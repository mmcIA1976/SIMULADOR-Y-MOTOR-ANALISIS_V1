from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

import db as dbmod


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.rows[0] if self.rows else None


class FakeDb:
    """Applies the backfill filters to in-memory recommendations."""

    def __init__(self, operations, recommendations):
        self.operations, self.recommendations, self.updates = operations, recommendations, []

    def execute(self, sql, params=()):
        if sql.lstrip().startswith("SELECT id, user_id, symbol, side, time_horizon"):
            return FakeCursor(self.operations)
        if "FROM recommendations" in sql:
            user_id, symbol, side, horizon, newest, oldest = params
            matches = [r for r in self.recommendations
                       if r["user_id"] == user_id and r["symbol"] == symbol and r["side"] == side
                       and r["operation_id"] is None and r["analysis_type"] == "pre_trade"
                       and r["time_horizon"] == horizon and oldest <= r["created_at"] <= newest]
            matches.sort(key=lambda r: r["created_at"], reverse=True)
            return FakeCursor(matches[:1])
        if sql.startswith("UPDATE recommendations"):
            self.updates.append(params)
            return FakeCursor([])
        raise AssertionError(sql)


NOW = datetime(2026, 12, 10, 9, 13, tzinfo=timezone.utc)


def rec(rid, minutes_before, horizon="swing_14d"):
    return {"id": rid, "user_id": 4, "symbol": "BTCUSDT", "side": "long", "operation_id": None,
            "analysis_type": "pre_trade", "time_horizon": horizon,
            "created_at": NOW - timedelta(minutes=minutes_before)}


class RecommendationLinkBackfillTests(unittest.TestCase):
    def run_backfill(self, recommendations):
        op = {"id": 211, "user_id": 4, "symbol": "BTCUSDT", "side": "long",
              "time_horizon": "swing_14d", "created_at": NOW}
        fake = FakeDb([op], recommendations)
        dbmod.backfill_recommendation_links(fake)
        return fake.updates

    def test_old_analysis_is_never_linked(self):
        self.assertEqual(self.run_backfill([rec(20, 5 * 24 * 60)]), [])

    def test_other_horizon_is_never_linked(self):
        self.assertEqual(self.run_backfill([rec(21, 5, horizon="intraday_wide")]), [])

    def test_recent_same_plan_analysis_is_linked(self):
        self.assertEqual(self.run_backfill([rec(20, 5 * 24 * 60), rec(22, 10)]), [(211, 22)])

    def test_minutes_before_accepts_naive_and_text(self):
        self.assertEqual(dbmod._minutes_before("2026-12-10T09:13:00", 30),
                         datetime(2026, 12, 10, 8, 43, tzinfo=timezone.utc))
        self.assertEqual(dbmod._minutes_before(NOW, 30), NOW - timedelta(minutes=30))


if __name__ == "__main__":
    unittest.main()
