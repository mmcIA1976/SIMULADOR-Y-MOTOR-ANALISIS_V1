import math
import unittest

import numpy as np

import ficha_contexto as fc

HOUR = fc.HOUR
DAY = fc.DAY
T0 = 1_780_000_000_000 // HOUR * HOUR


def op(symbol="BTCUSDT", side="long", entry=100.0, stop=99.0, take=102.0, lev=10.0, margin=100.0, reason="stop_loss",
       t=T0, horizon="intraday_wide"):
    return dict(symbol=symbol, side=side, entry=entry, stop_loss=stop, take_profit=take, leverage=lev, margin=margin,
                close_reason=reason, started_at=None, created_at=fc.datetime.fromtimestamp(t / 1000, fc.timezone.utc),
                time_horizon=horizon, mode="training")


class SigmaTests(unittest.TestCase):
    def test_hourly_sigma_definition(self):
        rng = np.random.default_rng(1)
        n = 31 * 24
        r = rng.normal(0, 0.01, n)
        closes = {T0 - (n - i) * HOUR: float(100 * math.exp(r[: i + 1].sum())) for i in range(n)}
        s = fc.sigma_at(closes, T0, 24)
        last_open = T0 - HOUR
        times = list(range(last_open - 30 * 24 * HOUR, last_open + HOUR, HOUR))
        c = np.log([closes[t] for t in times])
        self.assertAlmostEqual(s, float(np.diff(c).std() * math.sqrt(24)), places=12)

    def test_not_enough_hours(self):
        closes = {T0 - i * HOUR: 100.0 + i for i in range(1, 100)}
        self.assertIsNone(fc.sigma_at(closes, T0, 24))

    def test_hourly_cache_fetches_only_missing_edges(self):
        calls = []

        def klines(symbol, interval, limit, start_time_ms, end_time_ms):
            calls.append((start_time_ms, end_time_ms))
            return [[t, 0, 0, 0, 100.0] for t in range(start_time_ms, min(end_time_ms + 1, start_time_ms + limit * HOUR), HOUR)]

        fc._hourly.pop("TESTUSDT", None)
        fc.hourly_closes("TESTUSDT", T0 - 10 * DAY, T0, klines)
        n = len(calls)
        fc.hourly_closes("TESTUSDT", T0 - 10 * DAY, T0 + 2 * HOUR, klines)
        self.assertEqual(len(calls), n + 1)
        self.assertEqual(calls[-1][0], T0)
        fc._hourly.pop("TESTUSDT", None)


class HistoryTests(unittest.TestCase):
    def test_edge_reading_needs_50_resolved(self):
        rows = [fc.op_features(op(reason="take_profit" if i % 2 else "stop_loss", t=T0 + i * DAY)) for i in range(20)]
        self.assertEqual(fc.edge(rows)["reading"], "not_enough")
        self.assertEqual(fc.edge(rows)["n_resolved"], 20)

    def test_edge_equals_tp_share_minus_geometry(self):
        rows = [fc.op_features(op(reason="take_profit" if i % 6 == 0 else "stop_loss", t=T0 + i * DAY)) for i in range(60)]
        e = fc.edge(rows)
        p = math.log(100 / 99) / (math.log(100 / 99) + math.log(102 / 100))
        self.assertAlmostEqual(e["edge"], 10 / 60 - p, places=12)
        self.assertEqual(e["reading"], "below_chance")

    def test_margin_loss_uses_habitual_leverage_and_caps(self):
        rows = [fc.op_features(op(lev=10)) for _ in range(5)] + [fc.op_features(op(lev=150, stop=99.0))]
        m = fc.margin_loss_summary(rows)
        self.assertEqual(m["leverage"], 10.0)
        self.assertAlmostEqual(m["median"], 0.10, places=9)
        self.assertEqual(fc.op_features(op(lev=150))["margin_loss"], 0.995)

    def test_sigma_bins_only_with_20_ops(self):
        rows = [dict(sl_sigma=0.3, reason="stop_loss")] * 25 + [dict(sl_sigma=1.5, reason="take_profit")] * 5
        s = fc.sl_sigma_summary(rows)
        self.assertEqual([b["label"] for b in s["bins"]], ["menos de 0,5σ"])
        self.assertEqual(s["bins"][0]["sl_share"], 1.0)


class PortfolioTests(unittest.TestCase):
    def test_sum_and_liquidation_cap(self):
        a = op(symbol="ETHUSDT", lev=10, margin=100, stop=99.0)
        b = op(symbol="SOLUSDT", lev=200, margin=50, stop=99.0)        # SL beyond liquidation: whole margin
        self.assertAlmostEqual(fc.loss_at_sl(b), 50 * 0.995)
        p = fc.portfolio([a, b], dict(symbol="BTCUSDT", side="long", time_horizon="intraday_wide"), 10.0, 1000.0)
        self.assertAlmostEqual(p["total_loss"], fc.loss_at_sl(a) + 49.75 + 10.0)
        self.assertEqual([c["alt"] for c in p["co_sl"]], ["ETHUSDT", "SOLUSDT"])
        self.assertEqual(p["co_sl"][0]["conditional"], 0.79)
        self.assertEqual(p["n_eff"], 1.5)

    def test_no_btc_no_pair_and_inj_short_excluded(self):
        self.assertIsNone(fc.co_sl("ETHUSDT", "SOLUSDT", "long", 24))
        self.assertIsNone(fc.co_sl("BTCUSDT", "INJUSDT", "short", 24))
        self.assertEqual(fc.co_sl("INJUSDT", "BTCUSDT", "short", 4)["conditional"], 0.52)

    def test_opposite_side_not_counted(self):
        p = fc.portfolio([op(symbol="ETHUSDT", side="short", stop=101.0, take=98.0)],
                         dict(symbol="BTCUSDT", side="long", time_horizon="intraday_wide"), 10.0, 1000.0)
        self.assertEqual(p["co_sl"], [])
        self.assertIsNone(p["n_eff"])


class EventTests(unittest.TestCase):
    CAL = [dict(event="FOMC", utc_ms=T0 + 3 * HOUR, source=""), dict(event="CPI", utc_ms=T0 + 20 * HOUR, source="")]

    def test_window_by_horizon(self):
        self.assertEqual([e["event"] for e in fc.events(T0, 4, self.CAL)["items"]], ["FOMC"])
        self.assertEqual([e["event"] for e in fc.events(T0, 24, self.CAL)["items"]], ["FOMC", "CPI"])
        self.assertFalse(fc.events(T0, 168, self.CAL)["shown"])
        self.assertAlmostEqual(fc.events(T0, 4, self.CAL)["items"][0]["move_ratio"], math.sqrt(2.6))

    def test_calendar_file_parses_and_is_future(self):
        cal = fc.load_events()
        self.assertGreater(len(cal), 15)
        self.assertTrue(all(e["event"] in ("FOMC", "CPI") for e in cal))
        self.assertEqual(sorted(e["utc_ms"] for e in cal), [e["utc_ms"] for e in cal])


class BuildTests(unittest.TestCase):
    def test_build_with_fake_db_never_raises(self):
        class Cur:
            def __init__(self, rows): self.rows = rows
            def fetchall(self): return self.rows

        class Db:
            def execute(self, sql, params):
                return Cur([op(reason="stop_loss")] if "CLOSED" in sql else [op(symbol="ETHUSDT", reason=None)])

        def klines(*a, **k): raise RuntimeError("offline")

        out = fc.build(Db(), 1, dict(symbol="BTCUSDT", side="long", time_horizon="intraday_wide"),
                       dict(capital=1000.0, chosen=dict(loss_usdt=10.0), liquidation=dict(stop_beyond=False)), T0, klines)
        self.assertTrue(out["history"]["available"])
        self.assertEqual(out["history"]["sl_sigma"]["n"], 0)
        self.assertEqual(out["portfolio"]["open_positions"], 1)
        self.assertTrue(out["events"]["available"])


if __name__ == "__main__":
    unittest.main()
