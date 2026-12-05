"""Motor v2: σ (fase 0 definition), validated 24 h touch table and liquidation in the decision sheet."""
import math
import unittest

import numpy as np

import decision_sheet as ds
import ficha_sigma as fs

STEP = fs.STEP


def fake_klines(closes_by_time):
    def get_klines(symbol, interval, limit, start_time_ms=None, end_time_ms=None):
        ts = [t for t in sorted(closes_by_time) if start_time_ms <= t <= end_time_ms][:limit]
        return [[t, 0, 0, 0, closes_by_time[t], 0, t + STEP - 1] for t in ts]
    return get_klines


class SigmaTests(unittest.TestCase):
    def setUp(self):
        fs._cache.clear()
        rng = np.random.default_rng(1)
        self.now = 1_800_000_000_000 - (1_800_000_000_000 % STEP) + 60_000
        n = fs.WINDOW + 50
        t0 = (self.now // STEP) * STEP - n * STEP
        r = rng.normal(0, 0.002, n)
        self.closes = {t0 + i * STEP: float(100 * math.exp(r[: i + 1].sum())) for i in range(n)}

    def test_sigma_matches_the_lab_definition(self):
        got = fs.closes_5m('BTCUSDT', self.now, fake_klines(self.closes))
        s = fs.sigma_h(got, self.now, 24)
        last = (self.now // STEP) * STEP - STEP
        ts = [t for t in sorted(self.closes) if last - fs.WINDOW * STEP <= t <= last]
        r = np.diff(np.log([self.closes[t] for t in ts]))
        self.assertEqual(len(r), fs.WINDOW)
        self.assertAlmostEqual(s, float(np.std(r) * math.sqrt(24 * 12)), places=12)

    def test_unclosed_candle_is_ignored_and_cache_is_incremental(self):
        calls = []
        base = fake_klines(self.closes)
        def counting(*a, **k):
            calls.append(k['start_time_ms']); return base(*a, **k)
        fs.closes_5m('BTCUSDT', self.now, counting)
        n_first = len(calls)
        fs.closes_5m('BTCUSDT', self.now, counting)
        self.assertGreaterEqual(n_first, 6)
        self.assertEqual(len(calls), n_first)          # nothing new to fetch

    def test_insufficient_history_gives_none(self):
        few = dict(list(sorted(self.closes.items()))[-100:])
        self.assertIsNone(fs.sigma_h(few, self.now, 24))

    def test_touch_table_grid_and_bounds(self):
        self.assertAlmostEqual(fs.touch_24h(1.0)['probability'], 0.24615575396825398)
        mid = fs.touch_24h(1.25)['probability']
        self.assertAlmostEqual(mid, (0.24615575396825398 + 0.11879960317460317) / 2)
        self.assertEqual(fs.touch_24h(0.1)['bound'], 'above')
        self.assertEqual(fs.touch_24h(4.0)['bound'], 'below')

    def test_block_only_gives_touch_at_24h(self):
        k = fake_klines(self.closes)
        b24 = fs.block('BTCUSDT', 'long', 100.0, 99.0, 102.0, 24.0, self.now, k)
        b7d = fs.block('BTCUSDT', 'long', 100.0, 99.0, 102.0, 168.0, self.now, k)
        self.assertIn('touch_24h', b24)
        self.assertNotIn('touch_24h', b7d)
        self.assertAlmostEqual(b7d['sl_sigma'] / b24['sl_sigma'], math.sqrt(24 / 168), places=9)


class LiquidationTests(unittest.TestCase):
    def test_stop_beyond_liquidation_is_flagged_with_the_margin_loss(self):
        s = ds.build(side='long', entry=42888.8, stop=38000.0, take=50000.0, time_horizon='short_swing',
                     capital=1000.0, margin=200.0, leverage=10.0, entry_type='market', analysis={})
        self.assertTrue(s['liquidation']['stop_beyond'])
        self.assertAlmostEqual(s['liquidation']['price'], 42888.8 * (1 - 0.0995), delta=0.5)
        self.assertAlmostEqual(s['liquidation']['margin_lost'], 199.0)

    def test_short_and_safe_leverage(self):
        s = ds.build(side='short', entry=100.0, stop=104.0, take=90.0, time_horizon='intraday_wide',
                     capital=1000.0, margin=200.0, leverage=2.0, entry_type='market', analysis={})
        self.assertFalse(s['liquidation']['stop_beyond'])
        self.assertAlmostEqual(s['liquidation']['price'], 100.0 * (1 + 0.995 / 2), places=6)
        self.assertEqual(s['sigma'], {'available': False, 'reason': 'not_computed'})


if __name__ == '__main__':
    unittest.main()


class TrendTests(unittest.TestCase):
    """28-day trend (C1 / fase 0 H-V2-1): only at 7 d, sign of last closed close vs 28 d earlier."""

    def setUp(self):
        fs._cache.clear()
        self.now = 1_800_000_000_000 - (1_800_000_000_000 % STEP) + 60_000
        n = fs.WINDOW + 50
        t0 = (self.now // STEP) * STEP - n * STEP
        rng = np.random.default_rng(2)
        r = rng.normal(-0.00002, 0.002, n)
        self.closes = {t0 + i * STEP: float(100 * math.exp(r[: i + 1].sum())) for i in range(n)}

    def test_return_matches_c1_definition(self):
        last = (self.now // STEP) * STEP - STEP
        t = fs.trend_28d(self.closes, self.now, 'long')
        want = self.closes[last] / self.closes[last - 28 * 288 * STEP] - 1
        self.assertAlmostEqual(t['return_28d'], want, places=12)
        self.assertEqual(t['aligned'], want > 0)
        self.assertEqual(fs.trend_28d(self.closes, self.now, 'short')['aligned'], want < 0)

    def test_only_at_seven_days(self):
        k = fake_klines(self.closes)
        e = self.closes[max(self.closes)]
        b24 = fs.block('BTCUSDT', 'long', e, e * 0.98, e * 1.04, 24, self.now, k)
        b7 = fs.block('BTCUSDT', 'long', e, e * 0.98, e * 1.04, 168, self.now, k)
        self.assertNotIn('trend_28d', b24)
        self.assertTrue(b7['trend_28d']['available'])
        self.assertTrue(b7['trend_28d']['tested_pair'])

    def test_geometry_flag_and_untested_pair(self):
        k = fake_klines(self.closes)
        e = self.closes[max(self.closes)]
        b = fs.block('BTCUSDT', 'long', e, e * 0.98, e * 1.04, 168, self.now, k)
        sig = b['sigma_h']
        close = fs.block('BTCUSDT', 'long', e, e * math.exp(-1.5 * sig), e * math.exp(3 * sig), 168, self.now, k)
        self.assertTrue(close['trend_28d']['geometry_close'])
        far = fs.block('BTCUSDT', 'long', e, e * math.exp(-0.4 * sig), e * math.exp(3 * sig), 168, self.now, k)
        self.assertFalse(far['trend_28d']['geometry_close'])
        fs._cache.clear()
        other = fs.block('DOGEUSDT', 'long', e, e * 0.98, e * 1.04, 168, self.now, k)
        self.assertFalse(other['trend_28d']['tested_pair'])

    def test_reference_plan_follows_trend_and_sigma(self):
        k = fake_klines(self.closes)
        e = self.closes[max(self.closes)]
        b = fs.block('BTCUSDT', 'short', e, e * 1.02, e * 0.96, 168, self.now, k)
        t, sig = b['trend_28d'], b['sigma_h']
        refs = {r['key']: r for r in t['reference']}
        self.assertEqual(set(refs), {'wide', 'tight'})
        trend_side = 'long' if t['direction'] == 'up' else 'short'
        sign = 1 if trend_side == 'long' else -1
        for r in refs.values():
            self.assertEqual(r['side'], trend_side)
            self.assertAlmostEqual(r['stop'], e * math.exp(-sign * r['sl_sigma'] * sig), places=9)
            self.assertAlmostEqual(r['take'], e * math.exp(sign * r['tp_sigma'] * sig), places=9)
        self.assertTrue(refs['wide']['tested'])
        self.assertFalse(refs['tight']['tested'])
        self.assertEqual(sum(refs['wide']['exits'][:3]), refs['wide']['exits'][3])
        self.assertEqual(sum(refs['tight']['exits'][:3]), refs['tight']['exits'][3])
        fs._cache.clear()
        b14 = fs.block('BTCUSDT', 'short', e, e * 1.02, e * 0.96, 336, self.now, k)
        self.assertEqual([r['key'] for r in b14['trend_28d']['reference']], ['wide'])

    def test_reference_sizing_risks_one_percent(self):
        import decision_sheet as ds
        k = fake_klines(self.closes)
        e = self.closes[max(self.closes)]
        sig = fs.block('BTCUSDT', 'long', e, e * 0.98, e * 1.04, 168, self.now, k)
        sheet = ds.build(side='long', entry=e, stop=e * 0.98, take=e * 1.04, time_horizon='short_swing', capital=1000.0,
                         margin=50.0, leverage=2.0, entry_type='market', sigma=sig)
        for r in sheet['sigma']['trend_28d']['reference']:
            self.assertAlmostEqual(r['loss_usdt'], 10.0, places=3)
            self.assertAlmostEqual(r['margin'], r['notional'] / 2, places=3)
            self.assertEqual(r['leverage'], 2.0)

    def test_missing_candle_means_unavailable(self):
        last = (self.now // STEP) * STEP - STEP
        closes = dict(self.closes)
        del closes[last - 28 * 288 * STEP]
        self.assertFalse(fs.trend_28d(closes, self.now, 'long')['available'])


class FourteenDayTests(unittest.TestCase):
    def test_trend_at_14_days_uses_c1_evidence_and_no_touch(self):
        fs._cache.clear()
        now = 1_800_000_000_000 - (1_800_000_000_000 % STEP) + 60_000
        n = fs.WINDOW + 50
        t0 = (now // STEP) * STEP - n * STEP
        r = np.random.default_rng(3).normal(0, 0.002, n)
        closes = {t0 + i * STEP: float(100 * math.exp(r[: i + 1].sum())) for i in range(n)}
        e = closes[max(closes)]
        b = fs.block('ETHUSDT', 'short', e, e * 1.05, e * 0.9, 336, now, fake_klines(closes))
        self.assertNotIn('touch_24h', b)
        self.assertEqual(b['trend_28d']['horizon_hours'], 336.0)
        self.assertEqual([x['period'] for x in b['trend_28d']['evidence']], ['2020–22', '2025', '2026'])
        self.assertEqual(b['trend_28d']['evidence'][0]['short'], -10)

    def test_sheet_charges_funding_over_14_days(self):
        s = ds.build(side='long', entry=100.0, stop=95.0, take=110.0, time_horizon='swing_14d', capital=1000.0,
                     margin=100.0, leverage=2.0, entry_type='market', analysis={'last_settled_funding_rate': 0.0001})
        self.assertEqual(s['horizon_hours'], 336.0)
        self.assertAlmostEqual(s['per_notional']['funding_settlements'], 42.0)
