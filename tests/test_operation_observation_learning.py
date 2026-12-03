from __future__ import annotations

import json
import os
import unittest
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from backfill_operation_404_observation import (
    CHECKPOINTS,
    EXIT_REFERENCES,
    REPORTED_CHECKPOINTS,
    probability_values,
)
from operation_observation_learning import (
    MAX_SESSION_SUMMARY_BYTES,
    OBSERVATION_ANALYSIS_TYPE,
    OBSERVATION_CONTRACT_VERSION,
    OBSERVATION_INTERVAL_CHOICES,
    OBSERVATION_PREDICTIVE_EVALUATOR_VERSION,
    OBSERVATION_STORAGE_PROFILE,
    RULE_LABELS,
    _rule_evolution,
    _probability_triplet,
    build_observation_episode_summary,
    build_observation_terminal_counterfactual_payload,
    compact_observation_snapshot,
    canonical_json,
    checkpoint_code,
    observation_interval_minutes,
    observation_closure_advisory,
    finalize_closed_observation_sessions,
    observation_next_due_at,
    observation_rule_signals,
    observation_snapshot_for_finalization,
    observation_session_is_due,
    payload_sha256,
)
from db import runtime_database_bootstrap_enabled
from app import compact_observation_analysis_payload


ROOT = Path(__file__).resolve().parents[1]


class OperationObservationLearningTests(unittest.TestCase):
    def test_evaluated_legacy_snapshot_remains_immutable_during_finalization(self) -> None:
        legacy = {
            "storage_profile": "observation-learning-compact-v0.2",
            "contract_version": "operation-observation-contract-v0.4",
            "symbol": "ETHUSDT",
            "probability_trace": {"stage_traces": []},
        }

        prepared, should_persist, preserved = (
            observation_snapshot_for_finalization(
                legacy,
                already_evaluated=True,
            )
        )

        self.assertIs(prepared, legacy)
        self.assertFalse(should_persist)
        self.assertTrue(preserved)

    def test_unevaluated_legacy_snapshot_upgrades_to_current_compact_contract(self) -> None:
        legacy = {
            "storage_profile": "observation-learning-compact-v0.2",
            "contract_version": "operation-observation-contract-v0.4",
            "symbol": "ETHUSDT",
            "probability_trace": {"stage_traces": []},
        }

        prepared, should_persist, preserved = (
            observation_snapshot_for_finalization(
                legacy,
                already_evaluated=False,
            )
        )

        self.assertEqual(prepared["storage_profile"], OBSERVATION_STORAGE_PROFILE)
        self.assertTrue(should_persist)
        self.assertFalse(preserved)

    def test_checkpoint_identity_is_stable_and_unambiguous(self) -> None:
        self.assertEqual(checkpoint_code(404, 1), "404o1")
        self.assertEqual(checkpoint_code(450, 27), "450o27")
        with self.assertRaises(ValueError):
            checkpoint_code(404, 0)

    def test_json_hash_is_deterministic(self) -> None:
        left = {"operation": 404, "signals": {"ema": 1, "book": -1}}
        right = {"signals": {"book": -1, "ema": 1}, "operation": 404}
        self.assertEqual(canonical_json(left), canonical_json(right))
        self.assertEqual(payload_sha256(left), payload_sha256(right))

    def test_probability_contract_accepts_reconstructed_rounding(self) -> None:
        tp, sl, unresolved = probability_values(50.2, 49.7)
        normalized = _probability_triplet(tp, sl, unresolved)
        self.assertAlmostEqual(sum(normalized), 1.0)
        with self.assertRaises(ValueError):
            _probability_triplet(0.5, None, 0.5)

    def test_live_observation_interval_choices_are_exact(self) -> None:
        self.assertEqual(
            OBSERVATION_INTERVAL_CHOICES,
            (5, 10, 15, 20, 30, 40, 60),
        )
        for interval in OBSERVATION_INTERVAL_CHOICES:
            self.assertEqual(observation_interval_minutes(interval), interval)
        for invalid in (0, 6, 90, None):
            with self.assertRaises(ValueError):
                observation_interval_minutes(invalid)

    def test_first_control_is_immediate_then_respects_selected_interval(self) -> None:
        started_at = datetime(2026, 9, 8, 10, 0, tzinfo=timezone.utc)
        new_session = {
            "status": "active",
            "operation_status": "OPEN",
            "planned_interval_minutes": 20,
            "stored_checkpoint_count": 0,
            "started_at": started_at.isoformat(),
        }
        self.assertEqual(observation_next_due_at(new_session), started_at)
        self.assertTrue(
            observation_session_is_due(new_session, now=started_at)
        )

        observed_session = {
            **new_session,
            "stored_checkpoint_count": 1,
            "last_checkpoint_at": started_at.isoformat(),
        }
        self.assertFalse(
            observation_session_is_due(
                observed_session,
                now=started_at + timedelta(minutes=19, seconds=59),
            )
        )
        self.assertTrue(
            observation_session_is_due(
                observed_session,
                now=started_at + timedelta(minutes=20),
            )
        )

    def test_observation_stops_as_soon_as_operation_is_closed(self) -> None:
        session = {
            "status": "active",
            "operation_status": "CLOSED",
            "planned_interval_minutes": 5,
            "stored_checkpoint_count": 0,
            "started_at": "2026-09-08T10:00:00+00:00",
        }
        self.assertFalse(
            observation_session_is_due(
                session,
                now="2026-09-08T12:00:00+00:00",
            )
        )

    def test_paused_observation_never_becomes_due(self) -> None:
        self.assertFalse(
            observation_session_is_due(
                {
                    "status": "paused",
                    "operation_status": "OPEN",
                    "planned_interval_minutes": 5,
                    "stored_checkpoint_count": 4,
                    "last_checkpoint_at": "2026-09-08T10:00:00+00:00",
                },
                now="2026-09-08T12:00:00+00:00",
            )
        )

    def test_monitor_exposes_quantitative_observational_rule_without_weight(self) -> None:
        signals = observation_rule_signals(
            {
                "side": "long",
                "stage_rule_traces": {
                    "intraday_short": [
                        {
                            "rule_id": "LIB-CAND-EMA-TREND-001",
                            "status": "evaluated_shadow",
                            "probability_effect": "none_observation_only",
                            "outputs": {
                                "side_adjusted_slope_atr": -0.35,
                                "side_adjusted_close_vs_ema50_log": -0.01,
                                "side_adjusted_ema50_vs_ema200_log": -0.006,
                            },
                        }
                    ]
                },
            }
        )
        self.assertEqual(len(signals), 1)
        self.assertEqual(signals[0]["category"], "observational")
        self.assertEqual(signals[0]["tone"], "adverse")
        self.assertEqual(len(signals[0]["metrics"]), 3)

    def test_partial_ema_trace_splits_active_and_observational_formulas(self) -> None:
        signals = observation_rule_signals(
            {
                "side": "long",
                "stage_rule_traces": {
                    "intraday_short": [
                        {
                            "rule_id": "LIB-CAND-EMA-TREND-001",
                            "status": "evaluated",
                            "probability_effect": (
                                "analog_distance_input_partial_formula"
                            ),
                            "active_probability_outputs": [
                                "side_adjusted_ema50_vs_ema200_log"
                            ],
                            "observational_outputs": [
                                "side_adjusted_close_vs_ema50_log",
                                "side_adjusted_slope_atr",
                            ],
                            "outputs": {
                                "side_adjusted_slope_atr": -0.35,
                                "side_adjusted_close_vs_ema50_log": -0.01,
                                "side_adjusted_ema50_vs_ema200_log": 0.006,
                            },
                        }
                    ]
                },
            }
        )
        self.assertEqual(len(signals), 2)
        by_role = {signal["formula_role"]: signal for signal in signals}
        active = by_role["active_probability_subset"]
        observational = by_role["observation_only_subset"]
        self.assertEqual(active["category"], "principal")
        self.assertEqual(
            [metric["key"] for metric in active["metrics"]],
            ["side_adjusted_ema50_vs_ema200_log"],
        )
        self.assertEqual(observational["category"], "observational")
        self.assertEqual(
            {metric["key"] for metric in observational["metrics"]},
            {
                "side_adjusted_close_vs_ema50_log",
                "side_adjusted_slope_atr",
            },
        )
        self.assertNotEqual(active["key"], observational["key"])

    def test_episode_evolution_keeps_partial_formula_roles_separate(self) -> None:
        evolution = _rule_evolution(
            [
                {
                    "checkpoint_code": "700o1",
                    "rule_signals": [
                        {
                            "stage": "intraday_short",
                            "rule_id": "LIB-CAND-EMA-TREND-001",
                            "formula_role": "active_probability_subset",
                            "formula_outputs": [
                                "side_adjusted_ema50_vs_ema200_log"
                            ],
                            "category": "principal",
                            "tone": "favorable",
                        },
                        {
                            "stage": "intraday_short",
                            "rule_id": "LIB-CAND-EMA-TREND-001",
                            "formula_role": "observation_only_subset",
                            "formula_outputs": [
                                "side_adjusted_close_vs_ema50_log",
                                "side_adjusted_slope_atr",
                            ],
                            "category": "observational",
                            "tone": "adverse",
                        },
                    ],
                }
            ],
            "tp",
        )
        self.assertEqual(len(evolution), 2)
        by_role = {row["formula_role"]: row for row in evolution}
        self.assertEqual(
            by_role["active_probability_subset"]["category"],
            "principal",
        )
        self.assertEqual(
            by_role["observation_only_subset"]["category"],
            "observational",
        )

    def test_episode_summary_stays_bounded_with_three_stage_rule_library(self) -> None:
        signals = [
            {
                "stage": stage,
                "rule_id": rule_id,
                "formula_role": "whole_rule",
                "formula_outputs": [
                    f"rolling_depth.samples[{index}].visible_notional"
                    for index in range(124)
                ],
                "category": "observational",
                "tone": "adverse",
            }
            for stage in ("intraday_short", "intraday_wide", "short_swing")
            for rule_id in RULE_LABELS
        ]
        checkpoint = {
            "id": 1,
            "checkpoint_number": 1,
            "checkpoint_code": "900o1",
            "observed_at": "2026-09-14T10:00:00+00:00",
            "market_price": 100.0,
            "unrealized_pnl": -2.0,
            "remaining_seconds": 86_400,
            "tp_probability": 0.30,
            "sl_probability": 0.60,
            "range_probability": 0.10,
            "decision": "watch",
            "decision_candidate": False,
            "contract_quality": "exact",
            "formal_learning_eligible": True,
            "recommendation_id": 10,
            "engine_version": "v0.10",
            "snapshot_json": "{}",
            "context_json": json.dumps({"monitor_rule_signals": signals}),
        }
        summary = build_observation_episode_summary(
            session={"id": 1},
            operation={
                "id": 900,
                "user_id": 1,
                "symbol": "ETHUSDT",
                "side": "long",
                "time_horizon": "short_swing",
                "entry": 100.0,
                "take_profit": 104.0,
                "stop_loss": 98.0,
                "margin": 100.0,
                "leverage": 2.0,
                "close_reason": "stop_loss",
                "final_pnl": -4.0,
                "closed_at": "2026-09-15T10:00:00+00:00",
            },
            checkpoints=[checkpoint],
            storage={"profile": OBSERVATION_STORAGE_PROFILE},
            opening_learning=None,
        )

        self.assertLessEqual(
            len(canonical_json(summary).encode("utf-8")),
            MAX_SESSION_SUMMARY_BYTES,
        )
        self.assertEqual(summary["counts"]["rule_series"], 48)
        self.assertEqual(
            set(summary["rule_evolution"]["stages"]),
            {"intraday_short", "intraday_wide", "short_swing"},
        )
        self.assertTrue(
            all(
                "formula_outputs" not in item
                for stage in summary["rule_evolution"]["stages"].values()
                for item in stage
            )
        )

    def test_long_episode_summary_references_evidence_instead_of_failing_close(self) -> None:
        signals = [
            {
                "stage": stage,
                "rule_id": f"TEST-RULE-{index:03d}",
                "formula_role": "observation_only_subset",
                "formula_outputs": [f"metric_{index}_{part}" for part in range(8)],
                "category": "observational",
                "tone": "adverse",
            }
            for stage in ("intraday_short", "intraday_wide", "short_swing")
            for index in range(100)
        ]
        checkpoint = {
            "id": 1,
            "checkpoint_number": 1,
            "checkpoint_code": "541o1",
            "observed_at": "2026-09-27T12:00:00+00:00",
            "market_price": 100.0,
            "unrealized_pnl": -1.0,
            "remaining_seconds": 86_400,
            "tp_probability": 0.4,
            "sl_probability": 0.5,
            "range_probability": 0.1,
            "decision": "watch",
            "decision_candidate": False,
            "contract_quality": "exact",
            "formal_learning_eligible": True,
            "recommendation_id": 10,
            "engine_version": "v0.11",
            "snapshot_json": "{}",
            "context_json": json.dumps({"monitor_rule_signals": signals}),
        }
        summary = build_observation_episode_summary(
            session={"id": 1},
            operation={
                "id": 541,
                "user_id": 1,
                "symbol": "BTCUSDT",
                "side": "long",
                "time_horizon": "short_swing",
                "entry": 100.0,
                "take_profit": 104.0,
                "stop_loss": 98.0,
                "margin": 100.0,
                "leverage": 2.0,
                "close_reason": "manual",
                "final_pnl": -1.0,
                "closed_at": "2026-10-01T10:00:00+00:00",
            },
            checkpoints=[checkpoint],
            storage={"profile": OBSERVATION_STORAGE_PROFILE},
            opening_learning=None,
        )
        self.assertEqual(summary["counts"]["rule_series"], 300)
        self.assertLessEqual(
            len(canonical_json(summary).encode("utf-8")),
            MAX_SESSION_SUMMARY_BYTES,
        )
        self.assertEqual(
            summary["rule_evolution"]["representation"],
            "checkpoint_reference",
        )
        self.assertEqual(
            summary["rule_evolution"]["stage_rule_counts"]["short_swing"],
            100,
        )

    def test_manual_close_does_not_run_observational_finalizer_in_transaction(self) -> None:
        from app import CloseOperationPayload, close_operation
        from app import __dict__ as app_namespace

        class Cursor:
            rowcount = 1

            def fetchone(self):
                return {
                    "id": 541,
                    "user_id": 3,
                    "symbol": "BTCUSDT",
                    "status": "OPEN",
                    "mode": "contest",
                    "contest_season_id": 1,
                }

        class Database:
            def execute(self, query, params=()):
                return Cursor()

        @contextmanager
        def fake_connect():
            yield Database()

        with (
            patch.dict(app_namespace, {"connect": fake_connect}),
            patch("app.current_user", return_value={"id": 3}),
            patch("app.require_fresh_worker_market_price", return_value={"price": 100.0, "captured_at": "t"}),
            patch("app.load_limit_operation_context", return_value={}),
            patch("app.operation_evaluation_expires_at", return_value=datetime.now(timezone.utc)),
            patch("app.realized_close", return_value=(1.25, {"gross_pnl": 1.35, "fee_entry": 0.05, "fee_exit": 0.05,
                                                             "funding_pnl": 0.0, "cost_model_version": "test"})),
            patch("app.persist_limit_closure_event"),
            patch("app.sync_user_cash_balance", return_value={"contest": {"cash_balance": 1001.25}}),
            patch("app.record_wallet_event"),
            patch("app.finalize_closed_observation_sessions", side_effect=ValueError("observation_episode_summary_too_large")) as finalizer,
        ):
            result = close_operation(
                541,
                CloseOperationPayload(close_price=100.0, close_reason="manual"),
                session_token="test",
            )

        self.assertEqual(result["status"], "CLOSED")
        finalizer.assert_not_called()

    def test_terminal_payload_uses_only_active_ema_formula_as_predictor(self) -> None:
        cross = "intraday_short::LIB-CAND-EMA-TREND-001::side_adjusted_ema50_vs_ema200_log"
        snapshot = compact_observation_snapshot(
            {
                "analysis_at": "2026-09-08T10:00:00+00:00",
                "data_cutoff_at": "2026-09-08T09:59:59+00:00",
                "evaluation_horizon_seconds": 14400,
                "symbol": "ETHUSDT",
                "side": "long",
                "time_horizon": "intraday_short",
                "entry": 100.0,
                "take_profit": 102.0,
                "stop_loss": 99.0,
                "probability_trace": {
                    "stage_traces": [
                        {
                            "time_horizon": "intraday_short",
                            "interval": "5m",
                            "current_feature_values": {cross: 0.008},
                        }
                    ]
                },
                "stage_rule_traces": {
                    "intraday_short": [
                        {
                            "rule_id": "LIB-CAND-EMA-TREND-001",
                            "status": "evaluated",
                            "probability_effect": (
                                "analog_distance_input_partial_formula"
                            ),
                            "active_probability_outputs": [
                                "side_adjusted_ema50_vs_ema200_log"
                            ],
                            "observational_outputs": [
                                "side_adjusted_close_vs_ema50_log",
                                "side_adjusted_slope_atr",
                            ],
                            "outputs": {
                                "side_adjusted_ema50_vs_ema200_log": 0.008,
                                "side_adjusted_close_vs_ema50_log": 0.003,
                                "side_adjusted_slope_atr": 0.2,
                            },
                        }
                    ]
                },
                "version_contract": {
                    "engine_version": "TP-SL-EMPIRICAL-ANALOG-v0.10",
                    "scoring_version": "historical-analog-first-touch-v0.10",
                },
            }
        )
        payload = build_observation_terminal_counterfactual_payload(
            operation={
                "id": 700,
                "user_id": 2,
                "symbol": "ETHUSDT",
                "side": "long",
                "time_horizon": "intraday_short",
                "take_profit": 102.0,
                "stop_loss": 99.0,
                "close_reason": "take_profit",
                "close_price": 102.0,
                "closed_at": "2026-09-08T11:00:00+00:00",
            },
            checkpoint={
                "recommendation_id": 1700,
                "observed_at": "2026-09-08T10:00:00+00:00",
                "market_price": 100.0,
                "tp_probability": 0.55,
                "sl_probability": 0.30,
                "range_probability": 0.15,
                "engine_version": "TP-SL-EMPIRICAL-ANALOG-v0.10",
            },
            snapshot=snapshot,
        )
        features = json.loads(payload["feature_values_json"])
        self.assertEqual(features, {cross: 0.008})
        self.assertEqual(
            payload["source_scoring_version"],
            "historical-analog-first-touch-v0.10",
        )

    def test_v011_terminal_payload_merges_all_executed_stage_inputs(self) -> None:
        short_path = (
            "intraday_short::M4-RULE-PATH-STRUCTURE-001::"
            "directional_path_efficiency_h"
        )
        short_volume = (
            "intraday_short::LIB-CAND-RELATIVE-VOLUME-001::"
            "log_relative_horizon_volume"
        )
        wide_volume = (
            "intraday_wide::LIB-CAND-RELATIVE-VOLUME-001::"
            "log_relative_horizon_volume"
        )
        snapshot = {
            "analysis_at": "2026-09-15T10:00:00+00:00",
            "data_cutoff_at": "2026-09-15T09:59:59+00:00",
            "evaluation_horizon_seconds": 86400,
            "symbol": "ETHUSDT",
            "side": "long",
            "time_horizon": "intraday_wide",
            "entry": 100.0,
            "take_profit": 102.0,
            "stop_loss": 99.0,
            "probability_trace": {
                "stage_traces": [
                    {
                        "time_horizon": "intraday_short",
                        "interval": "5m",
                        "current_feature_values": {short_path: 0.2},
                    },
                    {
                        "time_horizon": "intraday_wide",
                        "interval": "1h",
                        "current_feature_values": {
                            "intraday_short::log_context_sigma": -4.0,
                            short_volume: 0.3,
                            "intraday_wide::log_context_sigma": -3.2,
                            wide_volume: 0.4,
                        },
                    },
                ]
            },
            "version_contract": {
                "engine_version": "TP-SL-EMPIRICAL-ANALOG-v0.11",
                "scoring_version": "historical-analog-first-touch-v0.11",
            },
        }
        payload = build_observation_terminal_counterfactual_payload(
            operation={
                "id": 701,
                "user_id": 2,
                "symbol": "ETHUSDT",
                "side": "long",
                "time_horizon": "intraday_wide",
                "take_profit": 102.0,
                "stop_loss": 99.0,
                "close_reason": "take_profit",
                "close_price": 102.0,
                "closed_at": "2026-09-15T12:00:00+00:00",
            },
            checkpoint={
                "recommendation_id": 1701,
                "observed_at": "2026-09-15T10:00:00+00:00",
                "market_price": 100.0,
                "tp_probability": 0.55,
                "sl_probability": 0.30,
                "range_probability": 0.15,
                "engine_version": "TP-SL-EMPIRICAL-ANALOG-v0.11",
            },
            snapshot=snapshot,
        )
        features = json.loads(payload["feature_values_json"])
        self.assertEqual(
            features,
            {
                short_path: 0.2,
                "intraday_short::log_context_sigma": -4.0,
                short_volume: 0.3,
                "intraday_wide::log_context_sigma": -3.2,
                wide_volume: 0.4,
            },
        )
        self.assertEqual(
            payload["source_scoring_version"],
            "historical-analog-first-touch-v0.11",
        )

    def test_side_adjusted_primary_path_is_not_inverted_twice_for_short(self) -> None:
        signals = observation_rule_signals(
            {
                "side": "short",
                "stage_rule_traces": {
                    "intraday_short": [
                        {
                            "rule_id": "M4-RULE-PATH-STRUCTURE-001",
                            "status": "evaluated",
                            "probability_effect": "analog_distance_input",
                            "outputs": {"directional_path_efficiency_h": 0.25},
                        }
                    ]
                },
            }
        )
        self.assertEqual(signals[0]["category"], "principal")
        self.assertEqual(signals[0]["tone"], "favorable")
        self.assertEqual(signals[0]["score"], 0.25)

    def test_absorption_displacement_alone_is_context_not_fake_absorption(self) -> None:
        signals = observation_rule_signals(
            {
                "side": "long",
                "stage_rule_traces": {
                    "intraday_short": [
                        {
                            "rule_id": "LIB-CAND-ABSORPTION-001",
                            "status": "evaluated_shadow",
                            "probability_effect": "none_observation_only",
                            "outputs": {
                                "side_adjusted_horizon_displacement_atr": 1.8,
                            },
                        }
                    ]
                },
            }
        )
        self.assertEqual(signals[0]["tone"], "context")
        self.assertIsNone(signals[0]["score"])

    def test_compact_snapshot_keeps_evaluable_outputs_and_drops_raw_arrays(self) -> None:
        snapshot = {
            "analysis_at": "2026-09-08T10:00:00+00:00",
            "data_cutoff_at": "2026-09-08T09:59:59+00:00",
            "evaluation_horizon_seconds": 14400,
            "symbol": "BTCUSDT",
            "side": "long",
            "time_horizon": "intraday_short",
            "entry": 100.0,
            "take_profit": 102.0,
            "stop_loss": 99.0,
            "probability_trace": {
                "stage_traces": [
                    {
                        "stage_id": "stage_0_4h",
                        "time_horizon": "intraday_short",
                        "interval": "5m",
                        "current_feature_values": {"path": 0.4},
                        "ranked_candidates": [{"x": index} for index in range(500)],
                    }
                ]
            },
            "stage_rule_traces": {
                "intraday_short": [
                    {
                        "rule_id": "LIB-CAND-EMA-TREND-001",
                        "status": "evaluated_shadow",
                        "probability_effect": "none_observation_only",
                        "active_probability_outputs": [
                            "side_adjusted_ema50_vs_ema200_log"
                        ],
                        "observational_outputs": [
                            "side_adjusted_slope_atr"
                        ],
                        "inputs": {"candles": list(range(1000))},
                        "outputs": {
                            "side_adjusted_slope_atr": 0.4,
                            "walls": [{"price": index} for index in range(1000)],
                        },
                    }
                ]
            },
        }
        compact = compact_observation_snapshot(snapshot)
        encoded = json.dumps(compact)
        self.assertEqual(compact["storage_profile"], OBSERVATION_STORAGE_PROFILE)
        self.assertNotIn("ranked_candidates", encoded)
        self.assertNotIn("walls", encoded)
        self.assertNotIn("inputs", encoded)
        self.assertEqual(
            compact["stage_rule_traces"]["intraday_short"][0]["outputs"]
            ["side_adjusted_slope_atr"],
            0.4,
        )
        self.assertEqual(
            compact["stage_rule_traces"]["intraday_short"][0]
            ["active_probability_outputs"],
            ["side_adjusted_ema50_vs_ema200_log"],
        )
        self.assertEqual(
            compact["stage_rule_traces"]["intraday_short"][0]
            ["observational_outputs"],
            ["side_adjusted_slope_atr"],
        )
        self.assertLess(len(encoded.encode("utf-8")), 10_000)

    def test_terminal_event_resolves_observation_before_full_horizon_matures(self) -> None:
        snapshot = compact_observation_snapshot(
            {
                "analysis_at": "2026-09-08T10:00:00+00:00",
                "data_cutoff_at": "2026-09-08T09:59:59+00:00",
                "evaluation_horizon_seconds": 86400,
                "symbol": "BTCUSDT",
                "side": "short",
                "time_horizon": "intraday_wide",
                "entry": 100.0,
                "take_profit": 95.0,
                "stop_loss": 103.0,
                "probability_trace": {
                    "stage_traces": [
                        {
                            "time_horizon": "intraday_wide",
                            "interval": "1h",
                            "current_feature_values": {"path": 0.2},
                        }
                    ]
                },
                "stage_rule_traces": {},
            }
        )
        payload = build_observation_terminal_counterfactual_payload(
            operation={
                "id": 429,
                "user_id": 2,
                "symbol": "BTCUSDT",
                "side": "short",
                "time_horizon": "intraday_wide",
                "take_profit": 95.0,
                "stop_loss": 103.0,
                "close_reason": "stop_loss",
                "close_price": 103.0,
                "closed_at": "2026-09-08T11:00:00+00:00",
            },
            checkpoint={
                "recommendation_id": 1400,
                "observed_at": "2026-09-08T10:00:00+00:00",
                "market_price": 100.0,
                "tp_probability": 0.70,
                "sl_probability": 0.25,
                "range_probability": 0.05,
                "engine_version": "test",
            },
            snapshot=snapshot,
        )
        self.assertEqual(payload["evaluation_status"], "evaluated")
        self.assertEqual(payload["outcome_label"], "sl_first_within_horizon")
        self.assertEqual(
            payload["evaluation_expires_at"],
            "2026-09-09T10:00:00+00:00",
        )
        self.assertEqual(payload["evidence_source"], "operation_terminal_event")

    def test_terminal_payload_recovers_features_from_compact_stage_context(self) -> None:
        snapshot = {
            "storage_profile": OBSERVATION_STORAGE_PROFILE,
            "analysis_at": "2026-09-08T10:00:00+00:00",
            "data_cutoff_at": "2026-09-08T09:59:59+00:00",
            "evaluation_horizon_seconds": 86400,
            "symbol": "BTCUSDT",
            "side": "short",
            "time_horizon": "intraday_wide",
            "entry": 100.0,
            "probability_trace": {"stage_traces": []},
            "stage_contexts": {
                "intraday_wide": {
                    "time_horizon": "intraday_wide",
                    "interval": "1h",
                    "feature_values": {
                        "M4-RULE-PATH-STRUCTURE-001::directional_path_efficiency_h": 0.25,
                        "LIB-CAND-COMPRESSION-001::compression_vector.atr_rank": 0.40,
                    },
                }
            },
        }

        payload = build_observation_terminal_counterfactual_payload(
            operation={
                "id": 429,
                "user_id": 2,
                "symbol": "BTCUSDT",
                "side": "short",
                "time_horizon": "intraday_wide",
                "take_profit": 95.0,
                "stop_loss": 103.0,
                "close_reason": "stop_loss",
                "close_price": 103.0,
                "closed_at": "2026-09-08T11:00:00+00:00",
            },
            checkpoint={
                "recommendation_id": 1400,
                "observed_at": "2026-09-08T10:00:00+00:00",
                "market_price": 100.0,
                "tp_probability": 0.70,
                "sl_probability": 0.25,
                "range_probability": 0.05,
                "engine_version": "test",
            },
            snapshot=snapshot,
        )

        self.assertEqual(payload["pretrade_interval"], "1h")
        self.assertEqual(
            json.loads(payload["feature_values_json"])[
                "LIB-CAND-COMPRESSION-001::compression_vector.atr_rank"
            ],
            0.40,
        )
        self.assertNotIn("feature_values_source", payload)

    def test_close_candidate_requires_persistent_primary_risk_and_confirmation(self) -> None:
        checkpoints = []
        for number, tp, sl in (
            (1, 0.42, 0.38),
            (2, 0.32, 0.48),
            (3, 0.25, 0.57),
            (4, 0.20, 0.64),
        ):
            checkpoints.append(
                {
                    "checkpoint_code": f"500o{number}",
                    "tp_probability": tp,
                    "sl_probability": sl,
                    "range_probability": 1 - tp - sl,
                    "unrealized_pnl": -12.0,
                    "remaining_seconds": 3600,
                    "analysis_horizon_seconds": 14400,
                    "rule_signals": [
                        {
                            "category": "observational",
                            "tone": "adverse",
                            "label": "Alineación con EMA",
                        },
                        {
                            "category": "observational",
                            "tone": "adverse",
                            "label": "Persistencia del flujo ejecutado",
                        },
                    ],
                }
            )
        advisory = observation_closure_advisory(checkpoints)
        self.assertEqual(advisory["level"], "close_candidate")
        self.assertEqual(advisory["production_effect"], "none")
        self.assertGreaterEqual(len(advisory["reasons"]), 3)

    def test_profit_protection_requires_three_positive_economic_confirmations(self) -> None:
        checkpoints = [
            {
                "checkpoint_code": f"600o{number}",
                "tp_probability": 0.35,
                "sl_probability": 0.60,
                "range_probability": 0.05,
                "unrealized_pnl": pnl,
                "rule_signals": [],
            }
            for number, pnl in ((1, 4.0), (2, 5.0), (3, 6.0))
        ]
        advisory = observation_closure_advisory(
            checkpoints,
            terminal_pnl={"tp": 12.0, "sl": -10.0},
        )
        self.assertEqual(advisory["level"], "protect_candidate")
        self.assertEqual(advisory["economic_confirmation_count"], 3)
        self.assertGreater(advisory["model_expected_close_advantage"], 0.0)

    def test_observation_storage_does_not_duplicate_full_snapshot(self) -> None:
        compact = compact_observation_analysis_payload(
            {
                "snapshot": {"large_rule_trace": "x" * 100_000},
                "tp_probability": 0.4,
                "sl_probability": 0.3,
                "range_probability": 0.3,
                "engine_version": "test-engine",
                "observation_context": {"source_operation_id": 404},
            }
        )
        self.assertNotIn("snapshot", compact)
        self.assertEqual(
            compact["snapshot_location"],
            "recommendations.snapshot_json",
        )
        self.assertLess(len(json.dumps(compact).encode("utf-8")), 4_096)

    def test_operation_404_reconstruction_never_claims_missing_evidence(self) -> None:
        self.assertEqual(REPORTED_CHECKPOINTS, 47)
        self.assertEqual(len(CHECKPOINTS), 32)
        self.assertEqual(CHECKPOINTS[0][0], 16)
        self.assertEqual(CHECKPOINTS[-1][0], 47)
        self.assertTrue(all(row[1] for row in CHECKPOINTS))
        self.assertEqual(
            [row[0] for row in CHECKPOINTS if row[-1]],
            [25, 32, 43],
        )
        self.assertEqual(sorted(EXIT_REFERENCES), [25, 32, 33, 35, 39, 43, 44, 45, 46])

    def test_schema_and_migration_preserve_exact_vs_reconstructed_contract(self) -> None:
        schema = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8")
        migration = (
            ROOT
            / "supabase"
            / "migrations"
            / "20260908_operation_observation_learning.sql"
        ).read_text(encoding="utf-8")
        for sql in (schema, migration):
            self.assertIn("operation_observation_sessions", sql)
            self.assertIn("operation_observation_checkpoints", sql)
            self.assertIn("operation_exit_counterfactuals", sql)
            self.assertIn("formal_learning_eligible", sql)
            self.assertIn("reconstructed_partial", sql)
            self.assertIn("operation_observation_fact_is_append_only", sql)
            self.assertIn("production_effect = 'none'", sql)
        monitor_migration = (
            ROOT
            / "supabase"
            / "migrations"
            / "20260908_operation_observation_monitor.sql"
        ).read_text(encoding="utf-8")
        self.assertIn("operation_observation_session_events", monitor_migration)
        self.assertIn("status IN ('active', 'paused'", monitor_migration)
        self.assertIn("ENABLE ROW LEVEL SECURITY", monitor_migration)

    def test_application_keeps_observations_out_of_trade_creation(self) -> None:
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn(
            "WHERE operation_id = ? AND analysis_type IN ('pre_trade', 'pre_trade_limit')",
            source,
        )
        self.assertIn("AND analysis_type = ?", source)
        self.assertIn('expected_analysis_type = "pre_trade_limit" if entry_type == "pending" else "pre_trade"', source)
        self.assertIn(
            "AND analysis_type <> 'operation_observation'",
            source,
        )
        self.assertIn(
            '@app.post("/api/operations/{operation_id}/observation-checkpoints")',
            source,
        )
        self.assertEqual(OBSERVATION_ANALYSIS_TYPE, "operation_observation")
        self.assertEqual(
            OBSERVATION_CONTRACT_VERSION,
            "operation-observation-contract-v0.5",
        )
        self.assertIn(
            'OBSERVATION_OPERATOR_USERNAME = "mauriciomc"',
            source,
        )
        self.assertGreaterEqual(
            source.count("require_observation_operator(user)"),
            4,
        )

    def test_database_bootstrap_releases_relation_locks_before_indexes(self) -> None:
        source = (ROOT / "db.py").read_text(encoding="utf-8")
        update = (
            "UPDATE recommendations SET time_horizon = 'intraday_short' "
            "WHERE time_horizon IS NULL OR time_horizon = ''"
        )
        update_position = source.index(update)
        commit_position = source.index("db.commit()", update_position)
        index_position = source.index("create_indexes(db)", update_position)
        self.assertLess(commit_position, index_position)

    def test_railway_runtime_verifies_schema_without_running_ddl(self) -> None:
        with patch.dict(
            os.environ,
            {"RAILWAY_ENVIRONMENT": "production"},
            clear=False,
        ):
            os.environ.pop("DB_BOOTSTRAP_ON_STARTUP", None)
            self.assertFalse(runtime_database_bootstrap_enabled())
        with patch.dict(
            os.environ,
            {
                "RAILWAY_ENVIRONMENT": "production",
                "DB_BOOTSTRAP_ON_STARTUP": "true",
            },
            clear=False,
        ):
            self.assertTrue(runtime_database_bootstrap_enabled())

    def test_global_finalizer_does_not_bind_an_untyped_null_parameter(self) -> None:
        class EmptyCursor:
            @staticmethod
            def fetchall():
                return []

        class RecordingDb:
            def __init__(self):
                self.query = ""
                self.params = None

            def execute(self, query, params):
                self.query = query
                self.params = params
                return EmptyCursor()

        db = RecordingDb()

        self.assertEqual(finalize_closed_observation_sessions(db), 0)
        self.assertNotIn("? IS NULL", db.query)
        self.assertEqual(
            db.params,
            (OBSERVATION_PREDICTIVE_EVALUATOR_VERSION,),
        )

    def test_frontend_exposes_automatic_observation_schedule(self) -> None:
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        javascript = (ROOT / "app.js").read_text(encoding="utf-8")
        worker = (ROOT / "operation_worker.py").read_text(encoding="utf-8")
        self.assertIn('id="startObservationButton"', html)
        self.assertIn('id="observationInterval"', html)
        self.assertIn('id="observationMonitor"', html)
        self.assertIn('id="pauseObservationButton"', html)
        self.assertIn('id="resumeObservationButton"', html)
        self.assertIn('id="stopObservationButton"', html)
        self.assertGreater(html.index('id="observationMonitor"'), html.index('id="tradeChart"'))
        self.assertNotIn('id="recordObservationButton"', html)
        for interval in OBSERVATION_INTERVAL_CHOICES:
            self.assertIn(f'<option value="{interval}"', html)
        self.assertIn("changeObservationInterval", javascript)
        self.assertIn("renderObservationMonitor", javascript)
        self.assertIn("changeObservationState", javascript)
        self.assertNotIn("recordObservationCheckpoint", javascript)
        self.assertIn("run_observation_scheduler_loop", worker)
        self.assertIn("record_operation_observation_checkpoint", worker)
        self.assertIn(
            'const OBSERVATION_OPERATOR_USERNAME = "mauriciomc";',
            javascript,
        )
        self.assertIn("canManageOperationObservations()", javascript)

    def test_monitor_query_projects_only_rule_fields_from_legacy_snapshots(self) -> None:
        source = (ROOT / "operation_observation_learning.py").read_text(
            encoding="utf-8"
        )
        start = source.index("def observation_monitor_report(")
        end = source.index("def unified_predictive_inventory(", start)
        monitor_source = source[start:end]

        self.assertIn("after_checkpoint_number", monitor_source)
        self.assertIn("jsonb_build_object", monitor_source)
        self.assertNotIn("recommendation.snapshot_json,", monitor_source)
        self.assertIn('"incremental": after_checkpoint_number is not None', monitor_source)


if __name__ == "__main__":
    unittest.main()
