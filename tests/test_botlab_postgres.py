"""Bot laboratory against a REAL PostgreSQL. Runs only when BOTLAB_TEST_DATABASE_URL points to a disposable database.

Applies the migration, runs the real runner every 8 h over synthetic data (Binance fetches replaced),
checks what is stored equals the lab simulator, and reads it back through the API.
Never set this variable to a production database: the test drops and recreates the botlab_* tables.
"""
from contextlib import contextmanager
import os
from pathlib import Path
import unittest

import psycopg
from psycopg.rows import dict_row

from botlab import bots, engine, runner, store
from botlab import strategy_sim as sim
from tests.test_botlab import DAY, full_run, key, synthetic_market

URL = os.environ.get('BOTLAB_TEST_DATABASE_URL')
MIGRATION = Path(__file__).resolve().parents[1] / 'supabase' / 'migrations' / '20261204090000_botlab.sql'


@unittest.skipUnless(URL and ('localhost' in URL or '127.0.0.1' in URL), 'needs a disposable local PostgreSQL')
class PostgresRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with psycopg.connect(URL, autocommit=True) as db:
            for t in reversed(store.TABLES): db.execute(f'DROP TABLE IF EXISTS {t} CASCADE')
            db.execute(MIGRATION.read_text(encoding='utf-8'))
            db.execute(MIGRATION.read_text(encoding='utf-8'))          # idempotent
        cls.m = synthetic_market(days=170)
        m = cls.m

        def candles(symbol, start, now):
            out = {}
            a, b = max(0, m.index(start)), min(len(m.times) - 1, m.index(now // sim.STEP * sim.STEP - sim.STEP))
            for k in range(a, b + 1):
                if m.c[symbol][k] == m.c[symbol][k]: out[m.time(k)] = (m.o[symbol][k], m.h[symbol][k], m.l[symbol][k], m.c[symbol][k])
            return out

        def hourly(symbol, start, end):
            from botlab import binance
            out = {}
            for k in range(max(0, m.index(start)), min(len(m.times), m.index(end))):
                if (m.time(k) + sim.STEP) % binance.HOUR == 0 and m.c[symbol][k] == m.c[symbol][k] and m.time(k) + sim.STEP <= end:
                    out[m.time(k)] = float(m.c[symbol][k])
            return out

        def funding(symbol, start, now):
            t, r = m.funding[symbol]
            sel = (t >= start) & (t <= now)
            return t[sel], r[sel]

        cls.first_now = m.time(DAY * 70) + 3 * 3_600_000 + 60_000        # 03:01 UTC, day 70
        cls.results = []
        now = cls.first_now
        cls.last_now = m.time(DAY * 160)
        while now <= cls.last_now:
            cls.results.append(runner.run(URL, now_ms=now, fetch_candles=candles, fetch_funding=funding, fetch_hourly=hourly))
            now += 8 * 3_600_000
        cls.lab_start = runner.next_midnight_ms(cls.first_now)

    def test_runs_ok(self):
        self.assertTrue(all(r['status'] == 'ok' for r in self.results), [r['status'] for r in self.results][:5])
        self.assertFalse(self.results[-1]['conflicts'])

    def test_stored_trades_equal_lab_simulator(self):
        m = self.m
        last_candle_i = m.index((self.last_now // sim.STEP) * sim.STEP - sim.STEP)
        with psycopg.connect(URL, row_factory=dict_row) as db:
            for bot in bots.BOTS:
                rows = db.execute("SELECT * FROM botlab_positions WHERE bot_id = %s AND status = 'closed'", (bot['id'],)).fetchall()
                got = sorted(key(dict(symbol=r['symbol'], side=r['side'], entry_ms=store.ms(r['entry_at']), exit_ms=store.ms(r['exit_at']),
                                      entry=r['entry_price'], exit=r['exit_price'], reason=r['reason'], notional=r['notional'],
                                      net_pnl=r['net_pnl']), m) for r in rows)
                full = full_run(m, bot, self.lab_start, len(m.times) - 1)
                expected = sorted(key(t, m) for t in full if t['exit_i'] <= last_candle_i and t['reason'] != 'end_of_data')
                self.assertGreater(len(expected), 10, bot['id'])
                self.assertEqual(got, expected, bot['id'])

    def test_state_equity_and_runs(self):
        with psycopg.connect(URL, row_factory=dict_row) as db:
            st = {r['bot_id']: r for r in db.execute('SELECT * FROM botlab_state').fetchall()}
            for bot in bots.BOTS:
                closed = db.execute("SELECT coalesce(sum(net_pnl),0) AS s FROM botlab_positions WHERE bot_id = %s AND status='closed'", (bot['id'],)).fetchone()['s']
                self.assertAlmostEqual(st[bot['id']]['closed_net'], closed, places=6)
            eq = db.execute("SELECT count(DISTINCT bot_id) AS n, count(*) AS rows FROM botlab_equity").fetchone()
            self.assertEqual(eq['n'], len(bots.BOTS) + 1)                     # + BTC reference
            self.assertGreaterEqual(db.execute("SELECT count(*) AS n FROM botlab_runs WHERE status = 'ok'").fetchone()['n'], len(self.results))
            opens = db.execute("SELECT count(*) AS n FROM botlab_positions WHERE status = 'open' AND mark_price IS NULL").fetchone()['n']
            self.assertEqual(opens, 0)

    def test_rerun_is_idempotent(self):
        before = self._snapshot()
        m = self.m
        r = runner.run(URL, now_ms=self.last_now, fetch_candles=lambda s, a, b: {m.time(k): (m.o[s][k], m.h[s][k], m.l[s][k], m.c[s][k])
                       for k in range(max(0, m.index(a)), min(len(m.times) - 1, m.index(b // sim.STEP * sim.STEP - sim.STEP)) + 1) if m.c[s][k] == m.c[s][k]},
                       fetch_funding=lambda s, a, b: (m.funding[s][0][(m.funding[s][0] >= a) & (m.funding[s][0] <= b)],
                                                      m.funding[s][1][(m.funding[s][0] >= a) & (m.funding[s][0] <= b)]),
                       fetch_hourly=self._hourly)
        self.assertEqual(r['status'], 'ok')
        self.assertEqual(self._snapshot(), before)

    def _hourly(self, symbol, start, end):
        from botlab import binance
        m = self.m
        return {m.time(k): float(m.c[symbol][k]) for k in range(max(0, m.index(start)), min(len(m.times), m.index(end)))
                if (m.time(k) + sim.STEP) % binance.HOUR == 0 and m.c[symbol][k] == m.c[symbol][k] and m.time(k) + sim.STEP <= end}

    def _snapshot(self):
        with psycopg.connect(URL, row_factory=dict_row) as db:
            return [tuple(r.values()) for r in db.execute(
                "SELECT bot_id, symbol, entry_at, status, exit_at, round(net_pnl::numeric, 6) FROM botlab_positions ORDER BY 1, 2, 3").fetchall()]

    def test_api_reads_the_real_tables(self):
        from fastapi import HTTPException
        from botlab import api

        class Session:
            def __init__(self, conn): self.conn = conn
            def execute(self, q, params=()): return self.conn.execute(q.replace('?', '%s'), params)

        @contextmanager
        def connect():
            with psycopg.connect(URL, row_factory=dict_row) as c: yield Session(c)
        eps = {r.path: r.endpoint for r in api.make_router(lambda t: dict(id=1), connect, 'c').routes}
        ov = eps['/api/botlab/overview'](session_token='x')
        self.assertTrue(ov['available'])
        self.assertEqual({b['id'] for b in ov['bots']}, {b['id'] for b in bots.BOTS} | {runner.BENCHMARK_ID})
        c1 = next(b for b in ov['bots'] if b['id'] == 'c1')
        self.assertGreater(c1['closed_trades'], 10)
        self.assertGreater(len(c1['curve']), 30)
        det = eps['/api/botlab/bots/{bot_id}'](bot_id='c1f', session_token='x')
        self.assertTrue(det['closed'])
        self.assertTrue({p['reason'] for p in det['closed']} <= {'tp', 'sl', 'time', 'flip', 'stop_moved'})
        with self.assertRaises(HTTPException): eps['/api/botlab/bots/{bot_id}'](bot_id='nope', session_token='x')


if __name__ == '__main__':
    unittest.main()
