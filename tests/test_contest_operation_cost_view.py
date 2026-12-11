import unittest

import app


class ContestOperationCostViewTests(unittest.TestCase):
    def base(self, **extra):
        operation = dict(id=1, symbol="ETHUSDT", side="short", entry=1000.0, margin=200.0, leverage=5,
                         take_profit=900.0, stop_loss=1050.0, status="OPEN", entry_type="market",
                         time_horizon="short_swing", auto_close=1,
                         started_at="2026-12-10T10:00:00+00:00", triggered_at=None)
        operation.update(extra)
        return operation

    def test_open_operation_has_now_tp_sl_scenarios_net_of_fees(self):
        view = app.contest_operation_cost_view(self.base(), 990.0)
        self.assertEqual(view["entry_role"], "taker")
        self.assertAlmostEqual(view["now"]["gross_pnl"], 10.0)
        self.assertAlmostEqual(view["now"]["fee_entry"], 0.45)
        self.assertAlmostEqual(view["now"]["net_pnl"], 10.0 - 0.45 - 0.4455, places=3)
        self.assertAlmostEqual(view["at_tp"]["net_pnl"], 100.0 - 0.45 - 0.135, places=3)
        self.assertLess(view["at_sl"]["net_pnl"], -50.0)
        self.assertTrue(view["auto_close"])
        self.assertTrue(view["auto_close_at"].startswith("2026-12-17T10:00"))

    def test_closed_operation_uses_stored_costs_or_flags_legacy(self):
        closed = self.base(status="CLOSED", close_reason="take_profit", final_pnl=4.7, gross_pnl=5.05,
                           fee_pnl=-0.3, funding_pnl=-0.05, cost_model_version="v1", auto_close=0)
        view = app.contest_operation_cost_view(closed, None)
        self.assertEqual(view["closed"]["fee_pnl"], -0.3)
        self.assertEqual(view["closed"]["exit_role"], "maker")
        self.assertIsNone(view["auto_close_at"])
        legacy = app.contest_operation_cost_view(self.base(status="CLOSED", final_pnl=3.0), None)
        self.assertTrue(legacy["closed"]["legacy"])

    def test_evolution_skips_extremes_of_the_candle_before_entry(self):
        operation = self.base()
        klines = [[0, "1000", "1200", "800", "1000", 0, 59_999], [60_000, "1000", "1010", "980", "990", 0, 119_999]]
        result = app.operation_evolution_points(operation, klines, start_ms=30_000)
        self.assertEqual(len(result["points"]), 2)
        self.assertGreater(result["max_favorable_net"], 0)
        self.assertGreater(result["max_adverse_net"], -12.0)  # 1010 high (-10 gross, fees); 1200 pre-entry ignored


if __name__ == "__main__":
    unittest.main()
