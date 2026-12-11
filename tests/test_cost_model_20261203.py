"""Cost model (fees, funding, SL slippage) and the ×2 net-target sizing policy."""
import unittest
from unittest import mock

import cost_model
import db


def op(side="long", entry_type="market"):
    return dict(symbol="BTCUSDT", side=side, entry=100.0, margin=50.0, leverage=2.0,
                stop_loss=98.0 if side == "long" else 102.0, take_profit=102.0 if side == "long" else 98.0,
                entry_type=entry_type)


class CostModelTests(unittest.TestCase):
    def test_default_profile_is_hyperliquid_base_tier(self):
        name, profile = cost_model.active_profile()
        self.assertEqual(name, "hyperliquid_perp")
        self.assertEqual((profile["maker"], profile["taker"]), (0.00015, 0.00045))

    def test_take_profit_exit_is_maker_and_stop_is_taker(self):
        tp = cost_model.realized_costs(op(), 102.0, "take_profit")
        self.assertEqual((tp["entry_role"], tp["exit_role"]), ("taker", "maker"))
        self.assertAlmostEqual(tp["gross_pnl"], 2.0)
        self.assertAlmostEqual(tp["net_pnl"], 2.0 - 100 * 0.00045 - 102 * 0.00015, places=4)
        sl = cost_model.realized_costs(op(), 98.0, "stop_loss")
        self.assertEqual(sl["exit_role"], "taker")
        self.assertAlmostEqual(sl["net_pnl"], -2.0 - 0.045 - 98 * 0.00045, places=4)

    def test_filled_limit_entry_pays_maker(self):
        self.assertEqual(cost_model.realized_costs(op(entry_type="pending"), 102.0, "take_profit")["entry_role"], "maker")

    def test_funding_sign_long_pays_short_receives_within_window(self):
        events = [dict(fundingTime=1_500, fundingRate="0.0001", markPrice="100"),
                  dict(fundingTime=5_000, fundingRate="0.0001", markPrice="100")]  # outside window
        loader = lambda s, a, b: events
        long_costs = cost_model.realized_costs(op("long"), 100.0, "manual", start_ms=1_000, end_ms=2_000, funding_loader=loader)
        short_costs = cost_model.realized_costs(op("short"), 100.0, "manual", start_ms=1_000, end_ms=2_000, funding_loader=loader)
        self.assertAlmostEqual(long_costs["funding_pnl"], -0.01)   # 1 unit x 100 x 0.0001
        self.assertAlmostEqual(short_costs["funding_pnl"], 0.01)
        self.assertEqual(long_costs["funding_events"], 1)

    def test_funding_failure_is_recorded_not_fatal(self):
        def broken(*_):
            raise RuntimeError("binance down")
        costs = cost_model.realized_costs(op(), 100.0, "manual", start_ms=1, end_ms=2, funding_loader=broken)
        self.assertEqual((costs["funding_status"], costs["funding_pnl"]), ("unavailable", 0.0))

    def test_stop_fills_at_worse_observed_price(self):
        self.assertEqual(cost_model.stop_fill_price(op("long"), 97.5), 97.5)
        self.assertEqual(cost_model.stop_fill_price(op("long"), 98.4), 98.0)
        self.assertEqual(cost_model.stop_fill_price(op("short"), 102.6), 102.6)

    def test_minimum_notional_is_none_when_fees_exceed_distance(self):
        self.assertIsNone(cost_model.minimum_notional_for_net_target(20, 0.0006))
        self.assertGreater(cost_model.minimum_notional_for_net_target(20, 0.02), 1000)

    def test_unknown_profile_is_rejected(self):
        with mock.patch.dict("os.environ", {"SIM_COST_PROFILE": "nope"}):
            with self.assertRaises(ValueError): cost_model.active_profile()


class SchemaGuardTests(unittest.TestCase):
    def test_boot_fails_when_cost_columns_are_missing(self):
        class Fake:
            def execute(self, query, params=()):
                rows = [dict(table_name=t) for t in params[0]] if "information_schema.tables" in query else [dict(column_name="gross_pnl")]
                return mock.Mock(fetchall=lambda: rows)
        with self.assertRaises(RuntimeError) as ctx:
            db.verify_runtime_schema(Fake())
        self.assertIn("operations.cost_model_version", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
