"""Motor v2 beta decision sheet: identical kit to the lab, pure calculation, never breaks an analysis."""
from hashlib import sha256
from pathlib import Path
import unittest

import cost_model
import decision_kit as dk
import decision_sheet as ds

LAB = Path(__file__).resolve().parents[3] / 'trading_lab' / 'lab' / 'decision_kit.py'


class SyncTests(unittest.TestCase):
    @unittest.skipUnless(LAB.exists(), 'trading lab not present on this machine')
    def test_kit_is_identical_to_the_lab(self):
        norm = lambda path: path.read_bytes().replace(bytes([13, 10]), bytes([10]))
        here = Path(__file__).resolve().parents[1] / 'decision_kit.py'
        self.assertEqual(sha256(norm(here)).hexdigest(), sha256(norm(LAB)).hexdigest())


class SheetTests(unittest.TestCase):
    def build(self, **kw):
        args = dict(side='long', entry=96400.0, stop=95200.0, take=98800.0, time_horizon='intraday_wide',
                    capital=1000.0, margin=500.0, leverage=2.0, entry_type='market', analysis={})
        args.update(kw)
        return ds.build(**args)

    def test_sheet_matches_the_simulator_cost_model(self):
        s = self.build()
        self.assertTrue(s['available'])
        op = dict(symbol='BTCUSDT', side='long', entry=96400.0, margin=500.0, leverage=2.0, stop_loss=95200.0, entry_type='market')
        tp = cost_model.realized_costs(op, 98800.0, 'take_profit')['net_pnl']
        sl = cost_model.realized_costs(op, 95200.0, 'stop_loss')['net_pnl']
        self.assertAlmostEqual(s['chosen']['win_usdt'], tp, places=2)
        self.assertAlmostEqual(-s['chosen']['loss_usdt'], sl, places=2)
        self.assertEqual(s['funding_source'], 'unavailable_assumed_zero')
        self.assertEqual(s['horizon_hours'], 24.0)

    def test_horizons_and_pending_entry(self):
        self.assertEqual(self.build(time_horizon='intraday_short')['horizon_hours'], 4.0)
        self.assertEqual(self.build(time_horizon='short_swing')['horizon_hours'], 168.0)
        self.assertEqual(self.build(entry_type='pending')['per_notional']['fee_entry'], 0.00015)   # Hyperliquid maker

    def test_funding_rate_found_in_nested_analysis(self):
        analysis = {'snapshot': {'derivatives': {'funding_rate_pct': 0.01}}}
        self.assertAlmostEqual(ds.funding_rate_from(analysis), 0.0001)
        self.assertAlmostEqual(ds.funding_rate_from({'context': [{'last_settled_funding_rate': 1.78e-06}]}), 1.78e-06)
        s = self.build(analysis=analysis)
        self.assertEqual(s['funding_source'], 'analysis_latest_rate')
        self.assertLess(s['chosen']['funding_usdt'], 0)          # long pays positive funding (3 settlements)

    def test_invalid_plan_does_not_raise(self):
        s = self.build(stop=99000.0)                               # stop above entry for a LONG
        self.assertEqual(s, {'available': False, 'sheet_version': ds.SHEET_VERSION, 'error': 'ValueError'})

    def test_leverage_warning_only_above_simulator_x10(self):
        codes = {w['code'] for w in self.build(margin=100.0, leverage=10.0)['warnings']}
        self.assertNotIn('leverage_above_retail_limit', codes)
        codes = {w['code'] for w in self.build(margin=50.0, leverage=20.0)['warnings']}
        self.assertIn('leverage_above_retail_limit', codes)

    def test_suggested_size_capped_at_x10(self):
        s = self.build(stop=96395.0, take=96600.0)               # stop 0.005 % away: 1 % risk needs > x10
        self.assertEqual(s['suggested']['max_leverage'], 10.0)
        self.assertTrue(s['suggested']['capped_by_leverage'])
        self.assertAlmostEqual(s['suggested']['notional'], 10000.0, places=3)

    def test_sheet_is_small(self):
        import json
        self.assertLess(len(json.dumps(self.build())), 2500)


if __name__ == '__main__':
    unittest.main()
