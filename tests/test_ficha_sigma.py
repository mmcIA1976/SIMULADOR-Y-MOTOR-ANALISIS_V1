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
