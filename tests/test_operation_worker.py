import os
import sqlite3
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import app
import operation_worker


class RowsCursor:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.rows[0] if self.rows else None


class RowcountCursor:
    def __init__(self, rowcount):
        self.rowcount = rowcount


class ActiveSymbolsDb:
    def __init__(self, rows, watched_rows=None):
        self.rows = rows
        self.watched_rows = watched_rows or []
        self.queries = []

    def execute(self, query, params=None):
        self.queries.append((query, params))
        if "GROUP BY symbol" in query:
            return RowsCursor(self.rows)
        if "FROM market_price_state" in query:
            return RowsCursor(self.watched_rows)
        if "INSERT INTO market_price_state" in query:
            return RowcountCursor(1)
        if "status = 'PENDING_ENTRY'" in query:
            return RowsCursor([])
        raise AssertionError(f"Unexpected SQL in worker orchestration test: {query}")


class StaleCloseDb:
    def __init__(self, operation):
        self.operation = operation

    def execute(self, query, params=None):
        if "SELECT * FROM operations" in query:
            return RowsCursor([self.operation])
        if "UPDATE operations" in query:
            return RowcountCursor(0)
        raise AssertionError(f"Unexpected SQL in stale close test: {query}")


class ListOperationsReadOnlyDb:
    def __init__(self, operation):
        self.operation = operation

    def execute(self, query, params=None):
        if "FROM operations" in query and "WHERE user_id = ?" in query:
            return RowsCursor([self.operation])
        if "SELECT DISTINCT ON (operation_id)" in query:
            return RowsCursor([])
        if "FROM price_ticks" in query:
            return RowsCursor([])
        raise AssertionError(f"Unexpected write or query in operations GET: {query}")


def connect_factory_for(db):
    @contextmanager
    def factory():
        yield db

    return factory


class OperationWorkerTests(unittest.TestCase):
    def test_only_price_collection_inherits_critical_reserve(self):
        from binance_request_budget import _critical
        observed = []
        def price(_symbol):
            observed.append(("price", _critical.get()))
            return 100.0
        def candles(*_args, **_kwargs):
            observed.append(("candles", _critical.get()))
            return []
        operation_worker.collect_market_inputs(
            {"BTCUSDT": 0}, set(), operation_worker.WorkerState(),
            operation_worker.WorkerSettings(), 1_775_383_200_000,
            price_loader=price, kline_loader=candles,
        )
        self.assertEqual(observed, [("price", True), ("candles", False)])

    def test_deferred_observer_retries_after_provider_window(self):
        from fastapi import HTTPException
        from binance_request_budget import BinanceDeferred
        self.assertEqual(operation_worker.observation_retry_seconds(
            BinanceDeferred("budget", retry_after_seconds=42), 20), 42)
        self.assertEqual(operation_worker.observation_retry_seconds(
            HTTPException(503, {"details": {"exception_type": "BinanceDeferred",
                                            "retry_after_seconds": 34}}), 20), 34)
        self.assertEqual(operation_worker.observation_retry_seconds(
            HTTPException(503, "quote temporarily unavailable"), 20), 120)
        self.assertEqual(operation_worker.observation_retry_seconds(
            ValueError("invalid calculation"), 20), 1200)
        self.assertEqual(operation_worker.observation_retry_seconds(
            BinanceDeferred("ban", retry_after_seconds=3600), 20), 3600)

    def test_fresh_price_still_reaches_exit_check_when_candles_fail(self):
        db = ActiveSymbolsDb([{"symbol": "BTCUSDT", "scan_start": "2026-08-03T10:00:00+00:00"}])
        settings = operation_worker.WorkerSettings(reconcile_seconds=60)
        state = operation_worker.WorkerState()
        with (
            patch.object(operation_worker, "refresh_symbol_active_operations", return_value=({}, {})) as refresh,
            patch.object(operation_worker, "finalize_due_observations", return_value=[]),
        ):
            result = operation_worker.run_worker_cycle(
                state, settings, connect_factory=connect_factory_for(db),
                price_loader=Mock(return_value=84000.0),
                kline_loader=Mock(side_effect=RuntimeError("temporary_kline_failure")),
                now_ms=1_775_383_200_000,
            )
        self.assertEqual(refresh.call_count, 1)
        self.assertEqual(refresh.call_args.kwargs["market_klines"], [])
        self.assertEqual(result["market_symbols"], 1)
        self.assertEqual(result["failures"], 0)
        self.assertEqual(result["reconciliation_failures"], 1)
        self.assertFalse(result["reconciled"])
        self.assertIsNone(state.last_reconcile_ms)
        self.assertTrue(result["reconciliation_pending"])

        with patch.object(operation_worker, "refresh_symbol_active_operations", return_value=({}, {})) as refresh:
            kline_loader = Mock(side_effect=AssertionError("retry too early"))
            next_cycle = operation_worker.run_worker_cycle(
                state, settings, connect_factory=connect_factory_for(db),
                price_loader=Mock(return_value=84001.0), kline_loader=kline_loader,
                now_ms=1_775_383_210_000,
            )
        refresh.assert_called_once()
        kline_loader.assert_not_called()
        self.assertEqual(next_cycle["market_symbols"], 1)

    def test_environment_defaults_worker_to_dry_run(self):
        with patch.dict("os.environ", {}, clear=True):
            settings = operation_worker.WorkerSettings.from_env()

        self.assertTrue(settings.dry_run)
        self.assertFalse(settings.persist_exit_window)

    def test_dry_run_collects_market_data_without_processing_operations(self):
        db = ActiveSymbolsDb(
            [{"symbol": "BTCUSDT", "scan_start": "2026-08-03T10:00:00+00:00"}]
        )
        settings = operation_worker.WorkerSettings(dry_run=True)

        with (
            patch.object(operation_worker, "refresh_symbol_active_operations") as refresh,
            patch.object(operation_worker, "finalize_due_observations") as finalize,
        ):
            result = operation_worker.run_worker_cycle(
                operation_worker.WorkerState(),
                settings,
                connect_factory=connect_factory_for(db),
                price_loader=Mock(return_value=64000.0),
                kline_loader=Mock(return_value=[]),
                now_ms=1_775_383_200_000,
            )

        refresh.assert_not_called()
        finalize.assert_not_called()
        self.assertTrue(result["dry_run"])
        self.assertEqual(result["persisted_price_samples"], 0)

    def test_worker_cycle_publishes_replaceable_prices_without_periodic_samples(self):
        db = ActiveSymbolsDb(
            [
                {"symbol": "BTCUSDT", "scan_start": "2026-08-03T10:00:00+00:00"},
                {"symbol": "ETHUSDT", "scan_start": "2026-08-03T10:00:00+00:00"},
            ]
        )
        prices = {"BTCUSDT": 64000.0, "ETHUSDT": 3200.0}
        price_loader = Mock(side_effect=lambda symbol: prices[symbol])
        kline_loader = Mock(return_value=[])
        settings = operation_worker.WorkerSettings(
            poll_seconds=10,
            reconcile_seconds=60,
            persist_exit_window=False,
        )
        state = operation_worker.WorkerState()

        with (
            patch.object(operation_worker, "refresh_symbol_active_operations", return_value=({}, {})) as refresh,
            patch.object(operation_worker, "finalize_due_observations", return_value=[]),
        ):
            result = operation_worker.run_worker_cycle(
                state,
                settings,
                connect_factory=connect_factory_for(db),
                price_loader=price_loader,
                kline_loader=kline_loader,
                now_ms=1_775_383_200_000,
            )

        self.assertEqual(price_loader.call_count, 2)
        self.assertEqual(kline_loader.call_count, 2)
        self.assertEqual(refresh.call_count, 2)
        for call in refresh.call_args_list:
            self.assertEqual(call.kwargs["market_klines"], [])
            self.assertFalse(call.kwargs["persist_exit_window"])
        self.assertEqual(result["persisted_price_samples"], 0)
        self.assertEqual(result["published_price_states"], 2)
        self.assertEqual(result["failures"], 0)
        self.assertEqual(result["active_symbols"], 2)
        self.assertTrue(result["reconciled"])

    def test_autonomous_mode_keeps_all_candidate_symbols_in_worker_price_state(self):
        db = ActiveSymbolsDb([])
        settings = operation_worker.WorkerSettings(
            dry_run=True,
            autonomous_contest_enabled=True,
        )
        price_loader = Mock(return_value=100.0)

        result = operation_worker.run_worker_cycle(
            operation_worker.WorkerState(),
            settings,
            connect_factory=connect_factory_for(db),
            price_loader=price_loader,
            kline_loader=Mock(return_value=[]),
            now_ms=1_775_383_200_000,
        )

        self.assertEqual(price_loader.call_count, 6)
        self.assertEqual(result["requested_symbols"], 6)
        self.assertEqual(result["market_symbols"], 6)
        self.assertTrue(result["autonomous_contest_enabled"])
        self.assertEqual(result["failures"], 0)
        self.assertTrue(result["reconciled"])

    def test_ordinary_cycle_skips_historical_download(self):
        db = ActiveSymbolsDb(
            [{"symbol": "BTCUSDT", "scan_start": "2026-08-03T10:00:00+00:00"}]
        )
        settings = operation_worker.WorkerSettings(reconcile_seconds=60, persist_exit_window=False)
        now_ms = 1_775_383_200_000
        state = operation_worker.WorkerState(last_reconcile_ms=now_ms - 10_000)
        kline_loader = Mock(side_effect=AssertionError("klines should not be fetched"))

        with patch.object(operation_worker, "refresh_symbol_active_operations", return_value=({}, {})) as refresh:
            result = operation_worker.run_worker_cycle(
                state,
                settings,
                connect_factory=connect_factory_for(db),
                price_loader=Mock(return_value=64000.0),
                kline_loader=kline_loader,
                now_ms=now_ms,
            )

        kline_loader.assert_not_called()
        self.assertEqual(refresh.call_args.kwargs["market_klines"], [])
        self.assertFalse(result["reconciled"])
        self.assertEqual(result["persisted_price_samples"], 0)
        self.assertEqual(result["failures"], 0)

    def test_order_book_summary_publishes_on_first_sample_and_ready_transition(self):
        db = ActiveSymbolsDb(
            [{"symbol": "BTCUSDT", "scan_start": "2026-08-03T10:00:00+00:00"}]
        )
        settings = operation_worker.WorkerSettings(
            reconcile_seconds=60,
            order_book_observation_enabled=True,
            order_book_publish_seconds=30,
        )
        state = operation_worker.WorkerState()
        current_ms = {"value": 1_775_383_200_000}

        def depth_loader(_symbol, _limit):
            return {
                "receivedAt": current_ms["value"],
                "bids": [["99.99", "10"], ["99.98", "8"]],
                "asks": [["100.01", "10"], ["100.02", "8"]],
            }

        with (
            patch.object(operation_worker, "refresh_symbol_active_operations", return_value=({}, {})),
            patch.object(operation_worker, "finalize_due_observations", return_value=[]),
            patch.object(operation_worker, "publish_order_book_observations", return_value=1) as publish,
        ):
            for offset in (0, 10_000, 20_000, 30_000, 40_000, 50_000, 60_000):
                current_ms["value"] = 1_775_383_200_000 + offset
                operation_worker.run_worker_cycle(
                    state,
                    settings,
                    connect_factory=connect_factory_for(db),
                    price_loader=Mock(return_value=64_000.0),
                    kline_loader=Mock(return_value=[]),
                    depth_loader=depth_loader,
                    trade_loader=Mock(return_value=[]),
                    now_ms=current_ms["value"],
                )

        self.assertEqual(publish.call_count, 3)
        self.assertEqual(
            state.order_book_last_published_status["BTCUSDT"],
            "ready",
        )

    def test_failed_reconciliation_does_not_advance_market_cursor(self):
        db = ActiveSymbolsDb(
            [{"symbol": "BTCUSDT", "scan_start": "2026-08-03T10:00:00+00:00"}]
        )
        settings = operation_worker.WorkerSettings(reconcile_seconds=60)
        state = operation_worker.WorkerState(last_reconcile_ms=1_775_383_000_000)
        now_ms = 1_775_383_200_000

        with patch.object(operation_worker, "finalize_due_observations", return_value=[]):
            result = operation_worker.run_worker_cycle(
                state,
                settings,
                connect_factory=connect_factory_for(db),
                price_loader=Mock(side_effect=RuntimeError("provider unavailable")),
                kline_loader=Mock(return_value=[]),
                now_ms=now_ms,
            )

        self.assertEqual(result["failures"], 1)
        self.assertEqual(state.last_reconcile_ms, 1_775_383_000_000)

    def test_web_price_poll_is_read_only_when_worker_owns_transitions(self):
        captured_at = datetime.now(timezone.utc)
        db = ActiveSymbolsDb([])
        db.watched_rows = []

        def execute(query, params=None):
            db.queries.append((query, params))
            if "INSERT INTO market_price_state" in query:
                return RowcountCursor(1)
            if "FROM market_price_state" in query:
                return RowsCursor(
                    [
                        {
                            "symbol": "BTCUSDT",
                            "price": 64000.0,
                            "source": "binance_usdm_futures_ticker_batch",
                            "publisher": "operation_worker",
                            "captured_at": captured_at,
                            "watch_until": captured_at,
                            "requested_at": captured_at,
                            "updated_at": captured_at,
                        }
                    ]
                )
            raise AssertionError(f"Unexpected SQL in price test: {query}")

        db.execute = execute
        with (
            patch.object(app, "WEB_OPERATION_REFRESH_ENABLED", False),
            patch.object(app.market_data, "get_price") as get_price,
            patch.object(app, "connect", connect_factory_for(db)),
        ):
            result = app.price(symbol="BTCUSDT", record=True, session_token=None)

        get_price.assert_not_called()
        self.assertEqual(result["operation_processing"], "worker")
        self.assertEqual(result["authority"], "operation_worker")
        self.assertFalse(result["stale"])
        self.assertEqual(result["operation_ids"], [])
        self.assertEqual(result["closed_operations"], [])

    def test_worker_close_uses_one_compact_tick_instead_of_dense_window(self):
        db = sqlite3.connect(":memory:")
        db.row_factory = sqlite3.Row
        db.executescript(
            """
            CREATE TABLE operations (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                status TEXT NOT NULL,
                mode TEXT NOT NULL,
                entry REAL NOT NULL,
                stop_loss REAL NOT NULL,
                take_profit REAL NOT NULL,
                closed_at TEXT,
                close_price REAL,
                close_reason TEXT,
                final_pnl REAL,
                observation_status TEXT,
                observation_until TEXT,
                closing_note TEXT,
                learning_outcome TEXT,
                learning_summary TEXT,
                exit_evidence_json TEXT,
                contest_season_id INTEGER,
                gross_pnl REAL, fee_pnl REAL, funding_pnl REAL, cost_model_version TEXT, cost_details_json TEXT
            );
            INSERT INTO operations (
                id, user_id, symbol, side, status, mode, entry, stop_loss, take_profit
            ) VALUES (1, 7, 'BTCUSDT', 'long', 'OPEN', 'training', 100, 90, 110);
            """
        )
        compact_tick = Mock()
        dense_window = Mock()

        with (
            patch.object(
                app,
                "triggered_exit_from_market_path",
                return_value=(
                    "take_profit",
                    110.0,
                    "2026-08-03T10:15:00+00:00",
                    {"source": "test_market_path"},
                ),
            ),
            patch.object(app, "realized_close", return_value=(10.0, {"gross_pnl": 10.0, "fee_entry": 0.0, "fee_exit": 0.0, "funding_pnl": 0.0, "cost_model_version": "test"})),
            patch.object(app, "record_compact_exit_tick", compact_tick),
            patch.object(app, "record_exit_window_ticks", dense_window),
            patch.object(
                app,
                "sync_user_cash_balance",
                return_value={"training": {"cash_balance": 1010.0}},
            ),
            patch.object(app, "record_wallet_event"),
        ):
            result = app.close_triggered_open_operations(
                db,
                "BTCUSDT",
                110.0,
                market_klines=[],
                persist_exit_window=False,
            )

        self.assertIn(1, result)
        compact_tick.assert_called_once()
        dense_window.assert_not_called()
        row = db.execute("SELECT status, close_reason FROM operations WHERE id = 1").fetchone()
        self.assertEqual(row["status"], "CLOSED")
        self.assertEqual(row["close_reason"], "take_profit")
        db.close()

    def test_stale_close_candidate_does_not_repeat_side_effects(self):
        operation = {
            "id": 1,
            "user_id": 7,
            "symbol": "BTCUSDT",
            "side": "long",
            "status": "OPEN",
            "mode": "training",
            "entry": 100.0,
            "margin": 100.0,
            "leverage": 1.0,
            "stop_loss": 90.0,
            "take_profit": 110.0,
            "contest_season_id": None,
        }
        db = StaleCloseDb(operation)

        with (
            patch.object(
                app,
                "triggered_exit_from_market_path",
                return_value=(
                    "take_profit",
                    110.0,
                    "2026-08-03T10:15:00+00:00",
                    {"source": "test_market_path"},
                ),
            ),
            patch.object(app, "realized_close", return_value=(10.0, {"gross_pnl": 10.0, "fee_entry": 0.0, "fee_exit": 0.0, "funding_pnl": 0.0, "cost_model_version": "test"})),
            patch.object(app, "record_compact_exit_tick") as compact_tick,
            patch.object(app, "record_exit_window_ticks") as dense_window,
            patch.object(app, "sync_user_cash_balance") as sync_balance,
            patch.object(app, "record_wallet_event") as wallet_event,
        ):
            result = app.close_triggered_open_operations(
                db,
                "BTCUSDT",
                110.0,
                market_klines=[],
                persist_exit_window=False,
            )

        self.assertEqual(result, {})
        compact_tick.assert_not_called()
        dense_window.assert_not_called()
        sync_balance.assert_not_called()
        wallet_event.assert_not_called()

    def test_ticks_get_does_not_synthesize_historical_exit_data(self):
        db = sqlite3.connect(":memory:")
        db.row_factory = sqlite3.Row
        db.executescript(
            """
            CREATE TABLE operations (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                status TEXT NOT NULL,
                close_reason TEXT,
                close_price REAL,
                closed_at TEXT,
                closing_note TEXT,
                exit_evidence_json TEXT,
                gross_pnl REAL, fee_pnl REAL, funding_pnl REAL, cost_model_version TEXT, cost_details_json TEXT
            );
            CREATE TABLE price_ticks (
                id INTEGER PRIMARY KEY,
                operation_id INTEGER,
                symbol TEXT NOT NULL,
                price REAL NOT NULL,
                source TEXT NOT NULL,
                captured_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            INSERT INTO operations (
                id, user_id, symbol, status, close_reason, close_price,
                exit_evidence_json
            ) VALUES (
                1, 7, 'BTCUSDT', 'CLOSED', 'stop_loss', 90,
                '{"source":"test_market_path"}'
            );
            """
        )

        with (
            patch.object(app, "current_user", return_value={"id": 7}),
            patch.object(app, "connect", connect_factory_for(db)),
        ):
            result = app.operation_ticks(1, limit=20, session_token="test-token")

        tick_count = db.execute("SELECT COUNT(*) AS count FROM price_ticks").fetchone()["count"]
        self.assertEqual(result["ticks"], [])
        self.assertEqual(tick_count, 0)
        db.close()

    def test_operations_get_does_not_backfill_historical_exit_data(self):
        operation = {
            "id": 1,
            "user_id": 7,
            "symbol": "BTCUSDT",
            "status": "CLOSED",
            "close_reason": "stop_loss",
            "close_price": 90.0,
            "closed_at": None,
            "closing_note": None,
            "exit_evidence_json": '{"source":"test_market_path"}',
            "activation_evidence_json": None,
        }
        db = ListOperationsReadOnlyDb(operation)

        with (
            patch.object(app, "current_user", return_value={"id": 7}),
            patch.object(app, "connect", connect_factory_for(db)),
            patch.object(app, "finalize_due_observations"),
            patch.object(app, "refresh_learning_conclusions"),
        ):
            result = app.list_operations(session_token="test-token")

        self.assertEqual(len(result["operations"]), 1)
        self.assertEqual(result["operations"][0]["ticks"], [])

    def test_operations_list_never_loads_full_analysis_snapshots(self):
        source = (Path(app.__file__).resolve()).read_text(encoding="utf-8")
        start = source.index('def list_operations(')
        end = source.index('def operation_analysis_detail(', start)
        route_source = source[start:end]

        self.assertIn("RECOMMENDATION_SUMMARY_COLUMNS", route_source)
        self.assertNotIn("analysis_json", route_source)
        self.assertNotIn("snapshot_json", route_source)
        self.assertNotIn("limit_learning_snapshots", route_source)
        self.assertNotIn("refresh_learning_conclusions", route_source)

    def test_full_analysis_is_loaded_only_for_one_owned_operation(self):
        source = (Path(app.__file__).resolve()).read_text(encoding="utf-8")
        start = source.index('def operation_analysis_detail(')
        end = source.index('def parse_operation_status_snapshot_ids(', start)
        route_source = source[start:end]

        self.assertIn("WHERE operation_id = ? AND user_id = ?", route_source)
        self.assertIn("RECOMMENDATION_DETAIL_COLUMNS", route_source)
        self.assertIn("LIMIT 1", route_source)

    def test_avatar_response_is_immutable_and_uses_versioned_cache(self):
        with patch.object(
            app,
            "cached_avatar_bytes",
            return_value=(b"avatar", "image/png"),
        ) as loader:
            response = app.avatar_asset("user_7.png", v="2026-09-12")

        loader.assert_called_once_with(7, "2026-09-12")
        self.assertEqual(
            response.headers["cache-control"],
            "public, max-age=31536000, immutable",
        )

    def test_startup_runtime_maintenance_is_disabled_on_railway(self):
        with patch.dict(os.environ, {"RAILWAY_ENVIRONMENT": "production"}, clear=False):
            os.environ.pop("RUN_STARTUP_MAINTENANCE", None)
            self.assertFalse(app.startup_runtime_maintenance_enabled())

    def test_startup_runtime_maintenance_requires_explicit_railway_override(self):
        with patch.dict(
            os.environ,
            {
                "RAILWAY_ENVIRONMENT": "production",
                "RUN_STARTUP_MAINTENANCE": "true",
            },
            clear=False,
        ):
            self.assertTrue(app.startup_runtime_maintenance_enabled())

    def test_shared_symbol_klines_before_operation_start_are_ignored(self):
        operation = {
            "symbol": "BTCUSDT",
            "side": "long",
            "entry": 100.0,
            "stop_loss": 90.0,
            "take_profit": 110.0,
            "started_at": "2026-08-03T10:05:00+00:00",
            "created_at": "2026-08-03T10:05:00+00:00",
        }
        old_open_ms = int(datetime(2026, 8, 3, 10, 0, tzinfo=timezone.utc).timestamp() * 1000)
        old_kline = [old_open_ms, "100", "111", "99", "110", "1", old_open_ms + 59_999]

        trigger = app.triggered_exit_from_market_klines(operation, 100.0, [old_kline])

        self.assertIsNone(trigger)


if __name__ == "__main__":
    unittest.main()
