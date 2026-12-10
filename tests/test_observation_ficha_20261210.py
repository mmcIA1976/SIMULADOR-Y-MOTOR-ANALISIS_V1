from __future__ import annotations

import math
import random
import unittest
from pathlib import Path

import observation_ficha as of
from operation_observation_learning import CHECKPOINT_QUALITIES, observation_closure_advisory

ROOT = Path(__file__).resolve().parents[1]
STEP = 300_000
NOW_MS = 1_786_000_000_000


def fake_klines(seed: int = 7, start_price: float = 100.0):
    rng = random.Random(seed)
    prices: dict[int, float] = {}

    def price_at(t: int) -> float:
        if t not in prices:
            prices[t] = start_price * math.exp(rng.gauss(0.0, 0.002) * 1.0)
        return prices[t]

    def get_klines(symbol, interval, limit, start_time_ms=None, end_time_ms=None):
        rows, t = [], int(start_time_ms)
        while t <= int(end_time_ms) and len(rows) < limit:
            rows.append([t, 0, 0, 0, price_at(t)])
            t += STEP
        return rows

    return get_klines


def operation(side="long", entry=100.0, stop=95.0, take=110.0, horizon="short_swing"):
    return {
        "id": 1, "symbol": f"TEST{side}{horizon}USDT", "side": side, "entry": entry,
        "stop_loss": stop, "take_profit": take, "margin": 100.0, "leverage": 5.0,
        "time_horizon": horizon, "entry_type": "market",
        "started_at": "2026-08-01T00:00:00+00:00",
    }


class ObservationFichaMathTests(unittest.TestCase):
    def test_driftless_odds_are_symmetric_and_side_free(self):
        self.assertAlmostEqual(of.driftless_tp_first("long", 100, 100 / 1.05, 105), 0.5, places=9)
        self.assertAlmostEqual(of.driftless_tp_first("short", 100, 105, 100 / 1.05), 0.5, places=9)
        # a closer stop makes the target less likely to come first
        self.assertLess(of.driftless_tp_first("long", 100, 98, 110), 0.5)

    def test_break_even_odds(self):
        self.assertAlmostEqual(of.break_even_odds(0.0, 40.0, -20.0), 20 / 60)
        self.assertEqual(of.break_even_odds(50.0, 40.0, -20.0), 1.0)
        self.assertIsNone(of.break_even_odds(0.0, -1.0, -1.0))


class ObservationFichaCheckpointTests(unittest.TestCase):
    def test_metrics_are_net_and_use_time_left(self):
        op = operation()
        m = of.checkpoint_metrics(op, 100.0, now_ms=NOW_MS, remaining_seconds=84 * 3600,
                                  get_klines=fake_klines())
        # flat price: closing now costs the two fees, nothing else
        self.assertLess(m["net_now"], 0.0)
        self.assertAlmostEqual(m["net_now"], -m["fees_now"], places=3)
        self.assertGreater(m["net_tp"], 0.0)
        self.assertLess(m["net_sl"], 0.0)
        self.assertTrue(m["sigma"]["available"])
        self.assertAlmostEqual(m["sigma"]["sigma_remaining"],
                               m["sigma"]["sigma_horizon"] * math.sqrt(84 / 168), places=12)
        self.assertGreater(m["break_even_odds"], 0.0)
        self.assertLess(m["break_even_odds"], 1.0)

    def test_finished_horizon_and_missing_history_keep_other_facts(self):
        op = operation(horizon="intraday_wide")
        m = of.checkpoint_metrics(op, 101.0, now_ms=NOW_MS, remaining_seconds=0, get_klines=fake_klines())
        self.assertEqual(m["sigma"]["reason"], "horizon_finished")
        empty = of.checkpoint_metrics({**operation(horizon="intraday_short"), "symbol": "NOHISTORYUSDT"}, 101.0, now_ms=NOW_MS,
                                      remaining_seconds=3600, get_klines=lambda *a, **k: [])
        self.assertFalse(empty["sigma"]["available"])
        self.assertIsNotNone(empty["tp_first_driftless"])

    def test_every_app_horizon_has_sigma(self):
        for horizon in ("intraday_short", "intraday_wide", "short_swing", "swing_14d"):
            m = of.checkpoint_metrics(operation(horizon=horizon), 100.0, now_ms=NOW_MS,
                                      remaining_seconds=3600, get_klines=fake_klines())
            self.assertTrue(m["sigma"]["available"], horizon)

    def test_short_profits_when_price_falls(self):
        op = operation(side="short", stop=105.0, take=90.0)
        m = of.checkpoint_metrics(op, 97.0, now_ms=NOW_MS, remaining_seconds=3600, get_klines=fake_klines())
        self.assertGreater(m["net_now"], 0.0)


class ObservationFichaReadingTests(unittest.TestCase):
    def view(self, p, need, net_now=5.0):
        return {"checkpoint_code": "1o1", "ficha": {
            "net_now": net_now, "net_tp": 40.0, "net_sl": -20.0, "tp_first_driftless": p,
            "break_even_odds": need, "remaining_seconds": 7200,
            "sigma": {"available": True, "sl_sigma": 2.5, "tp_sigma": 3.0}}}

    def test_reading_levels_and_wording(self):
        self.assertEqual(of.closure_reading([self.view(0.60, 0.40)])["level"], "hold_math")
        self.assertEqual(of.closure_reading([self.view(0.40, 0.60)])["level"], "close_math")
        reading = of.closure_reading([self.view(0.50, 0.49)])
        self.assertEqual(reading["level"], "equivalent")
        self.assertIn("Si cierras ahora: +5,00 USDT netos", reading["headline"])
        self.assertTrue(any("no toque ninguno" in r for r in reading["reasons"]))
        self.assertTrue(any("2,5 σ" in r and "3,0 σ" in r for r in reading["reasons"]))
        self.assertTrue(any("no una predicción" in r for r in reading["reasons"]))

    def test_monitor_uses_ficha_reading_and_never_flags_candidates(self):
        advisory = observation_closure_advisory([self.view(0.40, 0.60)])
        self.assertEqual(advisory["policy_version"], of.FICHA_OBSERVATION_VERSION)
        self.assertNotIn(advisory["level"], {"close_candidate", "protect_candidate"})
        self.assertEqual(of.closure_reading([])["level"], "waiting")


class ObservationFichaContractTests(unittest.TestCase):
    def test_quality_is_accepted_by_code_and_migration(self):
        self.assertIn("ficha_v2", CHECKPOINT_QUALITIES)
        sql = (ROOT / "supabase/migrations/20261210120000_observation_ficha_v2_checkpoints.sql").read_text(encoding="utf-8")
        self.assertIn("'ficha_v2'", sql)
        self.assertIn("recommendation_id IS NULL", sql)

    def test_live_control_no_longer_runs_the_old_engine(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        start = app.index("def record_operation_observation_checkpoint(")
        body = app[start:app.index('@app.post("/api/operations/{operation_id}/observation-checkpoints")')]
        self.assertNotIn("analyze_trade(", body)
        self.assertNotIn("INSERT INTO recommendations", body)
        self.assertIn("observation_ficha.checkpoint_metrics", body)
        self.assertNotIn("no está disponible a 14 días", app)


if __name__ == "__main__":
    unittest.main()
