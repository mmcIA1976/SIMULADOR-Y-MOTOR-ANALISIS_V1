"""Online bot laboratory: incremental runs must equal the lab simulator's single run."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import unittest

import numpy as np

from botlab import bots, engine
from botlab import strategy_sim as sim

LAB = Path(__file__).resolve().parents[2].parent / 'trading_lab' / 'lab'
DAY = 288


def synthetic_market(days=170, seed=7):
    rng = np.random.default_rng(seed)
    n = days * DAY
    start = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
    times = start + np.arange(n, dtype=np.int64) * sim.STEP
    o, h, l, c = {}, {}, {}, {}
    for k, s in enumerate(bots.SYMBOLS):
        regime = np.repeat(rng.normal(0, 0.00012, n // (DAY * 20) + 1), DAY * 20)[:n]
        r = regime + rng.normal(0, 0.002, n)
        close = 100 * (k + 1) * np.exp(np.cumsum(r))
        opn = np.concatenate([[close[0]], close[:-1]])
        wig = np.abs(rng.normal(0, 0.0015, n))
        o[s], c[s] = opn, close
        h[s], l[s] = np.maximum(opn, close) * (1 + wig), np.minimum(opn, close) * (1 - wig)
    o['INJUSDT'][DAY * 100 + 7] = np.nan                       # a missing candle
    for d in (h, l, c): d['INJUSDT'][DAY * 100 + 7] = np.nan
    ft = start + np.arange(0, n * sim.STEP, 8 * 3_600_000, dtype=np.int64) + 5
    funding = {s: (ft, rng.normal(0.00005, 0.0002, len(ft))) for s in bots.SYMBOLS}
    return sim.Market(times, o, h, l, c, tuple(bots.SYMBOLS), funding, {})


def full_run(m, bot, start_ms, end_i):
    cfg = sim.Config(**{**bot['sim'], 'start': datetime.fromtimestamp(start_ms / 1000, timezone.utc).strftime('%Y-%m-%dT%H:%M:%S'),
                        'end': datetime.fromtimestamp(m.time(end_i) / 1000, timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')})
    strat = engine.build_strategy(bot); strat.prepare(m)
    return sim.simulate(m, strat, cfg)['trades']


def fetched_market(m, fine_ms, coarse_ms, now_i):
    """What the runner builds: 5m candles from fine_ms, only hourly closes between coarse_ms and fine_ms."""
    from botlab import binance
    end_ms = m.time(now_i) + sim.STEP
    a5, ac = max(0, m.index(fine_ms)), max(0, m.index(coarse_ms))
    candles, hourly = {}, {}
    for s in m.symbols:
        candles[s] = {m.time(k): (m.o[s][k], m.h[s][k], m.l[s][k], m.c[s][k]) for k in range(a5, now_i + 1) if m.c[s][k] == m.c[s][k]}
        hourly[s] = {m.time(k): float(m.c[s][k]) for k in range(ac, a5) if (m.time(k) + sim.STEP) % binance.HOUR == 0
                     and m.c[s][k] == m.c[s][k] and m.time(k) + sim.STEP <= fine_ms}
    return binance.build_market(candles, m.funding, m.time(ac), hourly)


def incremental_run(m, bot, start_ms, end_i, every_candles):
    state = dict(start_ms=start_ms, last_decision_ms=start_ms - 1, closed_net=0.0, open=[])
    closed = []
    first_i = m.index(start_ms)
    for now_i in range(first_i, end_i + 1, every_candles):
        fine, coarse = engine.data_needs(bot, state, m.time(now_i))
        out = engine.step(fetched_market(m, fine, coarse, now_i), bot, state)
        closed += out['closed']
        keep = ('symbol', 'side', 'entry_ms', 'entry', 'tp_px', 'sl_px', 'notional', 'hold_i', 'policy', 'flip_days', 'risk', 'tag', 'sigma')
        state = dict(start_ms=start_ms, last_decision_ms=out['last_decision_ms'], closed_net=out['closed_net'],
                     open=[{k: p[k] for k in keep} for p in out['open']])
    return closed, state


def key(t, m):
    exit_ms = t['exit_ms'] if 'exit_ms' in t else m.time(t['exit_i']) + (0 if t['reason'] == 'flip' else sim.STEP)
    entry_ms = t['entry_ms'] if 'entry_ms' in t else m.time(t['entry_i'])
    # sigma comes from cumulative sums: a different window start changes only the last floating-point digits
    return (t['symbol'], t['side'], int(entry_ms), int(exit_ms), round(float(t['entry']), 6), round(float(t['exit']), 6),
            t['reason'], round(float(t['notional']), 4), round(float(t['net_pnl']), 4))


class EquivalenceTests(unittest.TestCase):
    def check(self, bot_id, every):
        m = synthetic_market()
        bot = bots.BY_ID[bot_id]
        start_ms, end_i = m.time(DAY * 70), len(m.times) - 1
        full = full_run(m, bot, start_ms, end_i)
        closed, state = incremental_run(m, bot, start_ms, end_i, every)
        # compare trades that the full run closed before the last incremental instant
        last_now = m.index(start_ms) + ((end_i - m.index(start_ms)) // every) * every
        expected = sorted(key(t, m) for t in full if t['exit_i'] <= last_now and t['reason'] != 'end_of_data')
        got = sorted(key(t, m) for t in closed)
        self.assertGreater(len(expected), 20)
        self.assertEqual(got, expected)

    def test_c1_hourly(self): self.check('c1', 12)
    def test_c1e_every_5h(self): self.check('c1e', 60)
    def test_c1f_flip_exits_hourly(self): self.check('c1f', 12)
    def test_aggressive_and_filter(self):
        self.check('c1e-agresivo', 36)
        self.check('c1e-filtro', 36)


class SyncTests(unittest.TestCase):
    @unittest.skipUnless(LAB.exists(), 'trading lab not present on this machine')
    def test_strategy_code_is_identical_to_the_lab(self):
        for name in ('strategy_sim.py', 'strategy_library.py'):
            norm = lambda path: path.read_bytes().replace(bytes([13, 10]), bytes([10]))      # git may convert line endings
            here = norm(Path(__file__).resolve().parents[1] / 'botlab' / name)
            self.assertEqual(sha256(here).hexdigest(), sha256(norm(LAB / name)).hexdigest(), name)

    def test_roster(self):
        self.assertEqual([b['id'] for b in bots.BOTS], ['c1', 'c1e', 'c1f', 'c1e-prudente', 'c1e-agresivo', 'c1e-filtro'])
        self.assertEqual(bots.C1E['stagger_cycle_days'], 14)
        self.assertEqual(bots.C1F['flip_lookback_days'], 28)
        self.assertTrue(all(b['sim']['max_leverage'] <= 2 for b in bots.BOTS))


if __name__ == '__main__':
    unittest.main()


class ApiTests(unittest.TestCase):
    def router(self, tables=()):
        from contextlib import contextmanager
        from fastapi import HTTPException
        from botlab import api

        class Rows:
            def __init__(self, rows): self.rows = rows
            def fetchall(self): return self.rows
            def fetchone(self): return self.rows[0] if self.rows else None

        class FakeDB:
            def execute(self, q, params=()):
                if 'information_schema' in q: return Rows([dict(table_name=t) for t in tables])
                return Rows([])

        @contextmanager
        def connect(): yield FakeDB()

        def current_user(token):
            if not token: raise HTTPException(status_code=401, detail='No autenticado')
            return dict(id=1)
        r = api.make_router(current_user, connect, 'cookie')
        return {route.path: route.endpoint for route in r.routes}

    def test_requires_session(self):
        from fastapi import HTTPException
        ep = self.router()['/api/botlab/overview']
        with self.assertRaises(HTTPException) as ctx: ep(session_token=None)
        self.assertEqual(ctx.exception.status_code, 401)

    def test_not_available_without_tables(self):
        self.assertEqual(self.router()['/api/botlab/overview'](session_token='x'), dict(available=False, bots=[]))

    def test_empty_lab(self):
        from botlab.store import TABLES
        out = self.router(TABLES)['/api/botlab/overview'](session_token='x')
        self.assertTrue(out['available']); self.assertEqual(out['bots'], [])

    def test_max_drawdown(self):
        from botlab.api import max_drawdown
        self.assertAlmostEqual(max_drawdown([1000, 1100, 990, 1200, 1080]), 0.1)


class RunnerHelpersTests(unittest.TestCase):
    def test_market_uses_last_candle_common_to_all_symbols(self):
        from botlab import binance
        t0 = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp() * 1000)
        a = {t0 + k * sim.STEP: (1, 1, 1, 1) for k in range(10)}
        b = {t0 + k * sim.STEP: (2, 2, 2, 2) for k in range(8)}
        m = binance.build_market({'BTCUSDT': a, 'ETHUSDT': b}, {}, t0)
        self.assertEqual(len(m.times), 8)

    def test_fetch_keeps_only_closed_candles(self):
        from botlab import binance
        t0 = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp() * 1000)
        now = t0 + 3 * sim.STEP + 100            # candle t0+3 is still forming
        rows = [[t0 + k * sim.STEP, 1, 2, 0.5, 1.5, 0, t0 + (k + 1) * sim.STEP - 1] for k in range(4)]
        got = binance.fetch_closed_candles('BTCUSDT', t0, now, get_klines=lambda *a, **k: rows)
        self.assertEqual(sorted(got), [t0, t0 + sim.STEP, t0 + 2 * sim.STEP])

    def test_new_bots_start_next_midnight(self):
        from botlab import runner
        t = int(datetime(2026, 12, 4, 15, 30, tzinfo=timezone.utc).timestamp() * 1000)
        self.assertEqual(runner.next_midnight_ms(t), int(datetime(2026, 12, 5, tzinfo=timezone.utc).timestamp() * 1000))


class ExpectationTests(unittest.TestCase):
    EXP = {'bots': {'c1': {'bands': {
        '30': {'return_pct': {'5': -4, '25': -1, '50': 0.5, '75': 3, '95': 8}, 'max_drawdown_pct': {'5': 1, '25': 2, '50': 3, '75': 4, '95': 6}},
        '90': {'return_pct': {'5': -7, '25': -1, '50': 3, '75': 7, '95': 12}, 'max_drawdown_pct': {'5': 2, '25': 3, '50': 5, '75': 7, '95': 9}}}}}}

    def test_statuses(self):
        from botlab.api import expectation
        self.assertEqual(expectation('c1', 10, -2, 1, self.EXP)['status'], 'demasiado_pronto')
        self.assertEqual(expectation('c1', 45, -2, 3, self.EXP)['status'], 'dentro')            # losing but normal
        self.assertEqual(expectation('c1', 45, -5, 3, self.EXP)['status'], 'por_debajo')
        self.assertEqual(expectation('c1', 45, 1, 7, self.EXP)['status'], 'por_debajo')        # drawdown beyond p95
        self.assertEqual(expectation('c1', 100, 13, 4, self.EXP)['horizon_days'], 90)
        self.assertEqual(expectation('c1', 100, 13, 4, self.EXP)['status'], 'por_encima')
        self.assertEqual(expectation('zz', 100, 0, 0, self.EXP)['status'], 'sin_referencia')

    def test_shipped_expectations_cover_every_bot(self):
        from botlab.api import EXPECTATIONS
        self.assertEqual(set(EXPECTATIONS['bots']), {b['id'] for b in bots.BOTS})
        self.assertEqual(EXPECTATIONS['horizons_days'], [30, 90, 180, 365])

    @unittest.skipUnless((LAB.parent / 'data' / 'botlab_expectations.json').exists(), 'trading lab data not present')
    def test_expectations_equal_the_lab_study(self):
        import json
        here = json.loads((Path(__file__).resolve().parents[1] / 'botlab' / 'expectations.json').read_text(encoding='utf-8'))
        lab = json.loads((LAB.parent / 'data' / 'botlab_expectations.json').read_text(encoding='utf-8'))
        self.assertEqual(here, lab)


class BandInterpolationTests(unittest.TestCase):
    def test_interpolates_between_horizons(self):
        from botlab.api import band_for_days
        bands = ExpectationTests.EXP['bots']['c1']['bands']
        b, h = band_for_days(bands, 60)                  # halfway between 30 and 90
        self.assertEqual(h, 60)
        self.assertAlmostEqual(b['return_pct']['95'], 10.0)
        self.assertAlmostEqual(b['max_drawdown_pct']['95'], 7.5)
        self.assertEqual(band_for_days(bands, 29), (None, 30))
        self.assertEqual(band_for_days(bands, 400)[1], 90)


class PacingTests(unittest.TestCase):
    def test_retries_while_budget_is_exhausted(self):
        from botlab import binance
        from binance_request_budget import BinanceDeferred
        calls, sleeps = [], []
        def flaky():
            calls.append(1)
            if len(calls) < 3: raise BinanceDeferred('binance_shared_budget_exhausted')
            return 'ok'
        self.assertEqual(binance._call(flaky, sleep=sleeps.append), 'ok')
        self.assertEqual(sleeps, [binance.RETRY_SECONDS, binance.RETRY_SECONDS, binance.PAUSE_SECONDS])

    def test_other_errors_are_not_retried(self):
        from botlab import binance
        def broken(): raise ValueError('x')
        with self.assertRaises(ValueError): binance._call(broken, sleep=lambda s: None)

    def test_hourly_closes_land_on_the_last_5m_candle(self):
        from botlab import binance
        t0 = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp() * 1000)
        rows = [[t0 + k * binance.HOUR, 1, 2, 0.5, 10.0 + k, 0, t0 + (k + 1) * binance.HOUR - 1] for k in range(3)]
        got = binance.fetch_hourly_closes('BTCUSDT', t0, t0 + 3 * binance.HOUR, get_klines=lambda *a, **k: rows)
        self.assertEqual(got, {t0 + binance.HOUR - sim.STEP: 10.0, t0 + 2 * binance.HOUR - sim.STEP: 11.0, t0 + 3 * binance.HOUR - sim.STEP: 12.0})


class DataNeedsTests(unittest.TestCase):
    def test_no_5m_history_between_decisions(self):
        bot = bots.BY_ID['c1e']
        d0 = int(datetime(2026, 12, 3, tzinfo=timezone.utc).timestamp() * 1000)
        state = dict(start_ms=d0, last_decision_ms=d0, closed_net=0.0, open=[dict(entry_ms=d0)])
        fine, coarse = engine.data_needs(bot, state, d0 + 9 * 3_600_000)          # 09:00, next decision tomorrow
        self.assertEqual(fine, d0)                                               # only since the open entry
        fine2, _ = engine.data_needs(bot, state, d0 + 24 * 3_600_000 + 7 * 60_000)  # 00:07 next day: decision pending
        self.assertEqual(fine2, d0 + engine.DAY_MS - 31 * engine.DAY_MS)

    def test_next_decision_is_on_the_daily_grid(self):
        bot = bots.BY_ID['c1']
        d0 = int(datetime(2026, 12, 3, tzinfo=timezone.utc).timestamp() * 1000)
        self.assertEqual(engine.next_decision_ms(bot, d0 + 1), d0 + engine.DAY_MS)
        self.assertEqual(engine.next_decision_ms(bot, d0), d0)
