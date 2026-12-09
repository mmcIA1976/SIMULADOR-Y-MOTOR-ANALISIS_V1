"""Optional automatic close when the chosen horizon ends (market operations)."""
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import app


def make_db(started_at, auto_close, time_horizon="intraday_short"):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript(
        """
        CREATE TABLE operations (
            id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, symbol TEXT NOT NULL, side TEXT NOT NULL,
            status TEXT NOT NULL, mode TEXT NOT NULL, entry REAL NOT NULL, margin REAL, leverage REAL,
            stop_loss REAL NOT NULL, take_profit REAL NOT NULL, time_horizon TEXT, started_at TEXT,
            triggered_at TEXT, auto_close INTEGER, entry_type TEXT,
            closed_at TEXT, close_price REAL, close_reason TEXT, final_pnl REAL, observation_status TEXT,
            observation_until TEXT, closing_note TEXT, learning_outcome TEXT, learning_summary TEXT,
            exit_evidence_json TEXT, contest_season_id INTEGER,
            gross_pnl REAL, fee_pnl REAL, funding_pnl REAL, cost_model_version TEXT, cost_details_json TEXT
        );
        """
    )
    db.execute(
        """INSERT INTO operations (id, user_id, symbol, side, status, mode, entry, margin, leverage, stop_loss,
               take_profit, time_horizon, started_at, auto_close, entry_type)
           VALUES (1, 7, 'BTCUSDT', 'long', 'OPEN', 'training', 100, 100, 1, 90, 110, ?, ?, ?, 'market')""",
        (time_horizon, started_at, auto_close),
    )
    return db


def iso(dt):
    return dt.isoformat()


class AutoCloseExpiryTest(unittest.TestCase):
    def test_no_expiry_without_the_option(self):
        op = {"auto_close": 0, "time_horizon": "intraday_wide", "started_at": "2026-12-09T10:00:00+00:00"}
        self.assertIsNone(app.auto_close_expires_at(op))
        self.assertIsNone(app.auto_close_expires_at({**op, "auto_close": None}))

    def test_expiry_is_start_plus_horizon(self):
        op = {"auto_close": 1, "time_horizon": "intraday_wide", "started_at": "2026-12-09T10:00:00+00:00"}
        self.assertEqual(app.auto_close_expires_at(op), datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc))
        op14 = {**op, "time_horizon": "swing_14d"}
        self.assertEqual(app.auto_close_expires_at(op14), datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc))

    def test_activation_time_wins_over_creation(self):
        op = {"auto_close": 1, "time_horizon": "intraday_short", "started_at": "2026-12-09T10:00:00+00:00",
              "triggered_at": "2026-12-09T12:00:00+00:00"}
        self.assertEqual(app.auto_close_expires_at(op), datetime(2026, 12, 9, 16, 0, tzinfo=timezone.utc))

    def test_unknown_horizon_or_start_gives_no_expiry(self):
        self.assertIsNone(app.auto_close_expires_at({"auto_close": 1, "time_horizon": "x", "started_at": "2026-12-09T10:00:00+00:00"}))
        self.assertIsNone(app.auto_close_expires_at({"auto_close": 1, "time_horizon": "intraday_short"}))


class AutoCloseRunTest(unittest.TestCase):
    def run_close(self, db, trigger=None):
        path = Mock(return_value=trigger)
        with (
            patch.object(app, "load_limit_operation_context", return_value=None),
            patch.object(app, "triggered_exit_from_market_path", path),
            patch.object(app, "get_operation_klines_1m", return_value=[]),
            patch.object(app, "last_trade_price_in_window", return_value=105.0),
            patch.object(app, "realized_close", return_value=(4.8, {"gross_pnl": 5.0, "fee_entry": 0.1, "fee_exit": 0.1,
                                                                   "funding_pnl": 0.0, "cost_model_version": "test"})),
            patch.object(app, "record_compact_exit_tick"),
            patch.object(app, "record_exit_window_ticks"),
            patch.object(app, "sync_user_cash_balance", return_value={"training": {"cash_balance": 1004.8}}),
            patch.object(app, "record_wallet_event"),
        ):
            result = app.close_triggered_open_operations(db, "BTCUSDT", 104.0, market_klines=[], persist_exit_window=False)
        return result, path

    def test_closes_at_market_when_the_horizon_has_ended(self):
        db = make_db(iso(datetime.now(timezone.utc) - timedelta(hours=5)), 1)
        result, path = self.run_close(db)
        self.assertIn(1, result)
        self.assertFalse(path.call_args.kwargs["allow_current_price"])  # TP/SL only inside the horizon
        row = db.execute("SELECT status, close_reason, close_price, closing_note FROM operations WHERE id = 1").fetchone()
        self.assertEqual((row["status"], row["close_reason"], row["close_price"]), ("CLOSED", "outcome_expired", 105.0))
        self.assertIn("terminar el plazo", row["closing_note"])

    def test_tp_inside_the_horizon_still_wins(self):
        db = make_db(iso(datetime.now(timezone.utc) - timedelta(hours=5)), 1)
        result, _ = self.run_close(db, ("take_profit", 110.0, "2026-12-09T11:00:00+00:00", {"source": "t"}))
        self.assertEqual(result[1]["reason"], "take_profit")

    def test_without_the_option_it_stays_open(self):
        db = make_db(iso(datetime.now(timezone.utc) - timedelta(hours=5)), 0)
        result, path = self.run_close(db)
        self.assertEqual(result, {})
        self.assertTrue(path.call_args.kwargs["allow_current_price"])
        self.assertEqual(db.execute("SELECT status FROM operations").fetchone()["status"], "OPEN")

    def test_before_the_end_it_stays_open(self):
        db = make_db(iso(datetime.now(timezone.utc) - timedelta(hours=3)), 1)
        result, _ = self.run_close(db)
        self.assertEqual(result, {})
        self.assertEqual(db.execute("SELECT status FROM operations").fetchone()["status"], "OPEN")


class AutoClosePayloadTest(unittest.TestCase):
    def test_api_default_is_off_so_bots_are_unchanged(self):
        payload = app.CreateOperationPayload(symbol="BTCUSDT", side="long", time_horizon="intraday_wide",
                                             entry=100, margin=10, leverage=2, stop_loss=90, take_profit=110)
        self.assertFalse(payload.auto_close)


if __name__ == "__main__":
    unittest.main()
