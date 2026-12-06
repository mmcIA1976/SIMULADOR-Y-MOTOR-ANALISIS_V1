"""Fixes from the 03/12/2026 audit: manual close price, secret, liquidation, limits, cache."""
import json
import unittest
from contextlib import contextmanager
from unittest import mock

from fastapi import HTTPException, Response

import app
import security


class Row(dict):
    pass


class FakeDb:
    def __init__(self, operation):
        self.operation, self.updates = operation, []

    def execute(self, query, params=()):
        text = " ".join(query.split())
        if text.startswith("SELECT * FROM operations"):
            return mock.Mock(fetchone=lambda: Row(self.operation))
        if text.startswith("UPDATE operations"):
            self.updates.append(params)
            return mock.Mock(rowcount=1)
        return mock.Mock(rowcount=1, fetchone=lambda: None, fetchall=lambda: [])


def open_long():
    return dict(id=7, user_id=3, symbol="BTCUSDT", side="long", status="OPEN", entry=100.0, margin=10.0,
                leverage=5.0, stop_loss=95.0, take_profit=110.0, mode="training", contest_season_id=None)


class ManualCloseTests(unittest.TestCase):
    def run_close(self, client_price, worker_price):
        db = FakeDb(open_long())

        @contextmanager
        def connect():
            yield db

        patches = [
            mock.patch.object(app, "connect", connect),
            mock.patch.object(app, "current_user", return_value={"id": 3}),
            mock.patch.object(app, "require_fresh_worker_market_price", return_value={"price": worker_price, "captured_at": "t"}),
            mock.patch.object(app, "load_limit_operation_context", return_value=None),
            mock.patch.object(app, "operation_evaluation_expires_at", return_value=mock.Mock(isoformat=lambda: "x")),
            mock.patch.object(app, "persist_limit_closure_event"),
            mock.patch.object(app, "sync_user_cash_balance", return_value={"training": {"cash_balance": 1000.0}}),
            mock.patch.object(app, "record_wallet_event"),
            mock.patch.object(app, "_funding_history_loader", return_value=[]),
        ]
        for p in patches: p.start()
        try:
            result = app.close_operation(7, app.CloseOperationPayload(close_price=client_price), "token")
        finally:
            for p in patches: p.stop()
        return result, db.updates[0]

    def test_client_price_is_ignored_and_worker_price_sets_pnl(self):
        result, params = self.run_close(client_price=1_000_000.0, worker_price=102.0)
        self.assertEqual(params[1], 102.0)                       # close_price stored
        # Net of Hyperliquid taker fees on entry (50 * 0.00045) and exit (51 * 0.00045), from the worker price, not 1e6.
        self.assertAlmostEqual(result["final_pnl"], 1.0 - 50 * 0.00045 - 51 * 0.00045, places=4)
        evidence = json.loads(params[8])
        costs = json.loads(params[13])
        self.assertEqual((costs["gross_pnl"], costs["entry_role"], costs["exit_role"]), (1.0, "taker", "taker"))
        self.assertEqual(evidence["client_reported_price"], 1_000_000.0)
        self.assertEqual(evidence["source"], "worker_market_price_manual_close")

    def test_close_price_is_optional_for_clients(self):
        result, params = self.run_close(client_price=None, worker_price=98.0)
        self.assertAlmostEqual(result["final_pnl"], -1.0 - 50 * 0.00045 - 49 * 0.00045, places=4)


class SecretTests(unittest.TestCase):
    def test_production_rejects_published_short_or_empty_secret(self):
        for bad in ("dev-secret-change-before-production", "change-me-before-production", "", "short"):
            with self.assertRaises(RuntimeError): security.require_safe_secret(bad, production=True)
        security.require_safe_secret("x" * 16, production=True)
        security.require_safe_secret("dev-secret-change-before-production", production=False)

    def test_production_detection_and_secure_cookie(self):
        with mock.patch.dict("os.environ", {"RAILWAY_ENVIRONMENT_NAME": "production"}):
            self.assertTrue(security.is_production())
            response = Response(); app.set_session_cookie(response, 1)
            self.assertIn("secure", response.headers["set-cookie"].lower())
        with mock.patch.dict("os.environ", {"RAILWAY_ENVIRONMENT_NAME": "", "APP_ENV": ""}):
            self.assertFalse(security.is_production())


class LiquidationTests(unittest.TestCase):
    def test_stop_beyond_liquidation_is_rejected(self):
        app.validate_stop_before_liquidation(100.0, 95.0, 10.0)          # 50 % of margin
        with self.assertRaises(HTTPException):
            app.validate_stop_before_liquidation(100.0, 85.0, 10.0)      # 150 % of margin
        with self.assertRaises(HTTPException):
            app.validate_stop_before_liquidation(100.0, 110.0, 10.0)     # short side, 100 %


class LimiterTests(unittest.TestCase):
    def test_limits_block_after_threshold_and_expire(self):
        clock = [0.0]
        limiter = app.AttemptLimiter(clock=lambda: clock[0])
        for _ in range(3): limiter.record([("login_user", "ana")])
        with self.assertRaises(HTTPException) as ctx: limiter.check([("login_user", "ana", (3, 60))])
        self.assertEqual(ctx.exception.status_code, 429)
        limiter.check([("login_user", "otro", (3, 60))])
        clock[0] = 61.0
        limiter.check([("login_user", "ana", (3, 60))])

    def test_client_ip_prefers_forwarded_header(self):
        request = mock.Mock(headers={"x-forwarded-for": "1.2.3.4, 10.0.0.1"}, client=mock.Mock(host="10.0.0.1"))
        self.assertEqual(app.client_ip(request), "1.2.3.4")

    def test_register_requires_longer_password_for_new_accounts(self):
        request = mock.Mock(headers={}, client=mock.Mock(host="9.9.9.9"))
        with self.assertRaises(HTTPException) as ctx:
            app.register(app.AuthPayload(username="nuevo", password="123456"), Response(), request)
        self.assertEqual(ctx.exception.status_code, 400)


class MarketHistoryCacheTests(unittest.TestCase):
    def setUp(self): app._market_history_cache.clear()

    def test_identical_requests_reuse_one_call_within_window(self):
        calls = []
        loader = lambda s, l, e: calls.append((s, l, e)) or [[1]]
        app.cached_market_history_klines("BTCUSDT", 60, None, loader=loader, now=0.0)
        app.cached_market_history_klines("BTCUSDT", 60, None, loader=loader, now=10.0)
        self.assertEqual(len(calls), 1)
        app.cached_market_history_klines("BTCUSDT", 60, None, loader=loader, now=31.0)
        app.cached_market_history_klines("ETHUSDT", 60, None, loader=loader, now=31.0)
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
