from __future__ import annotations

import json
import logging
import os
import signal
import threading
import time
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import partial
from typing import Callable

import market_data
from app import (
    ONE_MINUTE_MS,
    ensure_current_contest_season,
    expire_due_pending_limit_operations,
    finalize_due_observations,
    observation_monitor_enabled,
    get_operation_klines_1m,
    record_operation_observation_checkpoint,
    refresh_learning_conclusions,
    refresh_learning_evaluations,
    refresh_symbol_active_operations,
)
from autonomous_contest import (
    SYMBOLS as AUTONOMOUS_CONTEST_SYMBOLS,
    evaluate_due_candidates,
    run_due_scans,
)
from db import (
    close_pool,
    connect,
    runtime_database_bootstrap_enabled,
    verify_runtime_schema,
)
from market_price_state import (
    MARKET_PRICE_SOURCE,
    ensure_market_price_state_table,
    publish_market_prices,
    watched_market_symbols,
)
from order_book_observation import OrderBookObservationTracker
from order_book_observation_state import (
    ensure_order_book_observation_state_table,
    publish_order_book_observations,
)
from operation_worker_status import ensure_worker_status_table, upsert_worker_status
from operation_observation_learning import (
    due_observation_sessions,
    finalize_closed_observation_sessions,
)
from versioning import APP_VERSION, ENGINE_VERSION


logger = logging.getLogger("operation_worker")
WORKER_PRICE_TIMEOUT_SECONDS = 6.0
WORKER_PRICE_MAX_HOST_ATTEMPTS = 5


def env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def env_float(name: str, default: float, minimum: float) -> float:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        return max(float(raw), minimum)
    except ValueError:
        return default


def env_int(name: str, default: int, minimum: int) -> int:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        return max(int(raw), minimum)
    except ValueError:
        return default


@dataclass(frozen=True)
class WorkerSettings:
    poll_seconds: float = 10.0
    reconcile_seconds: float = 60.0
    heartbeat_seconds: float = 60.0
    reconcile_overlap_minutes: int = 2
    startup_lookback_minutes: int = 10_080
    startup_max_kline_pages: int = 12
    recent_max_kline_pages: int = 2
    persist_exit_window: bool = False
    dry_run: bool = False
    order_book_observation_enabled: bool = False
    order_book_window_seconds: int = 120
    order_book_publish_seconds: int = 30
    autonomous_contest_enabled: bool = False
    autonomous_contest_dry_run: bool = True
    autonomous_scan_poll_seconds: int = 30

    def __post_init__(self):
        # Three snapshots need two complete capture intervals plus execution
        # jitter. Keep two extra intervals of slack, without more API calls.
        # This also repairs an explicit, previously valid WINDOW_SECONDS=60.
        object.__setattr__(self, 'order_book_window_seconds', max(
            self.order_book_window_seconds, 4*self.order_book_publish_seconds))

    @classmethod
    def from_env(cls) -> "WorkerSettings":
        return cls(
            poll_seconds=env_float("OPERATION_WORKER_POLL_SECONDS", 10.0, 2.0),
            reconcile_seconds=env_float("OPERATION_WORKER_RECONCILE_SECONDS", 60.0, 15.0),
            heartbeat_seconds=env_float("OPERATION_WORKER_HEARTBEAT_SECONDS", 60.0, 15.0),
            reconcile_overlap_minutes=env_int("OPERATION_WORKER_RECONCILE_OVERLAP_MINUTES", 2, 1),
            startup_lookback_minutes=env_int("OPERATION_WORKER_STARTUP_LOOKBACK_MINUTES", 10_080, 60),
            startup_max_kline_pages=env_int("OPERATION_WORKER_STARTUP_MAX_KLINE_PAGES", 12, 1),
            recent_max_kline_pages=env_int("OPERATION_WORKER_RECENT_MAX_KLINE_PAGES", 2, 1),
            persist_exit_window=env_bool("OPERATION_WORKER_PERSIST_EXIT_WINDOW", False),
            dry_run=env_bool("OPERATION_WORKER_DRY_RUN", True),
            order_book_observation_enabled=env_bool(
                "ORDER_BOOK_OBSERVATION_ENABLED",
                True,
            ),
            order_book_window_seconds=env_int(
                "ORDER_BOOK_OBSERVATION_WINDOW_SECONDS",
                120,
                20,
            ),
            order_book_publish_seconds=env_int(
                "ORDER_BOOK_OBSERVATION_PUBLISH_SECONDS",
                30,
                10,
            ),
            autonomous_contest_enabled=env_bool(
                "AUTONOMOUS_CONTEST_ENABLED",
                False,
            ),
            autonomous_contest_dry_run=env_bool(
                "AUTONOMOUS_CONTEST_DRY_RUN",
                True,
            ),
            autonomous_scan_poll_seconds=env_int(
                "AUTONOMOUS_CONTEST_SCAN_POLL_SECONDS",
                30,
                15,
            ),
        )


@dataclass
class WorkerState:
    last_reconcile_ms: int | None = None
    reconcile_retry_after_ms: int = 0
    reconciliation_errors: dict[str, str] = field(default_factory=dict)
    cycles: int = 0
    observation_scheduler_status: str = "pending"
    observation_scheduler_last_run_at: str | None = None
    observation_scheduler_last_error: str | None = None
    observation_checkpoints_recorded: int = 0
    order_book_tracker: OrderBookObservationTracker = field(
        default_factory=OrderBookObservationTracker
    )
    order_book_last_sample_ms: int = 0
    order_book_last_publish_ms: dict[str, int] = field(default_factory=dict)
    order_book_last_published_status: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class SymbolMarketInput:
    symbol: str
    price: float
    klines: list[list]
    reconciliation_error: str | None = None


ConnectFactory = Callable[[], AbstractContextManager]
PriceLoader = Callable[[str], float]
KlineLoader = Callable[..., list[list]]
DepthLoader = Callable[..., dict]
TradeLoader = Callable[..., list[dict] | None]
load_order_book_trades = partial(market_data.get_agg_trades, preserve_unavailable=True)


def utc_now_ms() -> int:
    return int(datetime.now(timezone.utc).timestamp() * 1000)


def timestamp_ms(value) -> int:
    if isinstance(value, datetime):
        parsed = value
    else:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00").replace(" ", "T"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return int(parsed.timestamp() * 1000)


def log_event(event: str, **fields) -> None:
    logger.info(
        json.dumps(
            {
                "event": event,
                "app_version": APP_VERSION,
                "engine_version": ENGINE_VERSION,
                **fields,
            },
            ensure_ascii=True,
            sort_keys=True,
        )
    )


def publish_runtime_status(
    settings: WorkerSettings,
    started_at: str,
    lifecycle_status: str,
    result: dict | None = None,
    last_error: str | None = None,
    connect_factory: ConnectFactory = connect,
) -> bool:
    """Publish one replaceable heartbeat row without interrupting the worker."""
    heartbeat_at = datetime.now(timezone.utc).isoformat()
    try:
        with connect_factory() as db:
            upsert_worker_status(
                db,
                lifecycle_status=lifecycle_status,
                app_version=APP_VERSION,
                engine_version=ENGINE_VERSION,
                dry_run=settings.dry_run,
                persist_exit_window=settings.persist_exit_window,
                poll_seconds=settings.poll_seconds,
                reconcile_seconds=settings.reconcile_seconds,
                heartbeat_seconds=settings.heartbeat_seconds,
                started_at=started_at,
                heartbeat_at=heartbeat_at,
                result=result,
                last_error=last_error,
            )
        return True
    except Exception as exc:
        log_event(
            "worker_status_publish_failed",
            lifecycle_status=lifecycle_status,
            error=str(exc),
        )
        return False


def load_active_symbol_starts(connect_factory: ConnectFactory = connect) -> dict[str, int]:
    """Read active symbols and their earliest relevant market time without writing."""
    with connect_factory() as db:
        rows = db.execute(
            """
            SELECT
                symbol,
                MIN(
                    COALESCE(
                        NULLIF(started_at, '')::timestamptz,
                        created_at::timestamptz
                    )
                ) AS scan_start
            FROM operations
            WHERE status IN ('OPEN', 'PENDING_ENTRY')
            GROUP BY symbol
            ORDER BY symbol
            """
        ).fetchall()
    starts: dict[str, int] = {}
    for row in rows:
        symbol = str(row["symbol"]).upper()
        try:
            starts[symbol] = timestamp_ms(row["scan_start"])
        except (TypeError, ValueError):
            starts[symbol] = utc_now_ms() - ONE_MINUTE_MS
    return starts


def load_watched_market_symbols(
    connect_factory: ConnectFactory = connect,
) -> set[str]:
    """Read temporary UI demand without creating an unbounded queue."""
    with connect_factory() as db:
        return watched_market_symbols(db)


def collect_market_inputs(
    symbol_starts: dict[str, int],
    watched_symbols: set[str],
    state: WorkerState,
    settings: WorkerSettings,
    now_ms: int,
    price_loader: PriceLoader = market_data.get_price,
    kline_loader: KlineLoader = get_operation_klines_1m,
) -> tuple[list[SymbolMarketInput], bool, int, dict[str, float]]:
    reconcile_due = (
        now_ms >= state.reconcile_retry_after_ms
        and (
            state.last_reconcile_ms is None
            or now_ms - state.last_reconcile_ms >= int(settings.reconcile_seconds * 1000)
        )
    )
    first_reconciliation = state.last_reconcile_ms is None
    inputs: list[SymbolMarketInput] = []
    failures = 0
    requested_symbols = sorted(set(symbol_starts).union(watched_symbols))
    if price_loader is market_data.get_price:
        with market_data.critical_market_requests():
            price_snapshot = market_data.get_prices(
                requested_symbols,
                allow_stale=False,
                timeout_seconds=WORKER_PRICE_TIMEOUT_SECONDS,
                max_host_attempts=WORKER_PRICE_MAX_HOST_ATTEMPTS,
            )
    else:
        price_snapshot = {}
        for symbol in requested_symbols:
            try:
                with market_data.critical_market_requests():
                    price_snapshot[symbol] = float(price_loader(symbol))
            except Exception as exc:
                failures += 1
                log_event(
                    "worker_market_price_failed",
                    symbol=symbol,
                    error=str(exc),
                )
    for symbol in requested_symbols:
        if symbol not in price_snapshot:
            if price_loader is market_data.get_price:
                failures += 1
            continue
        price = float(price_snapshot[symbol])
        earliest_start_ms = symbol_starts.get(symbol)
        try:
            klines: list[list] = []
            if reconcile_due and earliest_start_ms is not None:
                if first_reconciliation:
                    startup_floor_ms = now_ms - settings.startup_lookback_minutes * ONE_MINUTE_MS
                    scan_start_ms = max(earliest_start_ms, startup_floor_ms)
                    max_pages = settings.startup_max_kline_pages
                else:
                    overlap_ms = settings.reconcile_overlap_minutes * ONE_MINUTE_MS
                    scan_start_ms = max(earliest_start_ms, int(state.last_reconcile_ms) - overlap_ms)
                    max_pages = settings.recent_max_kline_pages
                with market_data.normal_market_requests():
                    klines = kline_loader(
                        symbol,
                        scan_start_ms,
                        now_ms,
                        max_pages=max_pages,
                    )
            inputs.append(SymbolMarketInput(symbol=symbol, price=price, klines=klines))
        except Exception as exc:
            log_event("worker_market_input_failed", symbol=symbol, error=str(exc))
            # Historical reconciliation remains pending; a fresh quote must
            # still reach current-price TP/SL processing this cycle.
            inputs.append(SymbolMarketInput(symbol=symbol, price=price, klines=[],
                                           reconciliation_error=str(exc)[:200]))
    return inputs, reconcile_due, failures, price_snapshot


def collect_order_book_observations(
    state: WorkerState,
    symbols: set[str],
    now_ms: int,
    *,
    depth_loader: DepthLoader = market_data.get_depth,
    trade_loader: TradeLoader = load_order_book_trades,
) -> tuple[dict[str, dict], int]:
    observations: dict[str, dict] = {}
    failures = 0
    for symbol in sorted(symbols):
        try:
            depth = depth_loader(symbol, 100)
            try:
                observation_capture_ms = int(
                    depth.get("receivedAt") or now_ms
                )
            except (AttributeError, TypeError, ValueError, OverflowError):
                observation_capture_ms = int(now_ms)
            trade_start = state.order_book_tracker.trade_start_time_ms(
                symbol,
                observation_capture_ms,
            )
            trades = trade_loader(
                symbol,
                1000,
                start_time_ms=trade_start,
                end_time_ms=observation_capture_ms,
            )
            observations[symbol] = state.order_book_tracker.observe(
                symbol,
                depth,
                trades,
                captured_at_ms=observation_capture_ms,
            )
        except Exception as exc:
            failures += 1
            log_event(
                "worker_order_book_observation_failed",
                symbol=symbol,
                error=str(exc),
            )
    return observations, failures


def run_worker_cycle(
    state: WorkerState,
    settings: WorkerSettings,
    *,
    connect_factory: ConnectFactory = connect,
    price_loader: PriceLoader = market_data.get_price,
    kline_loader: KlineLoader = get_operation_klines_1m,
    depth_loader: DepthLoader = market_data.get_depth,
    trade_loader: TradeLoader = load_order_book_trades,
    now_ms: int | None = None,
) -> dict:
    """Process one cycle; quotes replace state instead of appending history."""
    cycle_started_ms = now_ms if now_ms is not None else utc_now_ms()
    symbol_starts = load_active_symbol_starts(connect_factory)
    watched_symbols = load_watched_market_symbols(connect_factory)
    if settings.autonomous_contest_enabled:
        watched_symbols.update(AUTONOMOUS_CONTEST_SYMBOLS)
    market_inputs, reconcile_due, failures, price_snapshot = collect_market_inputs(
        symbol_starts,
        watched_symbols,
        state,
        settings,
        cycle_started_ms,
        price_loader=price_loader,
        kline_loader=kline_loader,
    )
    order_book_observations: dict[str, dict] = {}
    order_book_observation_failures = 0
    reconciliation_failures = sum(bool(item.reconciliation_error) for item in market_inputs)
    if reconcile_due:
        state.reconciliation_errors = {
            item.symbol: item.reconciliation_error for item in market_inputs
            if item.reconciliation_error
        }

    activated: list[dict] = []
    closed: list[dict] = []
    finalized: list[dict] = []
    published_price_states = 0
    published_order_book_states = 0
    if not settings.dry_run:
        if price_snapshot:
            try:
                with connect_factory() as db:
                    published_price_states = publish_market_prices(
                        db,
                        price_snapshot,
                        captured_at=datetime.fromtimestamp(
                            cycle_started_ms / 1000,
                            tz=timezone.utc,
                        ),
                        source=MARKET_PRICE_SOURCE,
                    )
            except Exception as exc:
                failures += 1
                log_event("worker_market_price_publish_failed", error=str(exc))
        market_symbols = {item.symbol for item in market_inputs}
        for missing_symbol in set(symbol_starts).difference(market_symbols):
            try:
                with connect_factory() as db:
                    expired_by_id = expire_due_pending_limit_operations(
                        db,
                        missing_symbol,
                    )
                closed.extend(expired_by_id.values())
            except Exception as exc:
                failures += 1
                log_event(
                    "worker_limit_clock_processing_failed",
                    symbol=missing_symbol,
                    error=str(exc),
                )
        for market_input in market_inputs:
            if market_input.symbol not in symbol_starts:
                continue
            try:
                with market_data.critical_market_requests(), connect_factory() as db:
                    activated_by_id, closed_by_id = refresh_symbol_active_operations(
                        db,
                        market_input.symbol,
                        market_input.price,
                        market_klines=market_input.klines,
                        persist_exit_window=settings.persist_exit_window,
                    )
            except Exception as exc:
                failures += 1
                log_event(
                    "worker_symbol_processing_failed",
                    symbol=market_input.symbol,
                    error=str(exc),
                )
                continue
            activated.extend(activated_by_id.values())
            closed.extend(closed_by_id.values())

        if closed:
            with connect_factory() as db:
                refresh_learning_conclusions(db)
                refresh_learning_evaluations(db)
        if reconcile_due:
            with connect_factory() as db:
                finalized = finalize_due_observations(db)

    # Optional depth/flow sampling comes AFTER price publication and exits,
    # never using the reserved critical quota.
    order_book_sample_due = (
        settings.order_book_observation_enabled
        and bool(price_snapshot)
        and (
            state.order_book_last_sample_ms <= 0
            or cycle_started_ms - state.order_book_last_sample_ms
            >= int(settings.order_book_publish_seconds * 1000)
        )
    )
    if order_book_sample_due:
        with market_data.background_market_requests():
            order_book_observations, order_book_observation_failures = collect_order_book_observations(
                state, set(price_snapshot), utc_now_ms(),
                depth_loader=depth_loader, trade_loader=trade_loader,
            )
        # Throttle the expensive depth/flow capture independently from the
        # 10-second price/exit loop. A failed capture is retried next interval.
        if order_book_observations or order_book_observation_failures:
            state.order_book_last_sample_ms = cycle_started_ms
        due_order_book = {
            symbol: observation for symbol, observation in order_book_observations.items()
            if symbol not in state.order_book_last_publish_ms
            or str(observation.get("status")) != state.order_book_last_published_status.get(symbol)
            or cycle_started_ms - state.order_book_last_publish_ms[symbol]
            >= int(settings.order_book_publish_seconds * 1000)
        }
        if due_order_book and not settings.dry_run:
            try:
                with connect_factory() as db:
                    published_order_book_states = publish_order_book_observations(db, due_order_book)
                for symbol in due_order_book:
                    state.order_book_last_publish_ms[symbol] = cycle_started_ms
                    state.order_book_last_published_status[symbol] = str(due_order_book[symbol].get("status"))
            except Exception as exc:
                order_book_observation_failures += 1
                log_event("worker_order_book_observation_publish_failed", error=str(exc))

    # If any symbol failed, keep the old cursor so the next cycle replays the
    # missed market interval instead of silently skipping it.
    if reconcile_due and failures == 0 and reconciliation_failures == 0:
        state.last_reconcile_ms = cycle_started_ms
        state.reconcile_retry_after_ms = 0
    elif reconcile_due:
        # Never advance the unscanned cursor. Let quote checks continue while
        # a failed historical page waits for the next reconciliation interval.
        state.reconcile_retry_after_ms = cycle_started_ms + int(settings.reconcile_seconds * 1000)
    state.cycles += 1
    return {
        "cycle": state.cycles,
        "active_symbols": len(symbol_starts),
        "watched_symbols": len(watched_symbols),
        "requested_symbols": len(set(symbol_starts).union(watched_symbols)),
        "market_symbols": len(market_inputs),
        "activated": len(activated),
        "closed": len(closed),
        "finalized_observations": len(finalized),
        "failures": failures,
        "reconciliation_failures": reconciliation_failures,
        "reconciliation_last_error": "; ".join(
            f"{symbol}:{error}" for symbol, error in state.reconciliation_errors.items()
        )[:300] or None,
        "reconciled": reconcile_due and failures == 0 and reconciliation_failures == 0,
        "last_reconcile_at": (
            datetime.fromtimestamp(state.last_reconcile_ms / 1000, timezone.utc).isoformat()
            if state.last_reconcile_ms is not None else None
        ),
        "reconciliation_pending": bool(state.reconcile_retry_after_ms),
        "reconcile_retry_after_ms": state.reconcile_retry_after_ms or None,
        "binance_request_budget": market_data.budget.status(),
        "persisted_price_samples": 0,
        "published_price_states": published_price_states,
        "order_book_observation_enabled": settings.order_book_observation_enabled,
        "order_book_observation_symbols": len(order_book_observations),
        "order_book_observation_failures": order_book_observation_failures,
        "published_order_book_states": published_order_book_states,
        "order_book_storage_strategy": "single_row_upsert_per_symbol_no_raw_depth",
        "persist_exit_window": settings.persist_exit_window,
        "dry_run": settings.dry_run,
        "autonomous_contest_enabled": settings.autonomous_contest_enabled,
        "observation_scheduler_status": state.observation_scheduler_status,
        "observation_scheduler_last_run_at": (
            state.observation_scheduler_last_run_at
        ),
        "observation_scheduler_last_error": (
            state.observation_scheduler_last_error
        ),
        "observation_checkpoints_recorded": (
            state.observation_checkpoints_recorded
        ),
    }


def run_autonomous_scanner_loop(
    stop_event: threading.Event,
    settings: WorkerSettings,
    *,
    connect_factory: ConnectFactory = connect,
) -> None:
    bootstrap = True
    last_scanner_state: str | None = None
    while not stop_event.is_set():
        cycle_started = time.monotonic()
        try:
            scan_result = run_due_scans(
                connect_factory,
                ensure_current_contest_season,
                dry_run=settings.autonomous_contest_dry_run,
                bootstrap=bootstrap,
                confirmation_retry_wait=stop_event.wait,
            )
            bootstrap = False
            evaluation_result = evaluate_due_candidates(connect_factory)
            scanner_state = str(scan_result.get("status") or "ready")
            if (
                scanner_state != last_scanner_state
                or scan_result.get("scans")
                or evaluation_result.get("evaluated_candidates")
                or evaluation_result.get("failed_groups")
            ):
                log_event(
                    "autonomous_contest_cycle",
                    scan_result=scan_result,
                    evaluation_result=evaluation_result,
                )
            last_scanner_state = scanner_state
        except Exception as exc:
            log_event(
                "autonomous_contest_cycle_failed",
                error=f"{type(exc).__name__}:{exc}",
            )
            logger.exception("autonomous contest scanner cycle failed")
        wait_seconds = max(
            0.0,
            settings.autonomous_scan_poll_seconds
            - (time.monotonic() - cycle_started),
        )
        stop_event.wait(wait_seconds)


def observation_retry_seconds(exc: Exception, interval_minutes: int) -> float:
    """Retry a deferred control after the provider recovers, not a new interval."""
    detail = getattr(exc, "detail", None)
    details = detail.get("details", {}) if isinstance(detail, dict) else {}
    current = exc
    for _ in range(5):
        if isinstance(current, market_data.BinanceDeferred):
            return max(10.0, float(current.retry_after_seconds or 65))
        current = getattr(current, "__cause__", None)
        if current is None:
            break
    if details.get("provider_deferred") or details.get("exception_type") == "BinanceDeferred":
        return max(10.0, float(details.get("retry_after_seconds") or 65))
    if getattr(exc, "status_code", None) == 503:
        # Unavailable worker quote / network: capped retry, never fabricate a control.
        return min(max(int(interval_minutes) * 60, 60), 120)
    return max(int(interval_minutes) * 60, 60)


def run_observation_scheduler_loop(
    stop_event: threading.Event,
    settings: WorkerSettings,
    state: WorkerState,
    *,
    connect_factory: ConnectFactory = connect,
    checkpoint_runner: Callable[[int], dict] = (
        record_operation_observation_checkpoint
    ),
) -> None:
    """Generate due observation controls away from the price/exit loop."""
    retry_after: dict[int, float] = {}
    while not stop_event.is_set():
        cycle_started = time.monotonic()
        try:
            with connect_factory() as db:
                finalized = finalize_closed_observation_sessions(db)
                due_sessions = due_observation_sessions(db)
            if finalized:
                log_event(
                    "operation_observation_sessions_finalized",
                    sessions=finalized,
                )
            active_session_ids = {int(row["id"]) for row in due_sessions}
            retry_after = {
                session_id: deadline
                for session_id, deadline in retry_after.items()
                if session_id in active_session_ids
            }
            for session in due_sessions:
                session_id = int(session["id"])
                if time.monotonic() < retry_after.get(session_id, 0.0):
                    continue
                operation_id = int(session["operation_id"])
                try:
                    result = checkpoint_runner(operation_id)
                    retry_after.pop(session_id, None)
                    state.observation_checkpoints_recorded += 1
                    log_event(
                        "operation_observation_checkpoint_recorded",
                        operation_id=operation_id,
                        checkpoint_code=(
                            result.get("checkpoint", {}).get("checkpoint_code")
                        ),
                        interval_minutes=int(
                            session["planned_interval_minutes"]
                        ),
                    )
                except Exception as exc:
                    state.observation_scheduler_last_error = (
                        f"{type(exc).__name__}:{exc}"
                    )[:500]
                    retry_seconds = observation_retry_seconds(
                        exc, int(session["planned_interval_minutes"])
                    )
                    retry_after[session_id] = time.monotonic() + retry_seconds
                    log_event(
                        "operation_observation_checkpoint_failed",
                        operation_id=operation_id,
                        error=f"{type(exc).__name__}:{exc}",
                        retry_seconds=round(retry_seconds, 1),
                    )
            state.observation_scheduler_status = (
                "degraded" if retry_after else "ready"
            )
            if not retry_after:
                state.observation_scheduler_last_error = None
        except Exception as exc:
            state.observation_scheduler_status = "degraded"
            state.observation_scheduler_last_error = (
                f"{type(exc).__name__}:{exc}"
            )[:500]
            log_event(
                "operation_observation_scheduler_failed",
                error=f"{type(exc).__name__}:{exc}",
            )
            logger.exception("operation observation scheduler cycle failed")
        state.observation_scheduler_last_run_at = datetime.now(
            timezone.utc
        ).isoformat()
        wait_seconds = max(
            0.0,
            settings.poll_seconds - (time.monotonic() - cycle_started),
        )
        stop_event.wait(wait_seconds)


def run_forever(settings: WorkerSettings | None = None) -> None:
    settings = settings or WorkerSettings.from_env()
    stop_event = threading.Event()

    def request_stop(_signum, _frame) -> None:
        stop_event.set()

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    state = WorkerState(
        order_book_tracker=OrderBookObservationTracker(
            window_seconds=settings.order_book_window_seconds,
        )
    )
    last_heartbeat = 0.0
    last_failure_signature: tuple | None = None
    started_at = datetime.now(timezone.utc).isoformat()
    last_result: dict | None = None
    autonomous_thread: threading.Thread | None = None
    observation_thread: threading.Thread | None = None
    try:
        with connect() as db:
            if runtime_database_bootstrap_enabled():
                ensure_market_price_state_table(db)
                ensure_worker_status_table(db)
                ensure_order_book_observation_state_table(db)
                market_data.ensure_request_budget_table(db)
            else:
                verify_runtime_schema(
                    db,
                    (
                        "market_price_state",
                        "operation_worker_state",
                        "order_book_observation_state",
                        "binance_request_budget",
                    ),
                )
    except Exception as exc:
        log_event("worker_status_storage_failed", error=str(exc))
    publish_runtime_status(settings, started_at, "starting")
    log_event(
        "operation_worker_started",
        poll_seconds=settings.poll_seconds,
        reconcile_seconds=settings.reconcile_seconds,
        persist_exit_window=settings.persist_exit_window,
        dry_run=settings.dry_run,
        order_book_observation_enabled=settings.order_book_observation_enabled,
        order_book_window_seconds=settings.order_book_window_seconds,
        order_book_publish_seconds=settings.order_book_publish_seconds,
        autonomous_contest_enabled=settings.autonomous_contest_enabled,
        autonomous_contest_dry_run=settings.autonomous_contest_dry_run,
        autonomous_scan_poll_seconds=settings.autonomous_scan_poll_seconds,
    )
    if settings.autonomous_contest_enabled and settings.dry_run:
        log_event(
            "autonomous_contest_not_started",
            reason="operation_worker_dry_run_does_not_publish_worker_prices",
        )
    elif settings.autonomous_contest_enabled:
        autonomous_thread = threading.Thread(
            target=run_autonomous_scanner_loop,
            args=(stop_event, settings),
            name="autonomous-contest-scanner",
            daemon=True,
        )
        autonomous_thread.start()
    # Observation monitors removed 11/12/2026: the scheduler only runs if explicitly re-enabled.
    if not settings.dry_run and observation_monitor_enabled():
        observation_thread = threading.Thread(
            target=run_observation_scheduler_loop,
            args=(stop_event, settings, state),
            name="operation-observation-scheduler",
            daemon=True,
        )
        observation_thread.start()
    else:
        state.observation_scheduler_status = "disabled"
    try:
        while not stop_event.is_set():
            cycle_started = time.monotonic()
            try:
                result = run_worker_cycle(state, settings)
                last_result = result
            except Exception as exc:
                logger.exception(
                    json.dumps(
                        {
                            "event": "operation_worker_cycle_failed",
                            "error": str(exc),
                            "app_version": APP_VERSION,
                        },
                        ensure_ascii=True,
                        sort_keys=True,
                    )
                )
                result = None
                publish_runtime_status(
                    settings,
                    started_at,
                    "degraded",
                    result={**(last_result or {}), "failures": 1},
                    last_error=str(exc),
                )
            now_monotonic = time.monotonic()
            failure_signature = (
                result["failures"],
                result["market_symbols"],
                result["binance_request_budget"]["reason"],
            ) if result is not None and result["failures"] else None
            if result is not None and (
                result["activated"]
                or result["closed"]
                or result["finalized_observations"]
                or failure_signature != last_failure_signature
                or now_monotonic - last_heartbeat >= settings.heartbeat_seconds
            ):
                lifecycle_status = (
                    "degraded"
                    if result["failures"]
                    else "running"
                )
                publish_runtime_status(
                    settings,
                    started_at,
                    lifecycle_status,
                    result=result,
                    last_error=(
                        "Uno o mas simbolos fallaron en el ultimo ciclo; consultar logs."
                        if result["failures"]
                        else result["observation_scheduler_last_error"]
                    ),
                )
                log_event("operation_worker_heartbeat", **result)
                last_heartbeat = now_monotonic
                last_failure_signature = failure_signature
            wait_seconds = max(0.0, settings.poll_seconds - (time.monotonic() - cycle_started))
            stop_event.wait(wait_seconds)
    finally:
        stop_event.set()
        if autonomous_thread is not None:
            autonomous_thread.join(timeout=10.0)
        if observation_thread is not None:
            observation_thread.join(timeout=10.0)
        publish_runtime_status(
            settings,
            started_at,
            "stopped",
            result=last_result,
        )
        close_pool()
        log_event("operation_worker_stopped", cycles=state.cycles)


if __name__ == "__main__":
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO").upper())
    run_forever()
