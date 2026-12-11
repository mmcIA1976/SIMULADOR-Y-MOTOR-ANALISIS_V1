"""Users are analysed only with the decision sheet at every horizon (11/12/2026).

The lab.4 engine is no longer run from /api/analyze (it stays only for the bots), and a LIMIT order
analysed with the sheet can be created without the old two-stage recommendation.
"""
import unittest
from pathlib import Path
from unittest import mock

import app


ROOT = Path(__file__).resolve().parents[1]


class UsersFichaOnlyTests(unittest.TestCase):
    def payload(self, horizon, entry_type="market"):
        return app.TradePayload(
            symbol="BTCUSDT", side="short", time_horizon=horizon, entry_type=entry_type,
            trigger_condition="price_gte" if entry_type == "pending" else None,
            entry=50000.0, margin=100.0, leverage=2.0, stop_loss=52000.0, take_profit=46000.0,
        )

    def test_every_horizon_is_ficha_only(self):
        self.assertEqual(app.FICHA_ONLY_HORIZONS, app.VALID_TIME_HORIZONS)

    def test_analyze_never_calls_the_old_engine(self):
        for horizon in sorted(app.VALID_TIME_HORIZONS):
            for entry_type in ("market", "pending"):
                with self.subTest(horizon=horizon, entry_type=entry_type), \
                        mock.patch.object(app, "current_user", return_value={"id": 1}), \
                        mock.patch.object(app, "analyze_ficha_only", return_value={"ficha_only": True}) as ficha, \
                        mock.patch.object(app, "analyze_trade", side_effect=AssertionError("lab.4 called")), \
                        mock.patch.object(app, "analyze_limit_trade", side_effect=AssertionError("lab.4 LIMIT called")):
                    result = app.analyze(self.payload(horizon, entry_type), session_token="x")
                    self.assertTrue(result["ficha_only"])
                    ficha.assert_called_once()

    def test_limit_order_no_longer_requires_the_two_stage_recommendation(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn("La orden LIMIT necesita su analisis previo", source)
        self.assertIn('if entry_type == "pending" and recommendation is not None and learning_enabled():', source)

    def test_learning_is_paused_by_default(self):
        with mock.patch.dict("os.environ", {}, clear=False):
            import os
            os.environ.pop("LEARNING_ENABLED", None)
            self.assertFalse(app.learning_enabled())
            with mock.patch.object(app, "refresh_learning_conclusions_with_db", side_effect=AssertionError), \
                    mock.patch.object(app, "refresh_learning_evaluations_with_db", side_effect=AssertionError):
                self.assertEqual(app.refresh_learning_conclusions(object()), [])
                self.assertEqual(app.refresh_learning_evaluations(object()), [])
        with mock.patch.dict("os.environ", {"LEARNING_ENABLED": "1"}):
            self.assertTrue(app.learning_enabled())

    def test_observation_monitors_are_removed(self):
        import os
        with mock.patch.dict("os.environ", {}, clear=False):
            os.environ.pop("OBSERVATION_MONITOR_ENABLED", None)
            self.assertFalse(app.observation_monitor_enabled())
            with self.assertRaises(app.HTTPException) as error:
                app.require_observation_monitor()
            self.assertEqual(error.exception.status_code, 410)
        js = (ROOT / "app.js").read_text(encoding="utf-8")
        self.assertIn("const OBSERVATION_MONITOR_ENABLED = false;", js)
        self.assertIn("if (!OBSERVATION_MONITOR_ENABLED) return false;", js)
        worker = (ROOT / "operation_worker.py").read_text(encoding="utf-8")
        self.assertIn("if not settings.dry_run and observation_monitor_enabled():", worker)

    def test_manual_close_has_no_post_close_observation(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("observation_status = 'MANUAL_CLOSED'", source)
        self.assertNotIn("final_pnl = ?, observation_until = ?, observation_status = 'OBSERVING',", source)

    def test_runtime_engine_badge_is_gone(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("runtimeEngineBadge", html)
        self.assertNotIn("El motor cambia pesos", html)


if __name__ == "__main__":
    unittest.main()
