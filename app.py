from __future__ import annotations

import base64
import json
import logging
import math
import os
import re
import threading
import time
from functools import lru_cache
from pathlib import Path
from datetime import datetime, timedelta, timezone

from fastapi import Cookie, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import market_data
import data_engine
import liquidation_data
from observation_snapshot_codec import snapshot_rule_traces
from analysis_engine import TradeProposal, build_explained_metrics
from analysis_engine import time_horizon_profile
from db import (
    close_pool,
    connect,
    init_db,
    row_to_dict,
    runtime_database_bootstrap_enabled,
    verify_runtime_schema,
)
from economic_metrics import (
    economic_case_fields,
    economic_metrics_case_fields,
    group_economic_cases,
    normalize_operation_economics,
    signal_pattern_read,
    summarize_economic_cases,
)
from learning_evidence import (
    build_historical_evidence,
    reconstruction_window,
    upgrade_stored_historical_evidence,
)
from limit_learning_persistence import (
    LimitLearningPersistenceError,
    build_activation_snapshot_record,
    build_closure_snapshot_record,
    build_placement_snapshot_record,
    persist_limit_learning_snapshot,
)
from limit_lifecycle_runtime import (
    activation_expires_at,
    closure_snapshot_values,
    extract_limit_context,
    finite_price,
    outcome_expires_at,
    parse_utc as parse_limit_utc,
    recalculate_at_activation,
)
from limit_order_contract import LifecycleEvent
from limit_production_analysis import (
    LimitProductionAnalysisError,
    analyze_limit_trade,
)
from market_price_state import (
    MARKET_PRICE_AUTHORITY,
    fresh_market_prices,
    get_market_price_row,
    request_market_price_watch,
    summarize_market_price,
)
from order_book_observation_state import (
    ensure_order_book_observation_state_table,
    get_order_book_observation_row,
    summarize_order_book_observation,
)
from observational_shadow_evaluation import (
    build_observational_shadow_report,
)
from observational_learning_base import persist_closed_observational_case
from served_analysis import (
    NewEngineAnalysisError,
    analyze_trade,
)
from analysis_engine_selection import result_version_contract
from empirical_temporal_engine import HORIZON_SECONDS
from operation_worker_status import (
    add_transition_coverage,
    get_worker_status_row,
    summarize_worker_status,
)
from operation_observation_learning import (
    OBSERVATION_ANALYSIS_TYPE,
    OBSERVATION_CONTRACT_VERSION,
    OBSERVATION_INTERVAL_CHOICES,
    OBSERVATION_STORAGE_PROFILE,
    compact_observation_snapshot,
    create_or_get_observation_session,
    finalize_closed_observation_sessions,
    observation_checkpoint_view,
    observation_closure_advisory,
    observation_interval_minutes,
    observation_monitor_report,
    observation_rule_signals,
    observation_session_report,
    persist_observation_checkpoint,
    transition_observation_session,
    unified_predictive_inventory,
    update_active_observation_interval,
)
from predictive_rule_library import rule_metadata
from security import create_token, hash_password, is_production, read_token, require_safe_secret, verify_password
from cost_model import realized_costs, stop_fill_price
from decision_sheet import HORIZON_HOURS as DECISION_SHEET_HOURS, build as build_decision_sheet
import ficha_contexto
import ficha_sigma
from versioning import (
    APP_SEMVER,
    APP_VERSION,
    DATA_CONTRACT_VERSION,
    DATA_SOURCE_VERSION,
    ECONOMIC_NORMALIZATION_VERSION,
    ENGINE_VERSION,
    LEARNING_EVALUATOR_VERSION,
    LEARNING_SCHEMA_VERSION,
    SCORING_VERSION,
    build_data_contract,
    current_version_contract,
    scoring_version_for_legacy_engine,
    learning_evaluator_version_for_engine,
)


APP_DIR = Path(__file__).resolve().parent
AVATAR_DIR = APP_DIR / "data" / "avatars"
SESSION_COOKIE = "trading_trainer_session"
MAX_AVATAR_BYTES = 1_000_000
ONE_MINUTE_MS = 60_000
MAX_EXIT_KLINE_PAGES = 60
MAX_PENDING_ENTRY_KLINE_PAGES = 2
MAX_PENDING_ENTRY_BACKFILL_MINUTES = 360
MAX_EXIT_TRADE_PAGES = 8
EXIT_WINDOW_BEFORE_MINUTES = 90
EXIT_WINDOW_AFTER_MINUTES = 30
OPERATION_STATUS_SNAPSHOT_MAX_IDS = 16
UNSELECTED_ANALYSIS_FULL_PAYLOAD_TTL_HOURS = 24
OBSERVATION_OPERATOR_USERNAME = "mauriciomc"
ACTIVE_OPERATION_COLUMNS = """
    id, user_id, symbol, side, entry, margin, leverage, time_horizon,
    stop_loss, take_profit, status, created_at, started_at, closed_at,
    close_price, close_reason, final_pnl, observation_until,
    observation_status, mode, contest_season_id, entry_type,
    requested_entry, trigger_condition, entry_order_type, triggered_at,
    trigger_price, auto_close
"""
OPERATION_LIST_COLUMNS = """
    id, user_id, symbol, side, entry, margin, leverage, time_horizon,
    stop_loss, take_profit, status, created_at, started_at, closed_at,
    close_price, close_reason, final_pnl, observation_until,
    observation_status, post_emotion, plan_followed, closing_note,
    observation_result, observation_result_at, observation_summary,
    learning_outcome, learning_summary, exit_evidence_json, mode,
    contest_season_id, entry_type, requested_entry, trigger_condition,
    entry_order_type, triggered_at, trigger_price, activation_evidence_json,
    auto_close
"""
RECOMMENDATION_SUMMARY_COLUMNS = """
    id, operation_id, analysis_type, symbol, side, time_horizon,
    tp_probability, sl_probability, range_probability, risk_level,
    setup_grade, confidence, training_decision, engine_version, created_at
"""
RECOMMENDATION_DETAIL_COLUMNS = """
    id, operation_id, analysis_type, symbol, side, time_horizon,
    tp_probability, sl_probability, range_probability, risk_level,
    setup_grade, confidence, training_decision, parameter_advice_json,
    reasons_json, alerts_json,
    CASE WHEN analysis_json IS NULL THEN snapshot_json ELSE NULL END AS snapshot_json,
    analysis_json, engine_version, created_at
"""
WEB_OPERATION_REFRESH_ENABLED = os.environ.get(
    "WEB_OPERATION_REFRESH_ENABLED",
    "true",
).strip().lower() in {"1", "true", "yes", "on"}
AVATAR_MIME_TO_EXT = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}
VALID_OPERATION_MODES = {"training", "contest"}
VALID_TIME_HORIZONS = {"intraday_short", "intraday_wide", "short_swing", "swing_14d"}
# Motor v2: horizons analysed only with the decision sheet (no lab.4 engine, nothing stored for its learning).
FICHA_ONLY_HORIZONS = {"swing_14d"}
APP_HORIZON_SECONDS = {**HORIZON_SECONDS, "swing_14d": 14 * 86400}
TIME_HORIZON_DISPLAY_NAMES = {
    "intraday_short": "intradía corto (hasta 4 horas)",
    "intraday_wide": "intradía medio (hasta 24 horas)",
    "short_swing": "intradía largo (hasta 7 días)",
    "swing_14d": "swing (hasta 14 días)",
}
TRAINING_RECHARGE_AMOUNT = 1000.0
STALE_LEARNING_SUMMARY_MARKERS = (
    "este caso debe reforzar esas senales de riesgo",
    "rating tecnico no disponible --/100",
    "Patron M6 guardado para aprendizaje",
)
NEW_ENGINE_RULE_LABELS = {
    "M4-RULE-PATH-STRUCTURE-001": "estructura H",
    "M4-RULE-PRIOR-EXTREMA-001": "extremo previo",
    "M4-RULE-VOLATILITY-RANK-001": "rango de volatilidad",
    "M4-RULE-MTF-HIERARCHY-001": "jerarquia multitemporal",
    "M4-RULE-CONTINUOUS-REGIME-001": "regimen continuo",
    "M4-RULE-AGGRESSOR-IMBALANCE-001": "desequilibrio taker",
    "M4-RULE-OPEN-INTEREST-CHANGE-001": "variacion OI",
    "M4-RULE-PRICE-OI-STATE-001": "relacion precio/OI",
    "M4-RULE-SPOT-FUTURES-BASIS-001": "basis spot/futuros",
    "M4-RULE-MARK-INDEX-PREMIUM-001": "prima mark/index",
    "M4-RULE-FUNDING-STATE-001": "funding",
}

app = FastAPI(title="Trading Trainer", version=APP_SEMVER)
logger = logging.getLogger(__name__)


class AuthPayload(BaseModel):
    username: str = Field(min_length=2, max_length=40)
    password: str = Field(min_length=6, max_length=120)


class AvatarPayload(BaseModel):
    filename: str = Field(min_length=1, max_length=160)
    mime_type: str = Field(min_length=5, max_length=40)
    data_base64: str = Field(min_length=1)


class TradePayload(BaseModel):
    symbol: str = Field(min_length=5, max_length=20)
    side: str
    time_horizon: str = Field(min_length=1, max_length=30)
    entry_type: str = Field(default="market", max_length=20)
    trigger_condition: str | None = Field(default=None, max_length=20)
    entry: float = Field(gt=0)
    margin: float = Field(gt=0)
    leverage: float = Field(gt=0, le=10)
    stop_loss: float = Field(gt=0)
    take_profit: float = Field(gt=0)


class CreateOperationPayload(TradePayload):
    recommendation_id: int | None = None
    mode: str = Field(default="training", max_length=20)
    # Close at market when the horizon ends. Default off keeps API clients (bots) unchanged.
    auto_close: bool = False


class CloseOperationPayload(BaseModel):
    # Informational only: the server prices manual closes with the worker quote.
    close_price: float | None = Field(default=None, gt=0)
    close_reason: str = Field(default="manual", min_length=2, max_length=40)
    post_emotion: str | None = Field(default=None, max_length=40)
    plan_followed: str | None = Field(default=None, max_length=40)
    closing_note: str | None = Field(default=None, max_length=500)


class ObservationSessionPayload(BaseModel):
    planned_interval_minutes: int = Field(default=20, ge=1, le=1_440)


class ObservationSessionActionPayload(BaseModel):
    action: str = Field(min_length=4, max_length=10)
    note: str | None = Field(default=None, max_length=500)


def validate_trade_plan(side: str, entry: float, stop_loss: float, take_profit: float) -> None:
    if side == "long":
        if stop_loss >= entry:
            raise HTTPException(status_code=400, detail="En una operacion long, el Stop Loss debe estar por debajo de la entrada")
        if take_profit <= entry:
            raise HTTPException(status_code=400, detail="En una operacion long, el Take Profit debe estar por encima de la entrada")
    elif side == "short":
        if stop_loss <= entry:
            raise HTTPException(status_code=400, detail="En una operacion short, el Stop Loss debe estar por encima de la entrada")
        if take_profit >= entry:
            raise HTTPException(status_code=400, detail="En una operacion short, el Take Profit debe estar por debajo de la entrada")
    else:
        raise HTTPException(status_code=400, detail="Direccion no valida")


def validate_entry_order(entry_type: str, trigger_condition: str | None) -> None:
    if entry_type not in {"market", "pending"}:
        raise HTTPException(status_code=400, detail="Tipo de entrada no valido")
    if entry_type == "pending" and trigger_condition not in {"price_lte", "price_gte"}:
        raise HTTPException(status_code=400, detail="Condicion de activacion no valida")


def new_engine_error_detail(exc: NewEngineAnalysisError, symbol: str) -> dict:
    raw_code = str(exc.code or "analysis_unavailable")
    match = re.fullmatch(
        r"context_outside_historical_support:([^:]+):([0-9.]+)>([0-9.]+)",
        raw_code,
    )
    if match:
        time_horizon, nearest_distance, maximum_distance = match.groups()
        horizon_name = TIME_HORIZON_DISPLAY_NAMES.get(time_horizon, time_horizon)
        return {
            "code": "context_outside_historical_support",
            "message": (
                f"El contexto actual de {symbol.upper()} queda fuera del histórico "
                f"fiable para {horizon_name}. El motor ha detenido el análisis para "
                "no mostrar probabilidades sin respaldo. No se ha guardado ningún análisis."
            ),
            "details": {
                **exc.details,
                "time_horizon": time_horizon,
                "nearest_context_distance": float(nearest_distance),
                "maximum_context_distance_allowed": float(maximum_distance),
                "analysis_saved": False,
            },
        }
    return {
        "code": raw_code,
        "message": (
            "El motor no pudo completar un cálculo fiable y ha detenido el análisis "
            "sin guardar resultados ni recurrir a otro motor."
        ),
        "details": {**exc.details, "analysis_saved": False},
    }


def resolve_market_execution_price(
    symbol: str,
    side: str,
    stop_loss: float,
    take_profit: float,
) -> tuple[float, str]:
    """Use the fresh quote published by the operation worker."""
    quote = require_fresh_worker_market_price(symbol)
    execution_price = float(quote["price"])
    if not math.isfinite(execution_price) or execution_price <= 0:
        raise HTTPException(status_code=502, detail="Binance devolvio un precio de mercado no valido")
    try:
        validate_trade_plan(side, execution_price, stop_loss, take_profit)
    except HTTPException as exc:
        raise HTTPException(
            status_code=409,
            detail=(
                "El mercado se movio fuera de los niveles analizados antes de abrir la operacion. "
                "Actualiza el precio y vuelve a analizarla."
            ),
        ) from exc
    return execution_price, str(quote["captured_at"])


def entry_order_type(side: str, trigger_condition: str | None) -> str | None:
    if trigger_condition is None:
        return None
    if side == "long":
        return "limit_pullback" if trigger_condition == "price_lte" else "stop_breakout"
    return "limit_pullback" if trigger_condition == "price_gte" else "stop_breakdown"


def close_enough(left: float | int | None, right: float | int | None, tolerance: float = 0.01) -> bool:
    try:
        return abs(float(left) - float(right)) <= tolerance
    except (TypeError, ValueError):
        return False


def validate_recommendation_matches_operation(
    recommendation: dict,
    payload: CreateOperationPayload,
    entry_type: str,
    trigger_condition: str | None,
) -> None:
    if recommendation.get("symbol") != payload.symbol.upper():
        raise HTTPException(status_code=400, detail="El analisis previo no corresponde al simbolo de la operacion")
    if recommendation.get("side") != payload.side.lower():
        raise HTTPException(status_code=400, detail="El analisis previo no corresponde a la direccion de la operacion")
    if recommendation.get("time_horizon") != payload.time_horizon:
        raise HTTPException(status_code=400, detail="El analisis previo no corresponde al marco temporal de la operacion")

    analysis_payload = parse_exit_evidence(recommendation.get("analysis_json"))
    entry_context = analysis_payload.get("entry_order_context") or analysis_payload.get("snapshot", {}).get("entry_order_context") or {}
    analyzed_entry_type = entry_context.get("entry_type") or "market"
    if analyzed_entry_type != entry_type:
        raise HTTPException(status_code=400, detail="El analisis previo no corresponde al tipo de entrada de la operacion")
    if entry_type != "pending":
        return
    if entry_context.get("trigger_condition") != trigger_condition:
        raise HTTPException(status_code=400, detail="El analisis previo no corresponde a la condicion de activacion")
    expected_order_type = entry_order_type(payload.side.lower(), trigger_condition)
    if entry_context.get("entry_order_type") != expected_order_type:
        raise HTTPException(status_code=400, detail="El analisis previo no corresponde al tipo de orden pendiente")
    if not close_enough(entry_context.get("requested_entry"), payload.entry):
        raise HTTPException(status_code=400, detail="El analisis previo no corresponde al precio de activacion")


def persist_selected_limit_placement(
    db,
    recommendation: dict,
    *,
    operation_id: int,
) -> dict:
    analysis_payload = parse_exit_evidence(recommendation.get("analysis_json"))
    limit_analysis = (
        analysis_payload.get("limit_analysis")
        if isinstance(analysis_payload, dict)
        else None
    )
    if not isinstance(limit_analysis, dict):
        raise LimitLearningPersistenceError("limit_analysis_payload_missing")
    contract = limit_analysis.get("contract")
    activation_baseline = limit_analysis.get("activation_baseline")
    context_runtime = limit_analysis.get("context_runtime")
    snapshot = analysis_payload.get("snapshot") or {}
    record = build_placement_snapshot_record(
        contract,
        activation_baseline,
        context_runtime,
        operation_id=operation_id,
        recommendation_id=int(recommendation["id"]),
        data_cutoff_at=snapshot.get("data_cutoff_at"),
    )
    return persist_limit_learning_snapshot(db, record)


def load_limit_operation_context(db, operation: dict) -> dict | None:
    """Load the immutable LIMIT contract linked to a selected operation."""
    if operation.get("entry_order_type") != "limit_pullback":
        return None
    if getattr(db, "engine", None) == "postgres":
        query = """
            SELECT id, analysis_json::jsonb -> 'limit_analysis' AS limit_analysis
            FROM recommendations
            WHERE operation_id = ?
              AND analysis_type IN ('pre_trade', 'pre_trade_limit')
            ORDER BY created_at DESC
            LIMIT 1
        """
    else:
        query = """
            SELECT id, analysis_json
            FROM recommendations
            WHERE operation_id = ?
              AND analysis_type IN ('pre_trade', 'pre_trade_limit')
            ORDER BY created_at DESC
            LIMIT 1
        """
    recommendation = row_to_dict(
        db.execute(query, (operation["id"],)).fetchone()
    )
    if recommendation is None:
        return None
    limit_analysis = recommendation.get("limit_analysis")
    if limit_analysis is None and recommendation.get("analysis_json"):
        full_payload = parse_exit_evidence(recommendation.get("analysis_json")) or {}
        limit_analysis = full_payload.get("limit_analysis")
    if isinstance(limit_analysis, str):
        limit_analysis = parse_exit_evidence(limit_analysis)
    analysis_payload = {"limit_analysis": limit_analysis}
    context = extract_limit_context(analysis_payload)
    if context is None:
        return None
    context["recommendation_id"] = int(recommendation["id"])
    return context


def operation_evaluation_expires_at(
    db,
    operation: dict,
    limit_context: dict | None = None,
) -> datetime:
    """Return the immutable outcome deadline for post-close learning."""
    if limit_context is not None and (
        operation.get("triggered_at") or operation.get("started_at")
    ):
        return outcome_expires_at(
            limit_context["contract"],
            operation.get("triggered_at") or operation.get("started_at"),
        )
    if getattr(db, "engine", None) == "postgres":
        query = """
            SELECT snapshot_json::jsonb ->> 'evaluation_expires_at'
                   AS evaluation_expires_at
            FROM recommendations
            WHERE operation_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT 1
        """
    else:
        query = """
            SELECT snapshot_json
            FROM recommendations
            WHERE operation_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT 1
        """
    recommendation = row_to_dict(db.execute(query, (operation["id"],)).fetchone())
    expiry_value = recommendation.get("evaluation_expires_at") if recommendation else None
    if expiry_value is None and recommendation:
        snapshot = parse_exit_evidence(recommendation.get("snapshot_json")) or {}
        expiry_value = snapshot.get("evaluation_expires_at")
    if expiry_value:
        return parse_limit_utc(expiry_value)
    horizon_seconds = int(
        APP_HORIZON_SECONDS.get(
            str(operation.get("time_horizon") or "intraday_short"),
            APP_HORIZON_SECONDS["intraday_short"],
        )
    )
    started_at = parse_limit_utc(
        operation.get("triggered_at")
        or operation.get("started_at")
        or datetime.now(timezone.utc)
    )
    return started_at + timedelta(seconds=horizon_seconds)


def persist_limit_activation_event(
    db,
    operation: dict,
    context: dict,
    *,
    trigger_time: str,
    activation_evidence: dict,
) -> dict:
    values = recalculate_at_activation(
        operation,
        context,
        activated_at=trigger_time,
        activation_evidence=activation_evidence,
    )
    record = build_activation_snapshot_record(
        context["contract"],
        values,
        operation_id=int(operation["id"]),
        recommendation_id=context.get("recommendation_id"),
    )
    result = persist_limit_learning_snapshot(db, record)
    return {"values": values, "persistence": result}


def persist_limit_closure_event(
    db,
    operation: dict,
    context: dict | None,
    *,
    closed_at: str,
    terminal_event: str,
    evidence_source: str,
    close_price: float | None,
    pnl: float,
    market_klines: list[list] | None = None,
) -> dict | None:
    if context is None:
        return None
    values = closure_snapshot_values(
        operation,
        context,
        closed_at=closed_at,
        terminal_event=terminal_event,
        evidence_source=evidence_source,
        close_price=close_price,
        pnl=pnl,
        market_klines=market_klines,
    )
    record = build_closure_snapshot_record(
        context["contract"],
        values,
        operation_id=int(operation["id"]),
        recommendation_id=context.get("recommendation_id"),
    )
    return persist_limit_learning_snapshot(db, record)


def current_user(session_token: str | None) -> dict:
    if not session_token:
        raise HTTPException(status_code=401, detail="No autenticado")
    user_id = read_token(session_token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Sesion no valida")
    with connect() as db:
        user = row_to_dict(db.execute("SELECT id, username, starting_balance, cash_balance, avatar_path, avatar_mime_type, avatar_updated_at, created_at FROM users WHERE id = ?", (user_id,)).fetchone())
    if user is None:
        raise HTTPException(status_code=401, detail="Usuario no encontrado")
    return public_user(user)


def avatar_url(user: dict) -> str | None:
    if not user.get("avatar_mime_type"):
        return None
    version = user.get("avatar_updated_at") or ""
    return f"/avatars/user_{user['id']}?v={version}"


def public_user(user: dict) -> dict:
    return {
        **user,
        "avatar_data": None,
        "avatar_url": avatar_url(user),
    }


def is_valid_image_bytes(content: bytes, mime_type: str) -> bool:
    if mime_type == "image/jpeg":
        return content.startswith(b"\xff\xd8\xff")
    if mime_type == "image/png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if mime_type == "image/webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    return False


def migrate_file_avatars_to_database() -> None:
    if not AVATAR_DIR.exists():
        return
    extension_to_mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
    with connect() as db:
        rows = db.execute(
            """
            SELECT id, avatar_path
            FROM users
            WHERE avatar_path IS NOT NULL
              AND avatar_data IS NULL
            """
        ).fetchall()
        for row in rows:
            avatar_path = str(row["avatar_path"])
            file_path = AVATAR_DIR / Path(avatar_path).name
            extension = file_path.suffix.lower().lstrip(".")
            mime_type = extension_to_mime.get(extension)
            if not mime_type or not file_path.exists():
                continue
            content = file_path.read_bytes()
            if len(content) > MAX_AVATAR_BYTES or not is_valid_image_bytes(content, mime_type):
                continue
            db.execute(
                """
                UPDATE users
                SET avatar_mime_type = ?, avatar_data = ?, avatar_updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (mime_type, content, row["id"]),
            )


def set_session_cookie(response: Response, user_id: int) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        create_token(user_id),
        httponly=True,
        samesite="lax",
        secure=is_production(),
        max_age=60 * 60 * 24 * 7,
    )


@app.on_event("startup")
def startup() -> None:
    require_safe_secret()
    if runtime_database_bootstrap_enabled():
        init_db()
        with connect() as db:
            ensure_order_book_observation_state_table(db)
        ensure_analysis_attempt_storage()
        ensure_pending_entry_columns()
        migrate_file_avatars_to_database()
    else:
        with connect() as db:
            verify_runtime_schema(db)
    # Railway restarts must not replay the complete historical learning set or
    # every user portfolio.  Those jobs read large JSON payloads, delay the
    # healthcheck and consume Supabase egress even when nothing has changed.
    # The operation worker already finalizes observations/evaluations when a
    # close occurs; portfolio reconciliation is performed by the normal
    # operation/portfolio write paths.  Keep the old maintenance hook only as
    # an explicit local/administrative escape hatch.
    if startup_runtime_maintenance_enabled():
        finalize_due_observations()
        refresh_learning_conclusions()
        refresh_learning_evaluations()
        reconcile_all_user_cash_balances()


def startup_runtime_maintenance_enabled() -> bool:
    configured = os.environ.get("RUN_STARTUP_MAINTENANCE")
    if configured is not None:
        return configured.strip().lower() in {"1", "true", "yes", "on"}
    return not bool(os.environ.get("RAILWAY_ENVIRONMENT", "").strip())


@app.on_event("shutdown")
def shutdown() -> None:
    close_pool()


def ensure_pending_entry_columns() -> None:
    columns = {
        "entry_type": "TEXT NOT NULL DEFAULT 'market'",
        "requested_entry": "DOUBLE PRECISION",
        "trigger_condition": "TEXT",
        "entry_order_type": "TEXT",
        "triggered_at": "TEXT",
        "trigger_price": "DOUBLE PRECISION",
        "activation_evidence_json": "TEXT",
    }
    with connect() as db:
        for column, definition in columns.items():
            exists = db.execute(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_name = ? AND column_name = ?
                LIMIT 1
                """,
                ("operations", column),
            ).fetchone()
            if not exists:
                db.execute(f"ALTER TABLE operations ADD COLUMN {column} {definition}")
        db.execute("UPDATE operations SET entry_type = 'market' WHERE entry_type IS NULL OR entry_type = ''")
        db.execute("UPDATE operations SET requested_entry = entry WHERE requested_entry IS NULL")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(APP_DIR / "index.html", headers={"Cache-Control": "no-store"})


@app.get("/laboratorio-bots")
def botlab_page() -> FileResponse:
    return FileResponse(APP_DIR / "botlab.html", headers={"Cache-Control": "no-store"})


from botlab.api import make_router as make_botlab_router  # noqa: E402  (read-only bot laboratory)

app.include_router(make_botlab_router(current_user, connect, SESSION_COOKIE))


@app.get("/api/version")
def version_info() -> dict:
    return {
        **current_version_contract(),
        "deployment": {
            "git_commit_sha": (
                os.getenv("RAILWAY_GIT_COMMIT_SHA")
                or os.getenv("GIT_COMMIT_SHA")
                or os.getenv("SOURCE_COMMIT")
            ),
            "railway_environment": os.getenv("RAILWAY_ENVIRONMENT_NAME"),
            "railway_service": os.getenv("RAILWAY_SERVICE_NAME"),
        },
    }


@app.get("/api/operations/worker-status")
def operation_worker_status() -> dict:
    with connect() as db:
        row = get_worker_status_row(db)
    status = summarize_worker_status(row)
    return add_transition_coverage(status, WEB_OPERATION_REFRESH_ENABLED)


@app.get("/static/{asset_name}")
def static_asset(asset_name: str) -> FileResponse:
    allowed_assets = {"app.js", "styles.css", "botlab.js"}
    if asset_name not in allowed_assets:
        raise HTTPException(status_code=404, detail="Asset no encontrado")
    return FileResponse(APP_DIR / asset_name, headers={"Cache-Control": "no-store"})


@lru_cache(maxsize=128)
def cached_avatar_bytes(user_id: int, version: str) -> tuple[bytes, str] | None:
    """Load each immutable avatar version from Supabase only once per web process."""
    with connect() as db:
        row = db.execute(
            "SELECT avatar_mime_type, avatar_data FROM users WHERE id = ?",
            (int(user_id),),
        ).fetchone()
    if row is None or row["avatar_data"] is None or row["avatar_mime_type"] is None:
        return None
    return bytes(row["avatar_data"]), str(row["avatar_mime_type"])


@app.get("/avatars/{file_name}")
def avatar_asset(file_name: str, v: str = "") -> Response:
    safe_name = Path(file_name).name
    if safe_name != file_name or not safe_name.startswith("user_"):
        raise HTTPException(status_code=404, detail="Avatar no encontrado")
    try:
        user_id = int(safe_name.replace("user_", "", 1).split(".", 1)[0])
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Avatar no encontrado") from exc
    cached = cached_avatar_bytes(user_id, str(v or ""))
    if cached is None:
        raise HTTPException(status_code=404, detail="Avatar no encontrado")
    content, mime_type = cached
    return Response(
        content=content,
        media_type=mime_type,
        headers={"Cache-Control": "public, max-age=31536000, immutable"},
    )


LOGIN_USER_LIMIT = (10, 15 * 60)    # failed attempts per username / window seconds
LOGIN_IP_LIMIT = (30, 15 * 60)      # failed attempts per client IP
REGISTER_IP_LIMIT = (5, 60 * 60)    # new accounts per client IP
MIN_NEW_PASSWORD_LENGTH = 10


class AttemptLimiter:
    """In-process sliding window (single web replica). Restarts reset it; that is acceptable."""
    def __init__(self, clock=time.monotonic):
        self.clock, self.events, self.lock = clock, {}, threading.Lock()

    def _recent(self, key, window):
        now = self.clock()
        kept = [t for t in self.events.get(key, []) if now - t < window]
        self.events[key] = kept
        return kept

    def check(self, limits):
        with self.lock:
            for kind, value, (maximum, window) in limits:
                if len(self._recent((kind, value), window)) >= maximum:
                    raise HTTPException(status_code=429, detail="Demasiados intentos. Espera unos minutos y vuelve a probar.")

    def record(self, keys):
        with self.lock:
            now = self.clock()
            for kind, value in keys:
                self.events.setdefault((kind, value), []).append(now)


AUTH_LIMITER = AttemptLimiter()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@app.post("/api/auth/register")
def register(payload: AuthPayload, response: Response, request: Request) -> dict:
    username = payload.username.strip().lower()
    if not username:
        raise HTTPException(status_code=400, detail="Nombre de usuario requerido")
    if len(payload.password) < MIN_NEW_PASSWORD_LENGTH:
        raise HTTPException(status_code=400, detail=f"La contrasena debe tener al menos {MIN_NEW_PASSWORD_LENGTH} caracteres")
    ip = client_ip(request)
    AUTH_LIMITER.check([("register_ip", ip, REGISTER_IP_LIMIT)])
    AUTH_LIMITER.record([("register_ip", ip)])
    try:
        with connect() as db:
            cursor = db.execute(
                "INSERT INTO users (username, password_hash, starting_balance, cash_balance) VALUES (?, ?, 1000, 1000)",
                (username, hash_password(payload.password)),
            )
            user_id = int(cursor.lastrowid)
    except Exception as exc:
        if "UNIQUE" in str(exc).upper():
            raise HTTPException(status_code=409, detail="El usuario ya existe") from exc
        raise
    set_session_cookie(response, user_id)
    return {"id": user_id, "username": username, "avatar_url": None}


@app.post("/api/auth/login")
def login(payload: AuthPayload, response: Response, request: Request) -> dict:
    username = payload.username.strip().lower()
    ip = client_ip(request)
    AUTH_LIMITER.check([("login_user", username, LOGIN_USER_LIMIT), ("login_ip", ip, LOGIN_IP_LIMIT)])
    with connect() as db:
        row = db.execute("SELECT id, username, password_hash, avatar_path, avatar_mime_type, avatar_updated_at FROM users WHERE username = ?", (username,)).fetchone()
    user = row_to_dict(row)
    if user is None or not verify_password(payload.password, user["password_hash"]):
        AUTH_LIMITER.record([("login_user", username), ("login_ip", ip)])
        raise HTTPException(status_code=401, detail="Usuario o contrasena incorrectos")
    set_session_cookie(response, int(user["id"]))
    return public_user({
        "id": user["id"],
        "username": user["username"],
        "avatar_path": user.get("avatar_path"),
        "avatar_mime_type": user.get("avatar_mime_type"),
        "avatar_updated_at": user.get("avatar_updated_at"),
    })


@app.post("/api/auth/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(SESSION_COOKIE)
    return {"ok": True}


@app.get("/api/me")
def me(session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    return {**user, "portfolio": get_portfolio(user["id"])}


@app.post("/api/me/avatar")
def update_avatar(payload: AvatarPayload, session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    mime_type = payload.mime_type.lower()
    extension = AVATAR_MIME_TO_EXT.get(mime_type)
    if extension is None:
        raise HTTPException(status_code=400, detail="Formato no permitido. Usa JPG, PNG o WEBP.")
    try:
        content = base64.b64decode(payload.data_base64, validate=True)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Imagen no valida.") from exc
    if len(content) > MAX_AVATAR_BYTES:
        raise HTTPException(status_code=400, detail="La imagen supera el maximo de 1 MB.")
    if not is_valid_image_bytes(content, mime_type):
        raise HTTPException(status_code=400, detail="El archivo no coincide con el formato declarado.")

    avatar_name = f"user_{user['id']}.{extension}"
    with connect() as db:
        db.execute(
            """
            UPDATE users
            SET avatar_path = ?, avatar_mime_type = ?, avatar_data = ?, avatar_updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (avatar_name, mime_type, content, user["id"]),
        )
        updated = row_to_dict(
            db.execute(
                "SELECT id, username, avatar_path, avatar_mime_type, avatar_updated_at FROM users WHERE id = ?",
                (user["id"],),
            ).fetchone()
        )
    cached_avatar_bytes.cache_clear()
    return public_user(updated or {**user, "avatar_path": avatar_name, "avatar_mime_type": mime_type})


@app.get("/api/portfolio")
def portfolio(session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    return get_portfolio(user["id"])


@app.get("/api/contest/current")
def contest_current(
    response: Response,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    response.headers["Cache-Control"] = "no-store"
    user = current_user(session_token)
    with connect() as db:
        season = ensure_current_contest_season(db)
        season_id = int(season["id"])
        active_refresh = contest_active_refresh(db, season_id)
        price_symbols = contest_open_price_symbols(db, season_id)
        recorded_prices = latest_recorded_prices_for_symbols(db, price_symbols)
    live_prices = {**recorded_prices, **live_prices_for_symbols(price_symbols)}
    with connect() as db:
        entry = get_contest_entry(db, int(user["id"]), int(season["id"]))
        portfolio = calculate_portfolio_from_db(db, int(user["id"]))
        leaderboard = contest_leaderboard(db, season_id, live_prices=live_prices)
        history = contest_history(db)
        operation_revision = contest_operation_revision(db, season_id)
        if entry:
            apply_contest_unrealized_to_portfolio(
                db,
                portfolio["contest"],
                int(user["id"]),
                season_id,
                live_prices=live_prices,
            )
    return {
        "season": season,
        "entry": entry,
        "participating": entry is not None,
        "portfolio": portfolio["contest"],
        "leaderboard": leaderboard,
        "history": history,
        "active_refresh": active_refresh,
        "operation_revision": operation_revision,
    }


@app.post("/api/contest/join")
def contest_join(session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    with connect() as db:
        season = ensure_current_contest_season(db)
        season_id = int(season["id"])
        entry = ensure_contest_entry(db, int(user["id"]), season_id)
        active_refresh = contest_active_refresh(db, season_id)
        price_symbols = contest_open_price_symbols(db, season_id)
        recorded_prices = latest_recorded_prices_for_symbols(db, price_symbols)
    live_prices = {**recorded_prices, **live_prices_for_symbols(price_symbols)}
    with connect() as db:
        portfolio = sync_user_cash_balance(db, int(user["id"]))
        leaderboard = contest_leaderboard(db, season_id, live_prices=live_prices)
        history = contest_history(db)
        apply_contest_unrealized_to_portfolio(
            db,
            portfolio["contest"],
            int(user["id"]),
            season_id,
            live_prices=live_prices,
        )
    return {
        "season": season,
        "entry": entry,
        "participating": True,
        "portfolio": portfolio["contest"],
        "leaderboard": leaderboard,
        "history": history,
        "active_refresh": active_refresh,
    }


def latest_recorded_symbol_price(db, symbol: str) -> dict | None:
    row = db.execute(
        """
        SELECT price, source, captured_at
        FROM price_ticks
        WHERE symbol = ?
        ORDER BY captured_at DESC
        LIMIT 1
        """,
        (symbol.upper(),),
    ).fetchone()
    return row_to_dict(row)


def worker_market_price_snapshot(
    symbol: str,
    *,
    register_watch: bool = True,
) -> dict | None:
    """Read the worker-owned quote; never query Binance from the web process."""
    normalized = symbol.upper()
    with connect() as db:
        if register_watch:
            request_market_price_watch(db, normalized)
        quote = summarize_market_price(get_market_price_row(db, normalized))
        if quote is not None:
            return quote
        recorded = latest_recorded_symbol_price(db, normalized)
    if recorded is None:
        return None
    return {
        "symbol": normalized,
        "price": float(recorded["price"]),
        "source": f"stored_price_tick:{recorded.get('source') or 'unknown'}",
        "publisher": "historical_fallback",
        "captured_at": recorded.get("captured_at"),
        "age_seconds": None,
        "fresh": False,
        "authority": MARKET_PRICE_AUTHORITY,
    }


def require_fresh_worker_market_price(symbol: str) -> dict:
    quote = worker_market_price_snapshot(symbol)
    if quote is None or not quote.get("fresh"):
        raise HTTPException(
            status_code=503,
            detail={
                "code": "worker_market_price_pending",
                "message": (
                    "El worker todavia no ha publicado un precio fresco para "
                    f"{symbol.upper()}. La aplicacion reintentara automaticamente."
                ),
                "symbol": symbol.upper(),
                "captured_at": quote.get("captured_at") if quote else None,
            },
        )
    return quote


def worker_market_price_loader(symbol: str, *, force_refresh: bool = False) -> float:
    del force_refresh
    return float(require_fresh_worker_market_price(symbol)["price"])


def worker_order_book_observation_snapshot(symbol: str) -> dict | None:
    normalized = symbol.upper()
    with connect() as db:
        request_market_price_watch(db, normalized)
        row = get_order_book_observation_row(db, normalized)
    return summarize_order_book_observation(row)


def ensure_analysis_attempt_storage() -> None:
    """Apply the small, idempotent analysis-attempt migration."""
    with connect() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS analysis_attempts (
                id BIGSERIAL PRIMARY KEY,
                user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                recommendation_id BIGINT REFERENCES recommendations(id) ON DELETE SET NULL,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL CHECK(side IN ('long', 'short')),
                time_horizon TEXT NOT NULL,
                entry_type TEXT NOT NULL CHECK(entry_type IN ('market', 'pending')),
                outcome TEXT NOT NULL CHECK(outcome IN ('completed', 'blocked', 'failed')),
                error_code TEXT,
                engine_version TEXT NOT NULL,
                duration_ms INTEGER NOT NULL CHECK(duration_ms >= 0),
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_analysis_attempts_user_time
                ON analysis_attempts(user_id, created_at);
            CREATE INDEX IF NOT EXISTS idx_analysis_attempts_outcome_time
                ON analysis_attempts(outcome, created_at);
            ALTER TABLE analysis_attempts ENABLE ROW LEVEL SECURITY;
            REVOKE ALL PRIVILEGES ON TABLE analysis_attempts FROM anon, authenticated;
            """
        )


def compact_expired_unselected_analyses(db) -> int:
    """Remove bulky payloads after 24 h but retain the small audit row."""
    cursor = db.execute(
        """
        UPDATE recommendations
        SET analysis_json = NULL,
            snapshot_json = ?,
            parameter_advice_json = '{}',
            reasons_json = '[]',
            alerts_json = '[]'
        WHERE operation_id IS NULL
          AND analysis_type <> 'operation_observation'
          AND app_version = ?
          AND engine_version NOT IN (?, ?)
          AND analysis_json IS NOT NULL
          AND created_at < CURRENT_TIMESTAMP - INTERVAL '24 hours'
        """,
        (
            json.dumps(
                {
                    "retention_status": "expired_unselected_analysis",
                    "full_payload_retention_hours": (
                        UNSELECTED_ANALYSIS_FULL_PAYLOAD_TTL_HOURS
                    ),
                    "learning_eligible": False,
                }
            ),
            APP_VERSION,
            'TP-SL-EMPIRICAL-ANALOG-v0.11',
            'TP-SL-EXPERIMENTAL-v0.12-lab.4',
        ),
    )
    return max(int(getattr(cursor, "rowcount", 0) or 0), 0)


def insert_analysis_attempt(
    db,
    *,
    user_id: int,
    proposal: TradeProposal,
    entry_type: str,
    outcome: str,
    duration_ms: int,
    engine_version: str,
    recommendation_id: int | None = None,
    error_code: str | None = None,
) -> None:
    db.execute(
        """
        INSERT INTO analysis_attempts (
            user_id, recommendation_id, symbol, side, time_horizon,
            entry_type, outcome, error_code, engine_version, duration_ms
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            int(user_id),
            recommendation_id,
            proposal.symbol,
            proposal.side,
            proposal.time_horizon,
            entry_type,
            outcome,
            error_code,
            engine_version,
            max(int(duration_ms), 0),
        ),
    )


def record_failed_analysis_attempt(
    *,
    user_id: int,
    proposal: TradeProposal,
    entry_type: str,
    started_at: float,
    outcome: str,
    error_code: str,
) -> None:
    try:
        with connect() as db:
            insert_analysis_attempt(
                db,
                user_id=user_id,
                proposal=proposal,
                entry_type=entry_type,
                outcome=outcome,
                duration_ms=round((time.perf_counter() - started_at) * 1000),
                engine_version=ENGINE_VERSION,
                error_code=error_code[:240],
            )
    except Exception:
        logger.exception("Could not persist the minimal analysis-attempt audit row")


@app.get("/api/price")
def price(
    symbol: str = "BTCUSDT",
    record: bool = True,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    symbol = symbol.upper()
    del record, session_token
    quote = worker_market_price_snapshot(symbol)
    if quote is None:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "worker_market_price_pending",
                "message": (
                    "El worker ha recibido la solicitud del simbolo y todavia "
                    "no ha publicado su primer precio."
                ),
                "symbol": symbol,
            },
        )
    is_stale = not bool(quote.get("fresh"))
    return {
        "symbol": symbol,
        "price": float(quote["price"]),
        "operation_ids": [],
        "activated_operations": [],
        "closed_operations": [],
        "source": quote["source"],
        "authority": quote["authority"],
        "publisher": quote["publisher"],
        "stale": is_stale,
        "captured_at": quote.get("captured_at"),
        "price_age_seconds": quote.get("age_seconds"),
        "price_error": "worker_market_price_stale" if is_stale else None,
        "operation_refresh_error": None,
        "binance_backoff_until_ms": 0,
        "operation_processing": "worker",
    }


def sampled_market_history_points(
    klines: list[list],
    sample_seconds: int = 60,
    now_ms: int | None = None,
) -> list[dict]:
    safe_sample_seconds = min(max(int(sample_seconds or 60), 60), 900)
    sample_ms = safe_sample_seconds * 1000
    completed_before_ms = (
        now_ms if now_ms is not None else int(datetime.now(timezone.utc).timestamp() * 1000)
    )
    points_by_bucket: dict[int, dict] = {}
    for kline in klines:
        close_time_ms = int(kline[6])
        if close_time_ms > completed_before_ms:
            continue
        bucket = close_time_ms // sample_ms
        points_by_bucket[bucket] = {
            "price": float(kline[4]),
            "time": iso_from_ms(close_time_ms),
            "source": f"binance_usdm_futures_{safe_sample_seconds}s_reconstructed",
        }
    return [points_by_bucket[bucket] for bucket in sorted(points_by_bucket)]


MARKET_HISTORY_CACHE_SECONDS = 30.0
MARKET_HISTORY_CACHE_MAX = 256
_market_history_cache: dict[tuple, tuple[float, list]] = {}
_market_history_lock = threading.Lock()


def cached_market_history_klines(symbol: str, limit: int, end_time_ms: int | None, *, loader=None, now=None) -> list:
    """Public endpoint: identical requests within 30 s reuse one Binance call."""
    loader = loader or (lambda s, l, e: market_data.get_klines(s, "1m", l, end_time_ms=e))
    clock = time.monotonic() if now is None else now
    key = (symbol, int(limit), end_time_ms)
    with _market_history_lock:
        hit = _market_history_cache.get(key)
        if hit and clock - hit[0] < MARKET_HISTORY_CACHE_SECONDS:
            return hit[1]
    klines = loader(symbol, limit, end_time_ms)
    with _market_history_lock:
        if len(_market_history_cache) >= MARKET_HISTORY_CACHE_MAX:
            _market_history_cache.pop(min(_market_history_cache, key=lambda k: _market_history_cache[k][0]))
        _market_history_cache[key] = (clock, klines)
    return klines


@app.get("/api/market-history")
def market_history(
    symbol: str = "BTCUSDT",
    minutes: int = 60,
    sample_seconds: int = 60,
    end_time_ms: int | None = None,
) -> dict:
    symbol = symbol.upper()
    limit = min(max(minutes, 10), 480)
    try:
        klines = cached_market_history_klines(symbol, limit, end_time_ms)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"No se pudo cargar el historial de Binance: {exc}") from exc
    safe_sample_seconds = min(max(int(sample_seconds or 60), 60), 900)
    points = sampled_market_history_points(klines, safe_sample_seconds, now_ms=end_time_ms)
    return {
        "symbol": symbol,
        "interval": "1m",
        "minutes": limit,
        "source": "binance_usdm_futures_klines_1m",
        "sample_seconds": safe_sample_seconds,
        "end_time_ms": end_time_ms,
        "points": points[-240:],
    }


@app.get("/api/diagnostics/binance-futures")
def binance_futures_diagnostics(
    symbol: str = "ETHUSDT",
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    current_user(session_token)  # each call probes several Binance hosts
    symbol = symbol.upper()
    return {
        "symbol": symbol,
        "provider": "binance_usdm_futures",
        "results": market_data.diagnose_futures_hosts(symbol),
    }


@app.post("/api/operations/check-exits")
def check_operation_exits(
    symbol: str = "BTCUSDT",
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    user = current_user(session_token)
    symbol = symbol.upper()
    quote = worker_market_price_snapshot(symbol)
    if quote is None or not quote.get("fresh"):
        return {
            "symbol": symbol,
            "price": float(quote["price"]) if quote else None,
            "activated_operations": [],
            "closed_operations": [],
            "source": quote.get("source") if quote else None,
            "stale": True,
            "captured_at": quote.get("captured_at") if quote else None,
            "price_error": "worker_market_price_pending",
            "binance_backoff_until_ms": 0,
            "operation_processing": "worker" if not WEB_OPERATION_REFRESH_ENABLED else "web",
        }
    current_price = float(quote["price"])
    if not WEB_OPERATION_REFRESH_ENABLED:
        return {
            "symbol": symbol,
            "price": current_price,
            "activated_operations": [],
            "closed_operations": [],
            "source": quote["source"],
            "stale": False,
            "captured_at": quote["captured_at"],
            "price_error": None,
            "binance_backoff_until_ms": 0,
            "operation_processing": "worker",
        }
    with connect() as db:
        activated_by_trigger, closed_by_trigger = refresh_symbol_active_operations(db, symbol, current_price)
        if closed_by_trigger:
            refresh_learning_conclusions(db)
            refresh_learning_evaluations(db)
    return {
        "symbol": symbol,
        "price": current_price,
        "activated_operations": [
            operation for operation in activated_by_trigger.values() if operation.get("user_id") == user["id"]
        ],
        "closed_operations": [
            operation for operation in closed_by_trigger.values() if operation.get("user_id") == user["id"]
        ],
        "source": quote["source"],
        "stale": False,
        "captured_at": quote["captured_at"],
        "price_error": None,
        "binance_backoff_until_ms": 0,
        "operation_processing": "web",
    }


def refresh_symbol_active_operations(
    db,
    symbol: str,
    current_price: float,
    user_id: int | None = None,
    market_klines: list[list] | None = None,
    persist_exit_window: bool = True,
) -> tuple[dict[int, dict], dict[int, dict]]:
    activated = activate_triggered_pending_operations(
        db,
        symbol,
        current_price,
        user_id,
        market_klines=market_klines,
    )
    expired_pending = expire_due_pending_limit_operations(
        db,
        symbol,
        user_id=user_id,
    )
    closed = close_triggered_open_operations(
        db,
        symbol,
        current_price,
        user_id,
        market_klines=market_klines,
        persist_exit_window=persist_exit_window,
    )
    closed.update(expired_pending)
    return activated, closed


def refresh_contest_active_operations(db, season_id: int) -> dict[str, list[dict]]:
    rows = db.execute(
        """
        SELECT DISTINCT symbol
        FROM operations
        WHERE mode = 'contest'
          AND contest_season_id = ?
          AND status IN ('OPEN', 'PENDING_ENTRY')
        """,
        (season_id,),
    ).fetchall()
    activated: dict[int, dict] = {}
    closed: dict[int, dict] = {}
    symbols = [str(row["symbol"]).upper() for row in rows]
    for symbol in symbols:
        request_market_price_watch(db, symbol)
    prices = fresh_market_prices(db, symbols)
    for row in rows:
        symbol = str(row["symbol"]).upper()
        if symbol not in prices:
            continue
        current_price = prices[symbol]
        try:
            activated_for_symbol, closed_for_symbol = refresh_symbol_active_operations(db, symbol, current_price)
        except Exception:
            continue
        activated.update(activated_for_symbol)
        closed.update(closed_for_symbol)
    if closed:
        refresh_learning_conclusions(db)
        refresh_learning_evaluations(db)
    return {
        "activated_operations": list(activated.values()),
        "closed_operations": list(closed.values()),
    }


@app.get("/api/diagnostics/order-book-observation")
def order_book_observation_diagnostics(symbol: str = "ETHUSDT") -> dict:
    normalized = symbol.upper()
    observation = worker_order_book_observation_snapshot(normalized)
    if observation is None:
        return {
            "symbol": normalized,
            "available": False,
            "status": "pending",
            "reason": "worker_order_book_observation_missing",
            "storage_strategy": "single_row_upsert_per_symbol_no_raw_depth",
        }
    return observation


def contest_active_refresh(db, season_id: int) -> dict[str, list[dict]]:
    """Advance contest operations only when the web process owns transitions."""
    if not WEB_OPERATION_REFRESH_ENABLED:
        return {"activated_operations": [], "closed_operations": []}
    return refresh_contest_active_operations(db, season_id)


def activate_triggered_pending_operations(
    db,
    symbol: str,
    current_price: float,
    user_id: int | None = None,
    market_klines: list[list] | None = None,
) -> dict[int, dict]:
    operation_columns = (
        ACTIVE_OPERATION_COLUMNS
        if getattr(db, "engine", None) == "postgres"
        else "*"
    )
    if user_id is None:
        rows = db.execute(
            f"SELECT {operation_columns} FROM operations WHERE symbol = ? AND status = 'PENDING_ENTRY'",
            (symbol,),
        ).fetchall()
    else:
        rows = db.execute(
            f"SELECT {operation_columns} FROM operations WHERE symbol = ? AND status = 'PENDING_ENTRY' AND user_id = ?",
            (symbol, user_id),
        ).fetchall()
    activated: dict[int, dict] = {}
    for row in rows:
        operation = row_to_dict(row)
        operation["_pending_scan_start_ms"] = pending_entry_scan_start_ms(db, operation)
        limit_context = load_limit_operation_context(db, operation)
        try:
            if limit_context is None:
                trigger = triggered_entry_from_market_path(
                    operation,
                    current_price,
                    market_klines=market_klines,
                )
            else:
                expiry = activation_expires_at(limit_context["contract"])
                expiry_ms = int(expiry.timestamp() * 1000)
                bounded_klines = [
                    kline
                    for kline in (market_klines or [])
                    if int(kline[6]) <= expiry_ms
                ]
                # During a reconciliation the historical path has priority so
                # the real first touch is not replaced by today's ticker.
                trigger = triggered_entry_from_market_klines(
                    operation,
                    bounded_klines,
                )
                if trigger is None and datetime.now(timezone.utc) > expiry:
                    partial_start_ms = max(
                        timestamp_ms_from_operation_creation(operation),
                        (
                            int(bounded_klines[-1][6]) + 1
                            if bounded_klines
                            else timestamp_ms_from_operation_creation(operation)
                        ),
                    )
                    if partial_start_ms <= expiry_ms:
                        trigger = triggered_entry_from_trades(
                            operation,
                            partial_start_ms,
                            expiry_ms,
                        )
                if trigger is None and datetime.now(timezone.utc) <= expiry:
                    trigger = triggered_entry_from_current_price(
                        operation,
                        current_price,
                    )
        except Exception:
            trigger = (
                triggered_entry_from_current_price(operation, current_price)
                if limit_context is None
                else None
            )
        if not trigger:
            continue
        entry_price, trigger_time, activation_evidence = trigger
        if limit_context is not None and parse_limit_utc(trigger_time) > activation_expires_at(
            limit_context["contract"]
        ):
            continue
        update_cursor = db.execute(
            """
            UPDATE operations
            SET status = 'OPEN',
                started_at = ?,
                triggered_at = ?,
                trigger_price = ?,
                entry = ?,
                activation_evidence_json = ?
            WHERE id = ? AND status = 'PENDING_ENTRY'
            """,
            (
                trigger_time,
                trigger_time,
                entry_price,
                entry_price,
                json.dumps(activation_evidence, ensure_ascii=True),
                operation["id"],
            ),
        )
        if update_cursor.rowcount == 0:
            continue
        activation_snapshot = None
        if limit_context is not None:
            activation_snapshot = persist_limit_activation_event(
                db,
                operation,
                limit_context,
                trigger_time=trigger_time,
                activation_evidence=activation_evidence,
            )
        db.execute(
            "INSERT INTO price_ticks (operation_id, symbol, price, source, captured_at) VALUES (?, ?, ?, ?, ?)",
            (operation["id"], operation["symbol"], entry_price, "auto_entry", trigger_time),
        )
        mode = operation.get("mode") or "training"
        portfolio = sync_user_cash_balance(db, int(operation["user_id"]))
        record_wallet_event(
            db,
            user_id=int(operation["user_id"]),
            mode=mode,
            event_type="pending_entry_activated",
            amount=0,
            balance_after=float(portfolio[mode]["cash_balance"]),
            operation_id=int(operation["id"]),
            contest_season_id=operation.get("contest_season_id"),
            note=f"Orden pendiente activada en {entry_price}.",
        )
        activated[int(operation["id"])] = {
            "id": int(operation["id"]),
            "user_id": int(operation["user_id"]),
            "entry_price": entry_price,
            "trigger_time": trigger_time,
            "activation_evidence": activation_evidence,
            "limit_activation_snapshot": activation_snapshot,
        }
    return activated


def expire_due_pending_limit_operations(
    db,
    symbol: str,
    user_id: int | None = None,
    *,
    now: datetime | None = None,
) -> dict[int, dict]:
    params: tuple = (symbol,) if user_id is None else (symbol, user_id)
    user_clause = "" if user_id is None else " AND user_id = ?"
    operation_columns = (
        ACTIVE_OPERATION_COLUMNS
        if getattr(db, "engine", None) == "postgres"
        else "*"
    )
    rows = db.execute(
        f"SELECT {operation_columns} FROM operations WHERE symbol = ? AND status = 'PENDING_ENTRY'{user_clause}",
        params,
    ).fetchall()
    current_time = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    expired: dict[int, dict] = {}
    for row in rows:
        operation = row_to_dict(row)
        context = load_limit_operation_context(db, operation)
        if context is None:
            continue
        expires_at = activation_expires_at(context["contract"])
        if current_time <= expires_at:
            continue
        closed_at = expires_at.isoformat()
        update_cursor = db.execute(
            """
            UPDATE operations
            SET status = 'CLOSED', closed_at = ?, close_price = NULL,
                close_reason = 'pending_entry_expired', final_pnl = 0,
                observation_status = 'PLAN_EXECUTED', observation_until = NULL,
                closing_note = 'La orden LIMIT no activo dentro de su ventana.'
            WHERE id = ? AND status = 'PENDING_ENTRY'
            """,
            (closed_at, operation["id"]),
        )
        if update_cursor.rowcount == 0:
            continue
        persist_limit_closure_event(
            db,
            operation,
            context,
            closed_at=closed_at,
            terminal_event=LifecycleEvent.PENDING_EXPIRED.value,
            evidence_source="limit_activation_clock",
            close_price=None,
            pnl=0.0,
        )
        portfolio = sync_user_cash_balance(db, int(operation["user_id"]))
        mode = operation.get("mode") or "training"
        record_wallet_event(
            db,
            user_id=int(operation["user_id"]),
            mode=mode,
            event_type="pending_entry_expired",
            amount=float(operation.get("margin") or 0),
            balance_after=float(portfolio[mode]["cash_balance"]),
            operation_id=int(operation["id"]),
            contest_season_id=operation.get("contest_season_id"),
            note="Margen liberado al vencer la orden LIMIT sin activacion.",
        )
        expired[int(operation["id"])] = {
            "id": int(operation["id"]),
            "user_id": int(operation["user_id"]),
            "reason": "pending_entry_expired",
            "close_price": None,
            "final_pnl": 0.0,
            "trigger_time": closed_at,
        }
    return expired


def auto_close_expires_at(operation: dict) -> datetime | None:
    """End of the chosen horizon for a market operation opened with auto_close; None otherwise."""
    if not operation.get("auto_close"):
        return None
    hours = DECISION_SHEET_HOURS.get(str(operation.get("time_horizon") or ""))
    started = operation.get("triggered_at") or operation.get("started_at")
    if not hours or not started:
        return None
    return parse_limit_utc(started) + timedelta(hours=hours)


def close_triggered_open_operations(
    db,
    symbol: str,
    current_price: float,
    user_id: int | None = None,
    market_klines: list[list] | None = None,
    persist_exit_window: bool = True,
) -> dict[int, dict]:
    operation_columns = (
        ACTIVE_OPERATION_COLUMNS
        if getattr(db, "engine", None) == "postgres"
        else "*"
    )
    if user_id is None:
        rows = db.execute(
            f"SELECT {operation_columns} FROM operations WHERE symbol = ? AND status = 'OPEN'",
            (symbol,),
        ).fetchall()
    else:
        rows = db.execute(
            f"SELECT {operation_columns} FROM operations WHERE symbol = ? AND status = 'OPEN' AND user_id = ?",
            (symbol, user_id),
        ).fetchall()
    closed: dict[int, dict] = {}
    for row in rows:
        operation = row_to_dict(row)
        limit_context = load_limit_operation_context(db, operation)
        outcome_expiry = (
            outcome_expires_at(
                limit_context["contract"],
                operation.get("triggered_at") or operation.get("started_at"),
            )
            if limit_context is not None
            else auto_close_expires_at(operation)
        )
        now = datetime.now(timezone.utc)
        operation_market_klines = market_klines
        if outcome_expiry is not None and now > outcome_expiry and not operation_market_klines:
            operation_market_klines = get_operation_klines_1m(
                operation["symbol"],
                operation_start_time_ms(operation),
                int(outcome_expiry.timestamp() * 1000),
            )
        trigger = triggered_exit_from_market_path(
            operation,
            current_price,
            market_klines=operation_market_klines,
            end_time_ms=(
                int(outcome_expiry.timestamp() * 1000)
                if outcome_expiry is not None and now > outcome_expiry
                else None
            ),
            allow_current_price=(
                outcome_expiry is None or now <= outcome_expiry
            ),
        )
        terminal_event = None
        if trigger:
            reason, close_price, trigger_time, exit_evidence = trigger
            terminal_event = (
                LifecycleEvent.TAKE_PROFIT.value
                if reason == "take_profit"
                else LifecycleEvent.STOP_LOSS.value
            )
        elif outcome_expiry is not None and now > outcome_expiry:
            eligible_klines = [
                kline
                for kline in (operation_market_klines or [])
                if int(kline[6]) <= int(outcome_expiry.timestamp() * 1000)
            ]
            fallback_price = (
                float(eligible_klines[-1][4])
                if eligible_klines
                else finite_price(current_price, float(operation["entry"]))
            )
            partial_start_ms = max(
                operation_start_time_ms(operation),
                (
                    int(eligible_klines[-1][6]) + 1
                    if eligible_klines
                    else operation_start_time_ms(operation)
                ),
            )
            last_price = last_trade_price_in_window(
                operation["symbol"],
                partial_start_ms,
                int(outcome_expiry.timestamp() * 1000),
                fallback=fallback_price,
            )
            reason = "outcome_expired"
            close_price = last_price
            trigger_time = outcome_expiry.isoformat()
            terminal_event = LifecycleEvent.OUTCOME_EXPIRED.value
            exit_evidence = {
                "source": (
                    "binance_usdm_futures_market_path_at_outcome_expiry"
                ),
                "symbol": operation["symbol"],
                "side": operation["side"],
                "reason": reason,
                "trigger_time": trigger_time,
                "level": close_price,
                "entry": float(operation["entry"]),
                "stop_loss": float(operation["stop_loss"]),
                "take_profit": float(operation["take_profit"]),
                "market_data": {
                    "price": close_price,
                    "outcome_expires_at": trigger_time,
                },
            }
        else:
            continue
        if reason == "stop_loss" and trigger_time == "precio_actual":
            # A stop executes at market: a quote already beyond the level fills there.
            close_price = stop_fill_price(operation, current_price)
            exit_evidence = {**exit_evidence, "level": close_price, "stop_fill_model": "worse_of_level_and_observed_price"}
        closed_at = trigger_time if trigger_time != "precio_actual" else datetime.now(timezone.utc).isoformat()
        pnl, costs = realized_close(operation, close_price, reason, closed_at)
        update_cursor = db.execute(
            """
            UPDATE operations
            SET status = 'CLOSED', closed_at = ?, close_price = ?,
                close_reason = ?, final_pnl = ?, observation_status = 'PLAN_EXECUTED',
                observation_until = NULL, closing_note = ?, learning_outcome = NULL,
                learning_summary = NULL, exit_evidence_json = ?,
                gross_pnl = ?, fee_pnl = ?, funding_pnl = ?, cost_model_version = ?, cost_details_json = ?
            WHERE id = ? AND status = 'OPEN'
            """,
            (
                closed_at,
                close_price,
                reason,
                pnl,
                (
                    f"Cierre automatico al terminar el plazo ({trigger_time})."
                    if reason == "outcome_expired"
                    else f"Cierre automatico por cruce detectado en vela {trigger_time}."
                ),
                json.dumps(exit_evidence, ensure_ascii=True),
                *cost_columns(costs),
                operation["id"],
            ),
        )
        if update_cursor.rowcount == 0:
            continue
        persist_limit_closure_event(
            db,
            operation,
            limit_context,
            closed_at=closed_at,
            terminal_event=terminal_event,
            evidence_source=str(exit_evidence.get("source") or "worker_market_path"),
            close_price=close_price,
            pnl=pnl,
            market_klines=operation_market_klines,
        )
        if persist_exit_window:
            record_exit_window_ticks(db, operation, close_price, trigger_time)
        else:
            record_compact_exit_tick(db, operation, close_price, closed_at, exit_evidence)
        portfolio = sync_user_cash_balance(db, int(operation["user_id"]))
        mode = operation.get("mode") or "training"
        record_wallet_event(
            db,
            user_id=int(operation["user_id"]),
            mode=mode,
            event_type="operation_closed",
            amount=float(pnl),
            balance_after=float(portfolio[mode]["cash_balance"]),
            operation_id=int(operation["id"]),
            contest_season_id=operation.get("contest_season_id"),
            note=f"Cierre automatico por {reason}.",
        )
        closed[int(operation["id"])] = {
            "id": int(operation["id"]),
            "user_id": int(operation["user_id"]),
            "reason": reason,
            "close_price": close_price,
            "final_pnl": pnl,
            "trigger_time": trigger_time,
            "exit_evidence": exit_evidence,
        }
    return closed


def record_compact_exit_tick(
    db,
    operation: dict,
    close_price: float,
    captured_at: str,
    exit_evidence: dict,
) -> None:
    """Persist one terminal price instead of a dense 1-minute exit window."""
    source = str(exit_evidence.get("source") or "operation_worker")
    db.execute(
        """
        INSERT INTO price_ticks (operation_id, symbol, price, source, captured_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            operation["id"],
            operation["symbol"],
            close_price,
            f"{source}:compact_exit",
            captured_at,
        ),
    )


def record_exit_window_ticks(db, operation: dict, close_price: float, trigger_time: str) -> None:
    trigger_ms = timestamp_ms_from_trigger_time(trigger_time)
    if trigger_ms is None:
        db.execute(
            """
            INSERT INTO price_ticks (operation_id, symbol, price, source)
            VALUES (?, ?, ?, ?)
            """,
            (operation["id"], operation["symbol"], close_price, "auto_exit"),
        )
        return

    start_ms = max(operation_start_time_ms(operation), trigger_ms - EXIT_WINDOW_BEFORE_MINUTES * ONE_MINUTE_MS)
    end_ms = min(
        int(datetime.now(timezone.utc).timestamp() * 1000),
        trigger_ms + EXIT_WINDOW_AFTER_MINUTES * ONE_MINUTE_MS,
    )
    try:
        klines = market_data.get_klines(operation["symbol"], "1m", 200, start_time_ms=start_ms, end_time_ms=end_ms)
    except Exception:
        klines = []

    for kline in klines:
        db.execute(
            """
            INSERT INTO price_ticks (operation_id, symbol, price, source, captured_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                operation["id"],
                operation["symbol"],
                float(kline[4]),
                "binance_usdm_futures_1m_exit_window",
                iso_from_ms(int(kline[6])),
            ),
        )

    db.execute(
        """
        INSERT INTO price_ticks (operation_id, symbol, price, source, captured_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (operation["id"], operation["symbol"], close_price, "auto_exit", iso_from_ms(trigger_ms)),
    )


def timestamp_ms_from_trigger_time(trigger_time: str) -> int | None:
    if trigger_time == "precio_actual":
        return None
    try:
        parsed = datetime.fromisoformat(str(trigger_time).replace("Z", "+00:00").replace(" ", "T"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return int(parsed.timestamp() * 1000)


def trigger_time_from_closing_note(operation: dict) -> str | None:
    note = str(operation.get("closing_note") or "")
    match = re.search(r"vela\s+([0-9T:\-+.Z]+)", note)
    if match:
        return match.group(1).rstrip(".")
    return None


def finalize_due_observations(existing_db=None) -> list[dict]:
    if existing_db is not None:
        finalized = finalize_due_observations_with_db(existing_db)
        if finalized:
            refresh_learning_conclusions(existing_db)
            refresh_learning_evaluations(existing_db)
        return finalized
    with connect() as db:
        finalized = finalize_due_observations_with_db(db)
        if finalized:
            refresh_learning_conclusions(db)
            refresh_learning_evaluations(db)
        return finalized


def finalize_due_observations_with_db(db) -> list[dict]:
    rows = db.execute(
        """
        SELECT * FROM operations
        WHERE status = 'CLOSED'
          AND observation_status = 'OBSERVING'
          AND observation_until IS NOT NULL
          AND observation_until::timestamptz <= CURRENT_TIMESTAMP
        ORDER BY closed_at ASC
        """
    ).fetchall()
    finalized: list[dict] = []
    for row in rows:
        operation = row_to_dict(row)
        result = build_observation_result(db, operation)
        db.execute(
            """
            UPDATE operations
            SET observation_status = 'OBSERVATION_CLOSED',
                observation_result = ?,
                observation_result_at = CURRENT_TIMESTAMP,
                observation_summary = ?,
                learning_outcome = NULL,
                learning_summary = NULL
            WHERE id = ?
            """,
            (result["result"], result["summary"], operation["id"]),
        )
        finalized.append({"id": int(operation["id"]), **result})
    return finalized


def refresh_learning_conclusions(existing_db=None) -> list[dict]:
    if existing_db is not None:
        return refresh_learning_conclusions_with_db(existing_db)
    with connect() as db:
        return refresh_learning_conclusions_with_db(db)


def learning_summary_needs_refresh(summary: str | None) -> bool:
    if summary is None or summary == "":
        return True
    return any(marker in summary for marker in STALE_LEARNING_SUMMARY_MARKERS)


def refresh_learning_conclusions_with_db(db) -> list[dict]:
    rows = db.execute(
        """
        SELECT
            o.*,
            r.snapshot_json AS recommendation_snapshot_json,
            r.engine_version AS recommendation_engine_version,
            r.setup_grade AS recommendation_setup_grade,
            r.risk_level AS recommendation_risk_level,
            r.confidence AS recommendation_confidence,
            r.training_decision AS recommendation_training_decision,
            r.tp_probability AS recommendation_tp_probability,
            r.sl_probability AS recommendation_sl_probability,
            r.range_probability AS recommendation_range_probability
        FROM operations o
        LEFT JOIN recommendations r ON r.id = (
            SELECT r2.id
            FROM recommendations r2
            WHERE r2.operation_id = o.id
              AND r2.analysis_type IN ('pre_trade', 'pre_trade_limit')
            ORDER BY r2.created_at DESC, r2.id DESC
            LIMIT 1
        )
        WHERE o.status = 'CLOSED'
          AND (
            o.learning_summary IS NULL
            OR o.learning_summary = ''
            OR o.learning_summary LIKE ?
            OR o.learning_summary LIKE ?
            OR (
                (
                    r.engine_version LIKE ?
                    OR r.engine_version LIKE ?
                )
                AND o.learning_summary LIKE ?
            )
          )
        ORDER BY o.closed_at ASC, o.id ASC
        """,
        (
            f"%{STALE_LEARNING_SUMMARY_MARKERS[0]}%",
            f"%{STALE_LEARNING_SUMMARY_MARKERS[2]}%",
            "M6-ACTIVE-PREDICTIVE-RULES-%",
            "TP-SL-PROBABILITY-ENGINE-%",
            f"%{STALE_LEARNING_SUMMARY_MARKERS[1]}%",
        ),
    ).fetchall()
    conclusions: list[dict] = []
    for row in rows:
        operation = row_to_dict(row)
        if not learning_summary_needs_refresh(operation.get("learning_summary")):
            continue
        conclusion = build_learning_conclusion(operation)
        db.execute(
            """
            UPDATE operations
            SET learning_outcome = ?, learning_summary = ?
            WHERE id = ?
            """,
            (conclusion["outcome"], conclusion["summary"], operation["id"]),
        )
        conclusions.append({"id": int(operation["id"]), **conclusion})
    return conclusions


def refresh_learning_evaluations(existing_db=None) -> list[dict]:
    if existing_db is not None:
        return refresh_learning_evaluations_with_db(existing_db)
    with connect() as db:
        return refresh_learning_evaluations_with_db(db)


def reconstruct_operation_historical_evidence(operation: dict) -> dict:
    window = reconstruction_window(operation)
    start_ms = window.get("start_ms")
    plan_end_ms = window.get("plan_end_ms")
    raw_klines: list[list] = []
    fetch_error = None
    if start_ms is not None and plan_end_ms is not None and plan_end_ms >= start_ms:
        try:
            raw_klines = get_operation_klines_1m(
                operation["symbol"],
                int(start_ms) - (int(start_ms) % ONE_MINUTE_MS),
                int(plan_end_ms),
            )
        except Exception as exc:
            fetch_error = str(exc)

    def trade_loader(trade_start_ms: int, trade_end_ms: int) -> list[dict]:
        return market_data.get_agg_trades(
            operation["symbol"],
            1000,
            start_time_ms=trade_start_ms,
            end_time_ms=trade_end_ms,
        )

    evidence = build_historical_evidence(
        operation,
        raw_klines,
        trade_loader=trade_loader,
    )
    if fetch_error:
        evidence["fetch_error"] = fetch_error
    return evidence


def save_learning_evidence_audit(
    db,
    operation_id: int,
    evidence: dict,
    before_payload: dict | None,
    after_payload: dict,
) -> None:
    evaluation = db.execute(
        "SELECT id FROM learning_evaluations WHERE operation_id = ?",
        (operation_id,),
    ).fetchone()
    if evaluation is None:
        return
    db.execute(
        """
        INSERT INTO learning_evidence_reconstructions (
            operation_id, evaluation_id, reconstruction_version, status,
            evidence_source, evidence_quality, path_resolution,
            before_json, after_json, evidence_json, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT (operation_id, reconstruction_version) DO UPDATE SET
            evaluation_id = EXCLUDED.evaluation_id,
            status = EXCLUDED.status,
            evidence_source = EXCLUDED.evidence_source,
            evidence_quality = EXCLUDED.evidence_quality,
            path_resolution = EXCLUDED.path_resolution,
            after_json = EXCLUDED.after_json,
            evidence_json = EXCLUDED.evidence_json,
            updated_at = CURRENT_TIMESTAMP
        """,
        (
            operation_id,
            int(evaluation["id"]),
            evidence["version"],
            evidence["status"],
            evidence["source"],
            evidence["quality"],
            evidence["path_resolution"],
            json.dumps(before_payload, ensure_ascii=True) if before_payload is not None else None,
            json.dumps(after_payload, ensure_ascii=True),
            json.dumps(evidence, ensure_ascii=True),
        ),
    )


def save_learning_economic_audit(
    db,
    operation_id: int,
    metrics: dict,
    before_payload: dict | None,
    after_payload: dict,
) -> None:
    evaluation = db.execute(
        "SELECT id FROM learning_evaluations WHERE operation_id = ?",
        (operation_id,),
    ).fetchone()
    if evaluation is None:
        return
    db.execute(
        """
        INSERT INTO learning_economic_normalizations (
            operation_id, evaluation_id, normalization_version, status,
            exclusion_reason, before_json, after_json, metrics_json, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT (operation_id, normalization_version) DO UPDATE SET
            evaluation_id = EXCLUDED.evaluation_id,
            status = EXCLUDED.status,
            exclusion_reason = EXCLUDED.exclusion_reason,
            after_json = EXCLUDED.after_json,
            metrics_json = EXCLUDED.metrics_json,
            updated_at = CURRENT_TIMESTAMP
        """,
        (
            operation_id,
            int(evaluation["id"]),
            metrics["version"],
            metrics["status"],
            metrics.get("exclusion_reason"),
            (
                json.dumps(before_payload, ensure_ascii=True, default=str)
                if before_payload is not None
                else None
            ),
            json.dumps(after_payload, ensure_ascii=True, default=str),
            json.dumps(metrics, ensure_ascii=True, default=str),
        ),
    )


def refresh_learning_evaluations_with_db(db) -> list[dict]:
    rows = db.execute(
        """
        SELECT
            o.*,
            r.id AS recommendation_id,
            r.engine_version AS recommendation_engine_version,
            r.app_version AS recommendation_app_version,
            r.scoring_version AS recommendation_scoring_version,
            r.learning_schema_version AS recommendation_learning_schema_version,
            r.data_source_version AS recommendation_data_source_version,
            r.data_contract_version AS recommendation_data_contract_version,
            r.setup_grade AS recommendation_setup_grade,
            r.risk_level AS recommendation_risk_level,
            r.confidence AS recommendation_confidence,
            r.training_decision AS recommendation_training_decision,
            r.tp_probability AS recommendation_tp_probability,
            r.sl_probability AS recommendation_sl_probability,
            r.range_probability AS recommendation_range_probability,
            r.snapshot_json AS recommendation_snapshot_json,
            le.evidence_json AS existing_learning_evidence_json
        FROM operations o
        LEFT JOIN recommendations r ON r.id = (
            SELECT r2.id
            FROM recommendations r2
            WHERE r2.operation_id = o.id
            ORDER BY r2.created_at DESC, r2.id DESC
            LIMIT 1
        )
        LEFT JOIN learning_evaluations le ON le.operation_id = o.id
        WHERE o.status = 'CLOSED'
          AND COALESCE(o.observation_status, '') != 'OBSERVING'
          AND (
              le.id IS NULL
              OR (
                  r.engine_version = ?
                  AND COALESCE(le.learning_evaluator_version, '') != ?
                  AND le.evidence_json IS NOT NULL
              )
          )
        ORDER BY o.closed_at ASC, o.id ASC
        """,
        (ENGINE_VERSION, LEARNING_EVALUATOR_VERSION),
    ).fetchall()
    evaluations = []
    for row in rows:
        operation = row_to_dict(row)
        ticks = [
            row_to_dict(tick)
            for tick in db.execute(
                """
                SELECT price, captured_at
                FROM price_ticks
                WHERE operation_id = ?
                ORDER BY captured_at ASC
                """,
                (operation["id"],),
            ).fetchall()
        ]
        previous_evidence = parse_snapshot_json(
            operation.get("existing_learning_evidence_json")
        )
        historical_evidence = (
            upgrade_stored_historical_evidence(operation, previous_evidence)
            if previous_evidence
            else reconstruct_operation_historical_evidence(operation)
        )
        evaluation = build_structured_learning_evaluation(
            operation,
            ticks,
            historical_evidence=historical_evidence,
        )
        save_learning_evaluation(db, evaluation)
        if evaluation.get("operation_id") is not None:
            persist_closed_observational_case(
                db,
                int(evaluation["operation_id"]),
            )
        save_learning_evidence_audit(
            db,
            int(operation["id"]),
            historical_evidence,
            before_payload=previous_evidence or None,
            after_payload={
                "max_favorable_pct": evaluation["max_favorable_pct"],
                "max_adverse_pct": evaluation["max_adverse_pct"],
                "max_favorable_pnl": evaluation["max_favorable_pnl"],
                "max_adverse_pnl": evaluation["max_adverse_pnl"],
                "plan_result": evaluation["plan_result"],
                "analysis_verdict": evaluation["analysis_verdict"],
                "failure_type": evaluation["failure_type"],
            },
        )
        save_learning_economic_audit(
            db,
            int(operation["id"]),
            evaluation["economic_metrics"],
            before_payload=None,
            after_payload={
                "r_multiple": evaluation["r_multiple"],
                "unleveraged_return_pct": evaluation["unleveraged_return_pct"],
                "margin_return_pct": evaluation["margin_return_pct"],
                "initial_risk_amount": evaluation["initial_risk_amount"],
                "economic_plan_outcome": evaluation["economic_plan_outcome"],
            },
        )
        evaluations.append(evaluation)
    return evaluations


@app.get("/api/learning/fibonacci-audit")
def fibonacci_audit(session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    with connect() as db:
        return build_fibonacci_audit_report(db, int(user["id"]))


@app.get("/api/learning/pending-zone-audit")
def pending_zone_audit(session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    with connect() as db:
        return build_pending_zone_audit_report(db, int(user["id"]))


@app.get("/api/learning/underweighted-risk-audit")
def underweighted_risk_audit(session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    with connect() as db:
        return build_underweighted_risk_audit_report(db, int(user["id"]))


@app.get("/api/learning/liquidation-audit")
def liquidation_audit(session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    with connect() as db:
        return build_liquidation_audit_report(db, int(user["id"]))


@app.get("/api/learning/economic-audit")
def economic_audit(session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    with connect() as db:
        return build_economic_audit_report(db, int(user["id"]))


@app.get("/api/learning/observational-shadow-evaluation")
def observational_shadow_evaluation(
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    current_user(session_token)
    with connect() as db:
        return build_observational_shadow_report(db)


def build_economic_audit_report(db, user_id: int) -> dict:
    rows = db.execute(
        """
        SELECT
            le.*,
            o.entry,
            o.margin,
            o.leverage,
            o.stop_loss,
            o.take_profit,
            o.close_price,
            o.closed_at,
            r.engine_version
        FROM learning_evaluations le
        JOIN operations o ON o.id = le.operation_id
        LEFT JOIN recommendations r ON r.id = le.recommendation_id
        WHERE le.user_id = ?
        ORDER BY o.closed_at ASC, le.operation_id ASC
        """,
        (user_id,),
    ).fetchall()
    cases = []
    for raw_row in rows:
        row = row_to_dict(raw_row)
        fields = economic_case_fields(row)
        if not fields.get("economic_normalization_status"):
            metrics = normalize_operation_economics(
                row,
                effective_plan_result=(
                    row.get("reconstructed_plan_result")
                    or row.get("plan_result")
                ),
            )
            fields = economic_metrics_case_fields(metrics)
        cases.append(
            {
                "operation_id": int(row["operation_id"]),
                "user_id": int(row["user_id"]),
                "mode": row.get("mode") or "training",
                "symbol": row.get("symbol"),
                "side": row.get("side"),
                "time_horizon": row.get("time_horizon"),
                "scoring_version": (
                    row.get("scoring_version")
                    or scoring_version_for_legacy_engine(row.get("engine_version"))
                    or "unknown"
                ),
                "close_reason": row.get("close_reason"),
                "final_pnl": round(float(row.get("final_pnl") or 0), 4),
                "plan_result": row.get("plan_result"),
                "reconstructed_plan_result": row.get("reconstructed_plan_result"),
                **fields,
            }
        )
    return {
        "normalization_version": ECONOMIC_NORMALIZATION_VERSION,
        "user_id": user_id,
        "sample": {
            "evaluations": len(cases),
            "normalized": sum(
                1
                for case in cases
                if case.get("economic_normalization_status") == "included"
            ),
            "excluded": sum(
                1
                for case in cases
                if case.get("economic_normalization_status") != "included"
            ),
        },
        "summary": summarize_economic_cases(cases),
        "by_mode": group_economic_cases(cases, "mode"),
        "by_closure_type": group_economic_cases(cases, "closure_type"),
        "by_side": group_economic_cases(cases, "side"),
        "by_time_horizon": group_economic_cases(cases, "time_horizon"),
        "by_scoring_version": group_economic_cases(cases, "scoring_version"),
        "recent_cases": list(reversed(cases[-25:])),
    }


def build_liquidation_audit_report(db, user_id: int) -> dict:
    recommendation_stats = row_to_dict(db.execute(
        """
        SELECT
            COUNT(*) AS total_analyses,
            COUNT(CASE WHEN operation_id IS NULL THEN 1 END) AS unlinked_analyses,
            COUNT(CASE WHEN operation_id IS NOT NULL THEN 1 END) AS linked_operations
        FROM recommendations
        WHERE user_id = ?
          AND engine_version LIKE ?
        """,
        (user_id, "rules-v0.12%"),
    ).fetchone()) or {}
    rows = db.execute(
        """
        SELECT
            o.*,
            r.id AS recommendation_id,
            r.engine_version AS recommendation_engine_version,
            r.snapshot_json AS recommendation_snapshot_json,
            le.reconstructed_plan_result AS learning_reconstructed_plan_result,
            le.economic_normalization_version,
            le.economic_normalization_status,
            le.economic_exclusion_reason,
            le.closure_type,
            le.initial_risk_amount,
            le.unleveraged_return_pct,
            le.margin_return_pct,
            le.r_multiple,
            le.economic_plan_outcome,
            le.economic_final_pnl
        FROM operations o
        JOIN recommendations r ON r.id = (
            SELECT r2.id
            FROM recommendations r2
            WHERE r2.operation_id = o.id
              AND r2.engine_version LIKE ?
            ORDER BY r2.created_at DESC, r2.id DESC
            LIMIT 1
        )
        LEFT JOIN learning_evaluations le ON le.operation_id = o.id
        WHERE o.user_id = ?
          AND o.status = 'CLOSED'
        ORDER BY o.closed_at DESC, o.id DESC
        """,
        ("rules-v0.12%", user_id),
    ).fetchall()
    cases = []
    for row in rows:
        operation = row_to_dict(row)
        ticks = [
            row_to_dict(tick)
            for tick in db.execute(
                """
                SELECT price, captured_at
                FROM price_ticks
                WHERE operation_id = ?
                ORDER BY captured_at ASC
                """,
                (operation["id"],),
            ).fetchall()
        ]
        case = liquidation_case_from_operation(operation, ticks)
        if case is not None:
            cases.append(case)
    resolved = [case for case in cases if case["resolved"]]
    return {
        "audit_version": "liquidations-audit-v0.1",
        "user_id": user_id,
        "recommendations": {
            "total_analyses": int(recommendation_stats.get("total_analyses") or 0),
            "unlinked_analyses": int(recommendation_stats.get("unlinked_analyses") or 0),
            "linked_operations": int(recommendation_stats.get("linked_operations") or 0),
        },
        "sample": {
            "closed_cases": len(cases),
            "resolved_cases": len(resolved),
            "minimum_for_weight_review": 30,
            "ready_for_weight_review": len(resolved) >= 30,
        },
        "summary": summarize_liquidation_cases(resolved),
        "by_map_read": group_liquidation_cases(resolved, "map_read"),
        "by_squeeze_risk": group_liquidation_cases(resolved, "adverse_squeeze_risk"),
        "by_first_touch": group_liquidation_cases(resolved, "first_touch"),
        "by_side": group_liquidation_cases(resolved, "side"),
        "recent_cases": cases[:20],
    }


def liquidation_case_from_operation(operation: dict, ticks: list[dict]) -> dict | None:
    snapshot = parse_snapshot_json(operation.get("recommendation_snapshot_json"))
    observation = snapshot.get("liquidation_observation")
    if not isinstance(observation, dict) or not observation.get("available"):
        return None
    target_cluster = observation.get("target_cluster_near_tp")
    adverse_cluster = observation.get("dominant_adverse_cluster_before_sl") or observation.get("adverse_cluster_near_sl")
    target_price = safe_float(target_cluster.get("price")) if isinstance(target_cluster, dict) else None
    adverse_price = safe_float(adverse_cluster.get("price")) if isinstance(adverse_cluster, dict) else None
    target_mass = safe_float(observation.get("target_cascade_mass_2pct"))
    adverse_mass = safe_float(observation.get("adverse_cascade_mass_2pct"))
    ratio = safe_float(observation.get("adverse_to_target_mass_ratio_2pct"))
    if ratio is None and target_mass not in {None, 0} and adverse_mass is not None:
        ratio = round(adverse_mass / target_mass, 4)
    map_read = observation.get("map_read")
    if map_read is None and ratio is not None:
        map_read = "desfavorable" if ratio >= 1.5 else "favorable" if ratio <= (1 / 1.5) else "mixto"
    squeeze_risk = observation.get("adverse_squeeze_risk")
    if squeeze_risk is None:
        squeeze_risk = "alto" if ratio is not None and ratio >= 3 else "medio" if ratio is not None and ratio >= 1.25 else "bajo"
    path = liquidation_path_points(operation, ticks)
    target_touch = first_liquidation_touch(path, operation.get("side"), "target", target_price)
    adverse_touch = first_liquidation_touch(path, operation.get("side"), "adverse", adverse_price)
    if target_touch and adverse_touch:
        first_touch = "objetivo_primero" if target_touch["index"] < adverse_touch["index"] else "adverso_primero" if adverse_touch["index"] < target_touch["index"] else "ambos_mismo_tick"
    elif target_touch:
        first_touch = "solo_objetivo"
    elif adverse_touch:
        first_touch = "solo_adverso"
    else:
        first_touch = "ninguno"
    plan_result = (
        operation.get("learning_reconstructed_plan_result")
        or plan_result_from_operation(operation)
    )
    persisted_economics = economic_case_fields(operation)
    if persisted_economics.get("economic_normalization_status"):
        economic_fields = persisted_economics
    else:
        metrics = normalize_operation_economics(
            operation,
            effective_plan_result=plan_result,
        )
        economic_fields = economic_metrics_case_fields(metrics)
    success = plan_result in {"plan_success", "plan_would_succeed"}
    failure = plan_result in {"plan_failure", "plan_would_fail"}
    forecast_correct = None
    if map_read == "favorable" and (success or failure):
        forecast_correct = success
    elif map_read == "desfavorable" and (success or failure):
        forecast_correct = failure
    return {
        "operation_id": int(operation["id"]),
        "recommendation_id": operation.get("recommendation_id"),
        "engine_version": operation.get("recommendation_engine_version"),
        "symbol": operation.get("symbol"),
        "side": operation.get("side"),
        "time_horizon": operation.get("time_horizon"),
        "plan_result": plan_result,
        "resolved": success or failure,
        "success": success,
        "failure": failure,
        "final_pnl": round(float(operation.get("final_pnl") or 0), 4),
        "map_read": map_read or "sin_datos",
        "adverse_squeeze_risk": squeeze_risk,
        "adverse_to_target_mass_ratio_2pct": ratio,
        "target_cluster_price": target_price,
        "adverse_cluster_price": adverse_price,
        "target_touched": target_touch is not None,
        "adverse_touched": adverse_touch is not None,
        "target_touch_at": target_touch.get("captured_at") if target_touch else None,
        "adverse_touch_at": adverse_touch.get("captured_at") if adverse_touch else None,
        "first_touch": first_touch,
        "forecast_correct": forecast_correct,
        **economic_fields,
    }


def liquidation_path_points(operation: dict, ticks: list[dict]) -> list[dict]:
    started_at = parse_timestamp(operation.get("started_at"))
    closed_at = parse_timestamp(operation.get("closed_at"))
    points = []
    for tick in ticks:
        captured_at = parse_timestamp(str(tick.get("captured_at")) if tick.get("captured_at") is not None else None)
        if started_at and captured_at and captured_at < started_at:
            continue
        if closed_at and captured_at and captured_at > closed_at:
            continue
        price = safe_float(tick.get("price"))
        if price is not None:
            points.append({"price": price, "captured_at": str(tick.get("captured_at") or "")})
    close_price = safe_float(operation.get("close_price"))
    if close_price is not None:
        points.append({"price": close_price, "captured_at": str(operation.get("closed_at") or "cierre")})
    return points


def first_liquidation_touch(path: list[dict], side: str | None, kind: str, level: float | None) -> dict | None:
    if level is None or side not in {"long", "short"}:
        return None
    for index, point in enumerate(path):
        price = float(point["price"])
        reached = (
            price >= level
            if (side == "long" and kind == "target") or (side == "short" and kind == "adverse")
            else price <= level
        )
        if reached:
            return {"index": index, "price": price, "captured_at": point.get("captured_at")}
    return None


def summarize_liquidation_cases(cases: list[dict]) -> dict:
    if not cases:
        return {"available": False, "message": "Aun no hay operaciones cerradas con mapa de liquidaciones."}
    forecast_cases = [case for case in cases if case.get("forecast_correct") is not None]
    correct = sum(1 for case in forecast_cases if case["forecast_correct"])
    target_touched = sum(1 for case in cases if case["target_touched"])
    adverse_touched = sum(1 for case in cases if case["adverse_touched"])
    return {
        "available": True,
        "cases": len(cases),
        "forecast_evaluable_cases": len(forecast_cases),
        "forecast_correct_cases": correct,
        "forecast_accuracy": round(correct / len(forecast_cases), 4) if forecast_cases else None,
        "target_touch_rate": round(target_touched / len(cases), 4),
        "adverse_touch_rate": round(adverse_touched / len(cases), 4),
        "target_first_cases": sum(1 for case in cases if case["first_touch"] in {"objetivo_primero", "solo_objetivo"}),
        "adverse_first_cases": sum(1 for case in cases if case["first_touch"] in {"adverso_primero", "solo_adverso"}),
        **summarize_economic_cases(cases),
    }


def group_liquidation_cases(cases: list[dict], key: str) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for case in cases:
        groups.setdefault(str(case.get(key) or "sin_dato"), []).append(case)
    result = []
    for name, items in groups.items():
        forecast_cases = [item for item in items if item.get("forecast_correct") is not None]
        correct = sum(1 for item in forecast_cases if item["forecast_correct"])
        result.append({
            "name": name,
            "cases": len(items),
            "successes": sum(1 for item in items if item["success"]),
            "failures": sum(1 for item in items if item["failure"]),
            "forecast_evaluable_cases": len(forecast_cases),
            "forecast_accuracy": round(correct / len(forecast_cases), 4) if forecast_cases else None,
            "target_touch_rate": round(sum(1 for item in items if item["target_touched"]) / len(items), 4),
            "adverse_touch_rate": round(sum(1 for item in items if item["adverse_touched"]) / len(items), 4),
            **summarize_economic_cases(items),
        })
    return sorted(result, key=lambda item: (-item["cases"], item["name"]))


def build_fibonacci_audit_report(db, user_id: int) -> dict:
    recommendation_stats = row_to_dict(db.execute(
        """
        SELECT
            COUNT(*) AS total_v07,
            COUNT(CASE WHEN operation_id IS NULL THEN 1 END) AS pending_operations,
            COUNT(CASE WHEN operation_id IS NOT NULL THEN 1 END) AS linked_operations
        FROM recommendations
        WHERE user_id = ?
          AND engine_version = 'rules-v0.7-fibonacci-confluence'
        """,
        (user_id,),
    ).fetchone()) or {}
    rows = db.execute(
        """
        SELECT
            le.operation_id,
            le.symbol,
            le.side,
            le.time_horizon,
            le.final_pnl,
            le.plan_result,
            le.analysis_verdict,
            le.structured_json,
            le.economic_normalization_version,
            le.economic_normalization_status,
            le.economic_exclusion_reason,
            le.closure_type,
            le.initial_risk_amount,
            le.unleveraged_return_pct,
            le.margin_return_pct,
            le.r_multiple,
            le.economic_plan_outcome,
            o.closed_at,
            r.engine_version
        FROM learning_evaluations le
        JOIN operations o ON o.id = le.operation_id
        LEFT JOIN recommendations r ON r.id = le.recommendation_id
        WHERE le.user_id = ?
          AND r.engine_version = 'rules-v0.7-fibonacci-confluence'
        ORDER BY le.updated_at DESC, le.operation_id DESC
        """,
        (user_id,),
    ).fetchall()
    cases = [fibonacci_case_from_evaluation(row_to_dict(row)) for row in rows]
    cases = [case for case in cases if case is not None]
    resolved_cases = [case for case in cases if case["plan_result"] in {"plan_success", "plan_failure", "plan_would_succeed", "plan_would_fail"}]
    return {
        "engine_version": "rules-v0.7-fibonacci-confluence",
        "user_id": user_id,
        "recommendations": {
            "total_v07": int(recommendation_stats.get("total_v07") or 0),
            "pending_operations": int(recommendation_stats.get("pending_operations") or 0),
            "linked_operations": int(recommendation_stats.get("linked_operations") or 0),
        },
        "sample": {
            "evaluated_cases": len(cases),
            "resolved_cases": len(resolved_cases),
            "minimum_for_review": 30,
            "ready_for_weight_review": len(resolved_cases) >= 30,
        },
        "summary": summarize_fibonacci_cases(resolved_cases),
        "by_bias": group_fibonacci_cases(resolved_cases, "bias"),
        "by_entry_zone": group_fibonacci_cases(resolved_cases, "entry_zone"),
        "by_time_horizon": group_fibonacci_cases(resolved_cases, "time_horizon"),
        "by_side": group_fibonacci_cases(resolved_cases, "side"),
        "recent_cases": cases[:12],
    }


def fibonacci_case_from_evaluation(row: dict) -> dict | None:
    try:
        structured = json.loads(row.get("structured_json") or "{}")
    except json.JSONDecodeError:
        structured = {}
    context = structured.get("analysis_context") if isinstance(structured.get("analysis_context"), dict) else {}
    fibonacci = context.get("fibonacci") if isinstance(context.get("fibonacci"), dict) else {}
    if not fibonacci or fibonacci.get("bias") is None:
        return None
    plan_result = row.get("plan_result")
    success = plan_result in {"plan_success", "plan_would_succeed"}
    failure = plan_result in {"plan_failure", "plan_would_fail"}
    return {
        "operation_id": int(row["operation_id"]),
        "symbol": row.get("symbol"),
        "side": row.get("side"),
        "time_horizon": row.get("time_horizon"),
        "final_pnl": round(float(row.get("final_pnl") or 0), 4),
        "plan_result": plan_result,
        "analysis_verdict": row.get("analysis_verdict"),
        "resolved": success or failure,
        "success": success,
        "failure": failure,
        "bias": fibonacci.get("bias") or "sin_bias",
        "score": safe_float(fibonacci.get("score")),
        "entry_zone": fibonacci.get("entry_zone") or "sin_zona",
        "target_zone": fibonacci.get("target_zone") or "sin_zona",
        "stop_zone": fibonacci.get("stop_zone") or "sin_zona",
        "probability_adjustment": safe_float(fibonacci.get("probability_adjustment")),
        **economic_case_fields(row),
    }


def summarize_fibonacci_cases(cases: list[dict]) -> dict:
    if not cases:
        return {
            "available": False,
            "message": "Aun no hay operaciones cerradas evaluables con Fibonacci v0.7.",
        }
    successes = sum(1 for case in cases if case["success"])
    failures = sum(1 for case in cases if case["failure"])
    return {
        "available": True,
        "cases": len(cases),
        "successes": successes,
        "failures": failures,
        "success_rate": round(successes / len(cases), 4),
        **summarize_economic_cases(cases),
    }


def group_fibonacci_cases(cases: list[dict], key: str) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for case in cases:
        groups.setdefault(str(case.get(key) or "sin_dato"), []).append(case)
    result = []
    for name, items in groups.items():
        successes = sum(1 for item in items if item["success"])
        scores = [float(item["score"]) for item in items if item.get("score") is not None]
        result.append({
            "name": name,
            "cases": len(items),
            "successes": successes,
            "failures": sum(1 for item in items if item["failure"]),
            "success_rate": round(successes / len(items), 4) if items else 0,
            "avg_fibonacci_score": round(sum(scores) / len(scores), 4) if scores else None,
            **summarize_economic_cases(items),
        })
    return sorted(result, key=lambda item: (-item["cases"], item["name"]))


def build_pending_zone_audit_report(db, user_id: int) -> dict:
    recommendation_stats = row_to_dict(db.execute(
        """
        SELECT
            COUNT(*) AS total_v09,
            COUNT(CASE WHEN operation_id IS NULL THEN 1 END) AS pending_operations,
            COUNT(CASE WHEN operation_id IS NOT NULL THEN 1 END) AS linked_operations
        FROM recommendations
        WHERE user_id = ?
          AND engine_version = 'rules-v0.9-pending-zone-adjusted'
        """,
        (user_id,),
    ).fetchone()) or {}
    rows = db.execute(
        """
        SELECT
            le.operation_id,
            le.symbol,
            le.side,
            le.time_horizon,
            le.final_pnl,
            le.plan_result,
            le.analysis_verdict,
            le.structured_json,
            le.economic_normalization_version,
            le.economic_normalization_status,
            le.economic_exclusion_reason,
            le.closure_type,
            le.initial_risk_amount,
            le.unleveraged_return_pct,
            le.margin_return_pct,
            le.r_multiple,
            le.economic_plan_outcome,
            o.closed_at,
            r.engine_version
        FROM learning_evaluations le
        JOIN operations o ON o.id = le.operation_id
        LEFT JOIN recommendations r ON r.id = le.recommendation_id
        WHERE le.user_id = ?
          AND r.engine_version = 'rules-v0.9-pending-zone-adjusted'
        ORDER BY le.updated_at DESC, le.operation_id DESC
        """,
        (user_id,),
    ).fetchall()
    cases = [pending_zone_case_from_evaluation(row_to_dict(row)) for row in rows]
    cases = [case for case in cases if case is not None]
    resolved_cases = [
        case for case in cases
        if case["plan_result"] in {"plan_success", "plan_failure", "plan_would_succeed", "plan_would_fail"}
    ]
    return {
        "engine_version": "rules-v0.9-pending-zone-adjusted",
        "user_id": user_id,
        "recommendations": {
            "total_v09": int(recommendation_stats.get("total_v09") or 0),
            "pending_operations": int(recommendation_stats.get("pending_operations") or 0),
            "linked_operations": int(recommendation_stats.get("linked_operations") or 0),
        },
        "sample": {
            "evaluated_cases": len(cases),
            "resolved_cases": len(resolved_cases),
            "minimum_for_review": 30,
            "ready_for_weight_review": len(resolved_cases) >= 30,
        },
        "summary": summarize_pending_zone_cases(resolved_cases),
        "by_entry_order_type": group_pending_zone_cases(resolved_cases, "entry_order_type"),
        "by_entry_zone_type": group_pending_zone_cases(resolved_cases, "entry_zone_type"),
        "by_reaction_bias": group_pending_zone_cases(resolved_cases, "reaction_bias"),
        "by_sweep_risk": group_pending_zone_cases(resolved_cases, "liquidity_sweep_risk"),
        "by_probability_adjustment": group_pending_zone_cases(resolved_cases, "probability_adjustment_bucket"),
        "by_zone_learning_category": group_pending_zone_cases(resolved_cases, "zone_learning_category"),
        "by_time_horizon": group_pending_zone_cases(resolved_cases, "time_horizon"),
        "by_side": group_pending_zone_cases(resolved_cases, "side"),
        "recent_cases": cases[:12],
    }


def pending_zone_case_from_evaluation(row: dict) -> dict | None:
    try:
        structured = json.loads(row.get("structured_json") or "{}")
    except json.JSONDecodeError:
        structured = {}
    analysis_context = structured.get("analysis_context") if isinstance(structured.get("analysis_context"), dict) else {}
    pending_context = structured.get("pending_entry_context") if isinstance(structured.get("pending_entry_context"), dict) else {}
    zone = analysis_context.get("zone") if isinstance(analysis_context.get("zone"), dict) else {}
    zone_learning = analysis_context.get("zone_learning") if isinstance(analysis_context.get("zone_learning"), dict) else {}
    if not zone.get("available"):
        return None
    plan_result = row.get("plan_result")
    success = plan_result in {"plan_success", "plan_would_succeed"}
    failure = plan_result in {"plan_failure", "plan_would_fail"}
    probability_adjustment = safe_float(zone.get("probability_adjustment"))
    return {
        "operation_id": int(row["operation_id"]),
        "symbol": row.get("symbol"),
        "side": row.get("side"),
        "time_horizon": row.get("time_horizon"),
        "final_pnl": round(float(row.get("final_pnl") or 0), 4),
        "plan_result": plan_result,
        "analysis_verdict": row.get("analysis_verdict"),
        "resolved": success or failure,
        "success": success,
        "failure": failure,
        "activated": bool(pending_context.get("activated")),
        "entry_order_type": zone.get("entry_order_type") or pending_context.get("entry_order_type") or "sin_tipo",
        "entry_zone_type": zone.get("entry_zone_type") or "sin_zona",
        "reaction_bias": zone.get("reaction_bias") or "sin_reaccion",
        "liquidity_sweep_risk": zone.get("liquidity_sweep_risk") or "sin_riesgo",
        "zone_learning_category": zone_learning.get("category") or "sin_categoria",
        "zone_confluence_score": safe_float(zone.get("zone_confluence_score")),
        "activation_probability": safe_float(zone.get("activation_probability")),
        "target_path_quality": safe_float(zone.get("target_path_quality")),
        "invalidation_quality": safe_float(zone.get("invalidation_quality")),
        "probability_adjustment": probability_adjustment,
        "probability_adjustment_bucket": signed_value_bucket(probability_adjustment),
        "risk_score_addition": safe_float(zone.get("risk_score_addition")),
        "range_probability_adjustment": safe_float(zone.get("range_probability_adjustment")),
        **economic_case_fields(row),
    }


def summarize_pending_zone_cases(cases: list[dict]) -> dict:
    if not cases:
        return {
            "available": False,
            "message": "Aun no hay operaciones pendientes cerradas evaluables con motor v0.9.",
        }
    successes = sum(1 for case in cases if case["success"])
    failures = sum(1 for case in cases if case["failure"])
    activated = sum(1 for case in cases if case["activated"])
    confluence_scores = [float(case["zone_confluence_score"]) for case in cases if case.get("zone_confluence_score") is not None]
    activation_probabilities = [float(case["activation_probability"]) for case in cases if case.get("activation_probability") is not None]
    return {
        "available": True,
        "cases": len(cases),
        "successes": successes,
        "failures": failures,
        "success_rate": round(successes / len(cases), 4),
        "activated_cases": activated,
        "activation_rate": round(activated / len(cases), 4),
        "avg_zone_confluence_score": round(sum(confluence_scores) / len(confluence_scores), 4) if confluence_scores else None,
        "avg_activation_probability": round(sum(activation_probabilities) / len(activation_probabilities), 4) if activation_probabilities else None,
        **summarize_economic_cases(cases),
    }


def group_pending_zone_cases(cases: list[dict], key: str) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for case in cases:
        groups.setdefault(str(case.get(key) or "sin_dato"), []).append(case)
    result = []
    for name, items in groups.items():
        successes = sum(1 for item in items if item["success"])
        activated = sum(1 for item in items if item["activated"])
        confluence_scores = [float(item["zone_confluence_score"]) for item in items if item.get("zone_confluence_score") is not None]
        activation_probabilities = [float(item["activation_probability"]) for item in items if item.get("activation_probability") is not None]
        result.append({
            "name": name,
            "cases": len(items),
            "successes": successes,
            "failures": sum(1 for item in items if item["failure"]),
            "success_rate": round(successes / len(items), 4) if items else 0,
            "activated_cases": activated,
            "activation_rate": round(activated / len(items), 4) if items else 0,
            "avg_zone_confluence_score": round(sum(confluence_scores) / len(confluence_scores), 4) if confluence_scores else None,
            "avg_activation_probability": round(sum(activation_probabilities) / len(activation_probabilities), 4) if activation_probabilities else None,
            **summarize_economic_cases(items),
        })
    return sorted(result, key=lambda item: (-item["cases"], item["name"]))


def build_underweighted_risk_audit_report(db, user_id: int) -> dict:
    rows = db.execute(
        """
        SELECT
            o.*,
            r.id AS recommendation_id,
            r.engine_version AS recommendation_engine_version,
            r.app_version AS recommendation_app_version,
            r.scoring_version AS recommendation_scoring_version,
            r.learning_schema_version AS recommendation_learning_schema_version,
            r.data_source_version AS recommendation_data_source_version,
            r.data_contract_version AS recommendation_data_contract_version,
            r.setup_grade AS recommendation_setup_grade,
            r.risk_level AS recommendation_risk_level,
            r.confidence AS recommendation_confidence,
            r.training_decision AS recommendation_training_decision,
            r.tp_probability AS recommendation_tp_probability,
            r.sl_probability AS recommendation_sl_probability,
            r.range_probability AS recommendation_range_probability,
            r.snapshot_json AS recommendation_snapshot_json,
            le.economic_normalization_version,
            le.economic_normalization_status,
            le.economic_exclusion_reason,
            le.closure_type,
            le.initial_risk_amount,
            le.unleveraged_return_pct,
            le.margin_return_pct,
            le.r_multiple,
            le.economic_plan_outcome,
            le.economic_final_pnl
        FROM operations o
        LEFT JOIN recommendations r ON r.id = (
            SELECT r2.id
            FROM recommendations r2
            WHERE r2.operation_id = o.id
            ORDER BY r2.created_at DESC, r2.id DESC
            LIMIT 1
        )
        LEFT JOIN learning_evaluations le ON le.operation_id = o.id
        WHERE o.user_id = ?
          AND o.status = 'CLOSED'
          AND COALESCE(o.observation_status, '') != 'OBSERVING'
        ORDER BY o.closed_at DESC, o.id DESC
        """,
        (user_id,),
    ).fetchall()
    cases = []
    skipped = 0
    for row in rows:
        operation = row_to_dict(row)
        if not operation.get("recommendation_snapshot_json"):
            skipped += 1
            continue
        ticks = [
            row_to_dict(tick)
            for tick in db.execute(
                """
                SELECT price, captured_at
                FROM price_ticks
                WHERE operation_id = ?
                ORDER BY captured_at ASC
                """,
                (operation["id"],),
            ).fetchall()
        ]
        evaluation = build_structured_learning_evaluation(operation, ticks)
        persisted_economics = economic_case_fields(operation)
        if persisted_economics.get("economic_normalization_status"):
            evaluation.update(persisted_economics)
        case = underweighted_risk_case_from_evaluation(
            evaluation,
            engine_version=operation.get("recommendation_engine_version"),
        )
        if case is None:
            skipped += 1
            continue
        cases.append(case)
    resolved_cases = [
        case for case in cases
        if case["plan_result"] in {"plan_success", "plan_failure", "plan_would_succeed", "plan_would_fail"}
    ]
    risk_cases = [
        case for case in resolved_cases
        if case["decision_quality"] == "risk_underweighted"
        or case["analysis_verdict"] == "analysis_warned_but_underweighted_risk"
    ]
    risk_cases = sorted(
        risk_cases,
        key=lambda item: (
            item["failure"],
            item["opposing_signal_count"] + item["internal_inconsistency_count"],
            abs(float(item["r_multiple"])) if item.get("r_multiple") is not None else 0,
            abs(float(item["final_pnl"])),
        ),
        reverse=True,
    )
    return {
        "learning_evaluator_version": LEARNING_EVALUATOR_VERSION,
        "user_id": user_id,
        "sample": {
            "closed_operations_read": len(rows),
            "evaluated_cases": len(cases),
            "resolved_cases": len(resolved_cases),
            "skipped_without_snapshot_or_context": skipped,
            "minimum_for_weight_review": 30,
            "ready_for_weight_review": len(resolved_cases) >= 30,
        },
        "summary": summarize_underweighted_risk_cases(resolved_cases),
        "by_analysis_verdict": group_underweighted_risk_cases(resolved_cases, "analysis_verdict"),
        "by_decision_quality": group_underweighted_risk_cases(resolved_cases, "decision_quality"),
        "by_warning_detection_quality": group_underweighted_risk_cases(resolved_cases, "warning_detection_quality"),
        "by_engine_version": group_underweighted_risk_cases(resolved_cases, "engine_version"),
        "by_time_horizon": group_underweighted_risk_cases(resolved_cases, "time_horizon"),
        "by_side": group_underweighted_risk_cases(resolved_cases, "side"),
        "by_setup_grade": group_underweighted_risk_cases(resolved_cases, "setup_grade"),
        "by_confidence": group_underweighted_risk_cases(resolved_cases, "confidence"),
        "opposing_signal_effectiveness": group_signal_effectiveness(resolved_cases, "opposing_signal_codes"),
        "internal_inconsistency_effectiveness": group_signal_effectiveness(resolved_cases, "internal_inconsistency_codes"),
        "supporting_signal_effectiveness": group_signal_effectiveness(resolved_cases, "supporting_signal_codes"),
        "risk_underweighted_opposing_signals": group_signal_effectiveness(risk_cases, "opposing_signal_codes"),
        "risk_underweighted_internal_inconsistencies": group_signal_effectiveness(risk_cases, "internal_inconsistency_codes"),
        "risk_underweighted_signal_pairs": group_signal_pairs(
            risk_cases,
            ["opposing_signal_codes", "internal_inconsistency_codes"],
        ),
        "risk_cases": risk_cases[:25],
        "recent_cases": cases[:25],
    }


def underweighted_risk_case_from_evaluation(evaluation: dict, engine_version: str | None = None) -> dict | None:
    try:
        structured = json.loads(evaluation.get("structured_json") or "{}")
    except json.JSONDecodeError:
        structured = {}
    signal = structured.get("learning_signal") if isinstance(structured.get("learning_signal"), dict) else {}
    diagnostics = structured.get("signal_diagnostics") if isinstance(structured.get("signal_diagnostics"), dict) else {}
    analysis_context = structured.get("analysis_context") if isinstance(structured.get("analysis_context"), dict) else {}
    if not signal and not diagnostics:
        return None
    plan_result = evaluation.get("plan_result")
    success = plan_result in {"plan_success", "plan_would_succeed"}
    failure = plan_result in {"plan_failure", "plan_would_fail"}
    decision_quality = diagnostics.get("decision_quality") or signal.get("decision_quality") or "sin_dato"
    warning_detection = diagnostics.get("warning_detection_quality") or signal.get("warning_detection_quality") or "sin_dato"
    return {
        "operation_id": int(evaluation["operation_id"]),
        "symbol": evaluation.get("symbol"),
        "side": evaluation.get("side"),
        "time_horizon": evaluation.get("time_horizon"),
        "engine_version": engine_version or "sin_version",
        "final_pnl": round(float(evaluation.get("final_pnl") or 0), 4),
        "plan_result": plan_result,
        "analysis_verdict": evaluation.get("analysis_verdict"),
        "learning_category": signal.get("category") or "sin_categoria",
        "decision_quality": decision_quality,
        "warning_detection_quality": warning_detection,
        "failure_type": evaluation.get("failure_type"),
        "resolved": success or failure,
        "success": success,
        "failure": failure,
        "setup_grade": evaluation.get("setup_grade"),
        "risk_level": evaluation.get("risk_level"),
        "confidence": evaluation.get("confidence"),
        "training_decision": evaluation.get("training_decision"),
        "tp_probability": safe_float(evaluation.get("tp_probability")),
        "sl_probability": safe_float(evaluation.get("sl_probability")),
        "technical_label": evaluation.get("technical_label"),
        "technical_score": safe_float(evaluation.get("technical_score")),
        "market_regime": evaluation.get("market_regime"),
        "direction_score": safe_float(evaluation.get("direction_score")),
        "confidence_score": safe_float(evaluation.get("confidence_score")),
        "risk_reward_ratio": safe_float(evaluation.get("risk_reward_ratio")),
        "supporting_signal_count": int(diagnostics.get("supporting_signal_count") or signal.get("supporting_signal_count") or 0),
        "opposing_signal_count": int(diagnostics.get("opposing_signal_count") or signal.get("opposing_signal_count") or 0),
        "internal_inconsistency_count": int(diagnostics.get("internal_inconsistency_count") or signal.get("internal_inconsistency_count") or 0),
        "supporting_signal_codes": [item.get("code") for item in diagnostics.get("supporting_signals", []) if isinstance(item, dict)],
        "opposing_signal_codes": [item.get("code") for item in diagnostics.get("opposing_signals", []) if isinstance(item, dict)],
        "internal_inconsistency_codes": [item.get("code") for item in diagnostics.get("internal_inconsistencies", []) if isinstance(item, dict)],
        "fibonacci_bias": ((analysis_context.get("fibonacci") or {}).get("bias") if isinstance(analysis_context.get("fibonacci"), dict) else None),
        "fibonacci_entry_zone": ((analysis_context.get("fibonacci") or {}).get("entry_zone") if isinstance(analysis_context.get("fibonacci"), dict) else None),
        **economic_case_fields(evaluation),
    }


def summarize_underweighted_risk_cases(cases: list[dict]) -> dict:
    if not cases:
        return {
            "available": False,
            "message": "Aun no hay operaciones cerradas evaluables con la taxonomia de riesgo subponderado.",
        }
    successes = sum(1 for case in cases if case["success"])
    failures = sum(1 for case in cases if case["failure"])
    underweighted = sum(1 for case in cases if case["decision_quality"] == "risk_underweighted")
    underweighted_failures = sum(1 for case in cases if case["failure"] and case["decision_quality"] == "risk_underweighted")
    missed_risk_failures = sum(1 for case in cases if case["failure"] and case["analysis_verdict"] == "analysis_missed_risk")
    opposing_counts = [int(case["opposing_signal_count"]) for case in cases]
    inconsistency_counts = [int(case["internal_inconsistency_count"]) for case in cases]
    return {
        "available": True,
        "cases": len(cases),
        "successes": successes,
        "failures": failures,
        "success_rate": round(successes / len(cases), 4),
        "risk_underweighted_cases": underweighted,
        "risk_underweighted_rate": round(underweighted / len(cases), 4),
        "risk_underweighted_failures": underweighted_failures,
        "risk_underweighted_failure_rate": round(underweighted_failures / failures, 4) if failures else 0,
        "analysis_missed_risk_failures": missed_risk_failures,
        "avg_opposing_signal_count": round(sum(opposing_counts) / len(opposing_counts), 4) if opposing_counts else 0,
        "avg_internal_inconsistency_count": round(sum(inconsistency_counts) / len(inconsistency_counts), 4) if inconsistency_counts else 0,
        **summarize_economic_cases(cases),
    }


def group_underweighted_risk_cases(cases: list[dict], key: str) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for case in cases:
        groups.setdefault(str(case.get(key) or "sin_dato"), []).append(case)
    result = []
    for name, items in groups.items():
        successes = sum(1 for item in items if item["success"])
        failures = sum(1 for item in items if item["failure"])
        underweighted = sum(1 for item in items if item["decision_quality"] == "risk_underweighted")
        opposing_counts = [int(item["opposing_signal_count"]) for item in items]
        inconsistency_counts = [int(item["internal_inconsistency_count"]) for item in items]
        result.append({
            "name": name,
            "cases": len(items),
            "successes": successes,
            "failures": failures,
            "success_rate": round(successes / len(items), 4) if items else 0,
            "risk_underweighted_cases": underweighted,
            "risk_underweighted_rate": round(underweighted / len(items), 4) if items else 0,
            "avg_opposing_signal_count": round(sum(opposing_counts) / len(opposing_counts), 4) if opposing_counts else 0,
            "avg_internal_inconsistency_count": round(sum(inconsistency_counts) / len(inconsistency_counts), 4) if inconsistency_counts else 0,
            **summarize_economic_cases(items),
        })
    return sorted(result, key=lambda item: (-item["cases"], item["name"]))


def signal_learning_read(cases: int, successes: int, failures: int) -> str:
    if cases < 10:
        return "early_observation"
    if cases < 30:
        return "signal_to_monitor"
    if cases < 50 or successes < 10 or failures < 10:
        return "candidate_for_formal_review"
    return "eligible_for_validation"


def group_signal_effectiveness(cases: list[dict], signal_key: str) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for case in cases:
        for code in sorted(set(case.get(signal_key) or [])):
            if code:
                groups.setdefault(str(code), []).append(case)
    result = []
    for name, items in groups.items():
        successes = sum(1 for item in items if item["success"])
        failures = sum(1 for item in items if item["failure"])
        underweighted = sum(1 for item in items if item["decision_quality"] == "risk_underweighted")
        underweighted_failures = sum(1 for item in items if item["failure"] and item["decision_quality"] == "risk_underweighted")
        economic_summary = summarize_economic_cases(items)
        avg_r_multiple = economic_summary["avg_r_multiple"]
        result.append({
            "name": name,
            "cases": len(items),
            "successes": successes,
            "failures": failures,
            "success_rate": round(successes / len(items), 4) if items else 0,
            "failure_rate": round(failures / len(items), 4) if items else 0,
            "risk_underweighted_cases": underweighted,
            "risk_underweighted_failures": underweighted_failures,
            "learning_read": signal_learning_read(len(items), successes, failures),
            "pattern_read": signal_pattern_read(successes, failures, avg_r_multiple),
            "validation_gate": {
                "minimum_cases": 50,
                "minimum_successes": 10,
                "minimum_failures": 10,
                "eligible": len(items) >= 50 and successes >= 10 and failures >= 10,
            },
            "operation_ids": [int(item["operation_id"]) for item in items[:12]],
            **economic_summary,
        })
    return sorted(
        result,
        key=lambda item: (
            {
                "eligible_for_validation": 0,
                "candidate_for_formal_review": 1,
                "signal_to_monitor": 2,
                "early_observation": 3,
            }.get(item["learning_read"], 4),
            item["pattern_read"] != "observed_risk_pattern",
            -item["risk_underweighted_failures"],
            -item["failures"],
            item["avg_r_multiple"] if item["avg_r_multiple"] is not None else 0,
            item["name"],
        ),
    )


def group_signal_pairs(cases: list[dict], signal_keys: list[str]) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for case in cases:
        codes: list[str] = []
        for key in signal_keys:
            codes.extend(str(code) for code in (case.get(key) or []) if code)
        unique_codes = sorted(set(codes))
        for index, first in enumerate(unique_codes):
            for second in unique_codes[index + 1:]:
                groups.setdefault(f"{first} + {second}", []).append(case)
    result = []
    for name, items in groups.items():
        successes = sum(1 for item in items if item["success"])
        failures = sum(1 for item in items if item["failure"])
        economic_summary = summarize_economic_cases(items)
        avg_r_multiple = economic_summary["avg_r_multiple"]
        result.append({
            "name": name,
            "cases": len(items),
            "successes": successes,
            "failures": failures,
            "success_rate": round(successes / len(items), 4) if items else 0,
            "failure_rate": round(failures / len(items), 4) if items else 0,
            "learning_read": signal_learning_read(len(items), successes, failures),
            "pattern_read": signal_pattern_read(successes, failures, avg_r_multiple),
            "validation_gate": {
                "minimum_cases": 50,
                "minimum_successes": 10,
                "minimum_failures": 10,
                "eligible": len(items) >= 50 and successes >= 10 and failures >= 10,
            },
            "operation_ids": [int(item["operation_id"]) for item in items[:12]],
            **economic_summary,
        })
    return sorted(
        result,
        key=lambda item: (
            {
                "eligible_for_validation": 0,
                "candidate_for_formal_review": 1,
                "signal_to_monitor": 2,
                "early_observation": 3,
            }.get(item["learning_read"], 4),
            item["pattern_read"] != "observed_risk_pattern",
            -item["failures"],
            item["avg_r_multiple"] if item["avg_r_multiple"] is not None else 0,
            -item["cases"],
            item["name"],
        ),
    )[:50]


def recommendation_version_contract(operation: dict, snapshot: dict) -> dict:
    snapshot_versions = snapshot.get("version_contract")
    if not isinstance(snapshot_versions, dict):
        snapshot_versions = {}
    engine_version = (
        operation.get("recommendation_engine_version")
        or snapshot_versions.get("engine_version")
        or snapshot.get("engine_version")
    )
    scoring_version = (
        operation.get("recommendation_scoring_version")
        or snapshot_versions.get("scoring_version")
        or scoring_version_for_legacy_engine(engine_version)
    )
    return {
        "app_version": operation.get("recommendation_app_version") or snapshot_versions.get("app_version"),
        "engine_version": engine_version,
        "scoring_version": scoring_version,
        "learning_evaluator_version": learning_evaluator_version_for_engine(engine_version),
        "learning_schema_version": LEARNING_SCHEMA_VERSION,
        "data_source_version": (
            operation.get("recommendation_data_source_version")
            or snapshot_versions.get("data_source_version")
        ),
        "data_contract_version": (
            operation.get("recommendation_data_contract_version")
            or snapshot_versions.get("data_contract_version")
            or DATA_CONTRACT_VERSION
        ),
    }


def observed_outcome_from_plan_result(plan_result: str) -> str:
    if plan_result in {"plan_success", "plan_would_succeed"}:
        return "tp_first_within_horizon"
    if plan_result in {"plan_failure", "plan_would_fail"}:
        return "sl_first_within_horizon"
    return "neither_or_censored"


def learning_rule_metadata(rule_id: str) -> dict:
    try:
        return rule_metadata(rule_id)
    except KeyError:
        return {
            "family_id": "MODEL-OR-UNKNOWN",
            "role": "baseline",
            "interactions": {"parent_rule_ids": []},
            "evidence": {"source_ids": []},
        }


def empirical_predictive_rule_learning_snapshot(
    snapshot: dict,
    *,
    plan_result: str,
) -> dict | None:
    """Join empirical multiscale traces (v0.9+) to the observed outcome.

    The empirical engine does not expose the legacy ``m5_rule_effects`` contract. Its active
    inputs live in ``probability_trace.stage_traces.current_feature_values``
    and its candidate observations live in ``stage_rule_traces``.  Keeping
    those roles separate at formula level prevents a partially promoted rule
    from reporting its observational outputs as probability inputs.
    """
    stage_rule_payload = snapshot_rule_traces(snapshot)
    probability_trace = snapshot.get("probability_trace")
    if not isinstance(stage_rule_payload, dict) or not isinstance(
        probability_trace, dict
    ):
        return None
    model_stage_traces = probability_trace.get("stage_traces")
    if not isinstance(model_stage_traces, list) or not model_stage_traces:
        return None

    active_features: dict[str, dict[str, float | None]] = {}
    active_groups: list[str] = []
    context_sigma_features: dict[str, float | None] = {}
    for stage in model_stage_traces:
        if not isinstance(stage, dict):
            continue
        horizon = str(stage.get("time_horizon") or stage.get("stage_id") or "")
        for group in stage.get("active_rule_groups", []):
            group_name = str(group)
            if group_name and group_name not in active_groups:
                active_groups.append(group_name)
        current_values = stage.get("current_feature_values")
        if not isinstance(current_values, dict):
            continue
        for feature_name, value in current_values.items():
            feature_key = str(feature_name)
            parts = feature_key.split("::", 2)
            if len(parts) == 3:
                active_features.setdefault(parts[1], {})[feature_key] = safe_float(
                    value
                )
            elif feature_key.endswith("::log_context_sigma"):
                context_sigma_features[horizon or parts[0]] = safe_float(value)

    stage_traces_by_rule: dict[str, list[dict]] = {}
    traced_stage_rules: set[tuple[str, str]] = set()
    for horizon, raw_traces in stage_rule_payload.items():
        if not isinstance(raw_traces, list):
            continue
        for raw_trace in raw_traces:
            if not isinstance(raw_trace, dict) or not raw_trace.get("rule_id"):
                continue
            rule_id = str(raw_trace["rule_id"])
            raw_probability_effect = str(
                raw_trace.get("probability_effect") or ""
            )
            if rule_id in active_features:
                probability_effect = (
                    raw_probability_effect
                    if raw_probability_effect
                    and "none" not in raw_probability_effect
                    else "analog_distance_input"
                )
            else:
                probability_effect = (
                    raw_probability_effect or "none_observation_only"
                )
            trace = {
                **raw_trace,
                "time_horizon": str(horizon),
                "probability_effect": probability_effect,
            }
            stage_traces_by_rule.setdefault(rule_id, []).append(trace)
            traced_stage_rules.add((str(horizon), rule_id))

    # Early v0.9 rows already contain deterministic structural/Fibonacci
    # values in stage_contexts, although their trace list omitted those rules.
    # Reconstruct only the missing trace wrapper from that immutable snapshot;
    # no market data or probability is recalculated.
    stage_contexts = snapshot.get("stage_contexts")
    if isinstance(stage_contexts, dict):
        for horizon, raw_context in stage_contexts.items():
            if not isinstance(raw_context, dict):
                continue
            source_sha = raw_context.get("source_data_sha256")
            feature_values = raw_context.get("feature_values")
            if not isinstance(feature_values, dict):
                continue
            features_by_rule: dict[str, dict[str, float | None]] = {}
            for feature_name, value in feature_values.items():
                parts = str(feature_name).split("::", 1)
                if len(parts) != 2:
                    continue
                features_by_rule.setdefault(parts[0], {})[parts[1]] = safe_float(
                    value
                )
            for rule_id, values in features_by_rule.items():
                stage_key = (str(horizon), rule_id)
                if stage_key in traced_stage_rules:
                    continue
                stage_traces_by_rule.setdefault(rule_id, []).append(
                    {
                        "rule_id": rule_id,
                        "time_horizon": str(horizon),
                        "status": (
                            "evaluated"
                            if rule_id in active_features
                            else "evaluated_observation_reconstructed"
                        ),
                        "outputs": values,
                        "source_data_sha256": source_sha,
                        "probability_effect": (
                            "analog_distance_input"
                            if rule_id in active_features
                            else "none_observation_only"
                        ),
                        "trace_origin": "reconstructed_from_stage_context",
                    }
                )
                traced_stage_rules.add(stage_key)

    active_rule_ids = list(active_features)
    for rule_id in active_rule_ids:
        if rule_id not in stage_traces_by_rule:
            stage_traces_by_rule[rule_id] = [
                {
                    "rule_id": rule_id,
                    "status": "evaluated",
                    "probability_effect": "analog_distance_input",
                    "feature_values": active_features[rule_id],
                    "trace_origin": "reconstructed_from_probability_trace",
                }
            ]

    observational_rule_ids = [
        rule_id
        for rule_id in stage_traces_by_rule
        if rule_id not in active_features
    ]
    partial_observational_outputs: dict[str, list[str]] = {}
    for rule_id in active_rule_ids:
        names = sorted(
            {
                str(output_name)
                for trace in stage_traces_by_rule.get(rule_id, [])
                for output_name in trace.get("observational_outputs") or ()
            }
        )
        if names:
            partial_observational_outputs[rule_id] = names
    partially_observational_rule_ids = list(partial_observational_outputs)
    metadata = {
        rule_id: learning_rule_metadata(rule_id)
        for rule_id in {*active_rule_ids, *observational_rule_ids}
    }
    baseline_rule_ids = (
        ["MODEL-BASELINE-CONTEXT-SIGMA-v0.9"]
        if context_sigma_features
        else []
    )
    baseline_rules = {}
    if context_sigma_features:
        baseline_rules[baseline_rule_ids[0]] = {
            "family_id": "MODEL-EMPIRICAL-ANALOG-DISTANCE",
            "role": "baseline",
            "status": "evaluated",
            "probability_effect": "analog_distance_input",
            "feature_values": context_sigma_features,
        }
    return {
        "trace_contract": "empirical_multiscale_v0.11_target_horizon",
        "active_rule_groups": active_groups,
        "active_rule_ids": active_rule_ids,
        "active_rule_count": len(active_rule_ids),
        "baseline_rule_ids": baseline_rule_ids,
        "baseline_rules": baseline_rules,
        "observational_rule_ids": observational_rule_ids,
        "observational_rule_count": len(observational_rule_ids),
        "observational_rules": {
            rule_id: {
                "family_id": metadata[rule_id]["family_id"],
                "role": metadata[rule_id]["role"],
                "parent_rule_ids": metadata[rule_id]["interactions"][
                    "parent_rule_ids"
                ],
                "stage_traces": stage_traces_by_rule[rule_id],
                "probability_effect": "none_observation_only",
            }
            for rule_id in observational_rule_ids
        },
        "partially_observational_rule_ids": partially_observational_rule_ids,
        "partially_observational_rule_count": len(
            partially_observational_rule_ids
        ),
        "partially_observational_rules": {
            rule_id: {
                "family_id": metadata[rule_id]["family_id"],
                "role": metadata[rule_id]["role"],
                "formula_outputs": partial_observational_outputs[rule_id],
                "stage_traces": stage_traces_by_rule[rule_id],
                "probability_effect": "none_observation_only_formula_subset",
            }
            for rule_id in partially_observational_rule_ids
        },
        "observed_outcome": observed_outcome_from_plan_result(plan_result),
        "rules": {
            rule_id: {
                "family_id": metadata[rule_id]["family_id"],
                "role": metadata[rule_id]["role"],
                "parent_rule_ids": metadata[rule_id]["interactions"][
                    "parent_rule_ids"
                ],
                "source_ids": metadata[rule_id]["evidence"]["source_ids"],
                "rule_status": "evaluated",
                "probability_effect": "analog_distance_input",
                "probability_effect_reason": (
                    "La variable participa en la distancia que selecciona "
                    "analogos historicos; no es un ajuste aditivo."
                ),
                "features": list(active_features[rule_id]),
                "feature_values": active_features[rule_id],
                "active_probability_outputs": sorted(
                    {
                        feature_name.split("::", 2)[-1]
                        for feature_name in active_features[rule_id]
                    }
                ),
                "observational_outputs": partial_observational_outputs.get(
                    rule_id, []
                ),
                "stage_traces": stage_traces_by_rule[rule_id],
                "effect_mode": "empirical_analog_distance",
            }
            for rule_id in active_rule_ids
        },
    }


# Historical tests and offline readers imported this name directly. Keep the
# alias without retaining a v0.9-only implementation path.
v09_predictive_rule_learning_snapshot = empirical_predictive_rule_learning_snapshot


def predictive_rule_learning_snapshot(
    snapshot: dict,
    *,
    plan_result: str,
    operation: dict | None = None,
    historical_evidence: dict | None = None,
) -> dict:
    empirical_snapshot = empirical_predictive_rule_learning_snapshot(
        snapshot,
        plan_result=plan_result,
    )
    if empirical_snapshot is not None:
        from lab4_learning import enhance_rule_learning
        return enhance_rule_learning(snapshot, empirical_snapshot, plan_result=plan_result,
            operation=operation, evidence=historical_evidence)
    feature_snapshot = (
        snapshot.get("feature_snapshot")
        if isinstance(snapshot.get("feature_snapshot"), dict)
        else {}
    )
    effects = (
        snapshot.get("m5_rule_effects")
        if isinstance(snapshot.get("m5_rule_effects"), dict)
        else {}
    )
    active_rule_ids = [
        str(rule_id)
        for rule_id in feature_snapshot.get(
            "active_predictive_rule_ids",
            [],
        )
        if str(rule_id) in effects
    ]
    raw_feature_values = (
        feature_snapshot.get("values")
        if isinstance(feature_snapshot.get("values"), dict)
        else {}
    )
    standardized_feature_values = (
        feature_snapshot.get("standardized_candidate_values")
        if isinstance(
            feature_snapshot.get("standardized_candidate_values"),
            dict,
        )
        else {}
    )
    m5_trace_payload = (
        snapshot.get("m5_rule_trace")
        if isinstance(snapshot.get("m5_rule_trace"), dict)
        else {}
    )
    m5_traces = {
        str(trace.get("rule_id")): trace
        for trace in m5_trace_payload.get("traces", [])
        if isinstance(trace, dict) and trace.get("rule_id")
    }
    baseline_rule_ids = [
        str(rule_id)
        for rule_id, effect in effects.items()
        if isinstance(effect, dict)
        and effect.get("probability_effect") == "baseline_input"
    ]
    observational_payload = (
        feature_snapshot.get("observational_rule_traces")
        if isinstance(
            feature_snapshot.get("observational_rule_traces"),
            dict,
        )
        else {}
    )
    observational_traces = [
        trace
        for trace in observational_payload.get("traces", [])
        if isinstance(trace, dict) and trace.get("rule_id")
    ]
    library_metadata = {}
    for rule_id in {
        *active_rule_ids,
        *baseline_rule_ids,
        *(str(trace["rule_id"]) for trace in observational_traces),
    }:
        try:
            library_metadata[rule_id] = rule_metadata(rule_id)
        except KeyError:
            library_metadata[rule_id] = {
                "family_id": "LEGACY-OR-UNKNOWN",
                "role": "standalone",
                "interactions": {"parent_rule_ids": []},
                "evidence": {"source_ids": []},
            }
    observed_outcome = observed_outcome_from_plan_result(plan_result)
    return {
        "active_rule_ids": active_rule_ids,
        "active_rule_count": len(active_rule_ids),
        "baseline_rule_ids": baseline_rule_ids,
        "baseline_rules": {
            rule_id: {
                "family_id": library_metadata[rule_id]["family_id"],
                "role": library_metadata[rule_id]["role"],
                "formula_ids": (
                    m5_traces.get(rule_id, {}).get("formula_ids", [])
                ),
                "trace_sha256": m5_traces.get(rule_id, {}).get(
                    "trace_sha256"
                ),
                "status": m5_traces.get(rule_id, {}).get(
                    "status",
                    effects[rule_id].get("rule_status"),
                ),
                "outputs": m5_traces.get(rule_id, {}).get("outputs", {}),
            }
            for rule_id in baseline_rule_ids
        },
        "observational_rule_ids": [
            str(trace["rule_id"])
            for trace in observational_traces
        ],
        "observational_rules": {
            str(trace["rule_id"]): {
                "family_id": library_metadata[
                    str(trace["rule_id"])
                ]["family_id"],
                "role": library_metadata[str(trace["rule_id"])]["role"],
                "parent_rule_ids": trace.get("parent_rule_ids", []),
                "status": trace.get("status"),
                "formula_ids": trace.get("formula_ids", []),
                "inputs": trace.get("inputs", {}),
                "outputs": trace.get("outputs", {}),
                "source_data_sha256": trace.get(
                    "source_data_sha256"
                ),
                "trace_sha256": trace.get("trace_sha256"),
                "probability_effect": trace.get(
                    "probability_effect"
                ),
            }
            for trace in observational_traces
        },
        "observed_outcome": observed_outcome,
        "rules": {
            rule_id: {
                "family_id": library_metadata[rule_id]["family_id"],
                "role": library_metadata[rule_id]["role"],
                "parent_rule_ids": library_metadata[rule_id][
                    "interactions"
                ]["parent_rule_ids"],
                "source_ids": library_metadata[rule_id]["evidence"][
                    "source_ids"
                ],
                "formula_ids": m5_traces.get(rule_id, {}).get(
                    "formula_ids",
                    [],
                ),
                "trace_sha256": m5_traces.get(rule_id, {}).get(
                    "trace_sha256"
                ),
                "rule_status": effects[rule_id].get("rule_status"),
                "probability_effect": effects[rule_id].get(
                    "probability_effect"
                ),
                "probability_effect_reason": effects[rule_id].get(
                    "probability_effect_reason"
                ),
                "features": effects[rule_id].get("features", []),
                "feature_values": {
                    feature: safe_float(raw_feature_values.get(feature))
                    for feature in effects[rule_id].get("features", [])
                },
                "standardized_feature_values": {
                    feature: safe_float(
                        standardized_feature_values.get(feature)
                    )
                    for feature in effects[rule_id].get("features", [])
                },
                "coefficients": effects[rule_id].get("coefficients"),
                "signal": safe_float(effects[rule_id].get("signal")),
                "provisional_weight": safe_float(
                    effects[rule_id].get("provisional_weight")
                ),
                "effect_mode": effects[rule_id].get("effect_mode"),
                "signal_formula": effects[rule_id].get(
                    "signal_formula"
                ),
                "tp_log_effect": safe_float(
                    effects[rule_id].get("tp_log_effect")
                ),
                "sl_log_effect": safe_float(
                    effects[rule_id].get("sl_log_effect")
                ),
                "expiry_log_effect": safe_float(
                    effects[rule_id].get("expiry_log_effect")
                ),
                "tp_probability_delta": safe_float(
                    effects[rule_id].get("tp_probability_delta")
                ),
                "sl_probability_delta": safe_float(
                    effects[rule_id].get("sl_probability_delta")
                ),
                "ablation_probabilities_without_rule": effects[
                    rule_id
                ].get("ablation_probabilities_without_rule"),
                "ablation_probability_delta": effects[rule_id].get(
                    "ablation_probability_delta"
                ),
                "family_ablation": effects[rule_id].get(
                    "family_ablation"
                ),
            }
            for rule_id in active_rule_ids
        },
    }


def build_structured_learning_evaluation(
    operation: dict,
    ticks: list[dict],
    historical_evidence: dict | None = None,
) -> dict:
    snapshot = parse_snapshot_json(operation.get("recommendation_snapshot_json"))
    technical = snapshot.get("technical_rating") if isinstance(snapshot.get("technical_rating"), dict) else {}
    regime = snapshot.get("market_regime") if isinstance(snapshot.get("market_regime"), dict) else {}
    scores = snapshot.get("layered_scores") if isinstance(snapshot.get("layered_scores"), dict) else {}
    fibonacci = snapshot.get("fibonacci_context") if isinstance(snapshot.get("fibonacci_context"), dict) else {}
    entry_context = snapshot.get("entry_order_context") if isinstance(snapshot.get("entry_order_context"), dict) else {}
    zone_analysis = snapshot.get("zone_analysis") if isinstance(snapshot.get("zone_analysis"), dict) else {}
    zone_probability = snapshot.get("zone_probability_context") if isinstance(snapshot.get("zone_probability_context"), dict) else {}
    rr_ratio = safe_float(snapshot.get("risk_reward_ratio"))
    risk_margin_pct = safe_float(snapshot.get("risk_margin_pct"))
    reward_margin_pct = safe_float(snapshot.get("reward_margin_pct"))
    close_reason = operation.get("close_reason")
    plan_result = plan_result_from_operation(operation)
    predictive_rules = predictive_rule_learning_snapshot(
        snapshot,
        plan_result=plan_result,
        operation=operation,
        historical_evidence=historical_evidence,
    )
    evidence_post_close_touch = (
        historical_evidence.get("first_post_close_plan_touch")
        if isinstance(historical_evidence, dict)
        and isinstance(historical_evidence.get("first_post_close_plan_touch"), dict)
        else None
    )
    if evidence_post_close_touch and evidence_post_close_touch.get("status") == "resolved":
        manual_trigger = (
            evidence_post_close_touch["reason"],
            float(evidence_post_close_touch["price"]),
            str(evidence_post_close_touch["touched_at"]),
        )
    elif evidence_post_close_touch and evidence_post_close_touch.get("status") in {
        "no_plan_touch",
        "ambiguous_same_candle",
        "ambiguous_boundary_candle",
    }:
        manual_trigger = None
    else:
        manual_trigger = first_plan_trigger_after_close(operation, ticks_after_close(operation, ticks))
    would_hit_sl_after_manual = bool(manual_trigger and manual_trigger[0] == "stop_loss")
    would_hit_tp_after_manual = bool(manual_trigger and manual_trigger[0] == "take_profit")
    reconstructed_excursion = (
        historical_evidence.get("trade_excursion")
        if isinstance(historical_evidence, dict)
        and str(historical_evidence.get("quality") or "").startswith("complete")
        and isinstance(historical_evidence.get("trade_excursion"), dict)
        else None
    )
    mfe_mae = reconstructed_excursion or excursion_metrics(operation, ticks)
    time_to_close = minutes_between(operation.get("started_at"), operation.get("closed_at"))
    tp_probability = safe_float(operation.get("recommendation_tp_probability"))
    sl_probability = safe_float(operation.get("recommendation_sl_probability"))
    setup_grade = operation.get("recommendation_setup_grade")
    confidence = operation.get("recommendation_confidence")
    signal_diagnostics = build_signal_diagnostics(operation, snapshot)
    analysis_verdict = classify_analysis_verdict(
        plan_result=plan_result,
        tp_probability=tp_probability,
        sl_probability=sl_probability,
        setup_grade=setup_grade,
        confidence=confidence,
        training_decision=operation.get("recommendation_training_decision"),
        expected_value_usdt=expected_value_from_snapshot(snapshot),
        fibonacci_bias=fibonacci.get("bias"),
        zone_analysis=zone_analysis,
        zone_probability=zone_probability,
        signal_diagnostics=signal_diagnostics,
    )
    user_decision_quality = classify_user_decision_quality(operation, manual_trigger)
    failure_type = classify_failure_type(operation, snapshot, mfe_mae, plan_result)
    learning_signal = build_learning_signal(
        operation=operation,
        snapshot=snapshot,
        plan_result=plan_result,
        analysis_verdict=analysis_verdict,
        failure_type=failure_type,
    )
    primary_lesson = build_primary_lesson(
        operation=operation,
        plan_result=plan_result,
        analysis_verdict=analysis_verdict,
        failure_type=failure_type,
        user_decision_quality=user_decision_quality,
        technical_label=technical.get("label"),
        market_regime=regime.get("name"),
    )
    version_contract = recommendation_version_contract(operation, snapshot)
    analysis_context = {
        "setup_grade": setup_grade,
        "risk_level": operation.get("recommendation_risk_level"),
        "confidence": confidence,
        "training_decision": operation.get("recommendation_training_decision"),
        "tp_probability": tp_probability,
        "sl_probability": sl_probability,
        "range_probability": safe_float(operation.get("recommendation_range_probability")),
        "technical_label": technical.get("label"),
        "technical_score": safe_float(technical.get("score")),
        "market_regime": regime.get("name"),
        "direction_score": safe_float(scores.get("direction_score")),
        "confidence_score": safe_float(scores.get("confidence_score")),
        "risk_reward_ratio": rr_ratio,
        "risk_margin_pct": risk_margin_pct,
        "reward_margin_pct": reward_margin_pct,
        "fibonacci": {
            "bias": fibonacci.get("bias"),
            "score": safe_float(fibonacci.get("score")),
            "entry_zone": fibonacci.get("entry_zone"),
            "target_zone": fibonacci.get("target_zone"),
            "stop_zone": fibonacci.get("stop_zone"),
            "probability_adjustment": safe_float(fibonacci.get("probability_adjustment")),
        },
        "zone": {
            "available": bool(zone_analysis.get("available")),
            "entry_order_type": zone_analysis.get("entry_order_type") or entry_context.get("entry_order_type"),
            "entry_zone_type": zone_analysis.get("entry_zone_type"),
            "reaction_bias": zone_analysis.get("reaction_bias"),
            "liquidity_sweep_risk": zone_analysis.get("liquidity_sweep_risk"),
            "zone_confluence_score": safe_float(zone_analysis.get("zone_confluence_score")),
            "activation_probability": safe_float(zone_analysis.get("activation_probability")),
            "pullback_quality": safe_float(zone_analysis.get("pullback_quality")),
            "breakout_quality": safe_float(zone_analysis.get("breakout_quality")),
            "invalidation_quality": safe_float(zone_analysis.get("invalidation_quality")),
            "target_path_quality": safe_float(zone_analysis.get("target_path_quality")),
            "probability_adjustment": safe_float(zone_probability.get("probability_adjustment")),
            "range_probability_adjustment": safe_float(zone_probability.get("range_probability_adjustment")),
            "risk_score_addition": safe_float(zone_probability.get("risk_score_addition")),
            "zone_summary": zone_analysis.get("zone_summary"),
            "probability_summary": zone_probability.get("summary"),
        },
        "predictive_rules": predictive_rules,
    }
    pre_trade_entry_context = {
        "entry_type": entry_context.get("entry_type"),
        "trigger_condition": entry_context.get("trigger_condition"),
        "entry_order_type": entry_context.get("entry_order_type"),
        "requested_entry": safe_float(entry_context.get("requested_entry")),
    }
    zone_learning = build_zone_learning_context(
        plan_result=plan_result,
        zone_analysis=zone_analysis,
        zone_probability=zone_probability,
        operation=operation,
    )
    evidence = historical_evidence or {}
    reconstructed_result = evidence.get("reconstructed_plan_result")
    economic_metrics = normalize_operation_economics(
        operation,
        effective_plan_result=reconstructed_result or plan_result,
    )
    post_trade_outcomes = {
        "operation_id": int(operation["id"]),
        "plan_result": plan_result,
        "close_reason": close_reason,
        "final_pnl": round(float(operation.get("final_pnl") or 0), 4),
        "excursion": mfe_mae,
        "time_to_close_minutes": time_to_close,
        "entry_activation": {
            "activated": bool(operation.get("triggered_at") or operation.get("activation_evidence_json")),
            "triggered_at": operation.get("triggered_at"),
            "trigger_price": safe_float(operation.get("trigger_price")),
        },
        "manual_counterfactual": {
            "would_hit_tp_after_manual": would_hit_tp_after_manual,
            "would_hit_sl_after_manual": would_hit_sl_after_manual,
            "first_plan_trigger_after_close": {
                "reason": manual_trigger[0],
                "price": manual_trigger[1],
                "captured_at": manual_trigger[2],
            } if manual_trigger else None,
        },
        "historical_evidence": historical_evidence,
        "economic_metrics": economic_metrics,
    }
    diagnostic_labels = {
        "analysis_verdict": analysis_verdict,
        "primary_lesson": primary_lesson,
        "failure_type": failure_type,
        "learning_signal": learning_signal,
        "signal_diagnostics": signal_diagnostics,
        "user_decision_quality": user_decision_quality,
        "zone_learning": zone_learning,
    }
    data_contract = build_data_contract(
        pre_trade_features={
            "version_contract": version_contract,
            "trade_plan": {
                "symbol": operation.get("symbol"),
                "side": operation.get("side"),
                "time_horizon": operation.get("time_horizon") or "intraday_short",
                "entry": safe_float(operation.get("entry")),
                "margin": safe_float(operation.get("margin")),
                "leverage": safe_float(operation.get("leverage")),
                "stop_loss": safe_float(operation.get("stop_loss")),
                "take_profit": safe_float(operation.get("take_profit")),
            },
            "entry_order_context": pre_trade_entry_context,
            "analysis_context": analysis_context,
            "predictive_rules": predictive_rules,
        },
        post_trade_outcomes=post_trade_outcomes,
        diagnostic_labels=diagnostic_labels,
    )
    structured = {
        "operation_id": int(operation["id"]),
        "plan_result": plan_result,
        "analysis_verdict": analysis_verdict,
        "primary_lesson": primary_lesson,
        "failure_type": failure_type,
        "learning_signal": learning_signal,
        "learning_evaluator_version": version_contract["learning_evaluator_version"],
        "signal_diagnostics": signal_diagnostics,
        "user_decision_quality": user_decision_quality,
        "excursion": mfe_mae,
        "manual_counterfactual": {
            "would_hit_tp_after_manual": would_hit_tp_after_manual,
            "would_hit_sl_after_manual": would_hit_sl_after_manual,
            "first_plan_trigger_after_close": {
                "reason": manual_trigger[0],
                "price": manual_trigger[1],
                "captured_at": manual_trigger[2],
            } if manual_trigger else None,
        },
        "pending_entry_context": {
            **pre_trade_entry_context,
            "activated": bool(operation.get("triggered_at") or operation.get("activation_evidence_json")),
            "triggered_at": operation.get("triggered_at"),
            "trigger_price": safe_float(operation.get("trigger_price")),
        },
        "analysis_context": {
            **analysis_context,
            "zone_learning": zone_learning,
            "signal_diagnostics": signal_diagnostics,
            "predictive_rules": predictive_rules,
        },
        "version_contract": version_contract,
        **data_contract,
        "historical_evidence": historical_evidence,
        "economic_metrics": economic_metrics,
    }
    evidence_window = evidence.get("requested_window") if isinstance(evidence.get("requested_window"), dict) else {}
    first_touch = evidence.get("first_plan_touch") if isinstance(evidence.get("first_plan_touch"), dict) else {}
    first_post_close_touch = (
        evidence.get("first_post_close_plan_touch")
        if isinstance(evidence.get("first_post_close_plan_touch"), dict)
        else {}
    )
    first_touch_label = first_touch.get("reason") or first_touch.get("status")
    first_post_close_label = first_post_close_touch.get("reason") or first_post_close_touch.get("status")
    plan_result_consistency = (
        "ambiguous"
        if reconstructed_result == "ambiguous_same_candle"
        else "consistent"
        if reconstructed_result == plan_result
        else "mismatch"
        if reconstructed_result
        else None
    )
    return {
        "operation_id": int(operation["id"]),
        "user_id": int(operation["user_id"]),
        "recommendation_id": operation.get("recommendation_id"),
        "symbol": operation["symbol"],
        "side": operation["side"],
        "time_horizon": operation.get("time_horizon") or "intraday_short",
        "mode": operation.get("mode") or "training",
        "close_reason": close_reason,
        "final_pnl": round(float(operation.get("final_pnl") or 0), 4),
        "plan_result": plan_result,
        "analysis_verdict": analysis_verdict,
        "primary_lesson": primary_lesson,
        "failure_type": failure_type,
        "user_decision_quality": user_decision_quality,
        "max_favorable_pct": mfe_mae["max_favorable_pct"],
        "max_adverse_pct": mfe_mae["max_adverse_pct"],
        "max_favorable_pnl": mfe_mae["max_favorable_pnl"],
        "max_adverse_pnl": mfe_mae["max_adverse_pnl"],
        "time_to_close_minutes": time_to_close,
        "would_hit_tp_after_manual": int(would_hit_tp_after_manual),
        "would_hit_sl_after_manual": int(would_hit_sl_after_manual),
        "setup_grade": setup_grade,
        "risk_level": operation.get("recommendation_risk_level"),
        "confidence": confidence,
        "training_decision": operation.get("recommendation_training_decision"),
        "tp_probability": tp_probability,
        "sl_probability": sl_probability,
        "range_probability": safe_float(operation.get("recommendation_range_probability")),
        "technical_label": technical.get("label"),
        "technical_score": safe_float(technical.get("score")),
        "market_regime": regime.get("name"),
        "direction_score": safe_float(scores.get("direction_score")),
        "confidence_score": safe_float(scores.get("confidence_score")),
        "risk_reward_ratio": rr_ratio,
        "risk_margin_pct": risk_margin_pct,
        "reward_margin_pct": reward_margin_pct,
        "leverage_bucket": leverage_bucket(float(operation.get("leverage") or 0)),
        "app_version": version_contract["app_version"],
        "scoring_version": version_contract["scoring_version"],
        "learning_evaluator_version": version_contract["learning_evaluator_version"],
        "learning_schema_version": version_contract["learning_schema_version"],
        "data_source_version": version_contract["data_source_version"],
        "data_contract_version": version_contract["data_contract_version"],
        "evidence_version": evidence.get("version"),
        "evidence_source": evidence.get("source"),
        "evidence_quality": evidence.get("quality"),
        "evidence_status": evidence.get("status"),
        "evidence_path_resolution": evidence.get("path_resolution"),
        "evidence_start_at": evidence_window.get("started_at"),
        "evidence_end_at": evidence_window.get("plan_end_at"),
        "evidence_candle_count": evidence.get("candle_count"),
        "evidence_expected_candles": evidence.get("expected_candle_count"),
        "evidence_coverage_ratio": evidence.get("coverage_ratio"),
        "first_plan_touch": first_touch_label,
        "first_plan_touch_at": first_touch.get("touched_at"),
        "first_post_close_touch": first_post_close_label,
        "first_post_close_touch_at": first_post_close_touch.get("touched_at"),
        "reconstructed_plan_result": reconstructed_result,
        "plan_result_consistency": plan_result_consistency,
        "evidence_reconstructed_at": evidence.get("reconstructed_at"),
        "evidence_json": json.dumps(evidence, ensure_ascii=True) if evidence else None,
        "economic_normalization_version": economic_metrics["version"],
        "economic_normalization_status": economic_metrics["status"],
        "economic_exclusion_reason": economic_metrics.get("exclusion_reason"),
        "economic_normalized_at": economic_metrics["normalized_at"],
        "closure_type": economic_metrics["closure_type"],
        "notional_amount": economic_metrics.get("notional_amount"),
        "initial_risk_pct": economic_metrics.get("initial_risk_pct"),
        "initial_risk_amount": economic_metrics.get("initial_risk_amount"),
        "unleveraged_return_pct": economic_metrics.get("unleveraged_return_pct"),
        "margin_return_pct": economic_metrics.get("margin_return_pct"),
        "r_multiple": economic_metrics.get("r_multiple"),
        "economic_plan_outcome": economic_metrics["economic_plan_outcome"],
        "economic_final_pnl": economic_metrics.get("final_pnl_secondary"),
        "economic_metrics_json": json.dumps(economic_metrics, ensure_ascii=True),
        "economic_metrics": economic_metrics,
        "structured_json": json.dumps(structured, ensure_ascii=True),
    }


def save_learning_evaluation(db, evaluation: dict) -> None:
    db.execute(
        """
        INSERT INTO learning_evaluations (
            operation_id, user_id, recommendation_id, symbol, side, time_horizon, mode,
            close_reason, final_pnl, plan_result, analysis_verdict, primary_lesson,
            failure_type, user_decision_quality, max_favorable_pct, max_adverse_pct,
            max_favorable_pnl, max_adverse_pnl, time_to_close_minutes,
            would_hit_tp_after_manual, would_hit_sl_after_manual, setup_grade, risk_level,
            confidence, training_decision, tp_probability, sl_probability, range_probability,
            technical_label, technical_score, market_regime, direction_score, confidence_score,
            risk_reward_ratio, risk_margin_pct, reward_margin_pct, leverage_bucket,
            app_version, scoring_version, learning_evaluator_version, learning_schema_version,
            data_source_version, data_contract_version,
            evidence_version, evidence_source, evidence_quality, evidence_status,
            evidence_path_resolution, evidence_start_at, evidence_end_at,
            evidence_candle_count, evidence_expected_candles, evidence_coverage_ratio,
            first_plan_touch, first_plan_touch_at, first_post_close_touch,
            first_post_close_touch_at, reconstructed_plan_result,
            plan_result_consistency, evidence_reconstructed_at, evidence_json,
            economic_normalization_version, economic_normalization_status,
            economic_exclusion_reason, economic_normalized_at, closure_type,
            notional_amount, initial_risk_pct, initial_risk_amount,
            unleveraged_return_pct, margin_return_pct, r_multiple,
            economic_plan_outcome, economic_final_pnl, economic_metrics_json,
            structured_json,
            updated_at
        )
        VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            CURRENT_TIMESTAMP
        )
        ON CONFLICT (operation_id) DO UPDATE SET
            recommendation_id = EXCLUDED.recommendation_id,
            close_reason = EXCLUDED.close_reason,
            final_pnl = EXCLUDED.final_pnl,
            plan_result = EXCLUDED.plan_result,
            analysis_verdict = EXCLUDED.analysis_verdict,
            primary_lesson = EXCLUDED.primary_lesson,
            failure_type = EXCLUDED.failure_type,
            user_decision_quality = EXCLUDED.user_decision_quality,
            max_favorable_pct = EXCLUDED.max_favorable_pct,
            max_adverse_pct = EXCLUDED.max_adverse_pct,
            max_favorable_pnl = EXCLUDED.max_favorable_pnl,
            max_adverse_pnl = EXCLUDED.max_adverse_pnl,
            time_to_close_minutes = EXCLUDED.time_to_close_minutes,
            would_hit_tp_after_manual = EXCLUDED.would_hit_tp_after_manual,
            would_hit_sl_after_manual = EXCLUDED.would_hit_sl_after_manual,
            setup_grade = EXCLUDED.setup_grade,
            risk_level = EXCLUDED.risk_level,
            confidence = EXCLUDED.confidence,
            training_decision = EXCLUDED.training_decision,
            tp_probability = EXCLUDED.tp_probability,
            sl_probability = EXCLUDED.sl_probability,
            range_probability = EXCLUDED.range_probability,
            technical_label = EXCLUDED.technical_label,
            technical_score = EXCLUDED.technical_score,
            market_regime = EXCLUDED.market_regime,
            direction_score = EXCLUDED.direction_score,
            confidence_score = EXCLUDED.confidence_score,
            risk_reward_ratio = EXCLUDED.risk_reward_ratio,
            risk_margin_pct = EXCLUDED.risk_margin_pct,
            reward_margin_pct = EXCLUDED.reward_margin_pct,
            leverage_bucket = EXCLUDED.leverage_bucket,
            app_version = EXCLUDED.app_version,
            scoring_version = EXCLUDED.scoring_version,
            learning_evaluator_version = EXCLUDED.learning_evaluator_version,
            learning_schema_version = EXCLUDED.learning_schema_version,
            data_source_version = EXCLUDED.data_source_version,
            data_contract_version = EXCLUDED.data_contract_version,
            evidence_version = EXCLUDED.evidence_version,
            evidence_source = EXCLUDED.evidence_source,
            evidence_quality = EXCLUDED.evidence_quality,
            evidence_status = EXCLUDED.evidence_status,
            evidence_path_resolution = EXCLUDED.evidence_path_resolution,
            evidence_start_at = EXCLUDED.evidence_start_at,
            evidence_end_at = EXCLUDED.evidence_end_at,
            evidence_candle_count = EXCLUDED.evidence_candle_count,
            evidence_expected_candles = EXCLUDED.evidence_expected_candles,
            evidence_coverage_ratio = EXCLUDED.evidence_coverage_ratio,
            first_plan_touch = EXCLUDED.first_plan_touch,
            first_plan_touch_at = EXCLUDED.first_plan_touch_at,
            first_post_close_touch = EXCLUDED.first_post_close_touch,
            first_post_close_touch_at = EXCLUDED.first_post_close_touch_at,
            reconstructed_plan_result = EXCLUDED.reconstructed_plan_result,
            plan_result_consistency = EXCLUDED.plan_result_consistency,
            evidence_reconstructed_at = EXCLUDED.evidence_reconstructed_at,
            evidence_json = EXCLUDED.evidence_json,
            economic_normalization_version = EXCLUDED.economic_normalization_version,
            economic_normalization_status = EXCLUDED.economic_normalization_status,
            economic_exclusion_reason = EXCLUDED.economic_exclusion_reason,
            economic_normalized_at = EXCLUDED.economic_normalized_at,
            closure_type = EXCLUDED.closure_type,
            notional_amount = EXCLUDED.notional_amount,
            initial_risk_pct = EXCLUDED.initial_risk_pct,
            initial_risk_amount = EXCLUDED.initial_risk_amount,
            unleveraged_return_pct = EXCLUDED.unleveraged_return_pct,
            margin_return_pct = EXCLUDED.margin_return_pct,
            r_multiple = EXCLUDED.r_multiple,
            economic_plan_outcome = EXCLUDED.economic_plan_outcome,
            economic_final_pnl = EXCLUDED.economic_final_pnl,
            economic_metrics_json = EXCLUDED.economic_metrics_json,
            structured_json = EXCLUDED.structured_json,
            updated_at = CURRENT_TIMESTAMP
        """,
        (
            evaluation["operation_id"],
            evaluation["user_id"],
            evaluation["recommendation_id"],
            evaluation["symbol"],
            evaluation["side"],
            evaluation["time_horizon"],
            evaluation["mode"],
            evaluation["close_reason"],
            evaluation["final_pnl"],
            evaluation["plan_result"],
            evaluation["analysis_verdict"],
            evaluation["primary_lesson"],
            evaluation["failure_type"],
            evaluation["user_decision_quality"],
            evaluation["max_favorable_pct"],
            evaluation["max_adverse_pct"],
            evaluation["max_favorable_pnl"],
            evaluation["max_adverse_pnl"],
            evaluation["time_to_close_minutes"],
            evaluation["would_hit_tp_after_manual"],
            evaluation["would_hit_sl_after_manual"],
            evaluation["setup_grade"],
            evaluation["risk_level"],
            evaluation["confidence"],
            evaluation["training_decision"],
            evaluation["tp_probability"],
            evaluation["sl_probability"],
            evaluation["range_probability"],
            evaluation["technical_label"],
            evaluation["technical_score"],
            evaluation["market_regime"],
            evaluation["direction_score"],
            evaluation["confidence_score"],
            evaluation["risk_reward_ratio"],
            evaluation["risk_margin_pct"],
            evaluation["reward_margin_pct"],
            evaluation["leverage_bucket"],
            evaluation["app_version"],
            evaluation["scoring_version"],
            evaluation["learning_evaluator_version"],
            evaluation["learning_schema_version"],
            evaluation["data_source_version"],
            evaluation["data_contract_version"],
            evaluation["evidence_version"],
            evaluation["evidence_source"],
            evaluation["evidence_quality"],
            evaluation["evidence_status"],
            evaluation["evidence_path_resolution"],
            evaluation["evidence_start_at"],
            evaluation["evidence_end_at"],
            evaluation["evidence_candle_count"],
            evaluation["evidence_expected_candles"],
            evaluation["evidence_coverage_ratio"],
            evaluation["first_plan_touch"],
            evaluation["first_plan_touch_at"],
            evaluation["first_post_close_touch"],
            evaluation["first_post_close_touch_at"],
            evaluation["reconstructed_plan_result"],
            evaluation["plan_result_consistency"],
            evaluation["evidence_reconstructed_at"],
            evaluation["evidence_json"],
            evaluation["economic_normalization_version"],
            evaluation["economic_normalization_status"],
            evaluation["economic_exclusion_reason"],
            evaluation["economic_normalized_at"],
            evaluation["closure_type"],
            evaluation["notional_amount"],
            evaluation["initial_risk_pct"],
            evaluation["initial_risk_amount"],
            evaluation["unleveraged_return_pct"],
            evaluation["margin_return_pct"],
            evaluation["r_multiple"],
            evaluation["economic_plan_outcome"],
            evaluation["economic_final_pnl"],
            evaluation["economic_metrics_json"],
            evaluation["structured_json"],
        ),
    )


def parse_snapshot_json(raw: str | dict | None) -> dict:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def recommendation_probability_value(
    operation: dict,
    cause: str,
) -> float | None:
    analysis = parse_snapshot_json(
        operation.get("recommendation_analysis_json")
    )
    ranges = (
        analysis.get("probability_ranges")
        if isinstance(analysis.get("probability_ranges"), dict)
        else {}
    )
    range_payload = (
        ranges.get(cause)
        if isinstance(ranges.get(cause), dict)
        else {}
    )
    candidates = (
        range_payload.get("low"),
        analysis.get(f"{cause}_probability"),
        operation.get(f"recommendation_{cause}_probability"),
    )
    for candidate in candidates:
        try:
            value = float(candidate)
        except (TypeError, ValueError):
            continue
        if math.isfinite(value) and 0.0 <= value <= 1.0:
            return value
    return None


def safe_float(value) -> float | None:
    try:
        if value is None:
            return None
        return round(float(value), 6)
    except (TypeError, ValueError):
        return None


def plan_result_from_operation(operation: dict) -> str:
    close_reason = operation.get("close_reason")
    if close_reason == "take_profit":
        return "plan_success"
    if close_reason == "stop_loss":
        return "plan_failure"
    if operation.get("observation_result") == "manual_protected":
        return "plan_would_fail"
    if operation.get("observation_result") in {"manual_left_profit", "manual_better_than_plan"}:
        return "plan_would_succeed"
    if operation.get("observation_result") == "plan_unresolved":
        return "plan_unresolved"
    if close_reason == "contest_expired":
        return "contest_expiry_mark_to_market"
    return "manual_pending_or_unclassified"


def ticks_after_close(operation: dict, ticks: list[dict]) -> list[dict]:
    closed_at = parse_timestamp(operation.get("closed_at"))
    if closed_at is None:
        return ticks
    result = []
    for tick in ticks:
        captured_at = parse_timestamp(str(tick.get("captured_at")) if tick.get("captured_at") is not None else None)
        if captured_at is None or captured_at >= closed_at:
            result.append(tick)
    return result


def excursion_metrics(operation: dict, ticks: list[dict]) -> dict:
    entry = float(operation["entry"])
    margin = float(operation["margin"])
    leverage = float(operation["leverage"])
    side_multiplier = -1 if operation["side"] == "short" else 1
    variations = []
    for tick in ticks:
        try:
            price = float(tick["price"])
        except (TypeError, ValueError):
            continue
        variations.append(((price - entry) / entry) * side_multiplier)
    if not variations and operation.get("close_price") is not None:
        variations.append(((float(operation["close_price"]) - entry) / entry) * side_multiplier)
    if not variations:
        return {
            "max_favorable_pct": None,
            "max_adverse_pct": None,
            "max_favorable_pnl": None,
            "max_adverse_pnl": None,
        }
    max_favorable = max(variations)
    max_adverse = min(variations)
    return {
        "max_favorable_pct": round(max_favorable * 100, 4),
        "max_adverse_pct": round(max_adverse * 100, 4),
        "max_favorable_pnl": round(margin * leverage * max_favorable, 4),
        "max_adverse_pnl": round(margin * leverage * max_adverse, 4),
    }


def minutes_between(start_value: str | None, end_value: str | None) -> float | None:
    start = parse_timestamp(start_value)
    end = parse_timestamp(end_value)
    if start is None or end is None:
        return None
    return round((end - start).total_seconds() / 60, 2)


def classify_analysis_verdict(
    plan_result: str,
    tp_probability: float | None,
    sl_probability: float | None,
    setup_grade: str | None,
    confidence: str | None,
    training_decision: str | None = None,
    expected_value_usdt: float | None = None,
    fibonacci_bias: str | None = None,
    zone_analysis: dict | None = None,
    zone_probability: dict | None = None,
    signal_diagnostics: dict | None = None,
) -> str:
    tp = tp_probability if tp_probability is not None else 0
    sl = sl_probability if sl_probability is not None else 0
    decision = str(training_decision or "").lower()
    fib_bias = str(fibonacci_bias or "").lower()
    zone_analysis = zone_analysis or {}
    zone_probability = zone_probability or {}
    zone_delta = safe_float(zone_probability.get("probability_adjustment")) or 0
    zone_risk = safe_float(zone_probability.get("risk_score_addition")) or 0
    zone_sweep = str(zone_analysis.get("liquidity_sweep_risk") or "").lower()
    weak_setup = setup_grade in {"D", "E"} or confidence in {"baja", "media-baja"}
    analysis_warned = (
        weak_setup
        or decision == "observar"
        or tp < sl
        or (expected_value_usdt is not None and expected_value_usdt < 0)
        or fib_bias in {"alerta", "desfavorable"}
        or zone_delta < 0
        or zone_risk >= 0.02
        or zone_sweep == "alto"
    )
    if plan_result in {"plan_success", "plan_would_succeed"}:
        if not analysis_warned and (tp >= sl or setup_grade in {"A", "B", "C"}):
            return "analysis_supported_success"
        return "success_against_analysis"
    if plan_result in {"plan_failure", "plan_would_fail"}:
        decision_quality = (signal_diagnostics or {}).get("decision_quality")
        if analysis_warned and decision_quality == "risk_underweighted":
            return "analysis_warned_but_underweighted_risk"
        if analysis_warned or sl >= tp:
            return "analysis_warned_risk"
        return "analysis_missed_risk"
    return "analysis_unresolved"


def side_matches_bearish_context(side: str | None) -> bool:
    return str(side or "").lower() == "short"


def side_matches_bullish_context(side: str | None) -> bool:
    return str(side or "").lower() == "long"


def signal_text(code: str, detail: str) -> dict:
    return {"code": code, "detail": detail}


def signal_details_text(signals: list[dict], limit: int = 6) -> str:
    details = [
        str(item.get("detail"))
        for item in signals
        if isinstance(item, dict) and item.get("detail")
    ]
    return "; ".join(details[:limit]) if details else "sin senales relevantes registradas"


def build_signal_diagnostics(operation: dict, snapshot: dict) -> dict:
    side = str(operation.get("side") or "").lower()
    scores = snapshot.get("layered_scores") if isinstance(snapshot.get("layered_scores"), dict) else {}
    technical = snapshot.get("technical_rating") if isinstance(snapshot.get("technical_rating"), dict) else {}
    regime = snapshot.get("market_regime") if isinstance(snapshot.get("market_regime"), dict) else {}
    fibonacci = snapshot.get("fibonacci_context") if isinstance(snapshot.get("fibonacci_context"), dict) else {}
    score_components = snapshot.get("score_components") if isinstance(snapshot.get("score_components"), dict) else {}
    timeframes = snapshot.get("timeframes") if isinstance(snapshot.get("timeframes"), dict) else {}
    expected_value = snapshot.get("expected_value") if isinstance(snapshot.get("expected_value"), dict) else {}

    supporting_signals: list[dict] = []
    opposing_signals: list[dict] = []
    internal_inconsistencies: list[dict] = []

    setup_grade = operation.get("recommendation_setup_grade")
    confidence = str(operation.get("recommendation_confidence") or "").lower()
    training_decision = str(operation.get("recommendation_training_decision") or "").lower()
    tp_probability = safe_float(operation.get("recommendation_tp_probability"))
    sl_probability = safe_float(operation.get("recommendation_sl_probability"))
    direction_score = safe_float(scores.get("direction_score"))
    confidence_score = safe_float(scores.get("confidence_score"))
    quality_score = safe_float(scores.get("operation_quality_score"))
    expected_value_score = safe_float(scores.get("expected_value_score"))
    technical_score = safe_float(technical.get("score"))
    fib_score = safe_float(fibonacci.get("score"))

    if training_decision in {"simular", "simular con ajustes"}:
        supporting_signals.append(signal_text("training_decision_simulate", f"decision previa {training_decision}"))
    if setup_grade in {"A", "B"}:
        supporting_signals.append(signal_text("strong_setup_grade", f"setup {setup_grade}"))
    elif setup_grade == "C":
        supporting_signals.append(signal_text("acceptable_setup_grade", "setup C"))
    if confidence == "alta" or (confidence_score is not None and confidence_score >= 75):
        supporting_signals.append(signal_text("high_confidence", f"confianza {confidence or confidence_score}"))
    if tp_probability is not None and sl_probability is not None and tp_probability >= sl_probability:
        supporting_signals.append(signal_text("tp_probability_gte_sl", "probabilidad TP igual o superior a SL"))
    if expected_value_from_snapshot(snapshot) is not None and expected_value_from_snapshot(snapshot) >= 0:
        supporting_signals.append(signal_text("positive_expected_value", "EV positiva"))
    if technical.get("label") == "favorable" or (technical_score is not None and technical_score >= 65):
        detail = f"rating tecnico {technical_score:g}/100" if technical_score is not None else "rating tecnico favorable"
        supporting_signals.append(signal_text("favorable_technical_rating", detail))
    regime_name = str(regime.get("name") or "").lower()
    if ("bajista" in regime_name or "bearish" in regime_name) and side_matches_bearish_context(side):
        supporting_signals.append(signal_text("regime_aligned", f"regimen {regime.get('name')}"))
    if ("alcista" in regime_name or "bullish" in regime_name) and side_matches_bullish_context(side):
        supporting_signals.append(signal_text("regime_aligned", f"regimen {regime.get('name')}"))
    if direction_score is not None and direction_score >= 55:
        supporting_signals.append(signal_text("direction_score_favorable", f"direccion {direction_score:g}/100"))

    fib_bias = str(fibonacci.get("bias") or "").lower()
    if fib_bias in {"alerta", "desfavorable"} or (fib_score is not None and fib_score < 35):
        detail = f"Fibonacci {fib_bias or 'bajo'} {fib_score:g}/100" if fib_score is not None else f"Fibonacci {fib_bias}"
        opposing_signals.append(signal_text("fibonacci_against_plan", detail))
    if fib_score is not None and fib_score < 30:
        opposing_signals.append(signal_text("extreme_fibonacci_risk", f"Fibonacci extremo {fib_score:g}/100"))
    if fibonacci.get("entry_zone") == "retroceso_extremo":
        opposing_signals.append(signal_text("extreme_fibonacci_entry_zone", "entrada en retroceso_extremo"))
    if safe_float(score_components.get("cvd_bias")) is not None and safe_float(score_components.get("cvd_bias")) < -0.005:
        opposing_signals.append(signal_text("cvd_against_plan", "CVD contra la direccion propuesta"))
    if safe_float(score_components.get("taker_flow_bias")) is not None and safe_float(score_components.get("taker_flow_bias")) < -0.005:
        opposing_signals.append(signal_text("taker_flow_against_plan", "flujo taker contra la direccion propuesta"))
    if (safe_float(score_components.get("sentiment_penalty")) or 0) >= 0.01:
        opposing_signals.append(signal_text("extreme_sentiment_risk", "sentimiento extremo penaliza entrada"))
    if (safe_float(score_components.get("overextension_penalty")) or 0) >= 0.02:
        opposing_signals.append(signal_text("price_overextension_risk", "precio extendido respecto a medias"))
    if (safe_float(technical.get("barrier_penalty")) or 0) >= 0.02:
        opposing_signals.append(signal_text("technical_barrier_before_target", "barrera tecnica condiciona el TP"))

    rsi_timeframe = score_components.get("rsi_timeframe")
    primary_rsi = safe_float(technical.get("primary_rsi"))
    if rsi_timeframe and isinstance(timeframes.get(rsi_timeframe), dict):
        primary_rsi = safe_float(timeframes[rsi_timeframe].get("rsi_14")) or primary_rsi
    if primary_rsi is not None:
        if side == "short" and primary_rsi <= 30:
            opposing_signals.append(signal_text("short_into_oversold_rsi", f"RSI {primary_rsi:g} en sobreventa"))
        if side == "long" and primary_rsi >= 70:
            opposing_signals.append(signal_text("long_into_overbought_rsi", f"RSI {primary_rsi:g} en sobrecompra"))

    if confidence_score is not None and confidence_score >= 75 and quality_score is not None and quality_score <= 55:
        internal_inconsistencies.append(signal_text(
            "confidence_quality_mismatch",
            f"confianza {confidence_score:g}/100 con calidad {quality_score:g}/100",
        ))
    if confidence_score is not None and confidence_score >= 75 and expected_value_score is not None and expected_value_score <= 55:
        internal_inconsistencies.append(signal_text(
            "confidence_expected_value_mismatch",
            f"confianza {confidence_score:g}/100 con EV score {expected_value_score:g}/100",
        ))
    if expected_value and expected_value_score is not None and expected_value_score <= 55:
        internal_inconsistencies.append(signal_text(
            "thin_expected_value_score",
            f"EV positiva pero score ajustado {expected_value_score:g}/100",
        ))

    strong_support = sum(
        1
        for item in supporting_signals
        if item["code"] in {
            "training_decision_simulate",
            "strong_setup_grade",
            "high_confidence",
            "favorable_technical_rating",
            "regime_aligned",
            "direction_score_favorable",
        }
    )
    strong_opposition = len(opposing_signals)
    overconfident_decision = (
        strong_opposition >= 3
        and strong_support >= 3
        and (
            confidence == "alta"
            or setup_grade in {"A", "B"}
            or (confidence_score is not None and confidence_score >= 75)
        )
    )
    decision_quality = "risk_underweighted" if overconfident_decision else "decision_consistent_with_detected_risk"
    if strong_opposition == 0:
        warning_detection_quality = "no_material_warnings_detected"
    elif strong_opposition >= 3:
        warning_detection_quality = "detected_multiple_material_warnings"
    else:
        warning_detection_quality = "detected_limited_warnings"

    return {
        "version": LEARNING_EVALUATOR_VERSION,
        "supporting_signals": supporting_signals,
        "opposing_signals": opposing_signals,
        "internal_inconsistencies": internal_inconsistencies,
        "warning_detection_quality": warning_detection_quality,
        "decision_quality": decision_quality,
        "supporting_signal_count": len(supporting_signals),
        "opposing_signal_count": len(opposing_signals),
        "internal_inconsistency_count": len(internal_inconsistencies),
    }


def expected_value_from_snapshot(snapshot: dict) -> float | None:
    expected_value = snapshot.get("expected_value")
    if isinstance(expected_value, dict):
        return safe_float(expected_value.get("expected_value_usdt"))
    return None


def analysis_warning_reasons(operation: dict) -> list[str]:
    snapshot = parse_snapshot_json(operation.get("recommendation_snapshot_json"))
    fibonacci = snapshot.get("fibonacci_context") if isinstance(snapshot.get("fibonacci_context"), dict) else {}
    zone_analysis = snapshot.get("zone_analysis") if isinstance(snapshot.get("zone_analysis"), dict) else {}
    zone_probability = snapshot.get("zone_probability_context") if isinstance(snapshot.get("zone_probability_context"), dict) else {}
    expected_value_usdt = expected_value_from_snapshot(snapshot)
    setup_grade = operation.get("recommendation_setup_grade")
    training_decision = str(operation.get("recommendation_training_decision") or "").lower()
    tp_probability = safe_float(operation.get("recommendation_tp_probability"))
    sl_probability = safe_float(operation.get("recommendation_sl_probability"))
    fibonacci_bias = str(fibonacci.get("bias") or "").lower()

    reasons = []
    if training_decision == "observar":
        reasons.append("decision previa observar")
    if setup_grade in {"D", "E"}:
        reasons.append(f"setup {setup_grade}")
    if tp_probability is not None and sl_probability is not None and tp_probability < sl_probability:
        reasons.append("probabilidad de TP inferior a SL")
    if expected_value_usdt is not None and expected_value_usdt < 0:
        reasons.append("EV negativa")
    if fibonacci_bias in {"alerta", "desfavorable"}:
        reasons.append(f"Fibonacci {fibonacci_bias}")
    zone_delta = safe_float(zone_probability.get("probability_adjustment"))
    zone_risk = safe_float(zone_probability.get("risk_score_addition"))
    if zone_delta is not None and zone_delta < 0:
        reasons.append(f"zona pendiente ajuste {zone_delta:+.3f}")
    if zone_risk is not None and zone_risk >= 0.02:
        reasons.append("zona pendiente con riesgo anadido")
    if str(zone_analysis.get("liquidity_sweep_risk") or "").lower() == "alto":
        reasons.append("riesgo alto de barrida en zona")
    return reasons


def analysis_support_reasons(operation: dict) -> list[str]:
    snapshot = parse_snapshot_json(operation.get("recommendation_snapshot_json"))
    fibonacci = snapshot.get("fibonacci_context") if isinstance(snapshot.get("fibonacci_context"), dict) else {}
    zone_analysis = snapshot.get("zone_analysis") if isinstance(snapshot.get("zone_analysis"), dict) else {}
    zone_probability = snapshot.get("zone_probability_context") if isinstance(snapshot.get("zone_probability_context"), dict) else {}
    expected_value_usdt = expected_value_from_snapshot(snapshot)
    setup_grade = operation.get("recommendation_setup_grade")
    training_decision = str(operation.get("recommendation_training_decision") or "").lower()
    tp_probability = safe_float(operation.get("recommendation_tp_probability"))
    sl_probability = safe_float(operation.get("recommendation_sl_probability"))
    fibonacci_bias = str(fibonacci.get("bias") or "").lower()

    reasons = []
    if training_decision in {"simular", "simular con ajustes"}:
        reasons.append(f"decision previa {training_decision}")
    if setup_grade in {"A", "B", "C"}:
        reasons.append(f"setup {setup_grade}")
    if tp_probability is not None and sl_probability is not None and tp_probability >= sl_probability:
        reasons.append("probabilidad de TP igual o superior a SL")
    if expected_value_usdt is not None and expected_value_usdt >= 0:
        reasons.append("EV no negativa")
    if fibonacci_bias in {"favorable", "neutral"}:
        reasons.append(f"Fibonacci {fibonacci_bias}")
    zone_delta = safe_float(zone_probability.get("probability_adjustment"))
    if zone_delta is not None and zone_delta > 0:
        reasons.append(f"zona pendiente favorable {zone_delta:+.3f}")
    if safe_float(zone_analysis.get("zone_confluence_score")) is not None and safe_float(zone_analysis.get("zone_confluence_score")) >= 65:
        reasons.append("confluencia de zona pendiente alta")
    return reasons


def build_learning_signal(
    operation: dict,
    snapshot: dict,
    plan_result: str,
    analysis_verdict: str,
    failure_type: str | None,
) -> dict:
    technical = snapshot.get("technical_rating") if isinstance(snapshot.get("technical_rating"), dict) else {}
    regime = snapshot.get("market_regime") if isinstance(snapshot.get("market_regime"), dict) else {}
    scores = snapshot.get("layered_scores") if isinstance(snapshot.get("layered_scores"), dict) else {}
    fibonacci = snapshot.get("fibonacci_context") if isinstance(snapshot.get("fibonacci_context"), dict) else {}
    entry_context = snapshot.get("entry_order_context") if isinstance(snapshot.get("entry_order_context"), dict) else {}
    zone_analysis = snapshot.get("zone_analysis") if isinstance(snapshot.get("zone_analysis"), dict) else {}
    zone_probability = snapshot.get("zone_probability_context") if isinstance(snapshot.get("zone_probability_context"), dict) else {}
    expected_value_usdt = expected_value_from_snapshot(snapshot)
    zone_learning = build_zone_learning_context(
        plan_result=plan_result,
        zone_analysis=zone_analysis,
        zone_probability=zone_probability,
        operation=operation,
    )
    category_by_verdict = {
        "analysis_supported_success": "reinforce_supported_success",
        "success_against_analysis": "investigate_underestimated_opportunity",
        "analysis_warned_risk": "reinforce_warned_risk",
        "analysis_warned_but_underweighted_risk": "investigate_underweighted_detected_risk",
        "analysis_missed_risk": "investigate_underestimated_risk",
    }
    interpretation_by_verdict = {
        "analysis_supported_success": "El resultado confirma una lectura favorable previa; util solo agregado con casos comparables.",
        "success_against_analysis": "El resultado fue positivo pese a advertencias; no refuerza automaticamente el analisis, senala posible oportunidad infravalorada.",
        "analysis_warned_risk": "El resultado negativo confirma advertencias previas; util para reforzar senales de riesgo si se repite.",
        "analysis_warned_but_underweighted_risk": "El analisis detecto riesgos, pero la recomendacion final pudo infraponderarlos; revisar sobreconfianza y acumulacion de alertas.",
        "analysis_missed_risk": "El resultado negativo ocurrio pese a apoyo del analisis; senala riesgo subestimado.",
    }
    signal_diagnostics = build_signal_diagnostics(operation, snapshot)
    return {
        "category": category_by_verdict.get(analysis_verdict, "unresolved_context"),
        "analysis_verdict": analysis_verdict,
        "plan_result": plan_result,
        "failure_type": failure_type,
        "interpretation": interpretation_by_verdict.get(
            analysis_verdict,
            "Caso no concluyente; conservar como contexto sin ajustar pesos.",
        ),
        "actionability": "aggregate_only",
        "minimum_comparable_cases": 30,
        "decision_quality": signal_diagnostics.get("decision_quality"),
        "warning_detection_quality": signal_diagnostics.get("warning_detection_quality"),
        "supporting_signal_count": signal_diagnostics.get("supporting_signal_count"),
        "opposing_signal_count": signal_diagnostics.get("opposing_signal_count"),
        "internal_inconsistency_count": signal_diagnostics.get("internal_inconsistency_count"),
        "comparable_case_key": {
            "symbol": operation.get("symbol"),
            "side": operation.get("side"),
            "time_horizon": operation.get("time_horizon") or "intraday_short",
            "setup_grade": operation.get("recommendation_setup_grade"),
            "training_decision": operation.get("recommendation_training_decision"),
            "risk_level": operation.get("recommendation_risk_level"),
            "technical_label": technical.get("label"),
            "market_regime": regime.get("name"),
            "direction_score_bucket": score_bucket(safe_float(scores.get("direction_score"))),
            "expected_value_bucket": value_bucket(expected_value_usdt),
            "fibonacci_bias": fibonacci.get("bias"),
            "fibonacci_entry_zone": fibonacci.get("entry_zone"),
            "entry_type": entry_context.get("entry_type"),
            "entry_order_type": zone_analysis.get("entry_order_type") or entry_context.get("entry_order_type"),
            "zone_reaction_bias": zone_analysis.get("reaction_bias"),
            "zone_sweep_risk": zone_analysis.get("liquidity_sweep_risk"),
            "zone_confluence_bucket": score_bucket(safe_float(zone_analysis.get("zone_confluence_score"))),
            "zone_probability_adjustment_bucket": signed_value_bucket(safe_float(zone_probability.get("probability_adjustment"))),
            "zone_learning_category": zone_learning.get("category"),
            "decision_quality": signal_diagnostics.get("decision_quality"),
            "warning_detection_quality": signal_diagnostics.get("warning_detection_quality"),
        },
    }


def build_zone_learning_context(plan_result: str, zone_analysis: dict, zone_probability: dict, operation: dict) -> dict:
    if not zone_analysis.get("available"):
        return {
            "available": False,
            "category": "not_pending_zone",
            "interpretation": "Operacion sin zona pendiente evaluable.",
        }
    zone_delta = safe_float(zone_probability.get("probability_adjustment")) or 0
    risk_addition = safe_float(zone_probability.get("risk_score_addition")) or 0
    activated = bool(operation.get("triggered_at") or operation.get("activation_evidence_json"))
    favorable_zone = zone_delta > 0 and str(zone_analysis.get("liquidity_sweep_risk") or "").lower() != "alto"
    warned_zone = zone_delta < 0 or risk_addition >= 0.02 or str(zone_analysis.get("liquidity_sweep_risk") or "").lower() == "alto"

    if not activated and plan_result in {"manual_pending_or_unclassified", "plan_unresolved"}:
        category = "pending_zone_not_activated"
        interpretation = "La orden pendiente no aporta lectura direccional suficiente; conservar para medir probabilidad de activacion."
    elif plan_result in {"plan_success", "plan_would_succeed"} and favorable_zone:
        category = "reinforce_favorable_pending_zone"
        interpretation = "Zona pendiente favorable respaldada por resultado positivo; usar solo con casos comparables."
    elif plan_result in {"plan_failure", "plan_would_fail"} and favorable_zone:
        category = "investigate_failed_favorable_pending_zone"
        interpretation = "Zona pendiente favorable fallo; revisar barrida, invalidacion, camino al TP o timing."
    elif plan_result in {"plan_failure", "plan_would_fail"} and warned_zone:
        category = "reinforce_warned_pending_zone_risk"
        interpretation = "El fallo confirma advertencias de zona pendiente; puede reforzar riesgo si se repite."
    elif plan_result in {"plan_success", "plan_would_succeed"} and warned_zone:
        category = "investigate_success_against_pending_zone_warning"
        interpretation = "El plan gano pese a advertencias de zona; no reforzar automaticamente, investigar infravaloracion."
    else:
        category = "pending_zone_context_only"
        interpretation = "Zona pendiente sin conclusion fuerte; conservar como contexto agregado."
    return {
        "available": True,
        "category": category,
        "interpretation": interpretation,
        "activated": activated,
        "entry_order_type": zone_analysis.get("entry_order_type"),
        "entry_zone_type": zone_analysis.get("entry_zone_type"),
        "reaction_bias": zone_analysis.get("reaction_bias"),
        "liquidity_sweep_risk": zone_analysis.get("liquidity_sweep_risk"),
        "zone_confluence_score": safe_float(zone_analysis.get("zone_confluence_score")),
        "activation_probability": safe_float(zone_analysis.get("activation_probability")),
        "probability_adjustment": zone_delta,
        "range_probability_adjustment": safe_float(zone_probability.get("range_probability_adjustment")),
        "risk_score_addition": risk_addition,
        "minimum_comparable_cases": 30,
    }


def signed_value_bucket(value: float | None) -> str:
    if value is None:
        return "sin_dato"
    if value > 0.003:
        return "positivo"
    if value < -0.003:
        return "negativo"
    return "neutral"


def score_bucket(value: float | None) -> str:
    if value is None:
        return "sin_dato"
    if value < 35:
        return "muy_bajo"
    if value < 45:
        return "bajo"
    if value < 55:
        return "neutral"
    if value < 65:
        return "favorable"
    return "fuerte"


def value_bucket(value: float | None) -> str:
    if value is None:
        return "sin_dato"
    if value < 0:
        return "negativa"
    if value == 0:
        return "neutral"
    return "positiva"


def classify_user_decision_quality(operation: dict, manual_trigger) -> str | None:
    close_reason = operation.get("close_reason")
    if close_reason not in {"manual", "cut_loss", "take_partial", "emotion", "invalidated"}:
        return None
    observation_result = operation.get("observation_result")
    if observation_result == "manual_protected":
        return "protected_capital"
    if observation_result in {"manual_left_profit", "manual_worse_than_plan"}:
        return "premature_or_worse_exit"
    if observation_result == "manual_better_than_plan":
        return "better_than_plan"
    if manual_trigger is None:
        return "inconclusive"
    return "pending_classification"


def classify_failure_type(operation: dict, snapshot: dict, mfe_mae: dict, plan_result: str) -> str | None:
    if plan_result not in {"plan_failure", "plan_would_fail"}:
        return None
    technical = snapshot.get("technical_rating") if isinstance(snapshot.get("technical_rating"), dict) else {}
    scores = snapshot.get("layered_scores") if isinstance(snapshot.get("layered_scores"), dict) else {}
    zone_analysis = snapshot.get("zone_analysis") if isinstance(snapshot.get("zone_analysis"), dict) else {}
    zone_probability = snapshot.get("zone_probability_context") if isinstance(snapshot.get("zone_probability_context"), dict) else {}
    rr = safe_float(snapshot.get("risk_reward_ratio"))
    direction_score = safe_float(scores.get("direction_score"))
    max_favorable_pct = mfe_mae.get("max_favorable_pct")
    if zone_analysis.get("available"):
        if str(zone_analysis.get("liquidity_sweep_risk") or "").lower() == "alto":
            return "pending_zone_liquidity_sweep"
        if (safe_float(zone_probability.get("risk_score_addition")) or 0) >= 0.02:
            return "pending_zone_risk_confirmed"
        if (safe_float(zone_analysis.get("target_path_quality")) or 100) <= 40:
            return "pending_zone_target_path_blocked"
    if technical.get("label") == "desfavorable" or (direction_score is not None and direction_score <= 40):
        return "direction_against_structure"
    if rr is not None and rr < 1.15:
        return "weak_reward_for_risk"
    if max_favorable_pct is not None and max_favorable_pct > 0.6:
        return "management_or_target_issue"
    return "unclassified_risk"


def leverage_bucket(leverage: float) -> str:
    if leverage >= 8:
        return "alto"
    if leverage >= 4:
        return "medio"
    return "bajo"


def build_primary_lesson(
    operation: dict,
    plan_result: str,
    analysis_verdict: str,
    failure_type: str | None,
    user_decision_quality: str | None,
    technical_label: str | None,
    market_regime: str | None,
) -> str:
    side = str(operation["side"]).upper()
    horizon = operation.get("time_horizon") or "sin temporalidad"
    if plan_result in {"plan_success", "plan_would_succeed"}:
        if analysis_verdict == "success_against_analysis":
            return (
                f"El plan {side} en {horizon} gano, pero contra advertencias del analisis previo. "
                f"No debe reforzar automaticamente la lectura inicial; revisar que senal infravaloro el movimiento real."
            )
        return (
            f"El plan {side} en {horizon} quedo respaldado por el resultado. "
            f"Contexto tecnico: {technical_label or 'n/d'}, regimen {market_regime or 'n/d'}."
        )
    if plan_result in {"plan_failure", "plan_would_fail"}:
        if analysis_verdict == "analysis_missed_risk":
            return (
                f"El plan {side} en {horizon} fallo pese a no estar advertido por el analisis previo. "
                f"No debe reforzar patrones favorables; revisar que riesgo fue subestimado."
            )
        if analysis_verdict == "analysis_warned_but_underweighted_risk":
            return (
                f"El plan {side} en {horizon} fallo; el analisis detecto riesgos, "
                f"pero la decision final pudo infraponderarlos. Revisar sobreconfianza, acumulacion de alertas "
                f"y coherencia entre confianza, calidad del setup y senales contrarias."
            )
        return (
            f"El plan {side} en {horizon} fallo o habria fallado. "
            f"Lectura: {analysis_verdict}; causa candidata: {failure_type or 'sin clasificar'}."
        )
    if user_decision_quality:
        return f"La decision manual queda clasificada como {user_decision_quality}; requiere mas casos comparables."
    return "Resultado no concluyente para aprendizaje; conservar como caso de contexto."


def build_learning_conclusion(operation: dict) -> dict:
    pnl = float(operation["final_pnl"] or 0)
    side = str(operation["side"]).upper()
    symbol = str(operation["symbol"]).replace("USDT", "/USDT")
    close_reason = operation.get("close_reason")
    observation_status = operation.get("observation_status")
    observation_summary = operation.get("observation_summary")
    pattern_text = build_learning_pattern_text(operation)
    snapshot = parse_snapshot_json(operation.get("recommendation_snapshot_json"))
    signal_diagnostics = build_signal_diagnostics(operation, snapshot) if snapshot else {}

    if close_reason == "take_profit":
        warnings = analysis_warning_reasons(operation)
        if warnings:
            warning_text = ", ".join(warnings)
            return {
                "outcome": "plan_success",
                "summary": (
                    f"Aprendizaje: el plan de {symbol} en {side} funciono y alcanzo TAKE PROFIT. "
                    f"Resultado: {pnl:.2f} USDT. Sin embargo, el analisis previo contenia advertencias "
                    f"({warning_text}); por tanto este caso debe guardarse como operacion ganadora contra advertencias, "
                    f"no como refuerzo automatico de todas las condiciones del analisis. {pattern_text}"
                ),
            }
        success_interpretation = (
            "Esta operacion queda registrada como caso ganador, pero no valida automaticamente "
            "todas las reglas: cada contribucion se evaluara por separado y de forma agregada. "
            if snapshot.get("new_engine_only") or snapshot.get("feature_snapshot")
            else "Esta operacion refuerza las condiciones del analisis previo como caso ganador. "
        )
        return {
            "outcome": "plan_success",
            "summary": (
                f"Aprendizaje: el plan de {symbol} en {side} funciono y alcanzo TAKE PROFIT. "
                f"Resultado: {pnl:.2f} USDT. {success_interpretation}{pattern_text}"
            ),
        }
    if close_reason == "stop_loss":
        warnings = analysis_warning_reasons(operation)
        if warnings:
            warning_text = ", ".join(warnings)
            if signal_diagnostics.get("decision_quality") == "risk_underweighted":
                supporting = signal_details_text(signal_diagnostics.get("supporting_signals", []), limit=6)
                opposing = signal_details_text(signal_diagnostics.get("opposing_signals", []), limit=8)
                inconsistencies = signal_details_text(
                    signal_diagnostics.get("internal_inconsistencies", []),
                    limit=5,
                )
                return {
                    "outcome": "plan_failure",
                    "summary": (
                        f"Resultado: {side} {symbol} fallo por STOP LOSS ({pnl:.2f} USDT). "
                        f"Lectura previa: el motor recomendo mantener/simular pese a advertencias relevantes "
                        f"({warning_text}). "
                        f"Error probable: sobreponderacion de senales favorables frente a alertas acumuladas; "
                        f"clasificar como riesgo detectado pero subponderado, no como simple refuerzo de una alerta aislada. "
                        f"Senales que apoyaban: {supporting}. "
                        f"Senales que contradecian: {opposing}. "
                        f"Incoherencias internas: {inconsistencies}. "
                        f"Aprendizaje: en patrones comparables, reducir confianza y limitar recomendacion cuando coincidan "
                        f"alertas materiales de Fibonacci, flujo/CVD, RSI, sentimiento, barreras o EV/calidad justa. "
                        f"{pattern_text}"
                    ),
                }
            return {
                "outcome": "plan_failure",
                "summary": (
                    f"Resultado: {side} {symbol} fallo por STOP LOSS ({pnl:.2f} USDT). "
                    f"Lectura previa: el analisis ya contenia advertencias ({warning_text}). "
                    f"Error probable: el riesgo estaba detectado y debe reforzarse solo agregado con casos comparables, "
                    f"sin convertir una alerta aislada en regla automatica. "
                    f"Senales que apoyaban: {signal_details_text(signal_diagnostics.get('supporting_signals', []), limit=6)}. "
                    f"Senales que contradecian: {signal_details_text(signal_diagnostics.get('opposing_signals', []), limit=8)}. "
                    f"Incoherencias internas: {signal_details_text(signal_diagnostics.get('internal_inconsistencies', []), limit=5)}. "
                    f"Aprendizaje: revisar si las advertencias se repiten en patrones equivalentes antes de ajustar pesos. "
                    f"{pattern_text}"
                ),
            }
        support = analysis_support_reasons(operation)
        support_text = f" El analisis previo lo apoyaba ({', '.join(support)})." if support else ""
        return {
            "outcome": "plan_failure",
            "summary": (
                f"Aprendizaje: el plan de {symbol} en {side} fallo y alcanzo STOP LOSS. "
                f"Resultado: {pnl:.2f} USDT.{support_text} "
                f"Este caso debe guardarse como fallo no anticipado o riesgo subestimado, "
                f"no como refuerzo de las condiciones favorables del analisis. "
                f"{pattern_text}"
            ),
        }
    if observation_status == "OBSERVATION_CLOSED" and observation_summary:
        if operation.get("observation_result") == "manual_protected":
            outcome = "manual_protected_capital"
            lesson = "El cierre manual protegió capital frente a mantener el plan."
        elif operation.get("observation_result") == "manual_left_profit":
            outcome = "manual_left_profit"
            lesson = "El cierre manual salió peor que respetar el objetivo original."
        elif operation.get("observation_result") == "manual_better_than_plan":
            outcome = "manual_better_than_plan"
            lesson = "El cierre manual superó el resultado del plan original."
        else:
            outcome = "manual_inconclusive"
            lesson = "La observación no permite decidir si cerrar fue mejor o peor que mantener el plan."
        return {
            "outcome": outcome,
            "summary": f"Aprendizaje: {lesson} {observation_summary} {pattern_text}",
        }
    return {
        "outcome": "manual_pending_observation",
        "summary": (
            f"Aprendizaje pendiente: la operacion de {symbol} en {side} fue cerrada manualmente con resultado {pnl:.2f} USDT. "
            f"Aun falta completar la observacion de 2 dias para comparar la decision del usuario contra el plan original. {pattern_text}"
        ),
    }


def build_learning_pattern_text(operation: dict) -> str:
    raw = operation.get("recommendation_snapshot_json")
    if not raw:
        return "Patron guardado: sin snapshot tecnico asociado."
    try:
        snapshot = json.loads(raw)
    except json.JSONDecodeError:
        return "Patron guardado: snapshot tecnico no legible."
    if snapshot.get("new_engine_only") or snapshot.get("feature_snapshot"):
        return build_new_engine_learning_pattern_text(operation, snapshot)
    timeframes = snapshot.get("analysis_timeframes") or {}
    technical = snapshot.get("technical_rating") or {}
    regime = snapshot.get("market_regime") or {}
    scores = snapshot.get("layered_scores") or {}
    fibonacci = snapshot.get("fibonacci_context") or {}
    entry_context = snapshot.get("entry_order_context") or {}
    zone = snapshot.get("zone_analysis") or {}
    zone_probability = snapshot.get("zone_probability_context") or {}
    pieces = [
        f"horizonte {operation.get('time_horizon') or snapshot.get('time_horizon') or 'sin definir'}",
        f"rating tecnico {technical.get('label', 'no disponible')} {technical.get('score', '--')}/100",
        f"regimen {str(regime.get('name', 'no disponible')).replace('_', ' ')}",
        f"direccion {scores.get('direction_score', '--')}/100",
        f"confianza {scores.get('confidence_score', '--')}/100",
        f"fibonacci {fibonacci.get('bias', 'n/d')} {fibonacci.get('score', '--')}/100 zona {fibonacci.get('entry_zone', 'n/d')}",
        f"derivados {timeframes.get('derivatives_period', 'n/d')}",
        f"niveles {timeframes.get('levels', 'n/d')}",
    ]
    if entry_context.get("entry_type") == "pending" or zone.get("available"):
        pieces.extend([
            f"orden {zone.get('entry_order_type') or entry_context.get('entry_order_type') or 'pendiente'}",
            f"zona {zone.get('entry_zone_type', 'n/d')} confluencia {zone.get('zone_confluence_score', '--')}/100",
            f"reaccion {zone.get('reaction_bias', 'n/d')}",
            f"barrida {zone.get('liquidity_sweep_risk', 'n/d')}",
            f"ajuste zona {zone_probability.get('probability_adjustment', 'n/d')}",
        ])
    return f"Patron guardado para aprendizaje: {', '.join(pieces)}."


def build_new_engine_learning_pattern_text(
    operation: dict,
    snapshot: dict,
) -> str:
    features = (snapshot.get("feature_snapshot") or {}).get("values") or {}
    effects = snapshot.get("m5_rule_effects") or {}
    availability = snapshot.get("availability") or {}

    def numeric(value) -> float | None:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if math.isfinite(number) else None

    def number_text(value, digits: int = 4, *, signed: bool = False) -> str:
        number = numeric(value)
        if number is None:
            return "no registrado"
        sign_prefix = "+" if signed and number > 0 else ""
        return f"{sign_prefix}{number:.{digits}f}"

    def probability_text(value) -> str:
        number = numeric(value)
        return f"{number * 100:.2f}%" if number is not None else "no registrada"

    engine_version = (
        operation.get("recommendation_engine_version")
        or (snapshot.get("source") or {}).get("probability_model")
        or ENGINE_VERSION
    )
    if str(engine_version).startswith("M6-ACTIVE-PREDICTIVE-RULES-"):
        engine_version = ENGINE_VERSION
    horizon = (
        operation.get("time_horizon")
        or snapshot.get("time_horizon")
        or "sin definir"
    )
    horizon_seconds = numeric(snapshot.get("evaluation_horizon_seconds"))
    horizon_text = (
        f"{horizon_seconds / 3600:.1f} h"
        if horizon_seconds is not None
        else "duracion no registrada"
    )
    tp_probability = operation.get("recommendation_tp_probability")
    sl_probability = operation.get("recommendation_sl_probability")
    range_probability = operation.get("recommendation_range_probability")

    predictive_effects = {
        rule_id: effect
        for rule_id, effect in effects.items()
        if isinstance(effect, dict)
        and effect.get("rule_status") == "evaluated"
        and effect.get("probability_effect")
        in {
            "fitted_competing_risk_covariate",
            "provisional_rule_contribution",
        }
    }
    provisional_impacts = []
    for rule_id, effect in predictive_effects.items():
        delta = numeric(effect.get("tp_probability_delta"))
        if delta is None:
            continue
        provisional_impacts.append(
            (
                abs(delta),
                (
                    f"{NEW_ENGINE_RULE_LABELS.get(rule_id, rule_id)} "
                    f"{delta * 100:+.2f} pp TP"
                ),
            )
        )
    provisional_impacts.sort(reverse=True)
    impact_text = (
        ", ".join(value for _, value in provisional_impacts[:5])
        if provisional_impacts
        else "sin ajustes provisionales registrados"
    )
    target_extreme = numeric(
        features.get("target_extreme_between_entry_and_tp")
    )
    target_extreme_text = (
        "si" if target_extreme == 1.0
        else "no" if target_extreme == 0.0
        else "no registrado"
    )
    volatility = numeric(features.get("volatility_percentile_60"))
    volatility_text = (
        f"{volatility * 100:.1f}%"
        if volatility is not None
        else "no registrado"
    )
    omitted_sources = []
    if not availability.get("fibonacci"):
        omitted_sources.append("Fibonacci")
    if not availability.get("liquidation_heatmap"):
        omitted_sources.append("mapa de liquidaciones")
    omitted_text = (
        ", ".join(omitted_sources) + " no participaron"
        if omitted_sources
        else "sin fuentes complementarias omitidas"
    )
    return (
        "Patron del motor probabilistico TP/SL guardado para aprendizaje: "
        f"motor {engine_version}, horizonte {horizon} ({horizon_text}), "
        f"probabilidades previas TP {probability_text(tp_probability)}, "
        f"SL {probability_text(sl_probability)}, "
        f"sin toque {probability_text(range_probability)}, "
        f"RR {number_text(snapshot.get('risk_reward_ratio'), 3)}, "
        "recorrido direccional "
        f"H {number_text(features.get('directional_path_efficiency_h'), signed=True)}, "
        f"2H {number_text(features.get('directional_path_efficiency_2h'), signed=True)}, "
        f"4H {number_text(features.get('directional_path_efficiency_4h'), signed=True)}, "
        f"percentil de volatilidad {volatility_text}, "
        f"extremo previo entre entrada y TP {target_extreme_text}, "
        f"{len(predictive_effects)} reglas predictivas evaluadas. "
        f"Mayores ajustes registrados: {impact_text}. "
        f"Fuentes complementarias: {omitted_text}."
    )


def build_observation_result(db, operation: dict) -> dict:
    trigger = None
    evidence_status = "unavailable"
    try:
        evidence = reconstruct_operation_historical_evidence(operation)
        evidence_status = str(evidence.get("status") or "unavailable")
        post_close_touch = evidence.get("first_post_close_plan_touch")
        if (
            isinstance(post_close_touch, dict)
            and post_close_touch.get("status") == "resolved"
        ):
            trigger = (
                str(post_close_touch["reason"]),
                float(post_close_touch["price"]),
                str(post_close_touch["touched_at"]),
            )
    except Exception:
        evidence_status = "fetch_failed"
    if trigger is None and evidence_status != "complete":
        ticks = db.execute(
            """
            SELECT price, captured_at
            FROM price_ticks
            WHERE operation_id = ?
              AND captured_at >= COALESCE(?, captured_at)
            ORDER BY captured_at ASC
            """,
            (operation["id"], operation["closed_at"]),
        ).fetchall()
        trigger = first_plan_trigger_after_close(
            operation,
            [row_to_dict(tick) for tick in ticks],
        )
    manual_pnl = float(operation["final_pnl"] or 0)
    close_reason = operation.get("close_reason")
    if trigger is None:
        summary = (
            "Observacion cerrada hasta el vencimiento original del analisis: "
            "no se detecto TP ni SL con evidencia concluyente. "
            "El cierre del usuario queda como decision no concluyente frente "
            f"al plan original. PnL manual: {manual_pnl:.2f} USDT. "
            f"Estado de evidencia: {evidence_status}."
        )
        return {"result": "plan_unresolved", "summary": summary}

    reason, price, captured_at = trigger
    plan_pnl = approximate_pnl(operation, price)
    if reason == "stop_loss":
        result = "manual_protected" if manual_pnl > plan_pnl else "manual_worse_than_plan"
        summary = (
            f"Observacion cerrada: el plan original habria terminado en STOP LOSS en {price:.2f} "
            f"({captured_at}). Cierre manual: {manual_pnl:.2f} USDT; plan original: {plan_pnl:.2f} USDT."
        )
    else:
        result = "manual_left_profit" if manual_pnl < plan_pnl else "manual_better_than_plan"
        summary = (
            f"Observacion cerrada: el plan original habria terminado en TAKE PROFIT en {price:.2f} "
            f"({captured_at}). Cierre manual: {manual_pnl:.2f} USDT; plan original: {plan_pnl:.2f} USDT."
        )
    if close_reason == "cut_loss" and result == "manual_protected":
        summary = f"{summary} Conclusion: el corte manual protegió capital frente a mantener la operacion."
    elif result == "manual_left_profit":
        summary = f"{summary} Conclusion: el cierre manual salio peor que respetar el objetivo."
    return {"result": result, "summary": summary}


def first_plan_trigger_after_close(operation: dict, ticks: list[dict]) -> tuple[str, float, str] | None:
    for tick in ticks:
        price = float(tick["price"])
        reason = triggered_exit_reason(operation, price)
        if reason:
            return reason, triggered_exit_price(operation, reason), str(tick["captured_at"])
    return None


def triggered_exit_from_market_path(
    operation: dict,
    current_price: float,
    market_klines: list[list] | None = None,
    *,
    end_time_ms: int | None = None,
    allow_current_price: bool = True,
) -> tuple[str, float, str, dict] | None:
    if market_klines is None:
        start_time_ms = operation_start_time_ms(operation)
        scan_end_ms = end_time_ms or int(datetime.now(timezone.utc).timestamp() * 1000)
        market_klines = get_operation_klines_1m(operation["symbol"], start_time_ms, scan_end_ms)
    return triggered_exit_from_market_klines(
        operation,
        current_price,
        market_klines,
        end_time_ms=end_time_ms,
        allow_current_price=allow_current_price,
    )


def triggered_exit_from_market_klines(
    operation: dict,
    current_price: float,
    market_klines: list[list],
    *,
    end_time_ms: int | None = None,
    allow_current_price: bool = True,
) -> tuple[str, float, str, dict] | None:
    operation_started_ms = operation_start_time_ms(operation)
    latest_complete_ms = operation_started_ms - 1
    for kline in market_klines:
        open_time_ms = int(kline[0])
        if open_time_ms < operation_started_ms:
            continue
        close_time_ms = int(kline[6])
        if end_time_ms is not None and close_time_ms > end_time_ms:
            continue
        latest_complete_ms = max(latest_complete_ms, close_time_ms)
        open_time = iso_from_ms(open_time_ms)
        high = float(kline[2])
        low = float(kline[3])
        reason = triggered_exit_reason_from_range(operation, low, high)
        if reason:
            trade_trigger = triggered_exit_from_trades(
                operation,
                open_time_ms,
                close_time_ms,
            )
            if trade_trigger:
                return trade_trigger
            return reason, triggered_exit_price(operation, reason), open_time, build_exit_evidence(
                operation,
                reason,
                "binance_usdm_futures_1m_kline",
                open_time,
                {
                    "open": float(kline[1]),
                    "high": high,
                    "low": low,
                    "close": float(kline[4]),
                    "volume": float(kline[5]),
                    "open_time": open_time,
                    "close_time": iso_from_ms(close_time_ms),
                },
            )

    if end_time_ms is not None:
        partial_start_ms = max(operation_started_ms, latest_complete_ms + 1)
        if partial_start_ms <= end_time_ms:
            partial_trigger = triggered_exit_from_trades(
                operation,
                partial_start_ms,
                end_time_ms,
            )
            if partial_trigger:
                return partial_trigger

    immediate_reason = (
        triggered_exit_reason(operation, current_price)
        if allow_current_price
        else None
    )
    if immediate_reason:
        return immediate_reason, triggered_exit_price(operation, immediate_reason), "precio_actual", build_exit_evidence(
            operation,
            immediate_reason,
            "binance_usdm_futures_ticker",
            "precio_actual",
            {"price": current_price},
        )
    return None


def triggered_entry_from_market_path(
    operation: dict,
    current_price: float,
    market_klines: list[list] | None = None,
) -> tuple[float, str, dict] | None:
    current_trigger = triggered_entry_from_current_price(operation, current_price)
    if current_trigger:
        return current_trigger
    if market_klines is None:
        end_time_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        start_time_ms = int(
            operation.get("_pending_scan_start_ms")
            or max(
                timestamp_ms_from_operation_creation(operation),
                end_time_ms - MAX_PENDING_ENTRY_BACKFILL_MINUTES * ONE_MINUTE_MS,
            )
        )
        market_klines = get_operation_klines_1m(
            operation["symbol"],
            start_time_ms,
            end_time_ms,
            max_pages=MAX_PENDING_ENTRY_KLINE_PAGES,
        )
    return triggered_entry_from_market_klines(operation, market_klines)


def triggered_entry_from_market_klines(
    operation: dict,
    market_klines: list[list],
) -> tuple[float, str, dict] | None:
    entry_price = float(operation.get("requested_entry") or operation["entry"])
    operation_created_ms = timestamp_ms_from_operation_creation(operation)
    for kline in market_klines:
        if int(kline[0]) < operation_created_ms:
            continue
        open_time = iso_from_ms(int(kline[0]))
        high = float(kline[2])
        low = float(kline[3])
        if triggered_entry_condition_from_range(operation, low, high):
            trade_trigger = triggered_entry_from_trades(
                operation,
                int(kline[0]),
                int(kline[6]),
            )
            if trade_trigger:
                return trade_trigger
            return entry_price, open_time, build_activation_evidence(
                operation,
                "binance_usdm_futures_1m_kline",
                open_time,
                {
                    "open": float(kline[1]),
                    "high": high,
                    "low": low,
                    "close": float(kline[4]),
                    "volume": float(kline[5]),
                    "open_time": open_time,
                    "close_time": iso_from_ms(int(kline[6])),
                },
            )
    return None


def triggered_entry_from_trades(
    operation: dict,
    start_time_ms: int,
    end_time_ms: int,
) -> tuple[float, str, dict] | None:
    next_start = start_time_ms
    entry_price = float(operation.get("requested_entry") or operation["entry"])
    for _ in range(MAX_EXIT_TRADE_PAGES):
        trades = market_data.get_agg_trades(
            operation["symbol"],
            1000,
            start_time_ms=next_start,
            end_time_ms=end_time_ms,
        )
        if not trades:
            break
        for trade in trades:
            observed_price = float(trade.get("p", 0))
            if not triggered_entry_condition(operation, observed_price):
                continue
            trigger_time = iso_from_ms(int(trade.get("T", start_time_ms)))
            return entry_price, trigger_time, build_activation_evidence(
                operation,
                "binance_usdm_futures_agg_trade",
                trigger_time,
                {
                    "price": observed_price,
                    "trade_time": trigger_time,
                    "quantity": float(trade.get("q", 0)),
                },
            )
        last_trade_time = int(trades[-1].get("T", next_start))
        next_start = last_trade_time + 1
        if next_start > end_time_ms or len(trades) < 1000:
            break
    return None


def triggered_entry_from_current_price(operation: dict, current_price: float) -> tuple[float, str, dict] | None:
    if not triggered_entry_condition(operation, current_price):
        return None
    entry_price = float(operation.get("requested_entry") or operation["entry"])
    trigger_time = datetime.now(timezone.utc).isoformat()
    return entry_price, trigger_time, build_activation_evidence(
        operation,
        "binance_usdm_futures_ticker",
        trigger_time,
        {"price": current_price},
    )


def pending_entry_scan_start_ms(db, operation: dict) -> int:
    created_ms = timestamp_ms_from_operation_creation(operation)
    row = db.execute(
        """
        SELECT captured_at
        FROM price_ticks
        WHERE operation_id = ?
        ORDER BY captured_at DESC
        LIMIT 1
        """,
        (operation["id"],),
    ).fetchone()
    if row is None or row["captured_at"] is None:
        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        return max(created_ms, now_ms - MAX_PENDING_ENTRY_BACKFILL_MINUTES * ONE_MINUTE_MS)
    tick_ms = timestamp_ms_from_trigger_time(str(row["captured_at"]))
    if tick_ms is None:
        return created_ms
    return max(created_ms, tick_ms - ONE_MINUTE_MS)


def get_operation_klines_1m(
    symbol: str,
    start_time_ms: int,
    end_time_ms: int,
    max_pages: int = MAX_EXIT_KLINE_PAGES,
) -> list[list]:
    klines: list[list] = []
    next_start = start_time_ms
    for _ in range(max_pages):
        batch = market_data.get_klines(
            symbol,
            "1m",
            1000,
            start_time_ms=next_start,
            end_time_ms=end_time_ms,
        )
        if not batch:
            break
        klines.extend(batch)
        last_open_time = int(batch[-1][0])
        next_start = last_open_time + ONE_MINUTE_MS
        if next_start > end_time_ms or len(batch) < 1000:
            break
    return klines


def triggered_exit_from_trades(operation: dict, start_time_ms: int, end_time_ms: int) -> tuple[str, float, str, dict] | None:
    next_start = start_time_ms
    for _ in range(MAX_EXIT_TRADE_PAGES):
        trades = market_data.get_agg_trades(
            operation["symbol"],
            1000,
            start_time_ms=next_start,
            end_time_ms=end_time_ms,
        )
        if not trades:
            break
        for trade in trades:
            price = float(trade.get("p", 0))
            reason = triggered_exit_reason(operation, price)
            if reason:
                trigger_time = iso_from_ms(int(trade.get("T", start_time_ms)))
                return reason, triggered_exit_price(operation, reason), trigger_time, build_exit_evidence(
                    operation,
                    reason,
                    "binance_usdm_futures_agg_trade",
                    trigger_time,
                    {
                        "price": price,
                        "trade_time": trigger_time,
                        "quantity": float(trade.get("q", 0)),
                    },
                )
        last_trade_time = int(trades[-1].get("T", next_start))
        next_start = last_trade_time + 1
        if next_start > end_time_ms or len(trades) < 1000:
            break
    return None


def last_trade_price_in_window(
    symbol: str,
    start_time_ms: int,
    end_time_ms: int,
    *,
    fallback: float,
) -> float:
    next_start = start_time_ms
    last_price = float(fallback)
    for _ in range(MAX_EXIT_TRADE_PAGES):
        trades = market_data.get_agg_trades(
            symbol,
            1000,
            start_time_ms=next_start,
            end_time_ms=end_time_ms,
        )
        if not trades:
            break
        last_price = finite_price(trades[-1].get("p"), last_price)
        last_trade_time = int(trades[-1].get("T", next_start))
        next_start = last_trade_time + 1
        if next_start > end_time_ms or len(trades) < 1000:
            break
    return last_price


def build_exit_evidence(operation: dict, reason: str, source: str, trigger_time: str, market_data_payload: dict) -> dict:
    level = triggered_exit_price(operation, reason)
    return {
        "source": source,
        "symbol": operation["symbol"],
        "side": operation["side"],
        "reason": reason,
        "trigger_time": trigger_time,
        "level": level,
        "entry": float(operation["entry"]),
        "stop_loss": float(operation["stop_loss"]),
        "take_profit": float(operation["take_profit"]),
        "market_data": market_data_payload,
    }


def build_activation_evidence(operation: dict, source: str, trigger_time: str, market_data_payload: dict) -> dict:
    entry_price = float(operation.get("requested_entry") or operation["entry"])
    return {
        "source": source,
        "symbol": operation["symbol"],
        "side": operation["side"],
        "trigger_time": trigger_time,
        "entry_type": operation.get("entry_type") or "pending",
        "entry_order_type": operation.get("entry_order_type"),
        "trigger_condition": operation.get("trigger_condition"),
        "requested_entry": entry_price,
        "stop_loss": float(operation["stop_loss"]),
        "take_profit": float(operation["take_profit"]),
        "market_data": market_data_payload,
    }


def iso_from_ms(timestamp_ms: int) -> str:
    return datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc).isoformat()


def operation_start_time_ms(operation: dict) -> int:
    raw_started_at = operation.get("started_at") or operation.get("created_at")
    started_at = datetime.fromisoformat(str(raw_started_at).replace(" ", "T"))
    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=timezone.utc)
    return int(started_at.timestamp() * 1000)


def timestamp_ms_from_operation_creation(operation: dict) -> int:
    raw_created_at = operation.get("created_at") or operation.get("started_at")
    created_at = datetime.fromisoformat(str(raw_created_at).replace(" ", "T"))
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return int(created_at.timestamp() * 1000)


def operation_age_minutes(operation: dict) -> float:
    return (datetime.now(timezone.utc).timestamp() * 1000 - operation_start_time_ms(operation)) / 60000


def triggered_exit_price(operation: dict, reason: str) -> float:
    if reason == "stop_loss":
        return float(operation["stop_loss"])
    return float(operation["take_profit"])


def triggered_exit_reason(operation: dict, price_value: float) -> str | None:
    side = operation["side"]
    stop_loss = float(operation["stop_loss"])
    take_profit = float(operation["take_profit"])
    if side == "long":
        if price_value <= stop_loss:
            return "stop_loss"
        if price_value >= take_profit:
            return "take_profit"
    else:
        if price_value >= stop_loss:
            return "stop_loss"
        if price_value <= take_profit:
            return "take_profit"
    return None


def triggered_exit_reason_from_range(operation: dict, low: float, high: float) -> str | None:
    side = operation["side"]
    stop_loss = float(operation["stop_loss"])
    take_profit = float(operation["take_profit"])
    if side == "long":
        hit_stop = low <= stop_loss
        hit_target = high >= take_profit
    else:
        hit_stop = high >= stop_loss
        hit_target = low <= take_profit
    if hit_stop and hit_target:
        return "stop_loss"
    if hit_stop:
        return "stop_loss"
    if hit_target:
        return "take_profit"
    return None


def triggered_entry_condition(operation: dict, price_value: float) -> bool:
    entry_price = float(operation.get("requested_entry") or operation["entry"])
    if operation.get("trigger_condition") == "price_gte":
        return price_value >= entry_price
    return price_value <= entry_price


def triggered_entry_condition_from_range(operation: dict, low: float, high: float) -> bool:
    entry_price = float(operation.get("requested_entry") or operation["entry"])
    if operation.get("trigger_condition") == "price_gte":
        return high >= entry_price
    return low <= entry_price


def range_hits_both_exits(operation: dict, low: float, high: float) -> bool:
    side = operation["side"]
    stop_loss = float(operation["stop_loss"])
    take_profit = float(operation["take_profit"])
    if side == "long":
        return low <= stop_loss and high >= take_profit
    return high >= stop_loss and low <= take_profit


@app.get("/api/assets/top")
def top_assets(
    limit: int = 100,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    current_user(session_token)  # external market call; not used before login
    capped_limit = min(max(limit, 10), 250)
    return {"assets": market_data.get_top_crypto_assets(capped_limit)}


@app.get("/api/market/snapshot")
def market_snapshot(symbol: str = "BTCUSDT") -> dict:
    quote = require_fresh_worker_market_price(symbol)
    return data_engine.build_market_snapshot(
        symbol,
        current_price=float(quote["price"]),
    )


def analyze_ficha_only(user: dict, proposal, entry_type: str) -> dict:
    """Motor v2 only (14 d): decision sheet, σ, 28 d trend, history and portfolio. The lab.4 engine is not called and
    nothing is written to recommendations, so its learning never sees these analyses."""
    hours = DECISION_SHEET_HOURS.get(proposal.time_horizon, 24.0)
    now_ms = int(time.time() * 1000)
    try:
        sigma_block = ficha_sigma.block(proposal.symbol.upper(), proposal.side, proposal.entry, proposal.stop_loss,
                                        proposal.take_profit, hours, now_ms)
    except Exception as exc:
        sigma_block = {"available": False, "reason": type(exc).__name__}
    funding = {}
    try:
        snap = market_data.get_funding_snapshot(proposal.symbol.upper()) or {}
        if snap.get("lastFundingRate") not in (None, ""):
            funding = {"last_settled_funding_rate": float(snap["lastFundingRate"])}
    except Exception:
        funding = {}
    with connect() as db:
        sheet = build_decision_sheet(
            side=proposal.side, entry=proposal.entry, stop=proposal.stop_loss, take=proposal.take_profit,
            time_horizon=proposal.time_horizon, capital=training_capital(db, int(user["id"])),
            margin=proposal.margin, leverage=proposal.leverage, entry_type=entry_type, analysis=funding,
            sigma=sigma_block,
        )
        try:
            sheet.update(ficha_contexto.build(
                db, int(user["id"]),
                dict(symbol=proposal.symbol, side=proposal.side, time_horizon=proposal.time_horizon,
                     entry=proposal.entry, stop_loss=proposal.stop_loss),
                sheet, now_ms))
        except Exception as exc:
            logger.warning("ficha_contexto failed: %s", type(exc).__name__)
    return {
        "recommendation_id": None,
        "ficha_only": True,
        "analysis_type": "pre_trade",
        "engine_family": "ficha_v2",
        "engine_version": "ficha-v2-14d",
        "symbol": proposal.symbol.upper(),
        "side": proposal.side,
        "time_horizon": proposal.time_horizon,
        "ficha_beta": sheet,
    }


@app.post("/api/analyze")
def analyze(payload: TradePayload, session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    entry_type = payload.entry_type.lower()
    trigger_condition = payload.trigger_condition if entry_type == "pending" else None
    side = payload.side.lower()
    validate_entry_order(entry_type, trigger_condition)
    if side not in {"long", "short"}:
        raise HTTPException(status_code=400, detail="Direccion no valida")
    pending_order_type = entry_order_type(side, trigger_condition)
    if entry_type == "pending" and pending_order_type != "limit_pullback":
        raise HTTPException(
            status_code=400,
            detail=(
                "El motor LIMIT actual admite ordenes de retroceso: LONG "
                "por debajo del mercado o SHORT por encima del mercado."
            ),
        )
    proposal = TradeProposal(
        symbol=payload.symbol.upper(),
        side=side,
        time_horizon=payload.time_horizon,
        entry=payload.entry,
        margin=payload.margin,
        leverage=payload.leverage,
        stop_loss=payload.stop_loss,
        take_profit=payload.take_profit,
        entry_type=entry_type,
        trigger_condition=trigger_condition,
        entry_order_type=pending_order_type,
    )
    if proposal.time_horizon not in VALID_TIME_HORIZONS:
        raise HTTPException(status_code=400, detail="Marco temporal no valido")
    validate_trade_plan(proposal.side, proposal.entry, proposal.stop_loss, proposal.take_profit)
    if proposal.time_horizon in FICHA_ONLY_HORIZONS:
        if entry_type == "pending":
            raise HTTPException(status_code=400, detail="A 14 días solo se admite entrada a mercado")
        return analyze_ficha_only(user, proposal, entry_type)
    analysis_started_at = time.perf_counter()
    try:
        result = (
            analyze_limit_trade(
                proposal,
                price_loader=worker_market_price_loader,
                context_loader=liquidation_data.get_liquidation_context,
                order_book_observation_loader=worker_order_book_observation_snapshot,
                positioning_observation_loader=market_data.collect_positioning_observation,
            )
            if entry_type == "pending"
            else analyze_trade(
                proposal,
                context_loader=liquidation_data.get_liquidation_context,
                context_market_price=float(proposal.entry),
                order_book_observation_loader=worker_order_book_observation_snapshot,
                positioning_observation_loader=market_data.collect_positioning_observation,
            )
        )
    except LimitProductionAnalysisError as exc:
        record_failed_analysis_attempt(
            user_id=int(user["id"]),
            proposal=proposal,
            entry_type=entry_type,
            started_at=analysis_started_at,
            outcome="blocked",
            error_code=str(exc.code or "limit_analysis_blocked"),
        )
        logger.exception(
            "LIMIT analysis engine blocked the request: %s",
            exc.code,
        )
        raise HTTPException(
            status_code=exc.status_code,
            detail={
                "code": exc.code,
                "message": (
                    "El motor LIMIT no pudo completar el analisis de dos "
                    "etapas con datos fiables."
                ),
                "details": exc.details,
            },
        ) from exc
    except NewEngineAnalysisError as exc:
        record_failed_analysis_attempt(
            user_id=int(user["id"]),
            proposal=proposal,
            entry_type=entry_type,
            started_at=analysis_started_at,
            outcome="blocked",
            error_code=str(exc.code or "analysis_blocked"),
        )
        logger.exception(
            "New analysis engine blocked the request: %s",
            exc.code,
        )
        raise HTTPException(
            status_code=503,
            detail=new_engine_error_detail(exc, proposal.symbol),
        ) from exc
    except Exception as exc:
        record_failed_analysis_attempt(
            user_id=int(user["id"]),
            proposal=proposal,
            entry_type=entry_type,
            started_at=analysis_started_at,
            outcome="failed",
            error_code=type(exc).__name__,
        )
        raise
    entry_context = {
        "entry_type": entry_type,
        "trigger_condition": trigger_condition,
        "entry_order_type": entry_order_type(proposal.side, trigger_condition),
        "requested_entry": proposal.entry,
        "activation_rule": (
            "activate_when_price_reaches_or_exceeds_entry"
            if trigger_condition == "price_gte"
            else "activate_when_price_reaches_or_falls_below_entry"
            if trigger_condition == "price_lte"
            else "market_entry_at_current_price"
        ),
    }
    result["entry_order_context"] = entry_context
    result.setdefault("snapshot", {})["entry_order_context"] = entry_context
    version_contract = result_version_contract(result, current_version_contract())
    version_contract["served_engine_family"] = result.get(
        "engine_family",
        "tp_sl_competing_risks",
    )
    version_contract["served_engine_version"] = result.get(
        "engine_version",
        ENGINE_VERSION,
    )
    result["version_contract"] = version_contract
    result["snapshot"]["version_contract"] = version_contract
    result["data_contract"] = build_data_contract(pre_trade_features=result["snapshot"])
    try:  # motor v2: sigma distances and validated 24 h touch (informative; never blocks the analysis)
        sigma_block = ficha_sigma.block(
            proposal.symbol.upper(), proposal.side, proposal.entry, proposal.stop_loss, proposal.take_profit,
            DECISION_SHEET_HOURS.get(proposal.time_horizon, 24.0), int(time.time() * 1000),
        )
    except Exception as exc:
        sigma_block = {"available": False, "reason": type(exc).__name__}
    with connect() as db:
        result["ficha_beta"] = build_decision_sheet(
            side=proposal.side, entry=proposal.entry, stop=proposal.stop_loss, take=proposal.take_profit,
            time_horizon=proposal.time_horizon, capital=training_capital(db, int(user["id"])),
            margin=proposal.margin, leverage=proposal.leverage, entry_type=entry_type, analysis=result,
            sigma=sigma_block,
        )
        try:  # motor v2: own history (M8), portfolio (CORR-1), FOMC/CPI events; informative only
            result["ficha_beta"].update(ficha_contexto.build(db, int(user["id"]), dict(symbol=proposal.symbol, side=proposal.side, time_horizon=proposal.time_horizon, entry=proposal.entry, stop_loss=proposal.stop_loss), result["ficha_beta"], int(time.time() * 1000)))
        except Exception as exc:
            logger.warning("ficha_contexto failed: %s", type(exc).__name__)
        compact_expired_unselected_analyses(db)
        cursor = db.execute(
            """
            INSERT INTO recommendations (
                operation_id, user_id, analysis_type, symbol, side,
                tp_probability, sl_probability, range_probability, risk_level,
                setup_grade, confidence, training_decision, time_horizon, parameter_advice_json,
                reasons_json, alerts_json, snapshot_json, analysis_json, engine_version,
                app_version, scoring_version, learning_schema_version, data_source_version,
                data_contract_version
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                None,
                user["id"],
                result["analysis_type"],
                proposal.symbol,
                proposal.side,
                result["tp_probability"],
                result["sl_probability"],
                result["range_probability"],
                result["risk_level"],
                result["setup_grade"],
                result["confidence"],
                result["training_decision"],
                proposal.time_horizon,
                json.dumps(result["parameter_advice"]),
                json.dumps(result["reasons"]),
                json.dumps(result["alerts"]),
                json.dumps(result["snapshot"]),
                json.dumps(result),
                result.get("engine_version", ENGINE_VERSION),
                APP_VERSION,
                result.get("scoring_version", SCORING_VERSION),
                LEARNING_SCHEMA_VERSION,
                DATA_SOURCE_VERSION,
                DATA_CONTRACT_VERSION,
            ),
        )
        recommendation_id = int(cursor.lastrowid)
        insert_analysis_attempt(
            db,
            user_id=int(user["id"]),
            proposal=proposal,
            entry_type=entry_type,
            outcome="completed",
            duration_ms=round((time.perf_counter() - analysis_started_at) * 1000),
            engine_version=result.get("engine_version", ENGINE_VERSION),
            recommendation_id=recommendation_id,
        )
    return {"recommendation_id": recommendation_id, **result}


def _observation_operation(db, operation_id: int, user_id: int) -> dict:
    operation = row_to_dict(
        db.execute(
            "SELECT * FROM operations WHERE id = ? AND user_id = ?",
            (int(operation_id), int(user_id)),
        ).fetchone()
    )
    if operation is None:
        raise HTTPException(status_code=404, detail="Operacion no encontrada")
    return operation


def require_observation_operator(user: dict) -> None:
    username = str(user.get("username") or "").strip().lower()
    if username != OBSERVATION_OPERATOR_USERNAME:
        raise HTTPException(
            status_code=403,
            detail="Seguimiento observacional reservado a MauricioMC",
        )


def _opening_recommendation_id(db, operation_id: int) -> int | None:
    row = db.execute(
        """
        SELECT id
        FROM recommendations
        WHERE operation_id = ? AND analysis_type IN ('pre_trade', 'pre_trade_limit')
        ORDER BY created_at ASC, id ASC
        LIMIT 1
        """,
        (int(operation_id),),
    ).fetchone()
    return int(row["id"]) if row else None


def compact_observation_analysis_payload(result: dict) -> dict:
    """Keep the exact learning snapshot once, without duplicating UI payloads."""
    return {
        "analysis_type": OBSERVATION_ANALYSIS_TYPE,
        "storage_profile": OBSERVATION_STORAGE_PROFILE,
        "snapshot_location": "recommendations.snapshot_json",
        "tp_probability": result.get("tp_probability"),
        "sl_probability": result.get("sl_probability"),
        "range_probability": result.get("range_probability"),
        "risk_level": result.get("risk_level"),
        "setup_grade": result.get("setup_grade"),
        "confidence": result.get("confidence"),
        "training_decision": result.get("training_decision"),
        "engine_version": result.get("engine_version", ENGINE_VERSION),
        "observation_context": result.get("observation_context") or {},
        "version_contract": result.get("version_contract") or {},
    }


@app.post("/api/operations/{operation_id}/observation-session")
def start_operation_observation_session(
    operation_id: int,
    payload: ObservationSessionPayload | None = None,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    user = current_user(session_token)
    require_observation_operator(user)
    try:
        interval = observation_interval_minutes(
            payload.planned_interval_minutes if payload is not None else 20
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "observation_interval_invalid",
                "message": (
                    "El intervalo debe ser 5, 10, 15, 20, 30, 40 o 60 minutos."
                ),
                "allowed_minutes": list(OBSERVATION_INTERVAL_CHOICES),
            },
        ) from exc
    with connect() as db:
        operation = _observation_operation(db, operation_id, int(user["id"]))
        if operation["status"] != "OPEN":
            raise HTTPException(
                status_code=409,
                detail="Solo se puede iniciar la observacion sobre una operacion abierta",
            )
        if str(operation.get("time_horizon")) in FICHA_ONLY_HORIZONS:
            raise HTTPException(status_code=409, detail="El seguimiento con el motor anterior no está disponible a 14 días")
        session = create_or_get_observation_session(
            db,
            operation=operation,
            opening_recommendation_id=_opening_recommendation_id(db, operation_id),
            capture_mode="live",
            evidence_quality="exact",
            planned_interval_minutes=interval,
            status="active",
            evidence_source="application_live_observation",
            summary={
                "purpose": "unified_predictive_and_exit_learning",
                "predictive_contract": "same_production_analysis_engine",
                "checkpoint_schedule": "automatic_worker_cadence",
                "terminal_conditions": [
                    "take_profit",
                    "stop_loss",
                    "manual_close",
                ],
                "contract_version": OBSERVATION_CONTRACT_VERSION,
            },
        )
        if int(session["planned_interval_minutes"]) != interval:
            session = update_active_observation_interval(
                db,
                operation_id=operation_id,
                user_id=int(user["id"]),
                planned_interval_minutes=interval,
            )
        return observation_session_report(db, int(session["operation_id"]))


@app.patch("/api/operations/{operation_id}/observation-session")
def change_operation_observation_interval(
    operation_id: int,
    payload: ObservationSessionPayload,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    user = current_user(session_token)
    require_observation_operator(user)
    try:
        interval = observation_interval_minutes(payload.planned_interval_minutes)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "observation_interval_invalid",
                "message": (
                    "El intervalo debe ser 5, 10, 15, 20, 30, 40 o 60 minutos."
                ),
                "allowed_minutes": list(OBSERVATION_INTERVAL_CHOICES),
            },
        ) from exc
    with connect() as db:
        operation = _observation_operation(db, operation_id, int(user["id"]))
        if operation["status"] != "OPEN":
            raise HTTPException(
                status_code=409,
                detail="La observacion ya ha finalizado con la operacion",
            )
        try:
            update_active_observation_interval(
                db,
                operation_id=operation_id,
                user_id=int(user["id"]),
                planned_interval_minutes=interval,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=409,
                detail="No existe una observacion activa para esta operacion",
            ) from exc
        return observation_session_report(db, operation_id)


@app.get("/api/operations/{operation_id}/observation-session")
def get_operation_observation_session(
    operation_id: int,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    user = current_user(session_token)
    require_observation_operator(user)
    with connect() as db:
        _observation_operation(db, operation_id, int(user["id"]))
        report = observation_session_report(db, operation_id)
    return {"operation_id": operation_id, "session": report}


@app.post("/api/operations/{operation_id}/observation-session/action")
def change_operation_observation_state(
    operation_id: int,
    payload: ObservationSessionActionPayload,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    user = current_user(session_token)
    require_observation_operator(user)
    action = str(payload.action or "").strip().lower()
    if action not in {"pause", "resume", "stop"}:
        raise HTTPException(
            status_code=400,
            detail="Accion observacional no valida",
        )
    with connect() as db:
        _observation_operation(db, operation_id, int(user["id"]))
        try:
            transition_observation_session(
                db,
                operation_id=operation_id,
                user_id=int(user["id"]),
                action=action,
                note=payload.note,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "El estado actual no permite esa accion observacional",
                    "code": str(exc),
                },
            ) from exc
        return observation_session_report(db, operation_id)


@app.get("/api/operations/{operation_id}/observation-rule-evolution")
def get_operation_observation_rule_evolution(
    operation_id: int,
    rule_id: str | None = None,
    stage: str | None = None,
    metric: str | None = None,
    compare: bool = False,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    """Explicit owner audit, not a polling endpoint or a new trading engine."""
    from observation_evolution_store import (
        stored_report, persisted_status, report_view, historical_comparison,
        load_episode,
    )
    from observation_numeric_evolution import build_evolution

    user = current_user(session_token)
    require_observation_operator(user)
    with connect() as db:
        operation = _observation_operation(db, operation_id, int(user["id"]))
        report = stored_report(db, operation_id)
        status = persisted_status(db, operation_id)
        if report is None:
            # Live/on-demand reports are ephemeral. They never force a control
            # or persist predictions using a future outcome.
            try:
                source, session, rows = load_episode(db, operation_id)
                report = build_evolution(
                    source, rows, interval_minutes=session["planned_interval_minutes"] or 20,
                    include_points=bool(rule_id),
                )
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
        result = report_view(report, rule_id=rule_id, stage=stage, metric=metric)
        result["persistence"] = status
        result["operation_status"] = operation["status"]
        if compare and report.get("status") != "blocked":
            result["historical_comparison"] = historical_comparison(db, report)
        return result


@app.post("/api/operations/{operation_id}/observation-rule-evolution/repair")
def repair_operation_observation_rule_evolution(
    operation_id: int,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    """Explicit owner repair of a derived result; checkpoint facts stay immutable."""
    from observation_evolution_store import persisted_status, load_episode, persist_evolution
    user = current_user(session_token)
    require_observation_operator(user)
    with connect() as db:
        operation = _observation_operation(db, operation_id, int(user['id']))
        if operation['status'] != 'CLOSED':
            raise HTTPException(status_code=409, detail='numeric_evolution_closed_operation_required')
        status = persisted_status(db, operation_id)
        if status.get('status') == 'complete':
            return {**status, 'reused':True, 'production_effect':'none'}
        try:
            source, session, rows = load_episode(db, operation_id)
            result = persist_evolution(db, source, rows,
                interval_minutes=session['planned_interval_minutes'] or 20)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {**result, 'operation_id':operation_id, 'checkpoint_writes':0, 'production_effect':'none'}


@app.get("/api/operations/{operation_id}/observation-monitor")
def get_operation_observation_monitor(
    operation_id: int,
    limit: int = 120,
    before_checkpoint_number: int | None = None,
    after_checkpoint_number: int | None = None,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    user = current_user(session_token)
    require_observation_operator(user)
    with connect() as db:
        _observation_operation(db, operation_id, int(user["id"]))
        report = observation_monitor_report(
            db,
            operation_id,
            checkpoint_limit=limit,
            before_checkpoint_number=before_checkpoint_number,
            after_checkpoint_number=after_checkpoint_number,
        )
    return {"operation_id": operation_id, "monitor": report}


def record_operation_observation_checkpoint(
    operation_id: int,
    *,
    expected_user_id: int | None = None,
    trigger_source: str = "automatic_worker_schedule",
) -> dict:
    if trigger_source not in {"automatic_worker_schedule", "manual_api"}:
        raise ValueError("observation_trigger_source_invalid")
    with connect() as db:
        session = row_to_dict(
            db.execute(
                """
                SELECT *
                FROM operation_observation_sessions
                WHERE operation_id = ? AND status = 'active'
                LIMIT 1
                """,
                (operation_id,),
            ).fetchone()
        )
        if session is None:
            raise HTTPException(
                status_code=409,
                detail="Activa primero la observacion de esta operacion",
            )
        session_user_id = int(session["user_id"])
        if expected_user_id is not None and session_user_id != int(expected_user_id):
            raise HTTPException(status_code=404, detail="Operacion no encontrada")
        operation = _observation_operation(db, operation_id, session_user_id)
        if operation["status"] != "OPEN":
            raise HTTPException(
                status_code=409,
                detail="La operacion debe seguir abierta para registrar un control exacto",
            )
        if str(operation.get("time_horizon")) in FICHA_ONLY_HORIZONS:
            raise HTTPException(status_code=409, detail="El seguimiento con el motor anterior no está disponible a 14 días")
        original_expiry = operation_evaluation_expires_at(db, operation)

    quote = require_fresh_worker_market_price(str(operation["symbol"]))
    market_price = float(quote["price"])
    if triggered_exit_reason(operation, market_price):
        raise HTTPException(
            status_code=409,
            detail=(
                "El precio ya ha alcanzado una barrera del plan; espera a que "
                "el worker sincronice el cierre"
            ),
        )
    proposal = TradeProposal(
        symbol=str(operation["symbol"]).upper(),
        side=str(operation["side"]).lower(),
        time_horizon=str(operation["time_horizon"]),
        entry=market_price,
        margin=float(operation["margin"]),
        leverage=float(operation["leverage"]),
        stop_loss=float(operation["stop_loss"]),
        take_profit=float(operation["take_profit"]),
        entry_type="market",
        trigger_condition=None,
        entry_order_type=None,
    )
    validate_trade_plan(
        proposal.side,
        proposal.entry,
        proposal.stop_loss,
        proposal.take_profit,
    )
    analysis_started_at = time.perf_counter()
    try:
        result = analyze_trade(
            proposal,
            context_loader=liquidation_data.get_liquidation_context,
            context_market_price=market_price,
            order_book_observation_loader=worker_order_book_observation_snapshot,
            positioning_observation_loader=market_data.collect_positioning_observation,
        )
    except NewEngineAnalysisError as exc:
        record_failed_analysis_attempt(
            user_id=session_user_id,
            proposal=proposal,
            entry_type="market",
            started_at=analysis_started_at,
            outcome="blocked",
            error_code=str(exc.code or "observation_analysis_blocked"),
        )
        raise HTTPException(
            status_code=503,
            detail=new_engine_error_detail(exc, proposal.symbol),
        ) from exc

    observed_at = str(
        result.get("snapshot", {}).get("analysis_at")
        or datetime.now(timezone.utc).isoformat()
    )
    remaining_seconds = max(
        int(
            (
                original_expiry
                - datetime.fromisoformat(observed_at.replace("Z", "+00:00"))
            ).total_seconds()
        ),
        0,
    )
    unrealized_pnl = approximate_pnl(operation, market_price)
    entry_context = {
        "entry_type": "market",
        "trigger_condition": None,
        "entry_order_type": None,
        "requested_entry": market_price,
        "activation_rule": "observation_counterfactual_entry_at_current_price",
    }
    observation_context = {
        "contract_version": OBSERVATION_CONTRACT_VERSION,
        "analysis_origin": OBSERVATION_ANALYSIS_TYPE,
        "checkpoint_trigger": trigger_source,
        "source_operation_id": int(operation_id),
        "source_session_id": int(session["id"]),
        "opening_recommendation_id": session.get("opening_recommendation_id"),
        "real_operation_entry": float(operation["entry"]),
        "real_operation_started_at": operation.get("started_at"),
        "real_operation_expiry_at": original_expiry.isoformat(),
        "real_operation_remaining_seconds": remaining_seconds,
        "real_operation_unrealized_pnl": unrealized_pnl,
        "predictive_case_contract": (
            "fresh_entry_same_side_same_tp_sl_full_selected_horizon"
        ),
        "exit_learning_contract": "separate_manual_review",
        "production_effect": "none",
    }
    result["analysis_type"] = OBSERVATION_ANALYSIS_TYPE
    result["entry_order_context"] = entry_context
    result["observation_context"] = observation_context
    result.setdefault("snapshot", {})["entry_order_context"] = entry_context
    result["snapshot"]["observation_context"] = observation_context
    version_contract = result_version_contract(result, current_version_contract())
    version_contract["served_engine_family"] = result.get(
        "engine_family", "tp_sl_competing_risks"
    )
    version_contract["served_engine_version"] = result.get(
        "engine_version", ENGINE_VERSION
    )
    result["version_contract"] = version_contract
    result["snapshot"]["version_contract"] = version_contract
    result["data_contract"] = build_data_contract(
        pre_trade_features=result["snapshot"]
    )

    with connect() as db:
        current_operation = _observation_operation(
            db, operation_id, session_user_id
        )
        if current_operation["status"] != "OPEN":
            raise HTTPException(
                status_code=409,
                detail="La operacion se cerro mientras se realizaba el control",
            )
        current_session = row_to_dict(
            db.execute(
                """
                SELECT * FROM operation_observation_sessions
                WHERE id = ? AND operation_id = ? AND status = 'active'
                LIMIT 1
                """,
                (int(session["id"]), operation_id),
            ).fetchone()
        )
        if current_session is None:
            raise HTTPException(
                status_code=409,
                detail="La sesion de observacion ya no esta activa",
            )
        cursor = db.execute(
            """
            INSERT INTO recommendations (
                operation_id, user_id, analysis_type, symbol, side,
                tp_probability, sl_probability, range_probability, risk_level,
                setup_grade, confidence, training_decision, time_horizon,
                parameter_advice_json, reasons_json, alerts_json, snapshot_json,
                analysis_json, engine_version, app_version, scoring_version,
                learning_schema_version, data_source_version, data_contract_version
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                None,
                session_user_id,
                OBSERVATION_ANALYSIS_TYPE,
                proposal.symbol,
                proposal.side,
                result["tp_probability"],
                result["sl_probability"],
                result["range_probability"],
                result["risk_level"],
                result["setup_grade"],
                result["confidence"],
                result["training_decision"],
                proposal.time_horizon,
                json.dumps(result["parameter_advice"]),
                json.dumps(result["reasons"]),
                json.dumps(result["alerts"]),
                json.dumps(
                    compact_observation_snapshot(result["snapshot"]),
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
                json.dumps(compact_observation_analysis_payload(result)),
                result.get("engine_version", ENGINE_VERSION),
                APP_VERSION,
                result.get("scoring_version", SCORING_VERSION),
                LEARNING_SCHEMA_VERSION,
                DATA_SOURCE_VERSION,
                DATA_CONTRACT_VERSION,
            ),
        )
        recommendation_id = int(cursor.lastrowid)
        prior_rows = db.execute(
            """
            SELECT checkpoint.*, NULL AS snapshot_json,
                   recommendation.engine_version
            FROM operation_observation_checkpoints AS checkpoint
            LEFT JOIN recommendations AS recommendation
              ON recommendation.id = checkpoint.recommendation_id
            WHERE checkpoint.session_id = ?
            ORDER BY checkpoint.checkpoint_number DESC
            LIMIT 8
            """,
            (int(current_session["id"]),),
        ).fetchall()
        prior_views = [
            observation_checkpoint_view(dict(row))
            for row in reversed(prior_rows)
        ]
        current_checkpoint_number = int(
            current_session.get("next_checkpoint_number") or 1
        )
        monitor_rule_signals = observation_rule_signals(
            result.get("snapshot", {})
        )
        analysis_horizon_seconds = int(
            result.get("snapshot", {}).get("evaluation_horizon_seconds")
            or APP_HORIZON_SECONDS[proposal.time_horizon]
        )
        current_view = {
            "engine_version": result.get("engine_version", ENGINE_VERSION),
            "checkpoint_code": f"{operation_id}o{current_checkpoint_number}",
            "tp_probability": float(result["tp_probability"]),
            "sl_probability": float(result["sl_probability"]),
            "range_probability": float(result["range_probability"]),
            "unrealized_pnl": unrealized_pnl,
            "remaining_seconds": remaining_seconds,
            "analysis_horizon_seconds": analysis_horizon_seconds,
            "rule_signals": monitor_rule_signals,
        }
        closure_advisory = observation_closure_advisory(
            [*prior_views, current_view],
            terminal_pnl={
                "tp": approximate_pnl(
                    current_operation,
                    float(current_operation["take_profit"]),
                ),
                "sl": approximate_pnl(
                    current_operation,
                    float(current_operation["stop_loss"]),
                ),
            },
        )
        checkpoint_decision = {
            "close_candidate": "close",
            "protect_candidate": "protect",
            "watch": "watch",
            "hold": "hold",
            "waiting": "unreviewed",
        }.get(str(closure_advisory.get("level")), "unreviewed")
        checkpoint = persist_observation_checkpoint(
            db,
            session_id=int(current_session["id"]),
            operation_id=operation_id,
            recommendation_id=recommendation_id,
            observed_at=observed_at,
            market_price=market_price,
            unrealized_pnl=unrealized_pnl,
            remaining_seconds=remaining_seconds,
            tp_probability=float(result["tp_probability"]),
            sl_probability=float(result["sl_probability"]),
            range_probability=float(result["range_probability"]),
            decision=checkpoint_decision,
            decision_candidate=(
                closure_advisory.get("level") in {"close_candidate", "protect_candidate"}
            ),
            contract_quality="exact",
            evidence_source="application_live_observation",
            context={
                "analysis_origin": OBSERVATION_ANALYSIS_TYPE,
                "checkpoint_trigger": trigger_source,
                "opening_recommendation_id": current_session.get(
                    "opening_recommendation_id"
                ),
                "engine_version": result.get("engine_version", ENGINE_VERSION),
                "scoring_version": result.get("scoring_version", SCORING_VERSION),
                "market_price_source": quote.get("source"),
                "market_price_captured_at": quote.get("captured_at"),
                "original_plan": {
                    "entry": float(current_operation["entry"]),
                    "take_profit": float(current_operation["take_profit"]),
                    "stop_loss": float(current_operation["stop_loss"]),
                    "time_horizon": current_operation["time_horizon"],
                },
                "prediction_evaluation": (
                    "recommendation_counterfactual_evaluations"
                ),
                "exit_evaluation": "operation_exit_counterfactuals",
                "closure_advisory": {
                    "level": closure_advisory.get("level"),
                    "label": closure_advisory.get("label"),
                    "reason_count": len(closure_advisory.get("reasons") or []),
                    "method": "persistent_multi_signal_observation_only",
                    "production_effect": "none",
                },
            },
        )
        insert_analysis_attempt(
            db,
            user_id=session_user_id,
            proposal=proposal,
            entry_type="market",
            outcome="completed",
            duration_ms=round(
                (time.perf_counter() - analysis_started_at) * 1000
            ),
            engine_version=result.get("engine_version", ENGINE_VERSION),
            recommendation_id=recommendation_id,
        )
        report = observation_session_report(db, operation_id)
    return {
        "checkpoint": checkpoint,
        "session": report,
        "recommendation_id": recommendation_id,
        **result,
    }


@app.post("/api/operations/{operation_id}/observation-checkpoints")
def analyze_operation_observation_checkpoint(
    operation_id: int,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    """Run an immediate control; the UI uses the automatic worker schedule."""
    user = current_user(session_token)
    require_observation_operator(user)
    return record_operation_observation_checkpoint(
        operation_id,
        expected_user_id=int(user["id"]),
        trigger_source="manual_api",
    )


@app.get("/api/learning/predictive-inventory")
def predictive_learning_inventory(
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    user = current_user(session_token)
    require_observation_operator(user)
    with connect() as db:
        return unified_predictive_inventory(db)


@app.get("/api/bots/scan-audit")
def bot_scan_audit(
    start_at: datetime,
    end_at: datetime,
    participant: str = "auto_intraday_wide",
    before_id: int | None = None,
    limit: int = 6,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> Response:
    user = current_user(session_token)
    require_observation_operator(user)
    from autonomous_contest import POLICY_BY_CODE
    from autonomous_scan_audit import scan_audit_report
    if participant not in POLICY_BY_CODE:
        raise HTTPException(status_code=400, detail="Bot no valido")
    try:
        with connect() as db:
            report = scan_audit_report(
                db, participant_code=participant, start_at=start_at, end_at=end_at,
                before_id=before_id, limit=limit,
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return Response(
        content=json.dumps(report, default=str, ensure_ascii=False, allow_nan=False),
        media_type="application/json",
        headers={"Cache-Control": "private, no-store"},
    )


@app.post("/api/operations")
def create_operation(payload: CreateOperationPayload, session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    side = payload.side.lower()
    mode = payload.mode.lower()
    entry_type = payload.entry_type.lower()
    trigger_condition = payload.trigger_condition if entry_type == "pending" else None
    if side not in {"long", "short"}:
        raise HTTPException(status_code=400, detail="Direccion no valida")
    if payload.time_horizon not in VALID_TIME_HORIZONS:
        raise HTTPException(status_code=400, detail="Marco temporal no valido")
    validate_entry_order(entry_type, trigger_condition)
    validate_trade_plan(side, payload.entry, payload.stop_loss, payload.take_profit)
    validate_stop_before_liquidation(payload.entry, payload.stop_loss, payload.leverage)
    if mode not in VALID_OPERATION_MODES:
        raise HTTPException(status_code=400, detail="Modo de operacion no valido")
    requested_entry = float(payload.entry)
    execution_entry = requested_entry
    started_at = None
    if entry_type == "market":
        execution_entry, started_at = resolve_market_execution_price(
            payload.symbol,
            side,
            payload.stop_loss,
            payload.take_profit,
        )
    with connect() as db:
        recommendation = None
        season_id = None
        if mode == "contest":
            season = ensure_current_contest_season(db)
            season_id = int(season["id"])
            if get_contest_entry(db, int(user["id"]), season_id) is None:
                raise HTTPException(status_code=409, detail="Primero inicia tu participacion en el concurso mensual")
        if mode == "training":
            ensure_training_wallet_funded(
                db,
                int(user["id"]),
                note="Recarga automatica de entrenamiento antes de abrir una nueva operacion.",
            )
        portfolio = sync_user_cash_balance(db, int(user["id"]))
        active_count = db.execute(
            "SELECT COUNT(*) AS count FROM operations WHERE user_id = ? AND mode = ? AND status IN ('OPEN', 'PENDING_ENTRY')",
            (user["id"], mode),
        ).fetchone()["count"]
        if active_count >= 2:
            raise HTTPException(status_code=409, detail="Maximo 2 operaciones activas o pendientes por usuario en este modo")
        cash_balance = float(portfolio[mode]["cash_balance"])
        if payload.margin > cash_balance:
            raise HTTPException(status_code=400, detail="Saldo ficticio insuficiente para bloquear ese margen")
        if payload.recommendation_id is not None:
            # LIMIT previews have their own two-stage contract and analysis type.
            # Do not accept an observation or a market preview for a pending order.
            expected_analysis_type = "pre_trade_limit" if entry_type == "pending" else "pre_trade"
            recommendation = row_to_dict(db.execute(
                """
                SELECT id, symbol, side, time_horizon, analysis_json
                FROM recommendations
                WHERE id = ?
                  AND user_id = ?
                  AND operation_id IS NULL
                  AND analysis_type = ?
                """,
                (payload.recommendation_id, user["id"], expected_analysis_type),
            ).fetchone())
            if recommendation is None:
                raise HTTPException(status_code=400, detail="Analisis previo no valido para esta operacion")
            validate_recommendation_matches_operation(recommendation, payload, entry_type, trigger_condition)
        cursor = db.execute(
            """
            INSERT INTO operations (
                user_id, symbol, side, time_horizon, entry, margin, leverage, stop_loss, take_profit,
                status, started_at, mode, contest_season_id, entry_type, requested_entry, trigger_condition, entry_order_type,
                auto_close
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user["id"],
                payload.symbol.upper(),
                side,
                payload.time_horizon,
                execution_entry,
                payload.margin,
                payload.leverage,
                payload.stop_loss,
                payload.take_profit,
                "PENDING_ENTRY" if entry_type == "pending" else "OPEN",
                started_at,
                mode,
                season_id,
                entry_type,
                requested_entry,
                trigger_condition,
                entry_order_type(side, trigger_condition),
                1 if (payload.auto_close or entry_type == "pending") else 0,
            ),
        )
        operation_id = int(cursor.lastrowid)
        if entry_type == "market":
            db.execute(
                """
                INSERT INTO price_ticks (operation_id, symbol, price, source, captured_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    operation_id,
                    payload.symbol.upper(),
                    execution_entry,
                    "market_entry_binance_usdm_futures",
                    started_at,
                ),
            )
        if payload.recommendation_id is not None:
            db.execute(
                "UPDATE recommendations SET operation_id = ? WHERE id = ? AND user_id = ?",
                (operation_id, payload.recommendation_id, user["id"]),
            )
        if entry_type == "pending":
            if recommendation is None:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "La orden LIMIT necesita su analisis previo de dos "
                        "etapas."
                    ),
                )
            try:
                persist_selected_limit_placement(
                    db,
                    recommendation,
                    operation_id=operation_id,
                )
            except LimitLearningPersistenceError as exc:
                status_code = (
                    409
                    if str(exc) == "daily_selected_case_cap_reached"
                    else 500
                )
                raise HTTPException(
                    status_code=status_code,
                    detail={
                        "code": str(exc),
                        "message": (
                            "No se pudo registrar de forma compacta el caso "
                            "LIMIT seleccionado. La operacion no se ha creado."
                        ),
                    },
                ) from exc
        # Compute balance-after locally without re-syncing the whole portfolio:
        # we already validated cash_balance above and now reserve `payload.margin`.
        balance_after = round(cash_balance - float(payload.margin), 4)
        record_wallet_event(
            db,
            user_id=int(user["id"]),
            mode=mode,
            event_type="margin_reserved",
            amount=-float(payload.margin),
            balance_after=balance_after,
            operation_id=operation_id,
            contest_season_id=season_id,
            note="Margen bloqueado al crear orden pendiente." if entry_type == "pending" else "Margen bloqueado al iniciar operacion simulada.",
        )
    return {
        "id": operation_id,
        "status": "PENDING_ENTRY" if entry_type == "pending" else "OPEN",
        "entry": execution_entry,
        "requested_entry": requested_entry,
        "started_at": started_at,
    }


@app.get("/api/operations")
def list_operations(session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    with connect() as db:
        rows = db.execute(
            f"""
            SELECT {OPERATION_LIST_COLUMNS}
            FROM operations
            WHERE user_id = ?
            ORDER BY created_at DESC
            """,
            (user["id"],),
        ).fetchall()
        operations = [row_to_dict(row) for row in rows]
        for operation in operations:
            operation["exit_evidence"] = parse_exit_evidence(
                operation.pop("exit_evidence_json", None)
            )
            operation["activation_evidence"] = parse_exit_evidence(
                operation.pop("activation_evidence_json", None)
            )
            operation["recommendation"] = None
            operation["recommendation_detail_loaded"] = True
            operation["limit_lifecycle"] = {}
            operation["ticks"] = []

        if operations:
            op_ids = [op["id"] for op in operations]
            placeholders = ",".join(["?"] * len(op_ids))

            # Batch fetch latest recommendation per operation (1 query instead of N).
            rec_rows = db.execute(
                f"""
                SELECT DISTINCT ON (operation_id) {RECOMMENDATION_SUMMARY_COLUMNS}
                FROM recommendations
                WHERE user_id = ? AND operation_id IN ({placeholders})
                ORDER BY operation_id, created_at DESC, id DESC
                """,
                (user["id"], *op_ids),
            ).fetchall()
            rec_by_op = {row_to_dict(r)["operation_id"]: row_to_dict(r) for r in rec_rows}

            for op in operations:
                rec = rec_by_op.get(op["id"])
                if rec:
                    op["recommendation"] = format_recommendation_summary(rec)
                    op["recommendation_detail_loaded"] = False
    return {"operations": operations}


@app.get("/api/operations/{operation_id}/analysis")
def operation_analysis_detail(
    operation_id: int,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    """Load the one full analysis the user explicitly selected."""
    user = current_user(session_token)
    with connect() as db:
        operation = row_to_dict(
            db.execute(
                f"""
                SELECT {OPERATION_LIST_COLUMNS}
                FROM operations
                WHERE id = ? AND user_id = ?
                LIMIT 1
                """,
                (operation_id, user["id"]),
            ).fetchone()
        )
        if operation is None:
            raise HTTPException(status_code=404, detail="Operacion no encontrada")
        recommendation = row_to_dict(
            db.execute(
                f"""
                SELECT {RECOMMENDATION_DETAIL_COLUMNS}
                FROM recommendations
                WHERE operation_id = ? AND user_id = ?
                ORDER BY created_at DESC, id DESC
                LIMIT 1
                """,
                (operation_id, user["id"]),
            ).fetchone()
        )
        formatted = (
            format_recommendation(recommendation, operation)
            if recommendation
            else None
        )
        lifecycle: dict[str, dict] = {}
        if operation.get("entry_order_type") == "limit_pullback":
            rows = db.execute(
                """
                SELECT snapshot_type, event_at, learning_label, payload_json
                FROM limit_learning_snapshots
                WHERE operation_id = ?
                  AND snapshot_type IN ('activation', 'closure')
                ORDER BY event_at
                """,
                (operation_id,),
            ).fetchall()
            for raw_row in rows:
                item = row_to_dict(raw_row)
                payload = parse_exit_evidence(item.get("payload_json")) or {}
                payload["event_at"] = item.get("event_at")
                payload["learning_label"] = item.get("learning_label")
                lifecycle[str(item["snapshot_type"])] = payload
            if formatted and "activation" in lifecycle:
                formatted["activation_reanalysis"] = lifecycle["activation"]
    return {
        "operation_id": operation_id,
        "recommendation": formatted,
        "limit_lifecycle": lifecycle,
    }


def parse_operation_status_snapshot_ids(raw_ids: str | None) -> list[int]:
    operation_ids: list[int] = []
    for raw_value in (raw_ids or "").split(","):
        value = raw_value.strip()
        if not value:
            continue
        if not value.isdigit() or int(value) <= 0:
            raise HTTPException(status_code=400, detail="Identificadores de operacion no validos")
        operation_id = int(value)
        if operation_id not in operation_ids:
            operation_ids.append(operation_id)
        if len(operation_ids) > OPERATION_STATUS_SNAPSHOT_MAX_IDS:
            raise HTTPException(status_code=400, detail="Demasiadas operaciones para sincronizar")
    return operation_ids


def contest_operation_revision(db, season_id: int) -> dict:
    """Return a compact fingerprint for operation changes in one contest."""
    row = db.execute(
        """
        SELECT
            COUNT(*) AS operation_count,
            COALESCE(MAX(id), 0) AS max_operation_id,
            COALESCE(SUM(CASE WHEN status = 'OPEN' THEN 1 ELSE 0 END), 0) AS open_count,
            COALESCE(SUM(CASE WHEN status = 'PENDING_ENTRY' THEN 1 ELSE 0 END), 0) AS pending_count,
            COALESCE(SUM(CASE WHEN status = 'CLOSED' THEN 1 ELSE 0 END), 0) AS closed_count,
            MAX(created_at) AS last_created_at,
            MAX(triggered_at) AS last_triggered_at,
            MAX(closed_at) AS last_closed_at
        FROM operations
        WHERE mode = 'contest'
          AND contest_season_id = ?
        """,
        (int(season_id),),
    ).fetchone()
    revision = row_to_dict(row) or {}

    def revision_timestamp(value) -> str:
        if isinstance(value, datetime):
            return value.isoformat()
        return str(value or "")

    return {
        "season_id": int(season_id),
        "operation_count": int(revision.get("operation_count") or 0),
        "max_operation_id": int(revision.get("max_operation_id") or 0),
        "open_count": int(revision.get("open_count") or 0),
        "pending_count": int(revision.get("pending_count") or 0),
        "closed_count": int(revision.get("closed_count") or 0),
        "last_created_at": revision_timestamp(revision.get("last_created_at")),
        "last_triggered_at": revision_timestamp(revision.get("last_triggered_at")),
        "last_closed_at": revision_timestamp(revision.get("last_closed_at")),
    }


@app.get("/api/operations/status-snapshot")
def operation_status_snapshot(
    response: Response,
    ids: str = "",
    contest_season_id: int | None = None,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    """Return lifecycle fields only; this endpoint never advances operations."""
    response.headers["Cache-Control"] = "no-store"
    user = current_user(session_token)
    operation_ids = parse_operation_status_snapshot_ids(ids)
    if contest_season_id is not None and contest_season_id <= 0:
        raise HTTPException(status_code=400, detail="Concurso no valido")
    requested_clause = ""
    params: list[int] = [int(user["id"])]
    if operation_ids:
        placeholders = ",".join(["?"] * len(operation_ids))
        requested_clause = f" OR id IN ({placeholders})"
        params.extend(operation_ids)

    with connect() as db:
        rows = db.execute(
            f"""
            SELECT
                id,
                status,
                entry,
                triggered_at,
                trigger_price,
                closed_at,
                close_price,
                close_reason,
                final_pnl,
                observation_status,
                observation_until
            FROM operations
            WHERE user_id = ?
              AND (status IN ('OPEN', 'PENDING_ENTRY'){requested_clause})
            ORDER BY id DESC
            """,
            tuple(params),
        ).fetchall()
        contest_revision = (
            contest_operation_revision(db, contest_season_id)
            if contest_season_id is not None
            else None
        )
    return {
        "operations": [row_to_dict(row) for row in rows],
        "contest_operation_revision": contest_revision,
    }


@app.get("/api/operations/{operation_id}/ticks")
def operation_ticks(
    operation_id: int,
    limit: int = 240,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    user = current_user(session_token)
    safe_limit = min(max(int(limit or 120), 20), 240)
    with connect() as db:
        operation = db.execute(
            "SELECT * FROM operations WHERE id = ? AND user_id = ?",
            (operation_id, user["id"]),
        ).fetchone()
        if operation is None:
            raise HTTPException(status_code=404, detail="Operacion no encontrada")
        rows = db.execute(
            """
            SELECT price, source, captured_at
            FROM (
                SELECT price, source, captured_at,
                       ROW_NUMBER() OVER (ORDER BY captured_at DESC) AS rn
                FROM price_ticks
                WHERE operation_id = ?
            ) ranked
            WHERE rn <= ?
            ORDER BY captured_at ASC
            """,
            (operation_id, safe_limit),
        ).fetchall()
    return {
        "operation_id": operation_id,
        "limit": safe_limit,
        "ticks": [
            {
                "price": row["price"],
                "source": row["source"],
                "captured_at": row["captured_at"],
            }
            for row in rows
        ],
    }


def parse_exit_evidence(raw: str | dict | None) -> dict | None:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return None
    return parsed if isinstance(parsed, dict) else None


def format_recommendation_summary(recommendation: dict) -> dict:
    """Return only the fields needed by operation lists and compact cards."""
    return {
        "id": recommendation["id"],
        "recommendation_id": recommendation["id"],
        "operation_id": recommendation["operation_id"],
        "analysis_type": recommendation["analysis_type"],
        "symbol": recommendation["symbol"],
        "side": recommendation["side"],
        "time_horizon": recommendation.get("time_horizon") or "intraday_short",
        "tp_probability": recommendation["tp_probability"],
        "sl_probability": recommendation["sl_probability"],
        "range_probability": recommendation["range_probability"],
        "risk_level": recommendation["risk_level"],
        "setup_grade": recommendation["setup_grade"],
        "confidence": recommendation["confidence"],
        "training_decision": recommendation["training_decision"],
        "engine_version": recommendation["engine_version"],
        "created_at": recommendation["created_at"],
        "summary_only": True,
    }


def format_recommendation(recommendation: dict | None, operation: dict | None = None) -> dict | None:
    if recommendation is None:
        return None
    analysis_json = recommendation.get("analysis_json")
    if analysis_json:
        payload = parse_exit_evidence(analysis_json)
        if payload is None:
            return None
        payload["id"] = recommendation["id"]
        payload["recommendation_id"] = recommendation["id"]
        payload["operation_id"] = recommendation["operation_id"]
        payload["time_horizon"] = recommendation.get("time_horizon") or payload.get("time_horizon") or payload.get("snapshot", {}).get("time_horizon", "intraday_short")
        payload["created_at"] = recommendation["created_at"]
        return payload
    snapshot = parse_exit_evidence(recommendation["snapshot_json"]) or {}
    payload = {
        "id": recommendation["id"],
        "recommendation_id": recommendation["id"],
        "operation_id": recommendation["operation_id"],
        "analysis_type": recommendation["analysis_type"],
        "symbol": recommendation["symbol"],
        "side": recommendation["side"],
        "time_horizon": recommendation.get("time_horizon") or snapshot.get("time_horizon", "intraday_short"),
        "tp_probability": recommendation["tp_probability"],
        "sl_probability": recommendation["sl_probability"],
        "range_probability": recommendation["range_probability"],
        "risk_level": recommendation["risk_level"],
        "setup_grade": recommendation["setup_grade"],
        "confidence": recommendation["confidence"],
        "training_decision": recommendation["training_decision"],
        "parameter_advice": json.loads(recommendation["parameter_advice_json"]),
        "reasons": json.loads(recommendation["reasons_json"]),
        "alerts": json.loads(recommendation["alerts_json"]),
        "snapshot": snapshot,
        "probability_ranges": snapshot.get("probability_ranges"),
        "expected_value": snapshot.get("expected_value"),
        "layered_scores": snapshot.get("layered_scores"),
        "market_regime": snapshot.get("market_regime"),
        "invalidation_rules": snapshot.get("invalidation_rules", []),
        "plain_summary": build_snapshot_summary(recommendation, snapshot),
        "explained_metrics": rebuild_explained_metrics_from_snapshot(snapshot, operation),
        "engine_version": recommendation["engine_version"],
        "created_at": recommendation["created_at"],
    }
    return payload


def build_snapshot_summary(recommendation: dict, snapshot: dict) -> str:
    rr_ratio = snapshot.get("risk_reward_ratio")
    risk_distance = snapshot.get("risk_distance_pct")
    reward_distance = snapshot.get("reward_distance_pct")
    setup = recommendation["setup_grade"]
    risk = recommendation["risk_level"]
    confidence = recommendation["confidence"]
    horizon = snapshot.get("time_horizon_profile", {}).get("label") or (recommendation.get("time_horizon") or "intraday_short")
    tp_probability = float(recommendation["tp_probability"])
    sl_probability = float(recommendation["sl_probability"])
    return (
            f"Lectura operativa {horizon}: setup {setup}, riesgo {risk} y confianza {confidence}. "
        f"TP estimado {tp_probability:.0%}, SL {sl_probability:.0%}. "
        f"R/R {rr_ratio:.2f}; riesgo de precio {risk_distance:.2f}% frente a recompensa {reward_distance:.2f}%."
        if rr_ratio is not None and risk_distance is not None and reward_distance is not None
        else f"Lectura operativa {horizon}: setup {setup}, riesgo {risk} y confianza {confidence}."
    )


def rebuild_explained_metrics_from_snapshot(snapshot: dict, operation: dict | None) -> list[dict]:
    if operation is None:
        return []
    try:
        proposal = TradeProposal(
            symbol=operation["symbol"],
            side=operation["side"],
            time_horizon=operation.get("time_horizon") or snapshot.get("time_horizon", "intraday_short"),
            entry=float(operation["entry"]),
            margin=float(operation["margin"]),
            leverage=float(operation["leverage"]),
            stop_loss=float(operation["stop_loss"]),
            take_profit=float(operation["take_profit"]),
        )
        return build_explained_metrics(
            timeframes=snapshot["timeframes"],
            levels=snapshot["levels"],
            tf_5m=snapshot["timeframes"]["5m"],
            tf_1h=snapshot["timeframes"]["1h"],
            order_book=snapshot["order_book"],
            trade_flow=snapshot["trade_flow"],
            ticker_24h=snapshot["ticker_24h"],
            derivatives=snapshot["derivatives"],
            sentiment=snapshot["sentiment"],
            global_market=snapshot["global_market"],
            market_breadth=snapshot.get("market_breadth", {}),
            rr_ratio=float(snapshot.get("risk_reward_ratio", 0)),
            proposal=proposal,
            horizon_profile=snapshot.get("time_horizon_profile") or time_horizon_profile(proposal.time_horizon),
            risk_distance=float(snapshot.get("risk_distance_pct", 0)),
            reward_distance=float(snapshot.get("reward_distance_pct", 0)),
        )
    except Exception:
        return []


@app.post("/api/operations/{operation_id}/close")
def close_operation(
    operation_id: int,
    payload: CloseOperationPayload,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
) -> dict:
    user = current_user(session_token)
    with connect() as db:
        row = db.execute(
            "SELECT * FROM operations WHERE id = ? AND user_id = ?",
            (operation_id, user["id"]),
        ).fetchone()
        operation = row_to_dict(row)
    if operation is None:
        raise HTTPException(status_code=404, detail="Operacion no encontrada")
    if operation["status"] != "OPEN":
        raise HTTPException(status_code=409, detail="La operacion ya esta cerrada")
    # Never trust a client-supplied price: it would let a user set any PnL.
    quote = require_fresh_worker_market_price(str(operation["symbol"]))
    close_price = float(quote["price"])
    exit_evidence = {
        "source": "worker_market_price_manual_close",
        "price": close_price,
        "captured_at": quote.get("captured_at"),
        "client_reported_price": payload.close_price,
    }
    with connect() as db:
        limit_context = load_limit_operation_context(db, operation)
        closed_at = datetime.now(timezone.utc).isoformat()
        observation_until = operation_evaluation_expires_at(
            db,
            operation,
            limit_context,
        ).isoformat()
        pnl, costs = realized_close(operation, close_price, "manual", closed_at)
        update_cursor = db.execute(
            """
            UPDATE operations
            SET status = 'CLOSED', closed_at = ?, close_price = ?, close_reason = ?,
                final_pnl = ?, observation_until = ?, observation_status = 'OBSERVING',
                post_emotion = ?, plan_followed = ?, closing_note = ?,
                learning_outcome = NULL, learning_summary = NULL, exit_evidence_json = ?,
                gross_pnl = ?, fee_pnl = ?, funding_pnl = ?, cost_model_version = ?, cost_details_json = ?
            WHERE id = ? AND user_id = ? AND status = 'OPEN'
            """,
            (
                closed_at,
                close_price,
                payload.close_reason,
                pnl,
                observation_until,
                payload.post_emotion,
                payload.plan_followed,
                payload.closing_note,
                json.dumps(exit_evidence, ensure_ascii=True),
                *cost_columns(costs),
                operation_id,
                user["id"],
            ),
        )
        if update_cursor.rowcount == 0:
            raise HTTPException(status_code=409, detail="La operacion ya esta cerrada")
        persist_limit_closure_event(
            db,
            operation,
            limit_context,
            closed_at=closed_at,
            terminal_event=LifecycleEvent.MANUAL_CLOSE.value,
            evidence_source="user_manual_close",
            close_price=close_price,
            pnl=pnl,
        )
        portfolio = sync_user_cash_balance(db, int(user["id"]))
        mode = operation.get("mode") or "training"
        record_wallet_event(
            db,
            user_id=int(user["id"]),
            mode=mode,
            event_type="operation_closed_manual",
            amount=float(pnl),
            balance_after=float(portfolio[mode]["cash_balance"]),
            operation_id=operation_id,
            contest_season_id=operation.get("contest_season_id"),
            note=payload.close_reason,
        )
    return {
        "id": operation_id,
        "status": "CLOSED",
        "final_pnl": pnl,
        "learning_observation_until": observation_until,
    }


@app.post("/api/operations/{operation_id}/cancel")
def cancel_pending_operation(operation_id: int, session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE)) -> dict:
    user = current_user(session_token)
    with connect() as db:
        operation = row_to_dict(db.execute(
            "SELECT * FROM operations WHERE id = ? AND user_id = ?",
            (operation_id, user["id"]),
        ).fetchone())
        if operation is None:
            raise HTTPException(status_code=404, detail="Operacion no encontrada")
        if operation.get("status") != "PENDING_ENTRY":
            raise HTTPException(status_code=400, detail="Solo se pueden cancelar ordenes pendientes")
        limit_context = load_limit_operation_context(db, operation)
        closed_at = datetime.now(timezone.utc).isoformat()
        terminal_status = "CLOSED" if limit_context is not None else "CANCELLED"
        update_cursor = db.execute(
            """
            UPDATE operations
            SET status = ?,
                closed_at = ?,
                close_reason = 'pending_cancelled',
                final_pnl = 0
            WHERE id = ? AND user_id = ? AND status = 'PENDING_ENTRY'
            """,
            (terminal_status, closed_at, operation_id, user["id"]),
        )
        if update_cursor.rowcount == 0:
            raise HTTPException(status_code=400, detail="Solo se pueden cancelar ordenes pendientes")
        persist_limit_closure_event(
            db,
            operation,
            limit_context,
            closed_at=closed_at,
            terminal_event=LifecycleEvent.PENDING_CANCELLED.value,
            evidence_source="user_pending_cancel",
            close_price=None,
            pnl=0.0,
        )
        portfolio = sync_user_cash_balance(db, int(user["id"]))
        mode = operation.get("mode") or "training"
        record_wallet_event(
            db,
            user_id=int(user["id"]),
            mode=mode,
            event_type="pending_entry_cancelled",
            amount=float(operation.get("margin") or 0),
            balance_after=float(portfolio[mode]["cash_balance"]),
            operation_id=operation_id,
            contest_season_id=operation.get("contest_season_id"),
            note="Margen liberado al cancelar orden pendiente.",
        )
    return {"id": operation_id, "status": terminal_status, "final_pnl": 0}


def _funding_history_loader(symbol: str, start_ms: int, end_ms: int) -> list:
    return market_data.get_funding_history(symbol, limit=1000, start_time_ms=start_ms, end_time_ms=end_ms)


def _iso_to_ms(value) -> int | None:
    try:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return int(moment.timestamp() * 1000)


def realized_close(operation: dict, close_price: float, close_reason: str | None, closed_at, *, funding_loader=None) -> tuple[float, dict]:
    """Net realized PnL (fees + funding) for every real close; gross kept in the cost record."""
    try:
        start_ms = operation_start_time_ms(operation)
    except (KeyError, TypeError, ValueError):
        start_ms = None  # no reliable start: fees still apply, funding recorded as 'no_window'
    costs = realized_costs(
        operation,
        close_price,
        close_reason,
        start_ms=start_ms,
        end_ms=_iso_to_ms(closed_at),
        funding_loader=_funding_history_loader if funding_loader is None else funding_loader,
    )
    return float(costs["net_pnl"]), costs


def cost_columns(costs: dict) -> tuple:
    return (
        costs["gross_pnl"],
        round(-(costs["fee_entry"] + costs["fee_exit"]), 4),
        costs["funding_pnl"],
        costs["cost_model_version"],
        json.dumps(costs, ensure_ascii=True, sort_keys=True),
    )


LIQUIDATION_LOSS_FRACTION = 0.995  # approximate: a real exchange liquidates before 100 % of margin


def validate_stop_before_liquidation(entry: float, stop_loss: float, leverage: float) -> None:
    """Reject plans whose SL loss would exceed the posted margin (no liquidation is simulated)."""
    loss_fraction_of_margin = abs(float(entry) - float(stop_loss)) / float(entry) * float(leverage)
    if loss_fraction_of_margin >= LIQUIDATION_LOSS_FRACTION:
        raise HTTPException(
            status_code=400,
            detail=(
                "El stop loss queda mas alla del precio de liquidacion aproximado para ese "
                "apalancamiento. Acerca el SL o reduce el apalancamiento."
            ),
        )


def approximate_pnl(operation: dict, close_price: float) -> float:
    entry = float(operation["entry"])
    margin = float(operation["margin"])
    leverage = float(operation["leverage"])
    raw_variation = (close_price - entry) / entry
    if operation["side"] == "short":
        raw_variation *= -1
    return round(margin * leverage * raw_variation, 4)


def get_portfolio(user_id: int) -> dict:
    with connect() as db:
        return sync_user_cash_balance(db, user_id)


def reconcile_all_user_cash_balances() -> None:
    with connect() as db:
        user_ids = [int(row["id"]) for row in db.execute("SELECT id FROM users").fetchall()]
        for user_id in user_ids:
            sync_user_cash_balance(db, user_id)
        reconcile_all_contest_entry_balances(db)
        refresh_closed_contest_results(db)


def sync_user_cash_balance(db, user_id: int) -> dict:
    ensure_training_wallet_funded(
        db,
        user_id,
        note="Recarga automatica de entrenamiento por saldo agotado.",
    )
    portfolio = calculate_portfolio_from_db(db, user_id)
    db.execute(
        "UPDATE users SET cash_balance = ? WHERE id = ?",
        (portfolio["training"]["cash_balance"], user_id),
    )
    contest = portfolio.get("contest")
    if contest and contest.get("entry_id"):
        db.execute(
            "UPDATE contest_entries SET cash_balance = ? WHERE id = ?",
            (contest["cash_balance"], contest["entry_id"]),
        )
    return portfolio


def ensure_training_wallet_funded(
    db,
    user_id: int,
    note: str = "Recarga automatica de entrenamiento.",
) -> int:
    user = db.execute("SELECT starting_balance FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    starting_balance = float(user["starting_balance"])
    portfolio = calculate_mode_portfolio(db, user_id, "training", starting_balance, None)
    cash_balance = float(portfolio["cash_balance"])
    recharge_count = 0
    while cash_balance < 0.01:
        starting_balance = round(starting_balance + TRAINING_RECHARGE_AMOUNT, 4)
        recharge_count += 1
        portfolio = calculate_mode_portfolio(db, user_id, "training", starting_balance, None)
        cash_balance = float(portfolio["cash_balance"])
        db.execute(
            "UPDATE users SET starting_balance = ?, cash_balance = ? WHERE id = ?",
            (starting_balance, cash_balance, user_id),
        )
        record_wallet_event(
            db,
            user_id=user_id,
            mode="training",
            event_type="training_recharge",
            amount=TRAINING_RECHARGE_AMOUNT,
            balance_after=cash_balance,
            note=note,
        )
    return recharge_count


def reconcile_all_contest_entry_balances(db) -> None:
    entries = db.execute("SELECT id, season_id, user_id, starting_balance FROM contest_entries").fetchall()
    for entry in entries:
        portfolio = calculate_mode_portfolio(
            db,
            int(entry["user_id"]),
            "contest",
            float(entry["starting_balance"]),
            int(entry["season_id"]),
        )
        db.execute(
            "UPDATE contest_entries SET cash_balance = ? WHERE id = ?",
            (portfolio["cash_balance"], entry["id"]),
        )


def refresh_closed_contest_results(db) -> None:
    rows = db.execute("SELECT * FROM contest_seasons WHERE status = 'CLOSED' ORDER BY ends_at ASC").fetchall()
    for row in rows:
        season = row_to_dict(row)
        leaderboard = contest_leaderboard(db, int(season["id"]))
        winner = leaderboard[0] if leaderboard else {}
        db.execute(
            """
            UPDATE contest_seasons
            SET winner_user_id = ?,
                winner_username = ?,
                winner_equity = ?,
                winner_pnl = ?,
                final_leaderboard_json = ?
            WHERE id = ?
            """,
            (
                winner.get("user_id"),
                winner.get("username"),
                winner.get("estimated_equity"),
                winner.get("pnl_accumulated"),
                json.dumps(leaderboard, ensure_ascii=True),
                season["id"],
            ),
        )


def training_capital(db, user_id: int) -> float:
    """Read-only training equity (without unrealized PnL) for the decision sheet; 1,000 if unknown."""
    try:
        user = db.execute("SELECT starting_balance FROM users WHERE id = ?", (user_id,)).fetchone()
        if user is None:
            return 1000.0
        mode = calculate_mode_portfolio(db, user_id, "training", float(user["starting_balance"]), None)
        value = float(mode.get("total_equity_without_unrealized") or 0)
        return value if value > 0 else 1000.0
    except Exception:
        return 1000.0


def calculate_portfolio_from_db(db, user_id: int) -> dict:
    user = db.execute("SELECT starting_balance FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    training = calculate_mode_portfolio(db, user_id, "training", float(user["starting_balance"]), None)
    season = ensure_current_contest_season(db)
    entry = get_contest_entry(db, user_id, int(season["id"]))
    if entry:
        contest = calculate_mode_portfolio(db, user_id, "contest", float(entry["starting_balance"]), int(season["id"]))
        contest["entry_id"] = entry["id"]
    else:
        contest = {
            "mode": "contest",
            "starting_balance": float(season["starting_balance"]),
            "cash_balance": 0,
            "invested_margin": 0,
            "total_equity_without_unrealized": 0,
            "closed_pnl": 0,
            "open_operations": 0,
            "max_open_operations": 2,
            "entry_id": None,
        }
    contest["season"] = season
    return {
        **training,
        "training": training,
        "contest": contest,
        "active_mode": "training",
        "max_open_operations": 2,
    }


def calculate_mode_portfolio(db, user_id: int, mode: str, starting_balance: float, season_id: int | None) -> dict:
    params: tuple = (user_id, mode) if season_id is None else (user_id, mode, season_id)
    season_clause = "" if season_id is None else " AND contest_season_id = ?"
    active_rows = db.execute(
        f"SELECT margin FROM operations WHERE user_id = ? AND mode = ? AND status IN ('OPEN', 'PENDING_ENTRY'){season_clause}",
        params,
    ).fetchall()
    closed_pnl = db.execute(
        f"SELECT COALESCE(SUM(final_pnl), 0) AS pnl FROM operations WHERE user_id = ? AND mode = ? AND status = 'CLOSED'{season_clause}",
        params,
    ).fetchone()["pnl"]
    invested_margin = sum(float(row["margin"]) for row in active_rows)
    closed_pnl_value = float(closed_pnl)
    cash_balance = starting_balance + closed_pnl_value - invested_margin
    total_equity = cash_balance + invested_margin
    return {
        "mode": mode,
        "starting_balance": round(starting_balance, 4),
        "cash_balance": round(cash_balance, 4),
        "invested_margin": round(invested_margin, 4),
        "total_equity_without_unrealized": round(total_equity, 4),
        "closed_pnl": round(closed_pnl_value, 4),
        "open_operations": len(active_rows),
        "max_open_operations": 2,
    }


def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def timestamp_ms(value: datetime) -> int:
    return int(value.timestamp() * 1000)


def ensure_current_contest_season(db) -> dict:
    now = datetime.now(timezone.utc)
    finalize_expired_contest_seasons(db, now)
    code = now.strftime("%Y-%m")
    row = db.execute("SELECT * FROM contest_seasons WHERE code = ?", (code,)).fetchone()
    if row is None:
        starts_at = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
        if now.month == 12:
            ends_at = datetime(now.year + 1, 1, 1, tzinfo=timezone.utc)
        else:
            ends_at = datetime(now.year, now.month + 1, 1, tzinfo=timezone.utc)
        cursor = db.execute(
            """
            INSERT INTO contest_seasons (code, name, starts_at, ends_at, status, starting_balance)
            VALUES (?, ?, ?, ?, 'ACTIVE', 1000)
            """,
            (code, f"Concurso {code}", starts_at.isoformat(), ends_at.isoformat()),
        )
        row = db.execute("SELECT * FROM contest_seasons WHERE id = ?", (int(cursor.lastrowid),)).fetchone()
    return row_to_dict(row)


def finalize_expired_contest_seasons(db, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now(timezone.utc)
    rows = db.execute(
        """
        SELECT *
        FROM contest_seasons
        WHERE status = 'ACTIVE'
        ORDER BY starts_at ASC
        """
    ).fetchall()
    finalized: list[dict] = []
    for row in rows:
        season = row_to_dict(row)
        ends_at = parse_timestamp(season.get("ends_at"))
        if ends_at is None or ends_at > now:
            continue
        finalized.append(finalize_contest_season(db, season, ends_at))
    return finalized


def finalize_contest_season(db, season: dict, ends_at: datetime) -> dict:
    season_id = int(season["id"])
    open_rows = db.execute(
        """
        SELECT *
        FROM operations
        WHERE mode = 'contest'
          AND contest_season_id = ?
          AND status = 'OPEN'
        ORDER BY id ASC
        """,
        (season_id,),
    ).fetchall()
    operations = [row_to_dict(row) for row in open_rows]
    for operation in operations:
        close_price, close_source = contest_expiry_price(db, operation, ends_at)
        pnl, costs = realized_close(operation, close_price, "contest_expired", ends_at.isoformat())
        db.execute(
            """
            UPDATE operations
            SET status = 'CLOSED',
                closed_at = ?,
                close_price = ?,
                close_reason = 'contest_expired',
                final_pnl = ?,
                observation_until = NULL,
                observation_status = 'CONTEST_FINALIZED',
                closing_note = ?,
                learning_outcome = NULL,
                learning_summary = NULL,
                gross_pnl = ?, fee_pnl = ?, funding_pnl = ?, cost_model_version = ?, cost_details_json = ?
            WHERE id = ?
            """,
            (
                ends_at.isoformat(),
                close_price,
                pnl,
                "Cierre automatico por finalizacion del concurso mensual.",
                *cost_columns(costs),
                operation["id"],
            ),
        )
        db.execute(
            "INSERT INTO price_ticks (operation_id, symbol, price, source, captured_at) VALUES (?, ?, ?, ?, ?)",
            (operation["id"], operation["symbol"], close_price, close_source, ends_at.isoformat()),
        )
        entry = get_contest_entry(db, int(operation["user_id"]), season_id)
        starting_balance = float(entry["starting_balance"] if entry else season.get("starting_balance") or 1000)
        portfolio = calculate_mode_portfolio(db, int(operation["user_id"]), "contest", starting_balance, season_id)
        db.execute(
            "UPDATE contest_entries SET cash_balance = ? WHERE season_id = ? AND user_id = ?",
            (portfolio["cash_balance"], season_id, operation["user_id"]),
        )
        record_wallet_event(
            db,
            user_id=int(operation["user_id"]),
            mode="contest",
            event_type="contest_monthly_close",
            amount=float(pnl),
            balance_after=float(portfolio["cash_balance"]),
            operation_id=int(operation["id"]),
            contest_season_id=season_id,
            note="Cierre por fin de concurso mensual.",
        )

    leaderboard = contest_leaderboard(db, season_id)
    winner = leaderboard[0] if leaderboard else {}
    db.execute(
        """
        UPDATE contest_seasons
        SET status = 'CLOSED',
            finalized_at = CURRENT_TIMESTAMP,
            winner_user_id = ?,
            winner_username = ?,
            winner_equity = ?,
            winner_pnl = ?,
            final_leaderboard_json = ?
        WHERE id = ?
        """,
        (
            winner.get("user_id"),
            winner.get("username"),
            winner.get("estimated_equity"),
            winner.get("pnl_accumulated"),
            json.dumps(leaderboard, ensure_ascii=True),
            season_id,
        ),
    )
    refreshed = db.execute("SELECT * FROM contest_seasons WHERE id = ?", (season_id,)).fetchone()
    return row_to_dict(refreshed)


def contest_expiry_price(db, operation: dict, ends_at: datetime) -> tuple[float, str]:
    symbol = str(operation["symbol"]).upper()
    try:
        klines = market_data.get_klines(
            symbol,
            interval="1m",
            limit=1,
            start_time_ms=timestamp_ms(ends_at - timedelta(minutes=1)),
            end_time_ms=timestamp_ms(ends_at + timedelta(minutes=1)),
        )
        if klines:
            return round(float(klines[0][4]), 8), "contest_expiry_binance_usdm_futures_1m"
    except Exception:
        pass

    tick = db.execute(
        """
        SELECT price
        FROM price_ticks
        WHERE symbol = ?
          AND captured_at <= ?
        ORDER BY captured_at DESC
        LIMIT 1
        """,
        (symbol, ends_at.isoformat()),
    ).fetchone()
    if tick:
        return round(float(tick["price"]), 8), "contest_expiry_last_tick"

    quote = summarize_market_price(get_market_price_row(db, symbol))
    if quote and quote["fresh"]:
        return round(float(quote["price"]), 8), "contest_expiry_operation_worker_price"
    raise RuntimeError(f"No hay precio fresco del worker para cerrar {symbol}")


def contest_history(db, limit: int = 12) -> list[dict]:
    rows = db.execute(
        """
        SELECT *
        FROM contest_seasons
        WHERE status = 'CLOSED'
        ORDER BY ends_at DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    history = []
    for row in rows:
        item = row_to_dict(row)
        try:
            item["final_leaderboard"] = json.loads(item.get("final_leaderboard_json") or "[]")
        except json.JSONDecodeError:
            item["final_leaderboard"] = []
        history.append(item)
    return history


def ensure_contest_entry(db, user_id: int, season_id: int) -> dict:
    row = get_contest_entry(db, user_id, season_id)
    if row is None:
        cursor = db.execute(
            """
            INSERT INTO contest_entries (season_id, user_id, starting_balance, cash_balance)
            VALUES (?, ?, 1000, 1000)
            """,
            (season_id, user_id),
        )
        record_wallet_event(
            db,
            user_id=user_id,
            mode="contest",
            event_type="contest_monthly_start",
            amount=1000,
            balance_after=1000,
            contest_season_id=season_id,
            note="Asignacion mensual de capital ficticio para concurso.",
        )
        row = db.execute("SELECT * FROM contest_entries WHERE id = ?", (int(cursor.lastrowid),)).fetchone()
    return row_to_dict(row) if not isinstance(row, dict) else row


def get_contest_entry(db, user_id: int, season_id: int) -> dict | None:
    row = db.execute(
        "SELECT * FROM contest_entries WHERE season_id = ? AND user_id = ?",
        (season_id, user_id),
    ).fetchone()
    return row_to_dict(row)


def contest_open_price_symbols(db, season_id: int) -> list[str]:
    rows = db.execute(
        """
        SELECT DISTINCT symbol
        FROM operations
        WHERE mode = 'contest'
          AND contest_season_id = ?
          AND status = 'OPEN'
        ORDER BY symbol
        """,
        (season_id,),
    ).fetchall()
    return [str(row["symbol"]).upper() for row in rows]


def live_prices_for_symbols(symbols: list[str] | tuple[str, ...] | set[str]) -> dict[str, float]:
    normalized = sorted({str(symbol).upper() for symbol in symbols})
    if not normalized:
        return {}
    try:
        with connect() as db:
            for symbol in normalized:
                request_market_price_watch(db, symbol)
            return fresh_market_prices(db, normalized)
    except Exception:
        return {}


def latest_recorded_prices_for_symbols(db, symbols: list[str] | tuple[str, ...] | set[str]) -> dict[str, float]:
    prices: dict[str, float] = {}
    for symbol in sorted({str(value).upper() for value in symbols}):
        row = latest_recorded_symbol_price(db, symbol)
        if row is not None:
            prices[symbol] = float(row["price"])
    return prices


def live_prices_for_operations(operations: list[dict]) -> dict[str, float]:
    return live_prices_for_symbols(
        {str(operation["symbol"]).upper() for operation in operations}
    )


def apply_contest_unrealized_to_portfolio(
    db,
    portfolio: dict,
    user_id: int,
    season_id: int,
    *,
    live_prices: dict[str, float] | None = None,
) -> None:
    rows = db.execute(
        """
        SELECT *
        FROM operations
        WHERE user_id = ?
          AND mode = 'contest'
          AND contest_season_id = ?
          AND status = 'OPEN'
        """,
        (user_id, season_id),
    ).fetchall()
    operations = [row_to_dict(row) for row in rows]
    prices = live_prices if live_prices is not None else live_prices_for_operations(operations)
    unrealized_pnl = sum(
        approximate_pnl(operation, prices[str(operation["symbol"]).upper()])
        for operation in operations
        if str(operation["symbol"]).upper() in prices
    )
    portfolio["unrealized_pnl"] = round(unrealized_pnl, 4)
    portfolio["total_pnl"] = round(float(portfolio.get("closed_pnl") or 0), 4)
    portfolio["estimated_total_pnl"] = round(float(portfolio.get("closed_pnl") or 0) + unrealized_pnl, 4)
    portfolio["estimated_equity"] = round(float(portfolio.get("total_equity_without_unrealized") or 0) + unrealized_pnl, 4)


def contest_leaderboard(
    db,
    season_id: int,
    *,
    live_prices: dict[str, float] | None = None,
) -> list[dict]:
    rows = db.execute(
        """
        SELECT
            ce.user_id,
            u.username,
            u.avatar_mime_type,
            u.avatar_updated_at,
            ce.starting_balance,
            ce.cash_balance,
            COALESCE(SUM(CASE WHEN o.status IN ('OPEN', 'PENDING_ENTRY') THEN o.margin ELSE 0 END), 0) AS invested_margin,
            COALESCE(SUM(CASE WHEN o.status = 'CLOSED' THEN o.final_pnl ELSE 0 END), 0) AS closed_pnl,
            COALESCE(SUM(CASE WHEN o.status = 'CLOSED' AND COALESCE(o.final_pnl, 0) > 0 THEN 1 ELSE 0 END), 0) AS closed_wins,
            COALESCE(SUM(CASE WHEN o.status = 'CLOSED' AND COALESCE(o.final_pnl, 0) < 0 THEN 1 ELSE 0 END), 0) AS closed_losses,
            COUNT(o.id) AS operation_count,
            COALESCE(
                GROUP_CONCAT(
                    CASE
                        WHEN o.id IS NOT NULL THEN '#' || o.id || ' ' || o.symbol || ' ' || UPPER(o.side) || ' ' || o.status
                        ELSE NULL
                    END,
                    ' | '
                ),
                ''
            ) AS operations_description
        FROM contest_entries ce
        JOIN users u ON u.id = ce.user_id
        LEFT JOIN operations o ON o.user_id = ce.user_id
            AND o.mode = 'contest'
            AND o.contest_season_id = ce.season_id
        WHERE ce.season_id = ?
        GROUP BY ce.user_id, u.username, u.avatar_mime_type, u.avatar_updated_at, ce.starting_balance, ce.cash_balance
        LIMIT 50
        """,
        (season_id,),
    ).fetchall()
    open_rows = db.execute(
        """
        SELECT *
        FROM operations
        WHERE mode = 'contest'
          AND contest_season_id = ?
          AND status = 'OPEN'
        """,
        (season_id,),
    ).fetchall()
    open_operations = [row_to_dict(row) for row in open_rows]
    operation_rows = db.execute(
        """
        SELECT
            o.id,
            o.user_id,
            o.symbol,
            o.side,
            o.status,
            o.entry,
            o.stop_loss,
            o.take_profit,
            o.margin,
            o.leverage,
            o.final_pnl,
            o.close_price,
            o.close_reason,
            o.created_at,
            o.triggered_at,
            o.closed_at,
            o.time_horizon,
            o.entry_type,
            o.requested_entry,
            o.trigger_condition,
            o.entry_order_type,
            r.id AS recommendation_id,
            r.tp_probability AS recommendation_tp_probability,
            r.sl_probability AS recommendation_sl_probability,
            r.range_probability AS recommendation_range_probability,
            r.created_at AS recommendation_created_at
        FROM operations o
        LEFT JOIN recommendations r ON r.id = (
            SELECT r2.id
            FROM recommendations r2
            WHERE r2.operation_id = o.id
            ORDER BY r2.created_at DESC
            LIMIT 1
        )
        WHERE o.mode = 'contest'
          AND o.contest_season_id = ?
        ORDER BY
            CASE WHEN o.status = 'OPEN' THEN 0 WHEN o.status = 'PENDING_ENTRY' THEN 1 ELSE 2 END,
            o.id DESC
        """,
        (season_id,),
    ).fetchall()
    operations_by_user: dict[int, list[dict]] = {}
    for operation_row in operation_rows:
        operation = row_to_dict(operation_row)
        for cause in ("tp", "sl", "range"):
            operation[f"recommendation_{cause}_probability"] = (
                recommendation_probability_value(operation, cause)
            )
        for key, value in list(operation.items()):
            if isinstance(value, datetime):
                operation[key] = value.isoformat()
        operations_by_user.setdefault(int(operation["user_id"]), []).append(operation)
    prices = live_prices if live_prices is not None else live_prices_for_operations(open_operations)
    unrealized_by_user: dict[int, float] = {}
    unrealized_by_operation: dict[int, float] = {}
    for operation in open_operations:
        symbol = str(operation["symbol"]).upper()
        if symbol not in prices:
            continue
        user_id = int(operation["user_id"])
        operation_pnl = approximate_pnl(operation, prices[symbol])
        unrealized_by_operation[int(operation["id"])] = round(operation_pnl, 4)
        unrealized_by_user[user_id] = unrealized_by_user.get(user_id, 0) + operation_pnl

    for operations in operations_by_user.values():
        for operation in operations:
            if str(operation.get("status") or "").upper() == "OPEN":
                operation["unrealized_pnl"] = unrealized_by_operation.get(int(operation["id"]))

    leaderboard = []
    for row in rows:
        item = row_to_dict(row)
        unrealized_pnl = round(unrealized_by_user.get(int(item["user_id"]), 0), 4)
        starting_balance = float(item["starting_balance"])
        closed_pnl = float(item["closed_pnl"])
        invested_margin = float(item["invested_margin"])
        computed_cash_balance = round(starting_balance + closed_pnl - invested_margin, 4)
        item["cash_balance"] = computed_cash_balance
        item["invested_margin"] = round(invested_margin, 4)
        item["equity_without_unrealized"] = round(computed_cash_balance + invested_margin, 4)
        item["unrealized_pnl"] = unrealized_pnl
        item["estimated_equity"] = round(float(item["equity_without_unrealized"]) + unrealized_pnl, 4)
        item["estimated_total_pnl"] = round(closed_pnl + unrealized_pnl, 4)
        item["pnl_accumulated"] = round(closed_pnl, 4)
        item["closed_pnl"] = round(closed_pnl, 4)
        closed_wins = int(item.get("closed_wins") or 0)
        closed_losses = int(item.get("closed_losses") or 0)
        closed_resolved = closed_wins + closed_losses
        item["closed_wins"] = closed_wins
        item["closed_losses"] = closed_losses
        item["closed_win_rate"] = round(closed_wins / closed_resolved, 4) if closed_resolved else None
        item["contest_operations"] = operations_by_user.get(int(item["user_id"]), [])
        item["avatar_url"] = avatar_url(
            {
                "id": item["user_id"],
                "avatar_mime_type": item.get("avatar_mime_type"),
                "avatar_updated_at": item.get("avatar_updated_at"),
            }
        )
        leaderboard.append(item)
    leaderboard.sort(key=lambda item: item["estimated_equity"], reverse=True)
    for index, item in enumerate(leaderboard, start=1):
        item["rank"] = index
    return leaderboard


def record_wallet_event(
    db,
    user_id: int,
    mode: str,
    event_type: str,
    amount: float,
    balance_after: float | None = None,
    operation_id: int | None = None,
    contest_season_id: int | None = None,
    note: str | None = None,
) -> None:
    db.execute(
        """
        INSERT INTO wallet_events (
            user_id, mode, event_type, amount, balance_after, operation_id, contest_season_id, note
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (user_id, mode, event_type, amount, balance_after, operation_id, contest_season_id, note),
    )
