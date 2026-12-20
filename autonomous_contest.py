from __future__ import annotations

import json
import logging
import math
import os
import time
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Iterable

import liquidation_data
import market_data
import autonomous_confirmation as entry_confirmation
import autonomous_scan_audit as scan_audit
import autonomous_market_guard as market_guard
import autonomous_confirmation_io as confirmation_io
import short_trade_planner as short_planner
import swing_trade_planner as swing_planner
from autonomous_sizing_diagnostics import SizingLimitError, rejection_outcome
from analysis_engine import TradeProposal
from analysis_engine_selection import ENGINE_VERSION as EMPIRICAL_ENGINE_VERSION
from analysis_engine_selection import result_version_contract
from market_price_state import fresh_market_prices
from observation_snapshot_codec import snapshot_rule_traces
from multiscale_feature_runtime import STAGE_PROFILES, _closed_material, required_candle_count
from order_book_observation_state import (
    get_order_book_observation_row,
    summarize_order_book_observation,
)
from served_analysis import NewEngineAnalysisError, analyze_trade
from sequential_production_runtime import fetch_klines_range, normalize_kline
from sequential_temporal_engine import selected_stage_order
from versioning import (
    APP_VERSION,
    DATA_CONTRACT_VERSION,
    DATA_SOURCE_VERSION,
    LEARNING_SCHEMA_VERSION,
    SCORING_VERSION,
    build_data_contract,
    current_version_contract,
)


logger = logging.getLogger("autonomous_contest")

POLICY_VERSION = "autonomous-contest-policy-v0.11-hourly-swing-20pct-8pp"
SIZING_POLICY_VERSION = "autonomous-capital-allocation-v4-funded-margin-min20-25"
ENTRY_POLICY_VERSION = "immediate-final-revalidation-v1"
STORAGE_VERSION = "autonomous-contest-storage-v0.1"
WIDE_GEOMETRY_VERSION = "wide-24h-neutral-reach-v1"
WIDE_REACH_QUANTILE = 0.25
WIDE_MAX_UNRESOLVED_PROBABILITY = 0.20
SYMBOLS = (
    "BTCUSDT",
    "ETHUSDT",
    "SOLUSDT",
    "BNBUSDT",
    "XRPUSDT",
    "INJUSDT",
)
MIN_TP_PROBABILITY = 0.30
MAX_UNRESOLVED_PROBABILITY = 0.20
MIN_ANALOGS_PER_STAGE = 80
SCAN_RELEASE_DELAY_SECONDS = 75
NON_PANEL_STORAGE_CAP_PER_UTC_DAY = 12
# This cap applies only to detailed counterfactual learning samples below.
# Every scan's scalar audit is complete and is not subject to a daily cap.
OBSERVATIONAL_JSON_BYTE_BUDGET = 12_000
MAX_EXECUTION_DRIFT_SIGMA_FRACTION = 0.10
MAX_EXECUTION_DRIFT_FLOOR = 0.0002
MAX_AUTONOMOUS_LEVERAGE = 10
# Planned gross payoff at TP, not a net-profit or execution guarantee.
MIN_TARGET_PROFIT_USDT = 20.0
MIN_TARGET_PROFIT_BY_HORIZON = {
    "intraday_short": 20.0, "intraday_wide": 25.0, "short_swing": 25.0,
}


@dataclass(frozen=True)
class ParticipantPolicy:
    code: str
    username: str
    display_name: str
    time_horizon: str
    cadence_minutes: int
    daily_operation_limit: int
    # Open positions plus pending entries reserving capital; enforced again
    # under the per-bot transaction lock immediately before insertion.
    max_open_positions: int
    edge_threshold: float
    # Neutral reference values used only while the analysis engine estimates
    # TP/SL probabilities. Real capital is assigned after candidate selection.
    analysis_reference_margin: float = 100.0
    analysis_reference_leverage: float = 1.0
    symbols: tuple[str, ...] = SYMBOLS

    @property
    def minimum_target_profit_usdt(self) -> float:
        return MIN_TARGET_PROFIT_BY_HORIZON[self.time_horizon]


PARTICIPANT_POLICIES = (
    ParticipantPolicy(
        code="auto_intraday_short",
        username="Bot_Intradia_Corto",
        display_name="Bot Intradia Corto",
        time_horizon="intraday_short",
        cadence_minutes=15,
        daily_operation_limit=3,
        max_open_positions=8,
        edge_threshold=0.08,
    ),
    ParticipantPolicy(
        code="auto_intraday_wide",
        username="Bot_Intradia_Medio",
        display_name="Bot Intradia Medio",
        time_horizon="intraday_wide",
        cadence_minutes=60,
        daily_operation_limit=2,
        max_open_positions=8,
        edge_threshold=0.08,
    ),
    ParticipantPolicy(
        code="auto_short_swing",
        username="Bot_Swing_Corto",
        display_name="Bot Swing Corto",
        time_horizon="short_swing",
        cadence_minutes=60,
        daily_operation_limit=1,
        max_open_positions=8,
        edge_threshold=0.08,
    ),
)

POLICY_BY_CODE = {policy.code: policy for policy in PARTICIPANT_POLICIES}


@dataclass
class Candidate:
    symbol: str
    side: str
    time_horizon: str
    analyzed_at: datetime
    entry: float | None = None
    take_profit: float | None = None
    stop_loss: float | None = None
    sigma: float | None = None
    tp_probability: float | None = None
    sl_probability: float | None = None
    unresolved_probability: float | None = None
    edge: float | None = None
    selected_analogs_min: int | None = None
    max_context_distance_ratio: float | None = None
    artifact_id: str | None = None
    analysis_status: str = "blocked"
    rejection_code: str | None = None
    analysis_result: dict | None = field(default=None, repr=False)
    observational_json: dict = field(default_factory=dict)
    confirmation: dict = field(default_factory=dict)
    trade_plan: dict = field(default_factory=dict)
    horizon_geometry: dict = field(default_factory=dict)
    entry_guard: dict = field(default_factory=dict)
    market_guard_context: dict = field(default_factory=dict, repr=False)
    market_guard_evidence: dict = field(default_factory=dict, repr=False)
    data_retry_seconds: float | None = None

    @property
    def eligible_base(self) -> bool:
        return (
            self.analysis_status == "evaluated"
            and self.entry_guard.get("status") not in {"blocked", "deferred"}
            and self.rejection_code is None
            and self.tp_probability is not None
            and self.sl_probability is not None
            and self.unresolved_probability is not None
            and self.edge is not None
            and self.tp_probability >= MIN_TP_PROBABILITY
            and self.unresolved_probability <= MAX_UNRESOLVED_PROBABILITY
            and (self.selected_analogs_min or 0) >= MIN_ANALOGS_PER_STAGE
        )

    def eligible_for(self, policy: ParticipantPolicy) -> bool:
        return (self.eligible_base and float(self.edge) + 1e-12 >= policy.edge_threshold
                and float(self.tp_probability) - float(self.sl_probability) + 1e-12 >= policy.edge_threshold
                and short_planner.symmetric_radius_fraction(
                    self.entry, self.take_profit, self.stop_loss, self.side) is not None
                and (policy.code != "auto_intraday_wide"
                     or float(self.unresolved_probability) <= WIDE_MAX_UNRESOLVED_PROBABILITY)
                and (policy.code != "auto_intraday_short" or (
                    float(self.tp_probability) >= short_planner.MIN_TP_PROBABILITY
                    and short_planner.passes_forecast(self))))


@dataclass(frozen=True)
class PositionSizing:
    margin: float
    leverage: int
    available_cash: float
    margin_fraction: float
    notional: float
    reward_price_fraction: float
    risk_price_fraction: float
    reward_risk_ratio: float
    conditional_win_probability: float
    resolved_probability: float
    normalized_advantage: float
    target_margin_fraction: float
    target_sl_risk_fraction: float | None
    maximum_sl_loss_usdt: float | None
    estimated_tp_pnl: float
    estimated_sl_pnl: float
    expected_pnl: float
    minimum_target_profit_usdt: float

    def as_dict(self) -> dict[str, Any]:
        return {
            "policy_version": SIZING_POLICY_VERSION,
            "probability_effect": "none_post_selection_only",
            "margin": self.margin,
            "leverage": self.leverage,
            "available_cash": self.available_cash,
            "margin_fraction": self.margin_fraction,
            "notional": self.notional,
            "reward_price_fraction": self.reward_price_fraction,
            "risk_price_fraction": self.risk_price_fraction,
            "reward_risk_ratio": self.reward_risk_ratio,
            "conditional_win_probability": self.conditional_win_probability,
            "resolved_probability": self.resolved_probability,
            "normalized_advantage": self.normalized_advantage,
            "target_margin_fraction": self.target_margin_fraction,
            "target_sl_risk_fraction": self.target_sl_risk_fraction,
            "estimated_tp_pnl": self.estimated_tp_pnl,
            "estimated_sl_pnl": self.estimated_sl_pnl,
            "expected_pnl": self.expected_pnl,
            "minimum_target_profit_usdt": self.minimum_target_profit_usdt,
            "profit_basis": "price_gross_excludes_fees_and_funding",
            "maximum_sl_loss_usdt": self.maximum_sl_loss_usdt,
            "max_leverage": MAX_AUTONOMOUS_LEVERAGE,
            "allocation_method": "minimum_target_funded_margin",
            "capital_requirement": "reserved_margin_within_available_cash",
            "loss_budget_policy": "no_probability_based_percentage_cap",
            "leverage_selection": "highest_allowed_with_planned_sl_funded",
            "estimated_sl_loss_cash_fraction": abs(self.estimated_sl_pnl) / self.available_cash,
        }


def determine_position_sizing(
    candidate: Candidate,
    available_cash: float,
) -> PositionSizing:
    """Assign capital after analysis without feeding execution into probability.

    Cash funds reserved margin. TP/SL distances determine notional and planned
    payoff/loss. The selected probability edge is recorded, never converted to
    another percentage-of-cash risk budget. Historical budget fields remain
    readable and are null for this policy.
    """
    cash = float(available_cash)
    minimum_profit = MIN_TARGET_PROFIT_BY_HORIZON.get(candidate.time_horizon)
    if minimum_profit is None:
        raise ValueError("autonomous_sizing_unknown_horizon")
    if not math.isfinite(cash) or cash <= 0:
        raise ValueError("autonomous_contest_cash_insufficient")
    required = (
        candidate.entry,
        candidate.take_profit,
        candidate.stop_loss,
        candidate.tp_probability,
        candidate.sl_probability,
        candidate.unresolved_probability,
    )
    if any(value is None or not math.isfinite(float(value)) for value in required):
        raise ValueError("autonomous_sizing_inputs_missing")

    entry = float(candidate.entry)
    take_profit = float(candidate.take_profit)
    stop_loss = float(candidate.stop_loss)
    tp_probability = float(candidate.tp_probability)
    sl_probability = float(candidate.sl_probability)
    unresolved_probability = float(candidate.unresolved_probability)
    if entry <= 0 or not all(
        0.0 <= value <= 1.0
        for value in (tp_probability, sl_probability, unresolved_probability)
    ):
        raise ValueError("autonomous_sizing_inputs_invalid")
    if not math.isclose(tp_probability + sl_probability + unresolved_probability,
                        1., rel_tol=0, abs_tol=1e-6):
        raise ValueError("autonomous_sizing_invalid_probability_mass")
    if short_planner.symmetric_radius_fraction(
        entry, take_profit, stop_loss, candidate.side,
    ) is None:
        raise ValueError("autonomous_sizing_requires_symmetric_geometry")

    reward_price_fraction = abs(take_profit - entry) / entry
    risk_price_fraction = abs(entry - stop_loss) / entry
    if reward_price_fraction <= 0 or risk_price_fraction <= 0:
        raise ValueError("autonomous_sizing_geometry_invalid")
    resolved_probability = tp_probability + sl_probability
    if resolved_probability <= 0:
        raise ValueError("autonomous_sizing_probability_invalid")

    reward_risk_ratio = reward_price_fraction / risk_price_fraction
    conditional_win_probability = tp_probability / resolved_probability
    normalized_advantage = (
        tp_probability * reward_price_fraction
        - sl_probability * risk_price_fraction
    ) / risk_price_fraction
    if normalized_advantage <= 0:
        raise ValueError("autonomous_sizing_non_positive_advantage")
    # Reserve only the margin required by the target, leaving the remainder
    # available for other entries. Lower leverage only when a wide planned SL
    # would otherwise exhaust the posted margin before reaching its level.
    maximum_leverage = max(
        leverage for leverage in range(1, MAX_AUTONOMOUS_LEVERAGE + 1)
        if leverage * risk_price_fraction <= 1.0 + 1e-12
    )
    maximum_margin = math.floor(cash * 10_000) / 10_000
    maximum_tp_pnl = maximum_margin * maximum_leverage * reward_price_fraction
    def minimum_target_error():
        return SizingLimitError(dict(
            available_cash=round(cash, 4), minimum_target_profit_usdt=minimum_profit,
            applied_sl_risk_fraction=None,
            maximum_allowed_sl_loss_usdt=None,
            maximum_gross_tp_payoff_usdt=maximum_tp_pnl,
            maximum_leverage=MAX_AUTONOMOUS_LEVERAGE,
            feasible_leverage_for_planned_sl=maximum_leverage,
            required_margin_usdt=math.ceil(minimum_profit / (maximum_leverage * reward_price_fraction) * 10_000) / 10_000,
            limiting_factor='cash_and_leverage',
            profit_basis='price_gross_excludes_fees_and_funding'))
    if maximum_tp_pnl + 1e-9 < minimum_profit:
        raise minimum_target_error()
    for leverage in range(maximum_leverage, 0, -1):
        required_margin = math.ceil(
            minimum_profit / (leverage * reward_price_fraction) * 10_000
        ) / 10_000
        if required_margin > maximum_margin:
            continue
        margin = required_margin
        if margin * leverage * reward_price_fraction + 1e-9 >= minimum_profit:
            break
    else:
        raise minimum_target_error()
    notional = margin * leverage
    estimated_tp_pnl = notional * reward_price_fraction
    estimated_sl_pnl = -notional * risk_price_fraction
    if estimated_tp_pnl + 1e-9 < minimum_profit:
        raise minimum_target_error()
    if margin > cash or abs(estimated_sl_pnl) > margin + 1e-9:
        raise ValueError("autonomous_margin_funding_invalid")
    expected_pnl = notional * (
        tp_probability * reward_price_fraction
        - sl_probability * risk_price_fraction
    )
    return PositionSizing(
        margin=round(margin, 4),
        leverage=int(leverage),
        available_cash=round(cash, 4),
        margin_fraction=round(margin / cash, 8),
        notional=round(notional, 4),
        reward_price_fraction=round(reward_price_fraction, 10),
        risk_price_fraction=round(risk_price_fraction, 10),
        reward_risk_ratio=round(reward_risk_ratio, 8),
        conditional_win_probability=round(conditional_win_probability, 8),
        resolved_probability=round(resolved_probability, 8),
        normalized_advantage=round(normalized_advantage, 8),
        target_margin_fraction=round(margin / cash, 8),
        target_sl_risk_fraction=None,
        maximum_sl_loss_usdt=None,
        estimated_tp_pnl=round(estimated_tp_pnl, 4),
        estimated_sl_pnl=round(estimated_sl_pnl, 4),
        expected_pnl=round(expected_pnl, 4),
        minimum_target_profit_usdt=minimum_profit,
    )


AnalysisRunner = Callable[..., dict]
SigmaLoader = Callable[[str, str, datetime], float]
KlineLoader = Callable[..., list[list]]


class MemoizedKlineLoader:
    """Reuse equivalent closed-candle pages inside one autonomous scanner cycle.

    LONG and SHORT candidates, plus the nested horizons, request many of the
    same pages. Normalizing bounds to closed candles preserves the selected
    material and avoids reloading it just because confirmation is seconds later.
    """

    def __init__(self, loader: KlineLoader = market_data.get_klines):
        self.loader = loader
        self._cache: dict[tuple, tuple[tuple, ...]] = {}
        self._deferred: dict[tuple, market_data.BinanceDeferred] = {}
        self.requests = 0
        self.hits = 0

    def __call__(
        self,
        symbol: str,
        interval: str = "5m",
        limit: int = 80,
        start_time_ms: int | None = None,
        end_time_ms: int | None = None,
    ) -> list[list]:
        key = confirmation_io.closed_request_key(
            symbol, interval, limit, start_time_ms, end_time_ms)
        cached = self._cache.get(key)
        if cached is None:
            if key in self._deferred:
                raise self._deferred[key]
            try:
                rows = self.loader(
                    key[0],
                    key[1],
                    key[2],
                    start_time_ms=key[3],
                    end_time_ms=key[4],
                )
            except market_data.BinanceDeferred as exc:
                # Do not retry an identical blocked request for every side or
                # horizon. A new scanner cycle gets a new cache and can retry.
                self._deferred[key] = exc
                raise
            cached = tuple(tuple(row) for row in rows)
            self._cache[key] = cached
            self.requests += 1
        else:
            self.hits += 1
        return [list(row) for row in cached]

    def resume_deferred(self):
        self._deferred.clear()

    def stats(self) -> dict[str, int]:
        return {
            "provider_requests": self.requests,
            "cache_hits": self.hits,
            "cached_pages": len(self._cache),
        }

    def closed_tail(self, symbol: str, interval: str, at_ms: int, count: int) -> list[list]:
        """Read already loaded closed pages, including nested stages. No I/O.

        Do not substitute a bot's hourly/6h data if 5m history is unavailable.
        Conflicting closed prices fail closed instead of choosing page order.
        """
        if not 1 <= count <= market_guard.REQUIRED_CANDLES:
            raise ValueError("market_guard_cache_tail_budget_exceeded")
        by_time, conflicts = {}, set()
        for key, rows in self._cache.items():
            if key[:2] != (symbol.upper(), interval):
                continue
            for row in rows:
                if int(row[6]) > at_ms:
                    continue
                stamp = int(row[0])
                existing = by_time.get(stamp)
                if existing is not None and (int(existing[6]), float(existing[4])) != (int(row[6]), float(row[4])):
                    conflicts.add(stamp)
                by_time[stamp] = row
        times = sorted(by_time)[-count:]
        if conflicts.intersection(times):
            raise ValueError("market_guard_conflicting_closed_prices")
        return [list(by_time[t]) for t in times]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: Any) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    else:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _json(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=True,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def scan_slot(policy: ParticipantPolicy, now: datetime) -> datetime:
    current = _as_utc(now) - timedelta(seconds=SCAN_RELEASE_DELAY_SECONDS)
    cadence_seconds = policy.cadence_minutes * 60
    epoch = int(current.timestamp())
    return datetime.fromtimestamp(
        epoch // cadence_seconds * cadence_seconds,
        tz=timezone.utc,
    )


def is_canonical_panel(policy: ParticipantPolicy, slot: datetime) -> bool:
    value = _as_utc(slot)
    if policy.time_horizon == "intraday_short":
        return value.minute == 0 and value.hour % 4 == 0
    return value.minute == 0 and value.hour == 0


def ensure_autonomous_storage(db) -> None:
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS autonomous_contest_participants (
            id BIGSERIAL PRIMARY KEY,
            code TEXT NOT NULL UNIQUE,
            user_id BIGINT NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
            display_name TEXT NOT NULL,
            time_horizon TEXT NOT NULL UNIQUE
                CHECK(time_horizon IN ('intraday_short', 'intraday_wide', 'short_swing')),
            status TEXT NOT NULL DEFAULT 'active'
                CHECK(status IN ('active', 'paused')),
            policy_version TEXT NOT NULL,
            cadence_minutes INTEGER NOT NULL CHECK(cadence_minutes > 0),
            daily_operation_limit INTEGER NOT NULL CHECK(daily_operation_limit > 0),
            max_open_positions INTEGER NOT NULL CHECK(max_open_positions > 0),
            edge_threshold DOUBLE PRECISION NOT NULL CHECK(edge_threshold BETWEEN -1 AND 1),
            min_tp_probability DOUBLE PRECISION NOT NULL CHECK(min_tp_probability BETWEEN 0 AND 1),
            max_unresolved_probability DOUBLE PRECISION NOT NULL CHECK(max_unresolved_probability BETWEEN 0 AND 1),
            min_analogs_per_stage INTEGER NOT NULL CHECK(min_analogs_per_stage > 0),
            margin DOUBLE PRECISION NOT NULL CHECK(margin > 0),
            leverage DOUBLE PRECISION NOT NULL CHECK(leverage > 0),
            symbols_json JSONB NOT NULL CHECK(jsonb_typeof(symbols_json) = 'array'),
            last_scan_slot_at TIMESTAMPTZ,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS autonomous_scan_runs (
            id BIGSERIAL PRIMARY KEY,
            participant_id BIGINT NOT NULL
                REFERENCES autonomous_contest_participants(id) ON DELETE CASCADE,
            contest_season_id BIGINT NOT NULL
                REFERENCES contest_seasons(id) ON DELETE CASCADE,
            scan_slot_at TIMESTAMPTZ NOT NULL,
            analyzed_at TIMESTAMPTZ,
            status TEXT NOT NULL
                CHECK(status IN (
                    'running', 'no_trade', 'would_open', 'opened',
                    'failed', 'no_cash', 'quota_reached', 'capacity_reached'
                )),
            reason_code TEXT,
            candidates_evaluated INTEGER NOT NULL DEFAULT 0,
            candidates_blocked INTEGER NOT NULL DEFAULT 0,
            candidates_eligible INTEGER NOT NULL DEFAULT 0,
            selected_symbol TEXT,
            selected_side TEXT CHECK(selected_side IS NULL OR selected_side IN ('long', 'short')),
            selected_tp_probability DOUBLE PRECISION,
            selected_sl_probability DOUBLE PRECISION,
            selected_unresolved_probability DOUBLE PRECISION,
            selected_edge DOUBLE PRECISION,
            recommendation_id BIGINT REFERENCES recommendations(id) ON DELETE SET NULL,
            operation_id BIGINT REFERENCES operations(id) ON DELETE SET NULL,
            engine_version TEXT NOT NULL,
            artifact_id TEXT,
            policy_version TEXT NOT NULL,
            dry_run BOOLEAN NOT NULL,
            candidate_audit_json JSONB,
            duration_ms INTEGER,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(participant_id, scan_slot_at)
        );

        CREATE TABLE IF NOT EXISTS autonomous_candidate_observations (
            id BIGSERIAL PRIMARY KEY,
            scan_run_id BIGINT NOT NULL
                REFERENCES autonomous_scan_runs(id) ON DELETE CASCADE,
            participant_id BIGINT NOT NULL
                REFERENCES autonomous_contest_participants(id) ON DELETE CASCADE,
            contest_season_id BIGINT NOT NULL
                REFERENCES contest_seasons(id) ON DELETE CASCADE,
            symbol TEXT NOT NULL,
            side TEXT NOT NULL CHECK(side IN ('long', 'short')),
            time_horizon TEXT NOT NULL,
            analyzed_at TIMESTAMPTZ NOT NULL,
            evaluation_due_at TIMESTAMPTZ NOT NULL,
            entry DOUBLE PRECISION,
            take_profit DOUBLE PRECISION,
            stop_loss DOUBLE PRECISION,
            context_sigma DOUBLE PRECISION,
            tp_probability DOUBLE PRECISION,
            sl_probability DOUBLE PRECISION,
            unresolved_probability DOUBLE PRECISION,
            edge DOUBLE PRECISION,
            selected_analogs_min INTEGER,
            max_context_distance_ratio DOUBLE PRECISION,
            analysis_status TEXT NOT NULL CHECK(analysis_status IN ('evaluated', 'blocked', 'failed')),
            rejection_code TEXT,
            selected BOOLEAN NOT NULL DEFAULT FALSE,
            storage_reason TEXT NOT NULL CHECK(storage_reason IN ('panel', 'selected', 'boundary', 'confirmation')),
            observational_json JSONB NOT NULL DEFAULT '{}'::jsonb,
            engine_version TEXT NOT NULL,
            artifact_id TEXT,
            outcome_status TEXT NOT NULL DEFAULT 'pending'
                CHECK(outcome_status IN ('pending', 'evaluated', 'excluded')),
            first_touch TEXT CHECK(first_touch IS NULL OR first_touch IN ('tp', 'sl', 'ambiguous', 'unresolved')),
            first_touch_at TIMESTAMPTZ,
            terminal_price DOUBLE PRECISION,
            r_multiple DOUBLE PRECISION,
            evaluated_at TIMESTAMPTZ,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(scan_run_id, symbol, side)
        );

        CREATE INDEX IF NOT EXISTS idx_autonomous_participant_status
            ON autonomous_contest_participants(status, time_horizon);
        CREATE INDEX IF NOT EXISTS idx_autonomous_scan_due
            ON autonomous_scan_runs(participant_id, scan_slot_at DESC);
        CREATE INDEX IF NOT EXISTS idx_autonomous_scan_season
            ON autonomous_scan_runs(contest_season_id, status, scan_slot_at DESC);
        CREATE INDEX IF NOT EXISTS idx_autonomous_candidate_due
            ON autonomous_candidate_observations(outcome_status, evaluation_due_at)
            WHERE outcome_status = 'pending';
        CREATE INDEX IF NOT EXISTS idx_autonomous_candidate_learning
            ON autonomous_candidate_observations(
                time_horizon, symbol, side, outcome_status, analyzed_at
            );

        ALTER TABLE autonomous_contest_participants ENABLE ROW LEVEL SECURITY;
        ALTER TABLE autonomous_scan_runs ENABLE ROW LEVEL SECURITY;
        ALTER TABLE autonomous_candidate_observations ENABLE ROW LEVEL SECURITY;
        REVOKE ALL PRIVILEGES ON TABLE autonomous_contest_participants FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE autonomous_scan_runs FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE autonomous_candidate_observations FROM anon, authenticated;
        """
    )


def _disabled_password_hash() -> str:
    return "disabled_autonomous_participant_no_interactive_login"


def ensure_participants(db) -> list[dict]:
    rows = []
    for policy in PARTICIPANT_POLICIES:
        db.execute(
            """
            INSERT INTO users (
                username, password_hash, starting_balance, cash_balance
            ) VALUES (?, ?, 1000, 1000)
            ON CONFLICT (username) DO NOTHING
            """,
            (policy.username, _disabled_password_hash()),
        )
        user = db.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (policy.username,),
        ).fetchone()
        if user is None:
            raise RuntimeError(f"autonomous_user_missing:{policy.username}")
        existing = db.execute(
            "SELECT id FROM autonomous_contest_participants WHERE code = ?",
            (policy.code,),
        ).fetchone()
        if (
            existing is None
            and str(user["password_hash"]) != _disabled_password_hash()
        ):
            raise RuntimeError(f"autonomous_username_owned_by_interactive_user:{policy.username}")
        db.execute(
            """
            INSERT INTO autonomous_contest_participants (
                code, user_id, display_name, time_horizon, status,
                policy_version, cadence_minutes, daily_operation_limit,
                max_open_positions, edge_threshold, min_tp_probability,
                max_unresolved_probability, min_analogs_per_stage,
                margin, leverage, symbols_json, updated_at
            ) VALUES (?, ?, ?, ?, 'active', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?::jsonb, CURRENT_TIMESTAMP)
            ON CONFLICT (code) DO UPDATE SET
                user_id = excluded.user_id,
                display_name = excluded.display_name,
                time_horizon = excluded.time_horizon,
                policy_version = excluded.policy_version,
                cadence_minutes = excluded.cadence_minutes,
                daily_operation_limit = excluded.daily_operation_limit,
                max_open_positions = excluded.max_open_positions,
                edge_threshold = excluded.edge_threshold,
                min_tp_probability = excluded.min_tp_probability,
                max_unresolved_probability = excluded.max_unresolved_probability,
                min_analogs_per_stage = excluded.min_analogs_per_stage,
                margin = excluded.margin,
                leverage = excluded.leverage,
                symbols_json = excluded.symbols_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                policy.code,
                int(user["id"]),
                policy.display_name,
                policy.time_horizon,
                POLICY_VERSION,
                policy.cadence_minutes,
                policy.daily_operation_limit,
                policy.max_open_positions,
                policy.edge_threshold,
                short_planner.MIN_TP_PROBABILITY if policy.code == "auto_intraday_short" else MIN_TP_PROBABILITY,
                (short_planner.MAX_UNRESOLVED_PROBABILITY if policy.code == "auto_intraday_short"
                 else WIDE_MAX_UNRESOLVED_PROBABILITY if policy.code == "auto_intraday_wide"
                 else MAX_UNRESOLVED_PROBABILITY),
                MIN_ANALOGS_PER_STAGE,
                policy.analysis_reference_margin,
                policy.analysis_reference_leverage,
                _json(policy.symbols),
            ),
        )
        row = db.execute(
            "SELECT * FROM autonomous_contest_participants WHERE code = ?",
            (policy.code,),
        ).fetchone()
        rows.append(dict(row))
    return rows


def ensure_contest_entries(db, participants: Iterable[dict], season: dict) -> None:
    for participant in participants:
        cursor = db.execute(
            """
            INSERT INTO contest_entries (
                season_id, user_id, starting_balance, cash_balance
            ) VALUES (?, ?, 1000, 1000)
            ON CONFLICT (season_id, user_id) DO NOTHING
            RETURNING id
            """,
            (int(season["id"]), int(participant["user_id"])),
        )
        inserted = cursor.fetchone()
        if inserted is not None:
            db.execute(
                """
                INSERT INTO wallet_events (
                    user_id, mode, event_type, amount, balance_after,
                    contest_season_id, note
                ) VALUES (?, 'contest', 'contest_monthly_start', 1000, 1000, ?, ?)
                """,
                (
                    int(participant["user_id"]),
                    int(season["id"]),
                    "Alta automatica del participante autonomo en el concurso.",
                ),
            )


def load_horizon_material(
    symbol: str,
    time_horizon: str,
    analysis_at: datetime,
    *,
    loader: KlineLoader = market_data.get_klines,
) -> dict:
    profile = STAGE_PROFILES[time_horizon]
    count = required_candle_count(time_horizon)
    analysis = _as_utc(analysis_at)
    analysis_ms = int(analysis.timestamp() * 1000)
    start_ms = analysis_ms - (count + 2) * int(profile["interval_seconds"]) * 1000
    raw = fetch_klines_range(
        symbol,
        str(profile["interval"]),
        start_ms,
        analysis_ms,
        loader=loader,
    )
    plan = {
        "time_horizon": time_horizon,
        "analysis_at": analysis.isoformat(),
    }
    material = _closed_material(plan, [normalize_kline(row) for row in raw])
    return material


def market_data_grace_seconds(policy: ParticipantPolicy) -> int:
    """How long a slot may wait for candles before it is scanned as it is."""
    return min(600, policy.cadence_minutes * 30)


def warm_panel_klines(policy: ParticipantPolicy, analysis_at: datetime, loader: KlineLoader) -> None:
    """Load the panel's candles before claiming the slot.

    Same ranges as the analysis, so nothing is requested twice. A provider
    deferral propagates; any other error is left for the analysis to report.
    """
    for symbol in SYMBOLS:
        for horizon in selected_stage_order(policy.time_horizon):
            try:
                load_horizon_material(symbol, horizon, analysis_at, loader=loader)
            except market_data.BinanceDeferred:
                raise
            except Exception:
                logger.debug("panel warm-up skipped %s %s", symbol, horizon, exc_info=True)


def load_horizon_sigma(symbol, time_horizon, analysis_at, *, loader=market_data.get_klines) -> float:
    material = load_horizon_material(symbol, time_horizon, analysis_at, loader=loader)
    sigma = math.sqrt(float(material["current_variance"]))
    if not math.isfinite(sigma) or sigma <= 0.0 or sigma >= 0.50:
        raise ValueError(f"invalid_horizon_sigma:{sigma}")
    return sigma


def symmetric_geometry(entry: float, sigma: float, side: str) -> tuple[float, float]:
    lower = float(entry) * (1.0 - float(sigma))
    upper = float(entry) * (1.0 + float(sigma))
    return (upper, lower) if side == "long" else (lower, upper)


def wide_horizon_geometry(material: dict, current_sigma: float) -> dict:
    """Calibrate one direction-neutral radius from completed 24-hour paths.

    The 25th percentile of past *either-side* reach targets roughly 75% barrier
    reachability. Each historical reach is divided by volatility known before
    its window; the resulting multiple is applied to today's known volatility.
    Neither the winning side nor the analysis engine's probabilities are used.
    """
    if int(material["return_count"]) != 24 or int(material["interval_seconds"]) != 3600:
        raise ValueError("wide_geometry_requires_closed_hourly_24h_material")
    if not math.isfinite(current_sigma) or current_sigma <= 0:
        raise ValueError("wide_geometry_invalid_current_sigma")
    rows = material["selected"]
    reaches = []
    for start in range(24, len(rows) - 24, 24):
        baseline = float(rows[start]["close"])
        prior_closes = [float(row["close"]) for row in rows[start - 24:start + 1]]
        future = rows[start + 1:start + 25]
        if baseline <= 0 or len(prior_closes) != 25 or len(future) != 24:
            continue
        if any(not math.isfinite(value) or value <= 0 for value in prior_closes):
            continue
        known_sigma = math.sqrt(math.fsum(
            math.log(right / left) ** 2
            for left, right in zip(prior_closes, prior_closes[1:])
        ))
        if known_sigma <= 0 or not math.isfinite(known_sigma):
            continue
        upper_reach = max(float(row["high"]) for row in future) / baseline - 1.0
        lower_reach = 1.0 - min(float(row["low"]) for row in future) / baseline
        normalized_reach = max(upper_reach, lower_reach, 0.0) / known_sigma
        if math.isfinite(normalized_reach):
            reaches.append(normalized_reach)
    if len(reaches) < 30:
        raise ValueError("wide_geometry_insufficient_complete_reference_windows")
    ordered = sorted(reaches)
    position = (len(ordered) - 1) * WIDE_REACH_QUANTILE
    lower, upper = math.floor(position), math.ceil(position)
    reach_multiple = ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)
    radius_fraction = reach_multiple * current_sigma
    if not math.isfinite(radius_fraction) or not 0 < radius_fraction < 0.5:
        raise ValueError("wide_geometry_invalid_radius")
    return {
        "version": WIDE_GEOMETRY_VERSION,
        "horizon_seconds": 24 * 60 * 60,
        "radius_fraction": radius_fraction,
        "reach_quantile": WIDE_REACH_QUANTILE,
        "reference_windows": len(reaches),
        "historical_either_side_reach_rate": sum(
            value >= reach_multiple for value in reaches
        ) / len(reaches),
        "neutral_conditional_tp_reference": 0.5,
        "source_sha256": material["data_sha256"],
        "data_cutoff_at_ms": material["data_cutoff_at_ms"],
        "probability_effect": "none_proposal_construction_only",
    }


def _compact_observations(result: dict) -> dict:
    snapshot = result.get("snapshot") if isinstance(result, dict) else {}
    snapshot = snapshot if isinstance(snapshot, dict) else {}
    # Candidate analyses are normally unencoded; the shared reader also accepts
    # stored observational evidence without treating its envelope as a stage.
    traces_by_stage = snapshot_rule_traces(snapshot)
    traces_by_stage = traces_by_stage if isinstance(traces_by_stage, dict) else {}
    order_book = dict(snapshot.get("order_book_observation") or {})
    # All stages use the same capture. Reserve one copy before pruning traces.
    for traces in traces_by_stage.values():
        for trace in traces if isinstance(traces, list) else []:
            if not isinstance(trace, dict) or trace.get("rule_id") != "LIB-CAND-ORDERBOOK-IMBALANCE-001":
                continue
            outputs = trace.get("outputs")
            flow = outputs.get("executed_flow") if isinstance(outputs, dict) else None
            if isinstance(flow, dict) and flow.get("intervals"):
                order_book["executed_flow"] = flow
                break
        if "executed_flow" in order_book:
            break
    items = []
    for horizon, traces in traces_by_stage.items():
        for trace in traces if isinstance(traces, list) else []:
            if not isinstance(trace, dict):
                continue
            if trace.get("probability_effect") == "analog_distance_input":
                continue
            outputs = trace.get("outputs")
            outputs = outputs if isinstance(outputs, dict) else {}
            if ("executed_flow" in order_book
                    and outputs.get("executed_flow") == order_book["executed_flow"]):
                outputs = {**outputs, "executed_flow": {
                    key: value for key, value in order_book["executed_flow"].items()
                    if key != "intervals"
                }}
            item = {
                "time_horizon": horizon,
                "rule_id": trace.get("rule_id"),
                "status": trace.get("status"),
                "probability_effect": trace.get("probability_effect"),
                "outputs": outputs,
            }
            candidate = {"traces": [*items, item]}
            if len(_json(candidate).encode("utf-8")) > OBSERVATIONAL_JSON_BYTE_BUDGET:
                break
            items.append(item)
    compact = {
        "storage_version": STORAGE_VERSION,
        "traces": items,
        "liquidation": snapshot.get("liquidation_observation") or {},
        "order_book": order_book,
        "raw_market_payloads_stored": False,
    }
    while (
        len(_json(compact).encode("utf-8")) > OBSERVATIONAL_JSON_BYTE_BUDGET
        and compact["traces"]
    ):
        compact["traces"].pop()
    if len(_json(compact).encode("utf-8")) > OBSERVATIONAL_JSON_BYTE_BUDGET:
        compact["liquidation"] = {
            "status": compact["liquidation"].get("status"),
            "available": compact["liquidation"].get("available"),
            "provider_reason": compact["liquidation"].get("provider_reason"),
        }
        compact["order_book"] = {
            "status": order_book.get("status"),
            "available": order_book.get("available"),
            "provider_reason": order_book.get("provider_reason"),
        }
        if "executed_flow" in order_book:
            compact["order_book"]["executed_flow"] = order_book["executed_flow"]
            if len(_json(compact).encode("utf-8")) > OBSERVATIONAL_JSON_BYTE_BUDGET:
                compact["order_book"]["executed_flow"] = {
                    key: value for key, value in order_book["executed_flow"].items()
                    if key != "intervals"
                } | {"intervals_omitted_reason": "candidate_storage_budget"}
    return compact


def _support_from_result(result: dict) -> tuple[int, float, str | None]:
    model_trace = result.get("model_trace") if isinstance(result, dict) else {}
    model_trace = model_trace if isinstance(model_trace, dict) else {}
    traces = model_trace.get("stage_traces")
    traces = traces if isinstance(traces, list) else []
    selected = [int(trace.get("selected_analogs") or 0) for trace in traces]
    ratios = []
    for trace in traces:
        maximum = float(trace.get("maximum_context_distance_allowed") or 0.0)
        nearest = float(trace.get("nearest_context_distance") or 0.0)
        if maximum > 0.0:
            ratios.append(nearest / maximum)
    return (
        min(selected) if selected else 0,
        max(ratios) if ratios else math.inf,
        str(model_trace.get("artifact_id") or "") or None,
    )


def rejection_code(candidate: Candidate, policy: ParticipantPolicy) -> str | None:
    if candidate.analysis_status != "evaluated":
        return candidate.rejection_code or candidate.analysis_status
    if short_planner.symmetric_radius_fraction(candidate.entry, candidate.take_profit,
                                               candidate.stop_loss, candidate.side) is None:
        return "asymmetric_trade_geometry"
    if (candidate.selected_analogs_min or 0) < MIN_ANALOGS_PER_STAGE:
        return "insufficient_analog_support"
    tp_probability = (
        candidate.tp_probability if candidate.tp_probability is not None else 0.0
    )
    if float(tp_probability) < MIN_TP_PROBABILITY:
        return "tp_probability_below_gate"
    if float(
        candidate.unresolved_probability
        if candidate.unresolved_probability is not None
        else 1.0
    ) > MAX_UNRESOLVED_PROBABILITY:
        return "unresolved_probability_above_gate"
    if (policy.code == "auto_intraday_wide"
            and float(candidate.unresolved_probability) > WIDE_MAX_UNRESOLVED_PROBABILITY):
        return "wide_unresolved_probability_above_reachability_gate"
    edge = candidate.edge if candidate.edge is not None else -2.0
    if candidate.tp_probability is not None and candidate.sl_probability is not None:
        edge = min(edge, candidate.tp_probability - candidate.sl_probability)
    if float(edge) + 1e-12 < policy.edge_threshold:
        return "edge_below_horizon_gate"
    if policy.code == "auto_intraday_short":
        if float(tp_probability) < short_planner.MIN_TP_PROBABILITY:
            return "short_plan_tp_probability_below_gate"
        if float(candidate.unresolved_probability) > short_planner.MAX_UNRESOLVED_PROBABILITY:
            return "short_plan_unresolved_probability_above_gate"
        if not short_planner.passes_forecast(candidate):
            return "short_plan_non_positive_expected_payoff"
    return None


def analyze_candidates(
    policy: ParticipantPolicy,
    prices: dict[str, float],
    analysis_at: datetime,
    *,
    analysis_runner: AnalysisRunner = analyze_trade,
    sigma_loader: SigmaLoader = load_horizon_sigma,
    liquidation_contexts: dict[str, dict] | None = None,
    order_book_contexts: dict[str, dict] | None = None,
    kline_loader: KlineLoader | None = None,
    symbols: Iterable[str] | None = None,
    sides: Iterable[str] = ("long", "short"),
    fixed_candidate: Candidate | None = None,
    previous_confirmations: Iterable[dict] = (),
    audit_records: list[dict] | None = None,
    audit_phase: str = "panel",
) -> list[Candidate]:
    analyzed_at = _as_utc(analysis_at)
    liquidation_contexts = liquidation_contexts or {}
    order_book_contexts = order_book_contexts or {}
    shared_kline_loader = (kline_loader if isinstance(kline_loader, MemoizedKlineLoader)
                           else MemoizedKlineLoader(kline_loader or market_data.get_klines))
    candidates: list[Candidate] = []
    audit_start = len(audit_records) if audit_records is not None else 0
    prior_plans = {
        (row["symbol"], row["side"]): entry_confirmation.frozen_plan(
            row, plan_version=short_planner.PLAN_VERSION,
        ) for row in previous_confirmations if row.get("engine_version") == EMPIRICAL_ENGINE_VERSION
    }
    requested_symbols = tuple(symbols) if symbols is not None else policy.symbols
    requested_sides = tuple(str(side).lower() for side in sides)
    if not requested_sides or any(side not in {"long", "short"} for side in requested_sides):
        raise ValueError("autonomous_candidate_sides_invalid")
    for symbol in requested_symbols:
        entry = prices.get(symbol)
        if entry is None:
            for side in requested_sides:
                candidates.append(
                    Candidate(
                        symbol=symbol,
                        side=side,
                        time_horizon=policy.time_horizon,
                        analyzed_at=analyzed_at,
                        analysis_status="blocked",
                        rejection_code="worker_price_unavailable",
                    )
                )
            continue
        try:
            material = None
            if sigma_loader is load_horizon_sigma:
                material = load_horizon_material(
                    symbol,
                    policy.time_horizon,
                    analyzed_at,
                    loader=shared_kline_loader,
                )
                sigma = math.sqrt(float(material["current_variance"]))
                if not math.isfinite(sigma) or not 0 < sigma < .50:
                    raise ValueError("invalid_horizon_sigma")
            else:
                sigma = sigma_loader(symbol, policy.time_horizon, analyzed_at)
        except Exception as exc:
            for side in requested_sides:
                candidates.append(
                    Candidate(
                        symbol=symbol,
                        side=side,
                        time_horizon=policy.time_horizon,
                        analyzed_at=analyzed_at,
                        entry=float(entry),
                        analysis_status="failed",
                        rejection_code=f"sigma:{type(exc).__name__}:{exc}",
                        data_retry_seconds=confirmation_io.deferred_seconds(exc),
                    )
                )
            continue
        horizon_geometry = {}
        if policy.code == "auto_intraday_wide":
            try:
                if material is None:
                    material = load_horizon_material(
                        symbol, policy.time_horizon, analyzed_at,
                        loader=shared_kline_loader,
                    )
                horizon_geometry = wide_horizon_geometry(material, sigma)
            except Exception as exc:
                for side in requested_sides:
                    candidates.append(Candidate(
                        symbol=symbol, side=side, time_horizon=policy.time_horizon,
                        analyzed_at=analyzed_at, entry=float(entry), sigma=sigma,
                        analysis_status="blocked",
                        rejection_code=f"wide_geometry:{type(exc).__name__}:{exc}",
                        data_retry_seconds=confirmation_io.deferred_seconds(exc),
                    ))
                continue
        for side in requested_sides:
            plans = [{}]
            if policy.code in {"auto_intraday_short", "auto_short_swing"}:
                try:
                    planner = swing_planner if policy.code == "auto_short_swing" else short_planner
                    if material is None:
                        material = load_horizon_material(symbol, policy.time_horizon, analyzed_at, loader=shared_kline_loader)
                    frozen = fixed_candidate.trade_plan if fixed_candidate is not None else None
                    if not frozen and planner is short_planner:
                        frozen = prior_plans.get((symbol, side))
                    if frozen:
                        plans = [planner.validate_requote(
                            frozen, material, side=side, entry=float(entry),
                        )]
                    else:
                        plans = planner.proposals(material, side=side, entry=float(entry))
                except (short_planner.PlanRejected, swing_planner.PlanRejected) as exc:
                    candidates.append(Candidate(
                        symbol=symbol, side=side, time_horizon=policy.time_horizon,
                        analyzed_at=analyzed_at, entry=float(entry), sigma=sigma,
                        analysis_status="blocked", rejection_code=str(exc),
                    ))
                    continue
                except Exception as exc:
                    candidates.append(Candidate(
                        symbol=symbol, side=side, time_horizon=policy.time_horizon,
                        analyzed_at=analyzed_at, entry=float(entry), sigma=sigma,
                        analysis_status="failed", rejection_code=f"plan_data:{type(exc).__name__}:{exc}",
                        data_retry_seconds=confirmation_io.deferred_seconds(exc),
                    ))
                    continue
            alternatives = []
            for trade_plan in plans:
                alternatives.append(_analyze_candidate_plan(
                    policy, symbol, side, float(entry), sigma, analyzed_at, trade_plan,
                    analysis_runner, shared_kline_loader, liquidation_contexts, order_book_contexts,
                    horizon_geometry=horizon_geometry,
                ))
                if audit_records is not None:
                    audit_records.append(scan_audit.candidate_record(
                        alternatives[-1], policy, phase=audit_phase,
                    ))
            passing = [c for c in alternatives if c.eligible_for(policy)]
            measured = [c for c in alternatives if c.analysis_status == "evaluated"]
            choice = (select_candidate(passing, policy) if passing else
                      min(measured, key=entry_confirmation.rank_key) if measured else alternatives[0])
            if choice.trade_plan:
                choice.trade_plan = {**choice.trade_plan, "alternatives_evaluated": len(alternatives)}
            candidates.append(choice)
    if audit_records is not None:
        scan_audit.ensure_candidate_records(
            audit_records, candidates, policy, phase=audit_phase, start=audit_start,
        )
    return candidates


def _analyze_candidate_plan(policy, symbol, side, entry, sigma, analyzed_at, trade_plan,
                            analysis_runner, shared_kline_loader, liquidation_contexts, order_book_contexts,
                            *, horizon_geometry=None):
    horizon_geometry = horizon_geometry or {}
    take_profit, stop_loss = (
        (trade_plan["take_profit"], trade_plan["stop_loss"]) if trade_plan
        else symmetric_geometry(entry, horizon_geometry.get("radius_fraction", sigma), side)
    )
    proposal = TradeProposal(
        symbol=symbol, side=side, time_horizon=policy.time_horizon,
        entry=float(entry), margin=policy.analysis_reference_margin,
        leverage=policy.analysis_reference_leverage,
        stop_loss=stop_loss, take_profit=take_profit, entry_type="market",
    )
    try:
        analysis_kwargs = {
            "context_loader": (
                (lambda _symbol, _price, value=liquidation_contexts.get(symbol): value)
                if symbol in liquidation_contexts else None
            ),
            "context_market_price": float(entry),
            "order_book_observation_loader": (
                (lambda _symbol, value=order_book_contexts.get(symbol): value)
                if symbol in order_book_contexts else None
            ),
            "effective_analysis_at": analyzed_at,
        }
        if analysis_runner is analyze_trade:
            analysis_kwargs["loader"] = shared_kline_loader
            analysis_kwargs["positioning_observation_loader"] = market_data.collect_positioning_observation
        result = analysis_runner(proposal, **analysis_kwargs)
        selected_analogs, distance_ratio, artifact_id = _support_from_result(result)
        tp_probability = float(result["tp_probability"])
        sl_probability = float(result["sl_probability"])
        unresolved = float(result["range_probability"])
        candidate = Candidate(
            symbol=symbol, side=side, time_horizon=policy.time_horizon,
            analyzed_at=analyzed_at, entry=float(entry),
            take_profit=take_profit, stop_loss=stop_loss, sigma=sigma,
            tp_probability=tp_probability, sl_probability=sl_probability,
            unresolved_probability=unresolved, edge=tp_probability - sl_probability,
            selected_analogs_min=selected_analogs, max_context_distance_ratio=distance_ratio,
            artifact_id=artifact_id, analysis_status="evaluated", analysis_result=result,
            observational_json=_compact_observations(result), trade_plan=dict(trade_plan),
            horizon_geometry=dict(horizon_geometry),
        )
        candidate.rejection_code = rejection_code(candidate, policy)
        return candidate
    except NewEngineAnalysisError as exc:
        return Candidate(
            symbol=symbol, side=side, time_horizon=policy.time_horizon,
            analyzed_at=analyzed_at, entry=float(entry),
            take_profit=take_profit, stop_loss=stop_loss, sigma=sigma,
            analysis_status="blocked", rejection_code=str(exc.code or "analysis_blocked"),
            data_retry_seconds=confirmation_io.deferred_seconds(exc),
            trade_plan=dict(trade_plan), horizon_geometry=dict(horizon_geometry),
        )
    except Exception as exc:
        return Candidate(
            symbol=symbol, side=side, time_horizon=policy.time_horizon,
            analyzed_at=analyzed_at, entry=float(entry),
            take_profit=take_profit, stop_loss=stop_loss, sigma=sigma,
            analysis_status="failed", rejection_code=f"{type(exc).__name__}:{exc}",
            data_retry_seconds=confirmation_io.deferred_seconds(exc),
            trade_plan=dict(trade_plan), horizon_geometry=dict(horizon_geometry),
        )


def select_candidate(
    candidates: list[Candidate], policy: ParticipantPolicy
) -> Candidate | None:
    eligible = [candidate for candidate in candidates if candidate.eligible_for(policy)]
    if not eligible:
        return None
    if policy.code == "auto_intraday_short":
        return min(eligible, key=entry_confirmation.rank_key)
    return sorted(
        eligible,
        key=lambda candidate: (
            -float(candidate.edge),
            -float(candidate.tp_probability),
            float(candidate.unresolved_probability),
            candidate.symbol,
            candidate.side,
        ),
    )[0]


def _daily_operation_count(
    db, participant: dict, season_id: int, now: datetime, *, dry_run: bool
) -> int:
    day_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
    if dry_run:
        row = db.execute(
            """
            SELECT COUNT(*) AS count
            FROM autonomous_scan_runs
            WHERE participant_id = ?
              AND contest_season_id = ?
              AND status = 'would_open'
              AND scan_slot_at >= ?
            """,
            (int(participant["id"]), season_id, day_start.isoformat()),
        ).fetchone()
    else:
        row = db.execute(
            """
            SELECT COUNT(*) AS count
            FROM operations
            WHERE user_id = ?
              AND mode = 'contest'
              AND contest_season_id = ?
              AND created_at >= ?
            """,
            (int(participant["user_id"]), season_id, day_start.isoformat()),
        ).fetchone()
    return int(row["count"] or 0)


def _active_operation_count(db, user_id: int) -> int:
    row = db.execute(
        """SELECT COUNT(*) AS count FROM operations
           WHERE user_id = ? AND mode = 'contest'
             AND status IN ('OPEN', 'PENDING_ENTRY')""", (user_id,),
    ).fetchone()
    return int(row['count'] or 0)


def _lock_bot_entries(db, user_id: int) -> None:
    if getattr(db, 'engine', None) == 'postgres':
        # Transaction-scoped, including on a transaction pooler. All bot entry
        # checks, cash allocation and insertion remain in this transaction.
        db.execute('SELECT pg_advisory_xact_lock(?)', (9_000_000_000_000 + user_id,))


def _available_contest_cash(db, user_id: int, season_id: int) -> float:
    entry = db.execute(
        """
        SELECT starting_balance
        FROM contest_entries
        WHERE user_id = ? AND season_id = ?
        """,
        (user_id, season_id),
    ).fetchone()
    if entry is None:
        return 0.0
    totals = db.execute(
        """
        SELECT
            COALESCE(SUM(CASE WHEN status = 'CLOSED' THEN final_pnl ELSE 0 END), 0) AS closed_pnl,
            COALESCE(SUM(CASE WHEN status IN ('OPEN', 'PENDING_ENTRY') THEN margin ELSE 0 END), 0) AS active_margin
        FROM operations
        WHERE user_id = ? AND mode = 'contest' AND contest_season_id = ?
        """,
        (user_id, season_id),
    ).fetchone()
    return (
        float(entry["starting_balance"])
        + float(totals["closed_pnl"] or 0.0)
        - float(totals["active_margin"] or 0.0)
    )


def _claim_scan(db, participant: dict, season_id: int, slot: datetime, dry_run: bool) -> int | None:
    cursor = db.execute(
        """
        INSERT INTO autonomous_scan_runs (
            participant_id, contest_season_id, scan_slot_at, status,
            engine_version, policy_version, dry_run
        ) VALUES (?, ?, ?, 'running', ?, ?, ?)
        ON CONFLICT (participant_id, scan_slot_at) DO NOTHING
        RETURNING id
        """,
        (
            int(participant["id"]),
            season_id,
            slot.isoformat(),
            EMPIRICAL_ENGINE_VERSION,
            POLICY_VERSION,
            bool(dry_run),
        ),
    )
    row = cursor.fetchone()
    return int(row["id"]) if row is not None else None


def _candidate_storage_selection(
    db,
    policy: ParticipantPolicy,
    slot: datetime,
    candidates: list[Candidate],
    selected: Candidate | None,
) -> dict[tuple[str, str], str]:
    """Choose detailed learning samples; never filter the complete scan audit."""
    if entry_confirmation.enabled(policy):
        # Eligible, paused and terminal checkpoints only. No rejected
        # boundary candidates or repeated multi-kilobyte observational traces.
        return {
            (candidate.symbol, candidate.side): "confirmation"
            for candidate in candidates if candidate.confirmation
        }
    if is_canonical_panel(policy, slot):
        return {(candidate.symbol, candidate.side): "panel" for candidate in candidates}
    result = {}
    day_start = datetime(slot.year, slot.month, slot.day, tzinfo=timezone.utc)
    non_panel_count = int(
        db.execute(
            """
            SELECT COUNT(*) AS count
            FROM autonomous_candidate_observations
            WHERE storage_reason IN ('selected', 'boundary') AND analyzed_at >= ?
            """,
            (day_start.isoformat(),),
        ).fetchone()["count"]
        or 0
    )
    remaining_slots = NON_PANEL_STORAGE_CAP_PER_UTC_DAY - non_panel_count
    if remaining_slots <= 0:
        return result
    if selected is not None:
        result[(selected.symbol, selected.side)] = "selected"
        remaining_slots -= 1
    if remaining_slots > 0:
        remaining = [
            candidate
            for candidate in candidates
            if (candidate.symbol, candidate.side) not in result
            and candidate.analysis_status == "evaluated"
        ]
        if remaining:
            boundary = sorted(
                remaining,
                key=lambda candidate: (
                    abs(float(candidate.edge or 0.0) - policy.edge_threshold),
                    -float(candidate.tp_probability or 0.0),
                    candidate.symbol,
                    candidate.side,
                ),
            )[0]
            result[(boundary.symbol, boundary.side)] = "boundary"
    return result


def _persist_candidate_observations(
    db,
    *,
    scan_run_id: int,
    participant: dict,
    season_id: int,
    policy: ParticipantPolicy,
    slot: datetime,
    candidates: list[Candidate],
    selected: Candidate | None,
) -> int:
    selected_keys = _candidate_storage_selection(db, policy, slot, candidates, selected)
    persisted = 0
    for candidate in candidates:
        key = (candidate.symbol, candidate.side)
        storage_reason = selected_keys.get(key)
        if storage_reason is None:
            continue
        due_at = candidate.analyzed_at + timedelta(
            seconds=int(STAGE_PROFILES[policy.time_horizon]["horizon_seconds"])
        )
        payload = candidate.observational_json
        outcome_status = "pending" if candidate.analysis_status == "evaluated" else "excluded"
        if storage_reason == "confirmation":
            payload = entry_confirmation.compact_payload(candidate)
            # Evaluate only the initial opportunity and the actual confirmed
            # entry. Intermediate controls are evidence, not independent trades.
            outcome_status = (
                "pending" if candidate.confirmation.get("counterfactual_role")
                in {"immediate", "confirmed"} else "excluded"
            )
        db.execute(
            """
            INSERT INTO autonomous_candidate_observations (
                scan_run_id, participant_id, contest_season_id,
                symbol, side, time_horizon, analyzed_at, evaluation_due_at,
                entry, take_profit, stop_loss, context_sigma,
                tp_probability, sl_probability, unresolved_probability, edge,
                selected_analogs_min, max_context_distance_ratio,
                analysis_status, rejection_code, selected, storage_reason,
                observational_json, engine_version, artifact_id, outcome_status
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?::jsonb, ?, ?, ?
            )
            ON CONFLICT (scan_run_id, symbol, side) DO NOTHING
            """,
            (
                scan_run_id,
                int(participant["id"]),
                season_id,
                candidate.symbol,
                candidate.side,
                candidate.time_horizon,
                candidate.analyzed_at.isoformat(),
                due_at.isoformat(),
                candidate.entry,
                candidate.take_profit,
                candidate.stop_loss,
                candidate.sigma,
                candidate.tp_probability,
                candidate.sl_probability,
                candidate.unresolved_probability,
                candidate.edge,
                candidate.selected_analogs_min,
                candidate.max_context_distance_ratio,
                candidate.analysis_status,
                candidate.rejection_code,
                candidate is selected,
                storage_reason,
                _json(payload),
                EMPIRICAL_ENGINE_VERSION,
                candidate.artifact_id,
                outcome_status,
            ),
        )
        persisted += 1
    return persisted


def _previous_confirmation_rows(db, participant, season_id, policy, slot, dry_run):
    """One latest compact state per pair in this season, even after outages.

    Terminal states are included: filtering them out could resurrect a consumed
    or discarded episode. Only twelve compact rows cross the database boundary.
    """
    if not entry_confirmation.enabled(policy):
        return []
    rows = db.execute(
        """
        WITH latest AS (
            SELECT c.symbol, c.side, c.analyzed_at, c.engine_version, c.artifact_id,
                   c.take_profit, c.stop_loss,
                   c.observational_json -> 'proposal_plan' AS proposal_plan,
                   c.observational_json -> 'confirmation' AS confirmation,
                   ROW_NUMBER() OVER (
                       PARTITION BY c.symbol, c.side
                       ORDER BY s.scan_slot_at DESC, c.id DESC
                   ) AS recency
            FROM autonomous_scan_runs s
            JOIN autonomous_candidate_observations c ON c.scan_run_id = s.id
            WHERE s.participant_id = ? AND s.contest_season_id = ?
              AND s.scan_slot_at <= ? AND s.dry_run = ?
              AND s.status IN ('no_trade', 'opened', 'would_open', 'no_cash')
              AND c.storage_reason = 'confirmation'
        )
        SELECT symbol, side, analyzed_at, engine_version, artifact_id, confirmation,
               take_profit, stop_loss, proposal_plan
        FROM latest WHERE recency = 1
        LIMIT 12
        """,
        (int(participant["id"]), season_id,
         (slot - timedelta(minutes=policy.cadence_minutes)).isoformat(), bool(dry_run)),
    ).fetchall()
    latest = {}
    for row in rows:
        item = dict(row)
        latest.setdefault((item["symbol"], item["side"]), item)
    return list(latest.values())


def execution_drift_is_acceptable(
    candidate: Candidate,
    execution_entry: float,
) -> bool:
    if candidate.entry is None or candidate.sigma is None or candidate.entry <= 0:
        return False
    drift = abs(float(execution_entry) / float(candidate.entry) - 1.0)
    maximum = max(
        MAX_EXECUTION_DRIFT_FLOOR,
        float(candidate.sigma) * MAX_EXECUTION_DRIFT_SIGMA_FRACTION,
    )
    if candidate.trade_plan:
        sign = 1 if candidate.side == "long" else -1
        reward = sign * (float(candidate.take_profit) - execution_entry)
        risk = sign * (execution_entry - float(candidate.stop_loss))
        if risk <= 0 or reward <= 0:
            return False
    return drift <= maximum


def execution_geometry(candidate: Candidate, execution_entry: float) -> tuple[float, float]:
    radius = short_planner.symmetric_radius_fraction(
        candidate.entry, candidate.take_profit, candidate.stop_loss, candidate.side,
    )
    if radius is None:
        raise ValueError("autonomous_sizing_requires_symmetric_geometry")
    return symmetric_geometry(execution_entry, radius, candidate.side)


def _prepare_selected_analysis(
    candidate: Candidate,
    *,
    execution_entry: float,
    execution_take_profit: float,
    execution_stop_loss: float,
    executed_at: datetime,
) -> dict:
    result = dict(candidate.analysis_result or {})
    if candidate.market_guard_evidence:
        # Selection policy evidence, not a new input to the probability engine.
        result["autonomous_market_guard"] = candidate.market_guard_evidence
    analysis_entry = float(candidate.entry)
    execution_drift = abs(float(execution_entry) / analysis_entry - 1.0)
    entry_context = {
        "entry_type": "market",
        "trigger_condition": None,
        "entry_order_type": None,
        "requested_entry": execution_entry,
        "activation_rule": "market_entry_at_fresh_worker_execution_price",
        "selection_authority": POLICY_VERSION,
        "analysis_entry": analysis_entry,
        "execution_entry": execution_entry,
        "execution_drift_ratio": execution_drift,
        "analysis_completed_at": executed_at.isoformat(),
        "analysis_to_execution_seconds": max(
            0.0,
            (executed_at - candidate.analyzed_at).total_seconds(),
        ),
        "execution_price_authority": "operation_worker",
    }
    if candidate.confirmation:
        entry_context["entry_confirmation"] = dict(candidate.confirmation)
    if candidate.trade_plan:
        result["autonomous_trade_plan"] = dict(candidate.trade_plan)
        entry_context["proposal_plan_version"] = candidate.trade_plan.get("version", short_planner.PLAN_VERSION)
        entry_context["proposal_plan_key"] = candidate.trade_plan["lineage_key"]
    if candidate.horizon_geometry:
        result["autonomous_horizon_geometry"] = dict(candidate.horizon_geometry)
        entry_context["proposal_plan_version"] = WIDE_GEOMETRY_VERSION
        entry_context["neutral_conditional_tp_reference"] = 0.5
        entry_context["proposal_radius_fraction"] = candidate.horizon_geometry["radius_fraction"]
        resolved = float(candidate.tp_probability) + float(candidate.sl_probability)
        conditional_tp = float(candidate.tp_probability) / resolved if resolved > 0 else None
        result["autonomous_directional_diagnostic"] = {
            "neutral_conditional_tp_reference": 0.5,
            "estimated_conditional_tp_given_touch": conditional_tp,
            "estimated_lift_vs_neutral": (
                conditional_tp - 0.5 if conditional_tp is not None else None
            ),
            "probability_effect": "none_diagnostic_only",
        }
    result["entry_order_context"] = entry_context
    snapshot = result.setdefault("snapshot", {})
    snapshot.update(
        {
            "entry": execution_entry,
            "take_profit": execution_take_profit,
            "stop_loss": execution_stop_loss,
            "entry_order_context": entry_context,
            "analysis_reference_geometry": {
                "entry": analysis_entry,
                "take_profit": candidate.take_profit,
                "stop_loss": candidate.stop_loss,
                "context_sigma": candidate.sigma,
            },
            "execution_geometry": {
                "entry": execution_entry,
                "take_profit": execution_take_profit,
                "stop_loss": execution_stop_loss,
                "context_sigma": candidate.sigma,
            },
        }
    )
    result["training_decision"] = "seleccion_autonoma"
    version_contract = result_version_contract(result, current_version_contract())
    version_contract["autonomous_policy_version"] = POLICY_VERSION
    version_contract["autonomous_sizing_policy_version"] = SIZING_POLICY_VERSION
    version_contract["autonomous_entry_policy_version"] = (
        entry_confirmation.CONFIRMATION_VERSION if candidate.confirmation else ENTRY_POLICY_VERSION
    )
    version_contract["autonomous_market_guard_version"] = market_guard.VERSION
    if candidate.confirmation:
        version_contract["autonomous_entry_confirmation_version"] = entry_confirmation.CONFIRMATION_VERSION
    if candidate.trade_plan:
        version_contract["autonomous_trade_plan_version"] = candidate.trade_plan.get("version", short_planner.PLAN_VERSION)
    if candidate.horizon_geometry:
        version_contract["autonomous_horizon_geometry_version"] = WIDE_GEOMETRY_VERSION
    result["version_contract"] = version_contract
    snapshot["version_contract"] = version_contract
    result["data_contract"] = build_data_contract(
        pre_trade_features=snapshot
    )
    return result


def _open_selected_operation(
    db,
    *,
    participant: dict,
    season_id: int,
    candidate: Candidate,
    policy: ParticipantPolicy,
    execution_entry: float,
    executed_at: datetime,
) -> tuple[int, int]:
    if candidate.analysis_result is None:
        raise ValueError("selected_candidate_analysis_missing")
    user_id = int(participant["user_id"])
    _lock_bot_entries(db, user_id)
    if _active_operation_count(db, user_id) >= policy.max_open_positions:
        raise ValueError('autonomous_open_position_limit_reached')
    # Mandatory even for callers other than run_due_scans: no unguarded insert.
    evidence = _assess_entry_guard(db, participant, season_id,
                                  candidate.market_guard_context, executed_at)
    market_guard.apply([candidate], evidence, candidate.market_guard_context)
    if candidate.entry_guard["status"] != "allowed":
        raise ValueError(candidate.entry_guard["reason"])
    if candidate.time_horizon != policy.time_horizon:
        raise ValueError("autonomous_candidate_horizon_policy_mismatch")
    if not candidate.eligible_for(policy):
        raise ValueError(rejection_code(candidate, policy) or "selected_candidate_not_eligible")
    if _daily_operation_count(
        db,
        participant,
        season_id,
        executed_at,
        dry_run=False,
    ) >= policy.daily_operation_limit:
        raise ValueError("autonomous_daily_quota_reached")
    cash = _available_contest_cash(db, user_id, season_id)
    execution_take_profit, execution_stop_loss = execution_geometry(candidate, execution_entry)
    sizing = determine_position_sizing(
        replace(candidate, entry=execution_entry, take_profit=execution_take_profit,
                stop_loss=execution_stop_loss),
        cash,
    )
    result = _prepare_selected_analysis(
        candidate,
        execution_entry=execution_entry,
        execution_take_profit=execution_take_profit,
        execution_stop_loss=execution_stop_loss,
        executed_at=executed_at,
    )
    # Stored in the existing recommendation JSON, outside the immutable
    # pre-trade feature contract: auditable, but unable to change probabilities.
    result["position_sizing"] = sizing.as_dict()
    operation_cursor = db.execute(
        """
        INSERT INTO operations (
            user_id, symbol, side, time_horizon, entry, margin, leverage,
            stop_loss, take_profit, status, started_at, mode,
            contest_season_id, entry_type, requested_entry,
            trigger_condition, entry_order_type
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', ?, 'contest', ?, 'market', ?, NULL, NULL)
        """,
        (
            user_id,
            candidate.symbol,
            candidate.side,
            policy.time_horizon,
            execution_entry,
            sizing.margin,
            sizing.leverage,
            execution_stop_loss,
            execution_take_profit,
            executed_at.isoformat(),
            season_id,
            execution_entry,
        ),
    )
    operation_id = int(operation_cursor.lastrowid)
    recommendation_cursor = db.execute(
        """
        INSERT INTO recommendations (
            operation_id, user_id, analysis_type, symbol, side,
            tp_probability, sl_probability, range_probability, risk_level,
            setup_grade, confidence, training_decision, time_horizon,
            parameter_advice_json, reasons_json, alerts_json, snapshot_json,
            analysis_json, engine_version, app_version, scoring_version,
            learning_schema_version, data_source_version, data_contract_version
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            operation_id,
            user_id,
            result["analysis_type"],
            candidate.symbol,
            candidate.side,
            result["tp_probability"],
            result["sl_probability"],
            result["range_probability"],
            result["risk_level"],
            result["setup_grade"],
            result["confidence"],
            result["training_decision"],
            policy.time_horizon,
            _json(result["parameter_advice"]),
            _json(result["reasons"]),
            _json(result["alerts"]),
            _json(result["snapshot"]),
            _json(result),
            result.get("engine_version", EMPIRICAL_ENGINE_VERSION),
            APP_VERSION,
            result.get("scoring_version", SCORING_VERSION),
            LEARNING_SCHEMA_VERSION,
            DATA_SOURCE_VERSION,
            DATA_CONTRACT_VERSION,
        ),
    )
    recommendation_id = int(recommendation_cursor.lastrowid)
    db.execute(
        """
        INSERT INTO price_ticks (
            operation_id, symbol, price, source, captured_at
        ) VALUES (?, ?, ?, 'autonomous_market_entry_worker_price', ?)
        """,
        (
            operation_id,
            candidate.symbol,
            execution_entry,
            executed_at.isoformat(),
        ),
    )
    balance_after = cash - sizing.margin
    db.execute(
        """
        INSERT INTO wallet_events (
            user_id, mode, event_type, amount, balance_after,
            operation_id, contest_season_id, note
        ) VALUES (?, 'contest', 'margin_reserved', ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            -sizing.margin,
            balance_after,
            operation_id,
            season_id,
            f"Operacion elegida por {POLICY_VERSION}; capital por {SIZING_POLICY_VERSION}.",
        ),
    )
    db.execute(
        """
        UPDATE contest_entries SET cash_balance = ?
        WHERE season_id = ? AND user_id = ?
        """,
        (balance_after, season_id, user_id),
    )
    return operation_id, recommendation_id


def _load_order_book_contexts(db, symbols: Iterable[str], now: datetime) -> dict:
    order_books = {}
    for symbol in symbols:
        summary = summarize_order_book_observation(
            get_order_book_observation_row(db, symbol),
            now=now,
        )
        if summary is not None:
            order_books[symbol] = summary
    return order_books


def _load_liquidation_contexts(prices: dict[str, float]) -> dict:
    liquidations = {}
    for symbol, price in prices.items():
        try:
            liquidations[symbol] = liquidation_data.get_liquidation_context(
                symbol,
                float(price),
            )
        except Exception as exc:
            liquidations[symbol] = {
                "available": False,
                "status": "unavailable",
                "reason": f"{type(exc).__name__}:{exc}",
            }
    return liquidations


def _assess_entry_guard(db, participant, season_id, context, at):
    book = market_guard.read_book(db, int(participant["user_id"]), season_id)
    symbols = set(SYMBOLS) | {row["symbol"] for row in book}
    marks = fresh_market_prices(db, symbols, now=at)
    return market_guard.assess(context, book, marks, at)


def _common_market_context(kline_loader, at):
    """Same source/anchors for every bot; the analysis already loads 5m bars."""
    materials = {}
    for symbol in SYMBOLS:
        try:
            raw = kline_loader.closed_tail(symbol, "5m", int(at.timestamp() * 1000),
                                           market_guard.REQUIRED_CANDLES)
            materials[symbol] = {"interval_seconds": 300,
                                 "selected": [normalize_kline(row) for row in raw]}
        except (IndexError, TypeError, ValueError):
            # Missing/inconsistent cache is not a neutral market signal.
            continue
    return market_guard.capture_context(materials, SYMBOLS, at)


def _confirm_selected_candidate(connect_factory, policy, selected, *,
                                analysis_runner, sigma_loader, kline_loader,
                                audit_records, clock, retry_wait, panel_at):
    def attempt(at):
        with connect_factory() as db:
            prices = fresh_market_prices(db, (selected.symbol,), now=at)
            books = _load_order_book_contexts(db, (selected.symbol,), at)
        if selected.symbol not in prices:
            result = Candidate(symbol=selected.symbol, side=selected.side,
                               time_horizon=policy.time_horizon, analyzed_at=at,
                               rejection_code="selected_confirmation_worker_price_unavailable")
            audit_records.append(scan_audit.candidate_record(result, policy, phase="confirmation"))
            return result
        return analyze_candidates(
            policy, prices, at, analysis_runner=analysis_runner,
            sigma_loader=sigma_loader, liquidation_contexts=_load_liquidation_contexts(prices),
            order_book_contexts=books, kline_loader=kline_loader,
            symbols=(selected.symbol,), sides=(selected.side,), fixed_candidate=selected,
            audit_records=audit_records, audit_phase="confirmation",
        )[0]

    return confirmation_io.confirm_with_retry(
        attempt, clock=clock, wait=retry_wait, cache=kline_loader, panel_at=panel_at)


def run_due_scans(
    connect_factory,
    season_loader: Callable[[Any], dict],
    *,
    dry_run: bool,
    now: datetime | None = None,
    analysis_runner: AnalysisRunner = analyze_trade,
    sigma_loader: SigmaLoader = load_horizon_sigma,
    kline_loader: KlineLoader = market_data.get_klines,
    bootstrap: bool = True,
    confirmation_retry_wait: Callable[[float], bool] = confirmation_io.wait_for_retry,
) -> dict:
    current = _as_utc(now or utc_now())
    started = time.perf_counter()
    shared_kline_loader = MemoizedKlineLoader(kline_loader)
    with connect_factory() as db:
        if bootstrap:
            ensure_autonomous_storage(db)
        season = season_loader(db)
        participants = (
            ensure_participants(db)
            if bootstrap
            else [
                dict(row)
                for row in db.execute(
                    "SELECT * FROM autonomous_contest_participants"
                ).fetchall()
            ]
        )
        ensure_contest_entries(db, participants, season)
        prices = fresh_market_prices(db, SYMBOLS, now=current)
    missing_prices = sorted(set(SYMBOLS).difference(prices))
    if missing_prices:
        return {
            "policy_version": POLICY_VERSION,
            "dry_run": dry_run,
            "season_id": int(season["id"]),
            "status": "waiting_for_worker_prices",
            "missing_price_symbols": missing_prices,
            "fresh_price_symbols": len(prices),
            "kline_cache": shared_kline_loader.stats(),
            "scans": [],
            "duration_ms": round((time.perf_counter() - started) * 1000),
        }
    participant_by_code = {row["code"]: row for row in participants}
    scans = []
    for policy in PARTICIPANT_POLICIES:
        participant = participant_by_code[policy.code]
        if str(participant.get("status")) != "active":
            continue
        slot = scan_slot(policy, current)
        last_slot = participant.get("last_scan_slot_at")
        if last_slot is not None and _as_utc(last_slot) >= slot:
            continue
        with connect_factory() as db:
            daily_count = _daily_operation_count(
                db, participant, int(season["id"]), current, dry_run=dry_run
            )
            if daily_count >= policy.daily_operation_limit:
                db.execute(
                    "UPDATE autonomous_contest_participants SET last_scan_slot_at = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (slot.isoformat(), int(participant["id"])),
                )
                continue
        # One immutable market panel per scanner cycle makes the three nested
        # horizons comparable and lets them reuse identical closed-candle pages.
        analysis_at = current
        with connect_factory() as db:
            prices = fresh_market_prices(db, SYMBOLS, now=analysis_at)
            order_books = _load_order_book_contexts(db, SYMBOLS, analysis_at)
        missing_prices = sorted(set(SYMBOLS).difference(prices))
        if missing_prices:
            scans.append(
                {
                    "participant": policy.code,
                    "scan_run_id": None,
                    "slot": slot.isoformat(),
                    "status": "waiting_for_worker_prices",
                    "reason": "worker_prices_became_unavailable_before_claim",
                    "evaluated": 0,
                    "blocked": 0,
                    "eligible": 0,
                    "operation_id": None,
                }
            )
            continue
        # Quota exhausted: leave the slot unclaimed so the next poll retries it
        # with fresh prices. After the grace period, scan and record the gap.
        if (current - slot).total_seconds() < market_data_grace_seconds(policy):
            try:
                warm_panel_klines(policy, analysis_at, shared_kline_loader)
            except market_data.BinanceDeferred as exc:
                shared_kline_loader.resume_deferred()
                scans.append(
                    {
                        "participant": policy.code,
                        "scan_run_id": None,
                        "slot": slot.isoformat(),
                        "status": "waiting_for_market_data",
                        "reason": str(exc)[:160],
                        "evaluated": 0,
                        "blocked": 0,
                        "eligible": 0,
                        "operation_id": None,
                    }
                )
                continue
        with connect_factory() as db:
            scan_run_id = _claim_scan(
                db, participant, int(season["id"]), slot, dry_run
            )
        if scan_run_id is None:
            continue
        previous = []
        if entry_confirmation.enabled(policy):
            with connect_factory() as db:
                previous = _previous_confirmation_rows(
                    db, participant, int(season["id"]), policy, slot, dry_run
                )
        liquidations = _load_liquidation_contexts(prices)
        scan_started = time.perf_counter()
        audit_records = []
        sizing_diagnostic = None
        candidates = analyze_candidates(
            policy,
            prices,
            analysis_at,
            analysis_runner=analysis_runner,
            sigma_loader=sigma_loader,
            liquidation_contexts=liquidations,
            order_book_contexts=order_books,
            kline_loader=shared_kline_loader,
            previous_confirmations=previous,
            audit_records=audit_records,
        )
        guard_context = _common_market_context(shared_kline_loader, analysis_at)
        guard_at = current if now is not None else utc_now()
        try:
            with connect_factory() as db:
                guard_panel = _assess_entry_guard(db, participant, int(season["id"]),
                                                guard_context, guard_at)
        except Exception:
            logger.exception("autonomous entry guard data unavailable")
            guard_panel = market_guard.unavailable(guard_at)
        market_guard.apply(candidates, guard_panel, guard_context)
        guard_execution = None
        scan_audit.ensure_candidate_records(audit_records, candidates, policy)
        scan_audit.apply_entry_guard(audit_records, guard_panel, phase="panel")
        if entry_confirmation.enabled(policy):
            entry_confirmation.advance(
                candidates, policy, previous, slot=slot,
                scan_run_id=scan_run_id, engine_version=EMPIRICAL_ENGINE_VERSION,
            )
        selected = entry_confirmation.select(candidates, policy)
        confirmation_reason = None
        confirmation_io_evidence = None
        if selected is not None:
            confirmed, confirmation_io_evidence = _confirm_selected_candidate(
                connect_factory, policy, selected, analysis_runner=analysis_runner,
                sigma_loader=sigma_loader, kline_loader=shared_kline_loader,
                audit_records=audit_records,
                clock=(lambda: current) if now is not None else utc_now,
                retry_wait=confirmation_retry_wait, panel_at=analysis_at,
            )
            if confirmed.rejection_code == "selected_confirmation_worker_price_unavailable":
                confirmation_reason = "selected_confirmation_worker_price_unavailable"
                selected.rejection_code = confirmation_reason
                if selected.confirmation:
                    entry_confirmation.pause(
                        selected,
                        {"confirmation": selected.confirmation,
                         "analyzed_at": selected.analyzed_at.isoformat(),
                         "artifact_id": selected.artifact_id},
                        slot=slot, reason=confirmation_reason,
                    )
                selected = None
            else:
                scan_audit.ensure_candidate_records(
                    audit_records, [confirmed], policy, phase="confirmation",
                )
                confirmed.confirmation = dict(selected.confirmation)
                market_guard.apply([confirmed], guard_panel, guard_context)
                scan_audit.apply_entry_guard(audit_records, guard_panel, phase="confirmation")
                for index, candidate in enumerate(candidates):
                    if (
                        candidate.symbol == confirmed.symbol
                        and candidate.side == confirmed.side
                    ):
                        candidates[index] = confirmed
                        break
                if confirmed.eligible_for(policy):
                    # Recheck ranking after refreshing the selected signal,
                    # including immediate entries. Never open a stale fallback.
                    if entry_confirmation.select(candidates, policy) is not confirmed:
                        confirmation_reason = "selected_candidate_no_longer_best_after_reanalysis"
                        selected = None
                    else:
                        selected = confirmed
                else:
                    confirmation_reason = (
                        "selected_candidate_failed_final_confirmation:"
                        + str(confirmed.rejection_code or confirmed.analysis_status)
                    )
                    if confirmed.confirmation:
                        if entry_confirmation.data_unavailable(confirmed):
                            entry_confirmation.pause(
                                confirmed,
                                {"confirmation": confirmed.confirmation,
                                 "analyzed_at": selected.analyzed_at.isoformat(),
                                 "artifact_id": selected.artifact_id},
                                slot=slot, reason=confirmation_reason,
                            )
                        else:
                            confirmed.confirmation.update(
                                state="discarded", end_reason=confirmation_reason,
                                counterfactual_role="none",
                            )
                    selected = None
        evaluated = sum(candidate.analysis_status == "evaluated" for candidate in candidates)
        blocked = len(candidates) - evaluated
        eligible = sum(candidate.eligible_for(policy) for candidate in candidates)
        decision_analyzed_at = max(
            (candidate.analyzed_at for candidate in candidates),
            default=analysis_at,
        )
        status = "no_trade"
        reason = confirmation_reason or "no_candidate_passed_horizon_policy"
        missing_data = sum(entry_confirmation.data_unavailable(c) for c in candidates)
        if confirmation_reason is None and not eligible and missing_data:
            reason = (
                "candidate_market_data_unavailable" if missing_data == len(candidates)
                else "candidate_panel_incomplete_no_eligible_trade"
            )
        elif (confirmation_reason is None and not eligible and not evaluated
              and policy.code == "auto_intraday_short"):
            reason = "no_viable_short_trade_plan"
        if (entry_confirmation.enabled(policy) and selected is None
                and confirmation_reason is None and eligible):
            reason = "awaiting_30m_candidate_confirmation"
        if selected is None and confirmation_reason is None:
            guard_reasons = [c.entry_guard["reason"] for c in candidates
                             if c.rejection_code == c.entry_guard.get("reason")
                             and c.entry_guard.get("status") in {"blocked", "deferred"}]
            if guard_reasons:
                reason = ("market_exposure_guard_data_unavailable"
                          if "market_exposure_guard_data_unavailable" in guard_reasons
                          else guard_reasons[0])
        operation_id = recommendation_id = None
        try:
            with connect_factory() as db:
                if selected is not None:
                    season_id = int(season["id"])
                    execution_at = current if now is not None else utc_now()
                    execution_prices = fresh_market_prices(
                        db,
                        (selected.symbol,),
                        now=execution_at,
                    )
                    execution_entry = execution_prices.get(selected.symbol)
                    guard_execution = _assess_entry_guard(
                        db, participant, season_id, guard_context, execution_at,
                    )
                    market_guard.apply([selected], guard_execution, guard_context)
                    if selected.entry_guard["status"] != "allowed":
                        status, reason = "no_trade", selected.entry_guard["reason"]
                    elif execution_entry is None:
                        status = "no_trade"
                        reason = "fresh_worker_execution_price_unavailable"
                    elif not execution_drift_is_acceptable(
                        selected,
                        execution_entry,
                    ):
                        status = "no_trade"
                        reason = "execution_price_moved_beyond_analysis_contract"
                    elif _active_operation_count(db, int(participant['user_id'])) >= policy.max_open_positions:
                        status, reason = 'no_trade', 'autonomous_open_position_limit_reached'
                    elif dry_run:
                        try:
                            target, stop = execution_geometry(selected, execution_entry)
                            determine_position_sizing(
                                replace(selected, entry=execution_entry,
                                        take_profit=target, stop_loss=stop),
                                _available_contest_cash(db, int(participant["user_id"]), season_id),
                            )
                        except ValueError as exc:
                            status, reason, sizing_diagnostic = rejection_outcome(exc)
                        else:
                            status = "would_open"
                            reason = "dry_run_best_eligible_candidate"
                    else:
                        live_daily_count = _daily_operation_count(
                            db,
                            participant,
                            season_id,
                            execution_at,
                            dry_run=False,
                        )
                        live_cash = _available_contest_cash(
                            db,
                            int(participant["user_id"]),
                            season_id,
                        )
                        if live_daily_count >= policy.daily_operation_limit:
                            status = "quota_reached"
                            reason = "quota_reached_during_analysis"
                        elif live_cash <= 0:
                            status = "no_cash"
                            reason = "insufficient_contest_cash_during_analysis"
                        else:
                            try:
                                determine_position_sizing(selected, live_cash)
                            except ValueError as exc:
                                status, reason, sizing_diagnostic = rejection_outcome(exc)
                            else:
                                try:
                                    operation_id, recommendation_id = _open_selected_operation(
                                        db,
                                        participant=participant,
                                        season_id=season_id,
                                        candidate=selected,
                                        policy=policy,
                                        execution_entry=execution_entry,
                                        executed_at=execution_at,
                                    )
                                except ValueError as exc:
                                    if isinstance(exc, SizingLimitError):
                                        status, reason, sizing_diagnostic = rejection_outcome(exc)
                                    elif str(exc).startswith(("market_exposure_guard_", "market_against_losing_", "market_recent_conflict_", "autonomous_open_position_limit_reached")):
                                        status, reason = "no_trade", str(exc)
                                    else:
                                        raise
                                else:
                                    status = "opened"
                                    reason = "best_eligible_candidate_opened"
                                guard_execution = selected.market_guard_evidence
                if guard_execution is not None:
                    scan_audit.apply_entry_guard(audit_records, guard_execution, phase="confirmation")
                if selected is not None and selected.confirmation and selected.entry_guard.get("status") in {"blocked", "deferred"}:
                    if selected.entry_guard["status"] == "deferred":
                        entry_confirmation.pause(selected,
                            {"confirmation": dict(selected.confirmation),
                             "analyzed_at": selected.analyzed_at.isoformat(),
                             "artifact_id": selected.artifact_id},
                            slot=slot, reason=reason)
                    else:
                        selected.confirmation.update(state="discarded", end_reason=reason,
                                                     counterfactual_role="none")
                eligible = sum(candidate.eligible_for(policy) for candidate in candidates)
                if entry_confirmation.enabled(policy):
                    if selected is not None and status in {"opened", "would_open"}:
                        # The confirmed endpoint is the executable trade, not
                        # the earlier quote used to rank candidates.
                        selected.take_profit, selected.stop_loss = execution_geometry(selected, float(execution_entry))
                        selected.entry = float(execution_entry)
                        selected.analyzed_at = execution_at
                    entry_confirmation.finish(
                        candidates, selected, status=status, reason=reason, operation_id=operation_id,
                    )
                _persist_candidate_observations(
                    db,
                    scan_run_id=scan_run_id,
                    participant=participant,
                    season_id=int(season["id"]),
                    policy=policy,
                    slot=slot,
                    candidates=candidates,
                    selected=selected,
                )
                db.execute(
                    """
                    UPDATE autonomous_scan_runs
                    SET analyzed_at = ?, status = ?, reason_code = ?,
                        candidates_evaluated = ?, candidates_blocked = ?,
                        candidates_eligible = ?, selected_symbol = ?,
                        selected_side = ?, selected_tp_probability = ?,
                        selected_sl_probability = ?,
                        selected_unresolved_probability = ?, selected_edge = ?,
                        recommendation_id = ?, operation_id = ?, artifact_id = ?,
                        candidate_audit_json = ?::jsonb,
                        duration_ms = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ? AND status = 'running'
                    """,
                    (
                        decision_analyzed_at.isoformat(),
                        status,
                        reason,
                        evaluated,
                        blocked,
                        eligible,
                        selected.symbol if selected else None,
                        selected.side if selected else None,
                        selected.tp_probability if selected else None,
                        selected.sl_probability if selected else None,
                        selected.unresolved_probability if selected else None,
                        selected.edge if selected else None,
                        recommendation_id,
                        operation_id,
                        selected.artifact_id if selected else None,
                        scan_audit.encode_audit(
                            audit_records, policy, selected=selected,
                            gates={
                                "sizing_policy_version": SIZING_POLICY_VERSION,
                                "edge_threshold": policy.edge_threshold,
                                "position_sizing": sizing_diagnostic,
                                "min_tp_probability": (short_planner.MIN_TP_PROBABILITY
                                    if policy.code == "auto_intraday_short" else MIN_TP_PROBABILITY),
                                "max_unresolved_probability": (short_planner.MAX_UNRESOLVED_PROBABILITY
                                    if policy.code == "auto_intraday_short" else WIDE_MAX_UNRESOLVED_PROBABILITY
                                    if policy.code == "auto_intraday_wide" else MAX_UNRESOLVED_PROBABILITY),
                                "minimum_target_profit_usdt": policy.minimum_target_profit_usdt,
                                "entry_wait_required": entry_confirmation.enabled(policy),
                                "min_analogs_per_stage": MIN_ANALOGS_PER_STAGE,
                                "market_exposure_guard": {"panel": guard_panel,
                                                          "execution": guard_execution},
                                "confirmation_io": confirmation_io_evidence,
                            },
                        ),
                        round((time.perf_counter() - scan_started) * 1000),
                        scan_run_id,
                    ),
                )
                db.execute(
                    "UPDATE autonomous_contest_participants SET last_scan_slot_at = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (slot.isoformat(), int(participant["id"])),
                )
        except Exception as exc:
            with connect_factory() as db:
                db.execute(
                    """
                    UPDATE autonomous_scan_runs
                    SET status = 'failed', reason_code = ?, analyzed_at = ?,
                        candidates_evaluated = ?, candidates_blocked = ?, candidates_eligible = ?,
                        candidate_audit_json = ?::jsonb,
                        duration_ms = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ? AND status = 'running'
                    """,
                    (
                        f"{type(exc).__name__}:{exc}",
                        decision_analyzed_at.isoformat(),
                        evaluated,
                        blocked,
                        eligible,
                        scan_audit.encode_audit(audit_records, policy, gates={
                            "sizing_policy_version": SIZING_POLICY_VERSION,
                            "confirmation_io": confirmation_io_evidence,
                            "market_exposure_guard": {"panel": guard_panel,
                                                      "execution": guard_execution}}),
                        round((time.perf_counter() - scan_started) * 1000),
                        scan_run_id,
                    ),
                )
            logger.exception("autonomous scan persistence failed")
            status = "failed"
            reason = f"{type(exc).__name__}:{exc}"
        scans.append(
            {
                "participant": policy.code,
                "scan_run_id": scan_run_id,
                "slot": slot.isoformat(),
                "status": status,
                "reason": reason,
                "evaluated": evaluated,
                "blocked": blocked,
                "eligible": eligible,
                "operation_id": operation_id,
                "daily_target": policy.daily_operation_limit,
                "daily_opened": daily_count + int(status in {"opened", "would_open"}),
                "daily_remaining": max(0, policy.daily_operation_limit - daily_count
                                       - int(status in {"opened", "would_open"})),
            }
        )
    return {
        "policy_version": POLICY_VERSION,
        "dry_run": dry_run,
        "season_id": int(season["id"]),
        "fresh_price_symbols": len(prices),
        "kline_cache": shared_kline_loader.stats(),
        "scans": scans,
        "duration_ms": round((time.perf_counter() - started) * 1000),
    }


def _evaluate_path(
    candles: list[dict],
    *,
    side: str,
    entry: float,
    take_profit: float,
    stop_loss: float,
) -> dict:
    terminal = None
    for candle in candles:
        terminal = float(candle["close"])
        if side == "long":
            tp_hit = float(candle["high"]) >= take_profit
            sl_hit = float(candle["low"]) <= stop_loss
        else:
            tp_hit = float(candle["low"]) <= take_profit
            sl_hit = float(candle["high"]) >= stop_loss
        if tp_hit and sl_hit:
            return {
                "first_touch": "ambiguous",
                "first_touch_at": datetime.fromtimestamp(
                    int(candle["open_time_ms"]) / 1000, tz=timezone.utc
                ).isoformat(),
                "terminal_price": terminal,
                "r_multiple": None,
            }
        if tp_hit or sl_hit:
            label = "tp" if tp_hit else "sl"
            return {
                "first_touch": label,
                "first_touch_at": datetime.fromtimestamp(
                    int(candle["open_time_ms"]) / 1000, tz=timezone.utc
                ).isoformat(),
                "terminal_price": take_profit if tp_hit else stop_loss,
                "r_multiple": 1.0 if tp_hit else -1.0,
            }
    if terminal is None:
        raise ValueError("candidate_future_path_empty")
    risk = abs(entry - stop_loss)
    terminal_r = (
        (terminal - entry) / risk
        if side == "long"
        else (entry - terminal) / risk
    )
    return {
        "first_touch": "unresolved",
        "first_touch_at": None,
        "terminal_price": terminal,
        "r_multiple": terminal_r,
    }


def evaluate_due_candidates(
    connect_factory,
    *,
    now: datetime | None = None,
    loader: KlineLoader = market_data.get_klines,
    max_groups: int = 6,
) -> dict:
    current = _as_utc(now or utc_now())
    with connect_factory() as db:
        rows = [
            dict(row)
            for row in db.execute(
                """
                SELECT id, symbol, side, analyzed_at, evaluation_due_at,
                       entry, take_profit, stop_loss, storage_reason
                FROM autonomous_candidate_observations
                WHERE outcome_status = 'pending'
                  AND analysis_status = 'evaluated'
                  AND evaluation_due_at <= ?
                ORDER BY evaluation_due_at ASC, id ASC
                LIMIT 96
                """,
                (current.isoformat(),),
            ).fetchall()
        ]
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        key = (
            row["symbol"],
            str(row["analyzed_at"]),
            str(row["evaluation_due_at"]),
        )
        groups.setdefault(key, []).append(row)
    evaluated = failures = 0
    for (symbol, analyzed_at, due_at), members in list(groups.items())[:max_groups]:
        start_ms = int(_as_utc(analyzed_at).timestamp() * 1000)
        end_ms = int(_as_utc(due_at).timestamp() * 1000)
        try:
            confirmed_evidence = any(row["storage_reason"] == "confirmation" for row in members)
            # Boundary candles must be closed before classifying their evidence.
            if confirmed_evidence and int(current.timestamp() * 1000) < ((end_ms + 59_999) // 60_000) * 60_000:
                continue
            fetch_start = start_ms // 60_000 * 60_000 if confirmed_evidence else start_ms
            raw = fetch_klines_range(
                symbol,
                "1m",
                fetch_start,
                end_ms,
                loader=loader,
            )
            candles = [
                normalize_kline(row)
                for row in raw
                if int(row[0]) >= fetch_start and int(row[0]) < end_ms
            ]
            if not candles:
                raise ValueError("candidate_future_klines_unavailable")
            with connect_factory() as db:
                for member in members:
                    evaluator = entry_confirmation.evaluate_endpoint if member["storage_reason"] == "confirmation" else _evaluate_path
                    bounds = {"start_ms": start_ms, "end_ms": end_ms} if member["storage_reason"] == "confirmation" else {}
                    outcome = evaluator(
                        [c for c in candles if member["storage_reason"] == "confirmation" or c["open_time_ms"] >= start_ms],
                        **bounds,
                        side=str(member["side"]),
                        entry=float(member["entry"]),
                        take_profit=float(member["take_profit"]),
                        stop_loss=float(member["stop_loss"]),
                    )
                    db.execute(
                        """
                        UPDATE autonomous_candidate_observations
                        SET outcome_status = 'evaluated', first_touch = ?,
                            first_touch_at = ?, terminal_price = ?,
                            r_multiple = ?, evaluated_at = CURRENT_TIMESTAMP
                        WHERE id = ? AND outcome_status = 'pending'
                        """,
                        (
                            outcome["first_touch"],
                            outcome["first_touch_at"],
                            outcome["terminal_price"],
                            outcome["r_multiple"],
                            int(member["id"]),
                        ),
                    )
                    evaluated += 1
        except market_data.BinanceDeferred as exc:
            # Rows stay pending; the other groups would hit the same quota.
            failures += 1
            logger.warning("autonomous candidate evaluation deferred: %s", exc)
            break
        except Exception:
            failures += 1
            logger.exception("autonomous candidate evaluation failed")
    return {
        "evaluated_candidates": evaluated,
        "failed_groups": failures,
        "pending_rows_read": len(rows),
    }


def scanner_enabled_from_env() -> bool:
    return os.environ.get("AUTONOMOUS_CONTEST_ENABLED", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def confirmation_trial_report(db, *, start_at: datetime, end_at: datetime, fee_per_side=None) -> dict:
    """Bounded, read-only evaluation using existing candidate outcome records.

    No snapshots, candle downloads, reports written to disk or production
    weight changes. Refuse oversized requests rather than silently truncate.
    """
    start, end = _as_utc(start_at), _as_utc(end_at)
    if end <= start or end - start > timedelta(days=7):
        raise ValueError("confirmation_report_requires_at_most_seven_days")
    if fee_per_side is not None and not 0 <= fee_per_side < 1:
        raise ValueError("confirmation_report_invalid_fee")
    rows = [dict(row) for row in db.execute(
        """
        SELECT c.participant_id, c.symbol, c.side, c.analyzed_at,
               c.entry, c.stop_loss, c.tp_probability, c.terminal_price,
               c.outcome_status, c.first_touch, c.r_multiple,
               c.observational_json -> 'confirmation' AS confirmation
        FROM autonomous_scan_runs s
        JOIN autonomous_contest_participants p ON p.id = s.participant_id
        JOIN autonomous_candidate_observations c ON c.scan_run_id = s.id
        WHERE p.code = 'auto_intraday_short' AND c.storage_reason = 'confirmation'
          AND s.scan_slot_at >= ? AND s.scan_slot_at < ? AND s.dry_run = FALSE
        ORDER BY s.scan_slot_at, c.id
        LIMIT 8065
        """, (start.isoformat(), end.isoformat()),
    ).fetchall()]
    if len(rows) > 8064:
        raise ValueError("confirmation_report_row_budget_exceeded")
    return entry_confirmation.summarize_trials(rows, fee_per_side=fee_per_side)


__all__ = (
    "MAX_AUTONOMOUS_LEVERAGE",
    "MIN_TARGET_PROFIT_USDT",
    "NON_PANEL_STORAGE_CAP_PER_UTC_DAY",
    "PARTICIPANT_POLICIES",
    "POLICY_VERSION",
    "SIZING_POLICY_VERSION",
    "ParticipantPolicy",
    "PositionSizing",
    "SYMBOLS",
    "analyze_candidates",
    "determine_position_sizing",
    "ensure_autonomous_storage",
    "ensure_contest_entries",
    "ensure_participants",
    "evaluate_due_candidates",
    "is_canonical_panel",
    "load_horizon_sigma",
    "run_due_scans",
    "scan_slot",
    "scanner_enabled_from_env",
    "select_candidate",
    "symmetric_geometry",
)
