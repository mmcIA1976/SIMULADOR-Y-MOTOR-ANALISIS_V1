from __future__ import annotations

import os
import re
from contextlib import contextmanager
from typing import Iterator

import psycopg
from psycopg.pq import TransactionStatus
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from market_price_state import ensure_market_price_state_table
from operation_worker_status import ensure_worker_status_table
from operation_observation_learning import ensure_operation_observation_tables
from observational_learning_base import ensure_observational_learning_base_tables
from observation_evolution_store import ensure_numeric_evolution_table
from binance_request_budget import ensure_request_budget_table
from limit_order_contract import (
    LIMIT_ORDER_MAX_SELECTED_CASES_PER_UTC_DAY,
    LIMIT_ORDER_SNAPSHOT_BYTE_BUDGETS,
)
from versioning import APP_VERSION


_PG_POOL: ConnectionPool | None = None
APP_DIR = os.path.dirname(os.path.abspath(__file__))
RUNTIME_REQUIRED_OPERATION_COLUMNS = (
    "gross_pnl", "fee_pnl", "funding_pnl", "cost_model_version", "cost_details_json",
    "auto_close",
)
RUNTIME_SCHEMA_TABLES = (
    "users",
    "operations",
    "recommendations",
    "price_ticks",
    "contest_seasons",
    "contest_entries",
    "wallet_events",
    "learning_evaluations",
    "analysis_attempts",
    "market_price_state",
    "operation_worker_state",
    "order_book_observation_state",
    "recommendation_counterfactual_evaluations",
    "operation_observation_sessions",
    "operation_observation_session_events",
    "operation_observation_checkpoints",
    "operation_exit_counterfactuals",
    "observational_learning_cohorts",
    "observational_rule_baselines",
    "observational_learning_cases",
    "operation_observation_numeric_evaluations",
    "binance_request_budget",
)


def load_local_env() -> None:
    for filename in (".env.local", ".env"):
        path = os.path.join(APP_DIR, filename)
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as env_file:
            for raw_line in env_file:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                os.environ.setdefault(key, value)


load_local_env()


def database_url() -> str:
    url = os.environ.get("SUPABASE_DATABASE_URL", "").strip()
    if not url:
        url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError(
            "Falta SUPABASE_DATABASE_URL. Esta version solo soporta PostgreSQL/Supabase."
        )
    if not (url.startswith("postgresql://") or url.startswith("postgres://")):
        raise RuntimeError(
            "SUPABASE_DATABASE_URL debe empezar por postgresql:// o postgres://"
        )
    return url


def runtime_database_bootstrap_enabled() -> bool:
    """Run schema creation locally, but never as a Railway boot side effect.

    Production migrations are applied before deployment.  This keeps the web
    and worker processes from taking DDL locks while the previous deployment is
    still serving traffic.  The explicit override remains available for a new
    empty environment.
    """
    configured = os.environ.get("DB_BOOTSTRAP_ON_STARTUP")
    if configured is not None:
        return configured.strip().lower() in {"1", "true", "yes", "on"}
    return not bool(os.environ.get("RAILWAY_ENVIRONMENT", "").strip())


def verify_runtime_schema(db, required_tables=RUNTIME_SCHEMA_TABLES) -> None:
    rows = db.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
          AND table_name = ANY(?)
        """,
        (list(required_tables),),
    ).fetchall()
    present = {str(row["table_name"]) for row in rows}
    missing = sorted(set(required_tables) - present)
    if missing:
        raise RuntimeError(
            "database_schema_migration_required:" + ",".join(missing)
        )
    # Columns written on every close: fail at boot, not on the first TP/SL.
    columns = db.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'operations'
          AND column_name = ANY(?)
        """,
        (list(RUNTIME_REQUIRED_OPERATION_COLUMNS),),
    ).fetchall()
    missing_columns = sorted(set(RUNTIME_REQUIRED_OPERATION_COLUMNS) - {str(row["column_name"]) for row in columns})
    if missing_columns:
        raise RuntimeError(
            "database_schema_migration_required:operations." + ",operations.".join(missing_columns)
        )


def _get_pg_pool() -> ConnectionPool:
    """Lazy-init a process-wide connection pool to avoid per-request TCP+TLS setup."""
    global _PG_POOL
    if _PG_POOL is None:
        _PG_POOL = ConnectionPool(
            conninfo=database_url(),
            min_size=int(os.environ.get("DB_POOL_MIN_SIZE", "0")),
            max_size=int(os.environ.get("DB_POOL_MAX_SIZE", "5")),
            kwargs={"row_factory": dict_row, "prepare_threshold": None},
            open=True,
            timeout=30,
        )
    return _PG_POOL


def close_pool() -> None:
    global _PG_POOL
    if _PG_POOL is not None:
        _PG_POOL.close(timeout=5)
        _PG_POOL = None


class CursorProxy:
    """Wraps a psycopg cursor and exposes a SQLite-style `lastrowid` attribute."""

    __slots__ = ("cursor", "lastrowid")

    def __init__(self, cursor, lastrowid: int | None = None):
        self.cursor = cursor
        self.lastrowid = lastrowid

    def fetchone(self):
        return self.cursor.fetchone()

    def fetchall(self):
        return self.cursor.fetchall()

    @property
    def rowcount(self) -> int:
        return self.cursor.rowcount


class DbSession:
    """Thin wrapper around a psycopg connection that translates legacy
    SQLite-style placeholders (`?`) and a few SQLite-only functions to
    PostgreSQL syntax, and emulates `cursor.lastrowid` via `RETURNING id`."""

    __slots__ = ("connection",)

    # Kept for backwards compatibility with callers that branched on engine.
    engine: str = "postgres"

    def __init__(self, connection):
        self.connection = connection

    def _ensure_transaction_schema(self) -> None:
        # Transaction-pool backends can retain a different session search_path
        # (e.g. a maintenance client's empty path). Pin the application schema
        # in EVERY new transaction, including after explicit commit/rollback.
        # SET LOCAL stays inside this transaction and does not alter other clients.
        info = getattr(self.connection, 'info', None)
        if getattr(info, 'transaction_status', None) == TransactionStatus.IDLE:
            self.connection.execute('SET LOCAL search_path TO public')

    def execute(self, query: str, params: tuple | list | None = None):
        self._ensure_transaction_schema()
        pg_query = self._q(query)
        if self._should_return_id(pg_query):
            pg_query = f"{pg_query.rstrip().rstrip(';')} RETURNING id"
            cursor = self.connection.execute(pg_query, self._p(params))
            row = cursor.fetchone()
            lastrowid = None
            if row is not None:
                lastrowid = row["id"] if isinstance(row, dict) else row[0]
            return CursorProxy(cursor=cursor, lastrowid=lastrowid)
        return self.connection.execute(pg_query, self._p(params))

    def executemany(self, query: str, seq_of_params):
        self._ensure_transaction_schema()
        return self.connection.executemany(self._q(query), seq_of_params)

    def executescript(self, script: str):
        self._ensure_transaction_schema()
        for statement in (s.strip() for s in script.split(";") if s.strip()):
            self.connection.execute(statement)

    def commit(self) -> None:
        self.connection.commit()

    def rollback(self) -> None:
        self.connection.rollback()

    @staticmethod
    def _q(query: str) -> str:
        translated = query.replace("?", "%s")
        translated = re.sub(r"\bGROUP_CONCAT\b", "string_agg", translated, flags=re.IGNORECASE)
        return translated

    @staticmethod
    def _p(params: tuple | list | None):
        if params is None:
            return ()
        return tuple(params)

    @staticmethod
    def _should_return_id(query: str) -> bool:
        lowered = query.strip().lower()
        return lowered.startswith("insert into ") and " returning " not in lowered


@contextmanager
def connect() -> Iterator[DbSession]:
    """Yield a DbSession backed by a pooled PostgreSQL connection.

    `pool.connection()` commits on clean exit, rolls back on exception,
    and returns the connection to the pool automatically.
    """
    pool = _get_pg_pool()
    with pool.connection() as connection:
        yield DbSession(connection=connection)


def row_to_dict(row) -> dict | None:
    if row is None:
        return None
    if isinstance(row, dict):
        return row
    return dict(row)


def init_db() -> None:
    id_type = "BIGSERIAL PRIMARY KEY"
    fk_type = "BIGINT"
    blob_type = "BYTEA"
    text_timestamp = "TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP"

    with connect() as db:
        # Web and worker boot from the same code and may initialize together.
        # Serialize DDL so concurrent Railway starts cannot deadlock while
        # creating tables and indexes.
        db.execute("SELECT pg_advisory_xact_lock(812937451)")
        db.executescript(
            f"""
            CREATE TABLE IF NOT EXISTS users (
                id {id_type},
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                starting_balance REAL NOT NULL DEFAULT 1000,
                cash_balance REAL NOT NULL DEFAULT 1000,
                avatar_path TEXT,
                avatar_mime_type TEXT,
                avatar_data {blob_type},
                avatar_updated_at TEXT,
                created_at {text_timestamp}
            );

            CREATE TABLE IF NOT EXISTS operations (
                id {id_type},
                user_id {fk_type} NOT NULL,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL CHECK(side IN ('long', 'short')),
                entry DOUBLE PRECISION NOT NULL,
                margin REAL NOT NULL,
                leverage REAL NOT NULL,
                time_horizon TEXT NOT NULL DEFAULT 'intraday_short',
                stop_loss DOUBLE PRECISION NOT NULL,
                take_profit DOUBLE PRECISION NOT NULL,
                status TEXT NOT NULL DEFAULT 'PENDING_ANALYSIS',
                created_at {text_timestamp},
                started_at TEXT,
                closed_at TEXT,
                close_price DOUBLE PRECISION,
                close_reason TEXT,
                final_pnl REAL,
                observation_until TEXT,
                observation_status TEXT,
                post_emotion TEXT,
                plan_followed TEXT,
                closing_note TEXT,
                observation_result TEXT,
                observation_result_at TEXT,
                observation_summary TEXT,
                learning_outcome TEXT,
                learning_summary TEXT,
                mode TEXT NOT NULL DEFAULT 'training',
                contest_season_id {fk_type},
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS recommendations (
                id {id_type},
                operation_id {fk_type},
                user_id {fk_type} NOT NULL,
                analysis_type TEXT NOT NULL,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                tp_probability REAL NOT NULL,
                sl_probability REAL NOT NULL,
                range_probability REAL NOT NULL,
                risk_level TEXT NOT NULL,
                setup_grade TEXT NOT NULL,
                confidence TEXT NOT NULL,
                training_decision TEXT NOT NULL,
                time_horizon TEXT NOT NULL DEFAULT 'intraday_short',
                parameter_advice_json TEXT NOT NULL,
                reasons_json TEXT NOT NULL,
                alerts_json TEXT NOT NULL,
                snapshot_json TEXT NOT NULL,
                analysis_json TEXT,
                engine_version TEXT NOT NULL,
                app_version TEXT,
                scoring_version TEXT,
                learning_schema_version TEXT,
                data_source_version TEXT,
                data_contract_version TEXT,
                created_at {text_timestamp},
                FOREIGN KEY(operation_id) REFERENCES operations(id) ON DELETE SET NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS price_ticks (
                id {id_type},
                operation_id {fk_type},
                symbol TEXT NOT NULL,
                price DOUBLE PRECISION NOT NULL,
                source TEXT NOT NULL,
                captured_at {text_timestamp},
                FOREIGN KEY(operation_id) REFERENCES operations(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS contest_seasons (
                id {id_type},
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                starts_at TEXT NOT NULL,
                ends_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'ACTIVE',
                starting_balance REAL NOT NULL DEFAULT 1000,
                finalized_at TEXT,
                winner_user_id {fk_type},
                winner_username TEXT,
                winner_equity REAL,
                winner_pnl REAL,
                final_leaderboard_json TEXT,
                created_at {text_timestamp}
            );

            CREATE TABLE IF NOT EXISTS contest_entries (
                id {id_type},
                season_id {fk_type} NOT NULL,
                user_id {fk_type} NOT NULL,
                starting_balance REAL NOT NULL DEFAULT 1000,
                cash_balance REAL NOT NULL DEFAULT 1000,
                created_at {text_timestamp},
                UNIQUE(season_id, user_id),
                FOREIGN KEY(season_id) REFERENCES contest_seasons(id) ON DELETE CASCADE,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS wallet_events (
                id {id_type},
                user_id {fk_type} NOT NULL,
                mode TEXT NOT NULL,
                event_type TEXT NOT NULL,
                amount REAL NOT NULL,
                balance_after REAL,
                operation_id {fk_type},
                contest_season_id {fk_type},
                note TEXT,
                created_at {text_timestamp},
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY(operation_id) REFERENCES operations(id) ON DELETE SET NULL,
                FOREIGN KEY(contest_season_id) REFERENCES contest_seasons(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS learning_evaluations (
                id {id_type},
                operation_id {fk_type} NOT NULL UNIQUE,
                user_id {fk_type} NOT NULL,
                recommendation_id {fk_type},
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                time_horizon TEXT NOT NULL,
                mode TEXT NOT NULL,
                close_reason TEXT,
                final_pnl REAL NOT NULL DEFAULT 0,
                plan_result TEXT NOT NULL,
                analysis_verdict TEXT NOT NULL,
                primary_lesson TEXT NOT NULL,
                failure_type TEXT,
                user_decision_quality TEXT,
                max_favorable_pct REAL,
                max_adverse_pct REAL,
                max_favorable_pnl REAL,
                max_adverse_pnl REAL,
                time_to_close_minutes REAL,
                would_hit_tp_after_manual INTEGER NOT NULL DEFAULT 0,
                would_hit_sl_after_manual INTEGER NOT NULL DEFAULT 0,
                setup_grade TEXT,
                risk_level TEXT,
                confidence TEXT,
                training_decision TEXT,
                tp_probability REAL,
                sl_probability REAL,
                range_probability REAL,
                technical_label TEXT,
                technical_score REAL,
                market_regime TEXT,
                direction_score REAL,
                confidence_score REAL,
                risk_reward_ratio REAL,
                risk_margin_pct REAL,
                reward_margin_pct REAL,
                leverage_bucket TEXT,
                app_version TEXT,
                scoring_version TEXT,
                learning_evaluator_version TEXT,
                learning_schema_version TEXT,
                data_source_version TEXT,
                data_contract_version TEXT,
                evidence_version TEXT,
                evidence_source TEXT,
                evidence_quality TEXT,
                evidence_status TEXT,
                evidence_path_resolution TEXT,
                evidence_start_at TEXT,
                evidence_end_at TEXT,
                evidence_candle_count INTEGER,
                evidence_expected_candles INTEGER,
                evidence_coverage_ratio REAL,
                first_plan_touch TEXT,
                first_plan_touch_at TEXT,
                first_post_close_touch TEXT,
                first_post_close_touch_at TEXT,
                reconstructed_plan_result TEXT,
                plan_result_consistency TEXT,
                evidence_reconstructed_at TIMESTAMPTZ,
                evidence_json TEXT,
                economic_normalization_version TEXT,
                economic_normalization_status TEXT,
                economic_exclusion_reason TEXT,
                economic_normalized_at TIMESTAMPTZ,
                closure_type TEXT,
                notional_amount DOUBLE PRECISION,
                initial_risk_pct DOUBLE PRECISION,
                initial_risk_amount DOUBLE PRECISION,
                unleveraged_return_pct DOUBLE PRECISION,
                margin_return_pct DOUBLE PRECISION,
                r_multiple DOUBLE PRECISION,
                economic_plan_outcome TEXT,
                economic_final_pnl DOUBLE PRECISION,
                economic_metrics_json TEXT,
                structured_json TEXT NOT NULL,
                created_at {text_timestamp},
                updated_at {text_timestamp},
                FOREIGN KEY(operation_id) REFERENCES operations(id) ON DELETE CASCADE,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY(recommendation_id) REFERENCES recommendations(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS learning_evidence_reconstructions (
                id {id_type},
                operation_id {fk_type} NOT NULL,
                evaluation_id {fk_type} NOT NULL,
                reconstruction_version TEXT NOT NULL,
                status TEXT NOT NULL,
                evidence_source TEXT NOT NULL,
                evidence_quality TEXT NOT NULL,
                path_resolution TEXT NOT NULL,
                before_json TEXT,
                after_json TEXT NOT NULL,
                evidence_json TEXT NOT NULL,
                created_at {text_timestamp},
                updated_at {text_timestamp},
                UNIQUE(operation_id, reconstruction_version),
                FOREIGN KEY(operation_id) REFERENCES operations(id) ON DELETE CASCADE,
                FOREIGN KEY(evaluation_id) REFERENCES learning_evaluations(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS learning_economic_normalizations (
                id {id_type},
                operation_id {fk_type} NOT NULL,
                evaluation_id {fk_type} NOT NULL,
                normalization_version TEXT NOT NULL,
                status TEXT NOT NULL,
                exclusion_reason TEXT,
                before_json TEXT,
                after_json TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                created_at {text_timestamp},
                updated_at {text_timestamp},
                UNIQUE(operation_id, normalization_version),
                FOREIGN KEY(operation_id) REFERENCES operations(id) ON DELETE CASCADE,
                FOREIGN KEY(evaluation_id) REFERENCES learning_evaluations(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS learning_legacy_reevaluations (
                id {id_type},
                operation_id {fk_type} NOT NULL,
                evaluation_id {fk_type} NOT NULL,
                reevaluation_version TEXT NOT NULL,
                review_schema_version TEXT NOT NULL,
                review_status TEXT NOT NULL,
                source_engine_version TEXT,
                source_learning_schema_version TEXT,
                source_data_contract_version TEXT,
                source_evaluation_created_at TIMESTAMPTZ,
                source_evaluation_updated_at TIMESTAMPTZ,
                source_bundle_sha256 TEXT NOT NULL,
                original_interpretation_json TEXT NOT NULL,
                reevaluated_contract_json TEXT NOT NULL,
                missing_fields_json TEXT NOT NULL,
                predictive_eligibility_json TEXT NOT NULL,
                outcome_class TEXT NOT NULL,
                outcome_status TEXT NOT NULL,
                reviewed_at TIMESTAMPTZ NOT NULL,
                created_at {text_timestamp},
                UNIQUE(operation_id, reevaluation_version),
                FOREIGN KEY(operation_id) REFERENCES operations(id) ON DELETE CASCADE,
                FOREIGN KEY(evaluation_id) REFERENCES learning_evaluations(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS challenger_model_artifacts (
                id {id_type},
                model_version TEXT NOT NULL UNIQUE,
                schema_version TEXT NOT NULL,
                deployment_state TEXT NOT NULL CHECK(deployment_state = 'shadow'),
                artifact_sha256 TEXT NOT NULL UNIQUE,
                artifact_json TEXT NOT NULL,
                registration_reason TEXT NOT NULL,
                registered_by TEXT NOT NULL,
                created_at {text_timestamp}
            );

            CREATE TABLE IF NOT EXISTS challenger_shadow_config_events (
                id {id_type},
                action TEXT NOT NULL,
                enabled BOOLEAN NOT NULL,
                selected_model_version TEXT,
                previous_event_id {fk_type},
                previous_model_version TEXT,
                rollback_target_event_id {fk_type},
                reason TEXT NOT NULL,
                requested_by TEXT NOT NULL,
                app_version TEXT NOT NULL,
                code_commit_sha TEXT,
                created_at {text_timestamp},
                FOREIGN KEY(selected_model_version)
                    REFERENCES challenger_model_artifacts(model_version) ON DELETE RESTRICT,
                FOREIGN KEY(previous_event_id)
                    REFERENCES challenger_shadow_config_events(id) ON DELETE RESTRICT,
                FOREIGN KEY(rollback_target_event_id)
                    REFERENCES challenger_shadow_config_events(id) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS challenger_shadow_runs (
                id {id_type},
                run_key TEXT NOT NULL UNIQUE,
                recommendation_id {fk_type} NOT NULL,
                config_event_id {fk_type},
                run_origin TEXT NOT NULL CHECK(run_origin IN ('live_analysis', 'offline_replay')),
                champion_engine_version TEXT NOT NULL,
                champion_scoring_version TEXT NOT NULL,
                champion_result_json TEXT NOT NULL,
                challenger_version TEXT NOT NULL,
                model_version TEXT,
                challenger_status TEXT NOT NULL CHECK(challenger_status IN ('blocked', 'shadow_prediction')),
                block_code TEXT,
                challenger_result_json TEXT NOT NULL,
                comparison_json TEXT NOT NULL,
                plan_contract_json TEXT NOT NULL,
                feature_snapshot_json TEXT NOT NULL,
                source_snapshot_sha256 TEXT NOT NULL,
                admission_matrix_sha256 TEXT NOT NULL,
                production_effect TEXT NOT NULL CHECK(production_effect = 'none'),
                app_version TEXT NOT NULL,
                created_at {text_timestamp},
                FOREIGN KEY(recommendation_id)
                    REFERENCES recommendations(id) ON DELETE RESTRICT,
                FOREIGN KEY(config_event_id)
                    REFERENCES challenger_shadow_config_events(id) ON DELETE RESTRICT,
                FOREIGN KEY(model_version)
                    REFERENCES challenger_model_artifacts(model_version) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS m6_prospective_runs (
                id {id_type},
                run_key TEXT NOT NULL UNIQUE,
                recommendation_id {fk_type} NOT NULL,
                runtime_version TEXT NOT NULL,
                m5_engine_version TEXT NOT NULL,
                m6_engine_version TEXT NOT NULL,
                run_status TEXT NOT NULL CHECK(run_status IN ('evaluated', 'blocked')),
                block_code TEXT,
                analysis_at TIMESTAMPTZ NOT NULL,
                data_cutoff_at TIMESTAMPTZ,
                evaluation_expires_at TIMESTAMPTZ NOT NULL,
                horizon_seconds INTEGER NOT NULL,
                plan_contract_json TEXT NOT NULL,
                feature_snapshot_json TEXT NOT NULL,
                m5_trace_json TEXT NOT NULL,
                probability_result_json TEXT NOT NULL,
                source_data_sha256 TEXT NOT NULL,
                production_effect TEXT NOT NULL CHECK(production_effect = 'none'),
                app_version TEXT NOT NULL,
                created_at {text_timestamp},
                FOREIGN KEY(recommendation_id)
                    REFERENCES recommendations(id) ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS recommendation_counterfactual_evaluations (
                id {id_type},
                run_key TEXT NOT NULL UNIQUE,
                recommendation_id {fk_type} NOT NULL,
                user_id {fk_type} NOT NULL,
                evaluator_version TEXT NOT NULL,
                schema_version TEXT NOT NULL,
                contract_quality TEXT NOT NULL DEFAULT 'exact'
                    CHECK(contract_quality IN (
                        'exact', 'legacy_upper_bound_proxy'
                    )),
                formal_learning_eligible BOOLEAN NOT NULL DEFAULT TRUE,
                analysis_at_source TEXT NOT NULL DEFAULT 'snapshot.analysis_at',
                data_cutoff_source TEXT NOT NULL
                    DEFAULT 'snapshot.data_cutoff_at',
                plan_source TEXT NOT NULL DEFAULT 'snapshot.explicit_levels',
                horizon_source TEXT NOT NULL
                    DEFAULT 'snapshot.evaluation_horizon_seconds',
                source_engine_version TEXT NOT NULL,
                source_scoring_version TEXT,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL CHECK(side IN ('long', 'short')),
                time_horizon TEXT NOT NULL,
                analysis_at TIMESTAMPTZ NOT NULL,
                data_cutoff_at TIMESTAMPTZ NOT NULL,
                evaluation_expires_at TIMESTAMPTZ NOT NULL,
                horizon_seconds INTEGER NOT NULL CHECK(horizon_seconds > 0),
                entry DOUBLE PRECISION NOT NULL CHECK(entry > 0),
                take_profit DOUBLE PRECISION NOT NULL CHECK(take_profit > 0),
                stop_loss DOUBLE PRECISION NOT NULL CHECK(stop_loss > 0),
                tp_probability DOUBLE PRECISION NOT NULL
                    CHECK(tp_probability BETWEEN 0 AND 1),
                sl_probability DOUBLE PRECISION NOT NULL
                    CHECK(sl_probability BETWEEN 0 AND 1),
                range_probability DOUBLE PRECISION NOT NULL
                    CHECK(range_probability BETWEEN 0 AND 1),
                evaluation_status TEXT NOT NULL
                    CHECK(evaluation_status IN ('evaluated', 'excluded')),
                exclusion_code TEXT,
                pretrade_status TEXT NOT NULL,
                pretrade_interval TEXT,
                feature_values_json TEXT NOT NULL
                    CHECK(jsonb_typeof(feature_values_json::jsonb) = 'object'),
                feature_payload_bytes INTEGER NOT NULL
                    CHECK(feature_payload_bytes > 0 AND feature_payload_bytes <= 4096),
                outcome_status TEXT NOT NULL,
                outcome_label TEXT CHECK(
                    outcome_label IS NULL OR outcome_label IN (
                        'tp_first_within_horizon',
                        'sl_first_within_horizon',
                        'neither_barrier_before_expiry'
                    )
                ),
                first_touch_at TIMESTAMPTZ,
                coverage_ratio DOUBLE PRECISION,
                candle_count INTEGER,
                expected_candle_count INTEGER,
                market_sha256 TEXT,
                source_snapshot_sha256 TEXT NOT NULL
                    CHECK(source_snapshot_sha256 ~ '^[0-9a-f]{{64}}$'),
                result_sha256 TEXT NOT NULL
                    CHECK(result_sha256 ~ '^[0-9a-f]{{64}}$'),
                evidence_source TEXT NOT NULL,
                production_effect TEXT NOT NULL CHECK(production_effect = 'none'),
                created_at {text_timestamp},
                UNIQUE(recommendation_id, evaluator_version),
                CHECK(
                    feature_payload_bytes = octet_length(
                        convert_to(feature_values_json, 'UTF8')
                    )
                ),
                CONSTRAINT counterfactual_probability_mass_valid CHECK(
                    abs(tp_probability + sl_probability + range_probability - 1.0)
                    <= 0.0000011
                ),
                CONSTRAINT counterfactual_contract_quality_valid CHECK(
                    (contract_quality = 'exact'
                        AND formal_learning_eligible = TRUE)
                    OR
                    (contract_quality = 'legacy_upper_bound_proxy'
                        AND formal_learning_eligible = FALSE)
                ),
                CONSTRAINT counterfactual_data_cutoff_valid CHECK(
                    data_cutoff_at <= analysis_at
                ),
                CONSTRAINT counterfactual_expiry_valid CHECK(
                    evaluation_expires_at = analysis_at
                        + make_interval(secs => horizon_seconds)
                ),
                CHECK(
                    (evaluation_status = 'evaluated'
                        AND exclusion_code IS NULL
                        AND outcome_label IS NOT NULL)
                    OR
                    (evaluation_status = 'excluded'
                        AND exclusion_code IS NOT NULL
                        AND outcome_label IS NULL)
                ),
                FOREIGN KEY(recommendation_id)
                    REFERENCES recommendations(id) ON DELETE RESTRICT,
                FOREIGN KEY(user_id)
                    REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS counterfactual_episode_grouping_runs (
                id {id_type},
                run_key TEXT NOT NULL UNIQUE
                    CHECK(run_key ~ '^[0-9a-f]{{64}}$'),
                grouping_version TEXT NOT NULL,
                source_dataset_sha256 TEXT NOT NULL
                    CHECK(source_dataset_sha256 ~ '^[0-9a-f]{{64}}$'),
                source_row_count INTEGER NOT NULL CHECK(source_row_count > 0),
                evaluated_row_count INTEGER NOT NULL
                    CHECK(evaluated_row_count BETWEEN 0 AND source_row_count),
                formal_evaluated_row_count INTEGER NOT NULL CHECK(
                    formal_evaluated_row_count BETWEEN 0 AND evaluated_row_count
                ),
                market_episode_count INTEGER NOT NULL
                    CHECK(market_episode_count > 0),
                horizon_episode_count INTEGER NOT NULL
                    CHECK(horizon_episode_count > 0),
                calendar_block_count INTEGER NOT NULL
                    CHECK(calendar_block_count > 0),
                summary_json TEXT NOT NULL
                    CHECK(jsonb_typeof(summary_json::jsonb) = 'object'),
                summary_bytes INTEGER NOT NULL CHECK(
                    summary_bytes > 0 AND summary_bytes <= 16384
                    AND summary_bytes = octet_length(
                        convert_to(summary_json, 'UTF8')
                    )
                ),
                result_sha256 TEXT NOT NULL
                    CHECK(result_sha256 ~ '^[0-9a-f]{{64}}$'),
                production_effect TEXT NOT NULL
                    CHECK(production_effect = 'none'),
                created_at {text_timestamp}
            );

            CREATE TABLE IF NOT EXISTS counterfactual_episode_memberships (
                id {id_type},
                run_id {fk_type} NOT NULL,
                evaluation_id {fk_type} NOT NULL,
                symbol TEXT NOT NULL,
                time_horizon TEXT NOT NULL,
                contract_quality TEXT NOT NULL CHECK(
                    contract_quality IN ('exact', 'legacy_upper_bound_proxy')
                ),
                evaluation_status TEXT NOT NULL
                    CHECK(evaluation_status IN ('evaluated', 'excluded')),
                formal_learning_eligible BOOLEAN NOT NULL,
                eligible_for_metrics BOOLEAN NOT NULL,
                formal_metric_eligible BOOLEAN NOT NULL,
                calendar_block_utc DATE NOT NULL,
                market_episode_key TEXT NOT NULL
                    CHECK(market_episode_key ~ '^[0-9a-f]{{64}}$'),
                horizon_episode_key TEXT NOT NULL
                    CHECK(horizon_episode_key ~ '^[0-9a-f]{{64}}$'),
                formal_market_episode_key TEXT CHECK(
                    formal_market_episode_key IS NULL
                    OR formal_market_episode_key ~ '^[0-9a-f]{{64}}$'
                ),
                formal_horizon_episode_key TEXT CHECK(
                    formal_horizon_episode_key IS NULL
                    OR formal_horizon_episode_key ~ '^[0-9a-f]{{64}}$'
                ),
                market_episode_size INTEGER NOT NULL
                    CHECK(market_episode_size > 0),
                market_episode_evaluated_size INTEGER NOT NULL CHECK(
                    market_episode_evaluated_size
                        BETWEEN 0 AND market_episode_size
                ),
                market_episode_formal_size INTEGER NOT NULL CHECK(
                    market_episode_formal_size
                        BETWEEN 0 AND market_episode_evaluated_size
                ),
                horizon_episode_size INTEGER NOT NULL
                    CHECK(horizon_episode_size > 0),
                horizon_episode_evaluated_size INTEGER NOT NULL CHECK(
                    horizon_episode_evaluated_size
                        BETWEEN 0 AND horizon_episode_size
                ),
                horizon_episode_formal_size INTEGER NOT NULL CHECK(
                    horizon_episode_formal_size
                        BETWEEN 0 AND horizon_episode_evaluated_size
                ),
                market_weight DOUBLE PRECISION NOT NULL
                    CHECK(market_weight BETWEEN 0 AND 1),
                horizon_weight DOUBLE PRECISION NOT NULL
                    CHECK(horizon_weight BETWEEN 0 AND 1),
                formal_market_weight DOUBLE PRECISION NOT NULL
                    CHECK(formal_market_weight BETWEEN 0 AND 1),
                formal_horizon_weight DOUBLE PRECISION NOT NULL
                    CHECK(formal_horizon_weight BETWEEN 0 AND 1),
                membership_sha256 TEXT NOT NULL
                    CHECK(membership_sha256 ~ '^[0-9a-f]{{64}}$'),
                production_effect TEXT NOT NULL
                    CHECK(production_effect = 'none'),
                created_at {text_timestamp},
                UNIQUE(run_id, evaluation_id),
                CHECK(
                    formal_learning_eligible = (contract_quality = 'exact')
                ),
                CHECK(eligible_for_metrics = (evaluation_status = 'evaluated')),
                CHECK(
                    formal_metric_eligible = (
                        eligible_for_metrics AND formal_learning_eligible
                    )
                ),
                CHECK(
                    (formal_metric_eligible
                        AND formal_market_episode_key IS NOT NULL
                        AND formal_horizon_episode_key IS NOT NULL)
                    OR
                    (NOT formal_metric_eligible
                        AND formal_market_episode_key IS NULL
                        AND formal_horizon_episode_key IS NULL)
                ),
                CHECK(
                    (eligible_for_metrics
                        AND market_weight > 0 AND horizon_weight > 0)
                    OR
                    (NOT eligible_for_metrics
                        AND market_weight = 0 AND horizon_weight = 0)
                ),
                CHECK(
                    (formal_metric_eligible
                        AND formal_market_weight > 0
                        AND formal_horizon_weight > 0)
                    OR
                    (NOT formal_metric_eligible
                        AND formal_market_weight = 0
                        AND formal_horizon_weight = 0)
                ),
                FOREIGN KEY(run_id)
                    REFERENCES counterfactual_episode_grouping_runs(id)
                    ON DELETE RESTRICT,
                FOREIGN KEY(evaluation_id)
                    REFERENCES recommendation_counterfactual_evaluations(id)
                    ON DELETE RESTRICT
            );

            CREATE TABLE IF NOT EXISTS limit_learning_snapshots (
                id {id_type},
                operation_id {fk_type} NOT NULL,
                recommendation_id {fk_type},
                analysis_id TEXT NOT NULL,
                snapshot_type TEXT NOT NULL
                    CHECK(snapshot_type IN ('placement', 'activation', 'closure')),
                snapshot_schema_version TEXT NOT NULL
                    CHECK(snapshot_schema_version = 'limit-learning-snapshot-v0.1'),
                event_at TIMESTAMPTZ NOT NULL,
                selected_case_day DATE,
                daily_slot SMALLINT,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL CHECK(side IN ('long', 'short')),
                time_horizon TEXT NOT NULL,
                learning_label TEXT,
                payload_sha256 TEXT NOT NULL
                    CHECK(payload_sha256 ~ '^[0-9a-f]{{64}}$'),
                payload_bytes INTEGER NOT NULL,
                payload_json TEXT NOT NULL
                    CHECK(jsonb_typeof(payload_json::jsonb) = 'object'),
                production_effect TEXT NOT NULL
                    CHECK(production_effect = 'none'),
                created_at {text_timestamp},
                UNIQUE(operation_id, snapshot_type),
                CHECK(
                    payload_bytes = octet_length(convert_to(payload_json, 'UTF8'))
                ),
                CHECK(
                    payload_bytes > 0 AND payload_bytes <= CASE snapshot_type
                        WHEN 'placement' THEN {LIMIT_ORDER_SNAPSHOT_BYTE_BUDGETS['placement']}
                        WHEN 'activation' THEN {LIMIT_ORDER_SNAPSHOT_BYTE_BUDGETS['activation']}
                        WHEN 'closure' THEN {LIMIT_ORDER_SNAPSHOT_BYTE_BUDGETS['closure']}
                    END
                ),
                CHECK(
                    (
                        snapshot_type = 'placement'
                        AND selected_case_day IS NOT NULL
                        AND daily_slot IS NOT NULL
                        AND selected_case_day = (event_at AT TIME ZONE 'UTC')::date
                        AND daily_slot BETWEEN 1 AND {LIMIT_ORDER_MAX_SELECTED_CASES_PER_UTC_DAY}
                    ) OR (
                        snapshot_type <> 'placement'
                        AND selected_case_day IS NULL
                        AND daily_slot IS NULL
                    )
                ),
                CHECK(
                    (snapshot_type = 'closure' AND learning_label IS NOT NULL)
                    OR (snapshot_type <> 'closure' AND learning_label IS NULL)
                ),
                FOREIGN KEY(operation_id)
                    REFERENCES operations(id) ON DELETE RESTRICT,
                FOREIGN KEY(recommendation_id)
                    REFERENCES recommendations(id) ON DELETE RESTRICT
            );
            """
        )
        ensure_market_price_state_table(db)
        ensure_worker_status_table(db)
        ensure_operation_observation_tables(db)
        ensure_observational_learning_base_tables(db)
        ensure_numeric_evolution_table(db)
        ensure_request_budget_table(db)
        ensure_column(db, "operations", "observation_until", "TEXT")
        ensure_column(db, "operations", "observation_status", "TEXT")
        ensure_column(db, "operations", "observation_result", "TEXT")
        ensure_column(db, "operations", "observation_result_at", "TEXT")
        ensure_column(db, "operations", "observation_summary", "TEXT")
        ensure_column(db, "operations", "learning_outcome", "TEXT")
        ensure_column(db, "operations", "learning_summary", "TEXT")
        ensure_column(db, "operations", "exit_evidence_json", "TEXT")
        # Realized cost breakdown (cost_model.py). final_pnl is net when cost_model_version is set;
        # older rows keep their original gross final_pnl and NULL here.
        ensure_column(db, "operations", "gross_pnl", "DOUBLE PRECISION")
        ensure_column(db, "operations", "fee_pnl", "DOUBLE PRECISION")
        ensure_column(db, "operations", "funding_pnl", "DOUBLE PRECISION")
        ensure_column(db, "operations", "cost_model_version", "TEXT")
        ensure_column(db, "operations", "cost_details_json", "TEXT")
        # 1 = close at market when the chosen horizon ends (limit orders always expire by contract).
        ensure_column(db, "operations", "auto_close", "INTEGER")
        ensure_column(db, "operations", "time_horizon", "TEXT NOT NULL DEFAULT 'intraday_short'")
        ensure_column(db, "operations", "mode", "TEXT NOT NULL DEFAULT 'training'")
        ensure_column(db, "operations", "contest_season_id", "BIGINT")
        ensure_column(db, "users", "starting_balance", "REAL NOT NULL DEFAULT 1000")
        ensure_column(db, "users", "cash_balance", "REAL NOT NULL DEFAULT 1000")
        ensure_column(db, "users", "avatar_path", "TEXT")
        ensure_column(db, "users", "avatar_mime_type", "TEXT")
        ensure_column(db, "users", "avatar_data", blob_type)
        ensure_column(db, "users", "avatar_updated_at", "TEXT")
        ensure_column(db, "contest_seasons", "finalized_at", "TEXT")
        ensure_column(db, "contest_seasons", "winner_user_id", "BIGINT")
        ensure_column(db, "contest_seasons", "winner_username", "TEXT")
        ensure_column(db, "contest_seasons", "winner_equity", "REAL")
        ensure_column(db, "contest_seasons", "winner_pnl", "REAL")
        ensure_column(db, "contest_seasons", "final_leaderboard_json", "TEXT")
        ensure_column(db, "recommendations", "analysis_json", "TEXT")
        ensure_column(db, "recommendations", "time_horizon", "TEXT NOT NULL DEFAULT 'intraday_short'")
        ensure_column(db, "recommendations", "app_version", "TEXT")
        ensure_column(db, "recommendations", "scoring_version", "TEXT")
        ensure_column(db, "recommendations", "learning_schema_version", "TEXT")
        ensure_column(db, "recommendations", "data_source_version", "TEXT")
        ensure_column(db, "recommendations", "data_contract_version", "TEXT")
        ensure_column(db, "learning_evaluations", "app_version", "TEXT")
        ensure_column(db, "learning_evaluations", "scoring_version", "TEXT")
        ensure_column(db, "learning_evaluations", "learning_evaluator_version", "TEXT")
        ensure_column(db, "learning_evaluations", "learning_schema_version", "TEXT")
        ensure_column(db, "learning_evaluations", "data_source_version", "TEXT")
        ensure_column(db, "learning_evaluations", "data_contract_version", "TEXT")
        ensure_column(db, "learning_evaluations", "evidence_version", "TEXT")
        ensure_column(db, "learning_evaluations", "evidence_source", "TEXT")
        ensure_column(db, "learning_evaluations", "evidence_quality", "TEXT")
        ensure_column(db, "learning_evaluations", "evidence_status", "TEXT")
        ensure_column(db, "learning_evaluations", "evidence_path_resolution", "TEXT")
        ensure_column(db, "learning_evaluations", "evidence_start_at", "TEXT")
        ensure_column(db, "learning_evaluations", "evidence_end_at", "TEXT")
        ensure_column(db, "learning_evaluations", "evidence_candle_count", "INTEGER")
        ensure_column(db, "learning_evaluations", "evidence_expected_candles", "INTEGER")
        ensure_column(db, "learning_evaluations", "evidence_coverage_ratio", "REAL")
        ensure_column(db, "learning_evaluations", "first_plan_touch", "TEXT")
        ensure_column(db, "learning_evaluations", "first_plan_touch_at", "TEXT")
        ensure_column(db, "learning_evaluations", "first_post_close_touch", "TEXT")
        ensure_column(db, "learning_evaluations", "first_post_close_touch_at", "TEXT")
        ensure_column(db, "learning_evaluations", "reconstructed_plan_result", "TEXT")
        ensure_column(db, "learning_evaluations", "plan_result_consistency", "TEXT")
        ensure_column(db, "learning_evaluations", "evidence_reconstructed_at", "TIMESTAMPTZ")
        ensure_column(db, "learning_evaluations", "evidence_json", "TEXT")
        ensure_column(db, "learning_evaluations", "economic_normalization_version", "TEXT")
        ensure_column(db, "learning_evaluations", "economic_normalization_status", "TEXT")
        ensure_column(db, "learning_evaluations", "economic_exclusion_reason", "TEXT")
        ensure_column(db, "learning_evaluations", "economic_normalized_at", "TIMESTAMPTZ")
        ensure_column(db, "learning_evaluations", "closure_type", "TEXT")
        ensure_column(db, "learning_evaluations", "notional_amount", "DOUBLE PRECISION")
        ensure_column(db, "learning_evaluations", "initial_risk_pct", "DOUBLE PRECISION")
        ensure_column(db, "learning_evaluations", "initial_risk_amount", "DOUBLE PRECISION")
        ensure_column(db, "learning_evaluations", "unleveraged_return_pct", "DOUBLE PRECISION")
        ensure_column(db, "learning_evaluations", "margin_return_pct", "DOUBLE PRECISION")
        ensure_column(db, "learning_evaluations", "r_multiple", "DOUBLE PRECISION")
        ensure_column(db, "learning_evaluations", "economic_plan_outcome", "TEXT")
        ensure_column(db, "learning_evaluations", "economic_final_pnl", "DOUBLE PRECISION")
        ensure_column(db, "learning_evaluations", "economic_metrics_json", "TEXT")
        ensure_column(db, "learning_evaluations", "updated_at", text_timestamp)
        db.execute("UPDATE users SET starting_balance = 1000 WHERE starting_balance IS NULL")
        db.execute("UPDATE users SET cash_balance = 1000 WHERE cash_balance IS NULL")
        db.execute("UPDATE operations SET mode = 'training' WHERE mode IS NULL OR mode = ''")
        db.execute("UPDATE operations SET time_horizon = 'intraday_short' WHERE time_horizon IS NULL OR time_horizon = ''")
        db.execute("UPDATE recommendations SET time_horizon = 'intraday_short' WHERE time_horizon IS NULL OR time_horizon = ''")
        # Do not carry bootstrap locks from every table into the index phase.
        # Railway replaces the web service while the worker keeps reading and
        # writing the same database; holding the market-state lock and then
        # asking for a contest-table lock can deadlock with an in-flight worker
        # transaction that acquired those relations in the opposite order.
        # Everything above is idempotent, so this is a safe transaction
        # boundary and leaves the following index/constraint phase retryable.
        db.commit()
        create_indexes(db)
        ensure_market_price_precision(db)
        ensure_economic_metric_precision(db)
        secure_internal_learning_tables(db)
        ensure_legacy_reevaluations_append_only(db)
        ensure_challenger_shadow_append_only(db)
        ensure_counterfactual_append_only(db)
        ensure_counterfactual_episode_append_only(db)
        ensure_challenger_shadow_baseline(db)
        backfill_recommendation_links(db)


def ensure_column(db: DbSession, table: str, column: str, definition: str) -> None:
    exists = db.execute(
        """
        SELECT 1
        FROM information_schema.columns
        WHERE table_name = %s AND column_name = %s
        LIMIT 1
        """,
        (table, column),
    ).fetchone()
    if not exists:
        db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def create_indexes(db: DbSession) -> None:
    db.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_operations_user_mode_status ON operations(user_id, mode, status);
        CREATE INDEX IF NOT EXISTS idx_operations_contest ON operations(contest_season_id, user_id);
        CREATE INDEX IF NOT EXISTS idx_price_ticks_operation_time ON price_ticks(operation_id, captured_at);
        CREATE INDEX IF NOT EXISTS idx_recommendations_user_operation ON recommendations(user_id, operation_id);
        CREATE INDEX IF NOT EXISTS idx_wallet_events_user_mode ON wallet_events(user_id, mode, created_at);
        CREATE INDEX IF NOT EXISTS idx_contest_entries_season ON contest_entries(season_id, user_id);
        CREATE INDEX IF NOT EXISTS idx_learning_evaluations_user_horizon ON learning_evaluations(user_id, time_horizon, side);
        CREATE INDEX IF NOT EXISTS idx_learning_evaluations_pattern ON learning_evaluations(symbol, side, time_horizon, plan_result);
        CREATE INDEX IF NOT EXISTS idx_learning_evidence_status ON learning_evidence_reconstructions(status, evidence_quality);
        CREATE INDEX IF NOT EXISTS idx_learning_evidence_evaluation ON learning_evidence_reconstructions(evaluation_id);
        CREATE INDEX IF NOT EXISTS idx_learning_economic_status ON learning_economic_normalizations(status, exclusion_reason);
        CREATE INDEX IF NOT EXISTS idx_learning_economic_evaluation ON learning_economic_normalizations(evaluation_id);
        CREATE INDEX IF NOT EXISTS idx_learning_evaluations_economics ON learning_evaluations(economic_normalization_status, closure_type);
        CREATE INDEX IF NOT EXISTS idx_learning_legacy_review_status ON learning_legacy_reevaluations(review_status, outcome_class);
        CREATE INDEX IF NOT EXISTS idx_learning_legacy_review_evaluation ON learning_legacy_reevaluations(evaluation_id);
        CREATE INDEX IF NOT EXISTS idx_challenger_artifacts_state ON challenger_model_artifacts(deployment_state, created_at);
        CREATE INDEX IF NOT EXISTS idx_challenger_config_selected_model ON challenger_shadow_config_events(selected_model_version);
        CREATE INDEX IF NOT EXISTS idx_challenger_config_previous_event ON challenger_shadow_config_events(previous_event_id);
        CREATE INDEX IF NOT EXISTS idx_challenger_config_rollback_target ON challenger_shadow_config_events(rollback_target_event_id);
        CREATE INDEX IF NOT EXISTS idx_challenger_shadow_recommendation ON challenger_shadow_runs(recommendation_id);
        CREATE INDEX IF NOT EXISTS idx_challenger_shadow_config ON challenger_shadow_runs(config_event_id);
        CREATE INDEX IF NOT EXISTS idx_challenger_shadow_model ON challenger_shadow_runs(model_version);
        CREATE INDEX IF NOT EXISTS idx_challenger_shadow_status ON challenger_shadow_runs(challenger_status, block_code, created_at);
        CREATE INDEX IF NOT EXISTS idx_m6_prospective_recommendation ON m6_prospective_runs(recommendation_id);
        CREATE INDEX IF NOT EXISTS idx_m6_prospective_status ON m6_prospective_runs(run_status, block_code, created_at);
        CREATE INDEX IF NOT EXISTS idx_m6_prospective_expiry ON m6_prospective_runs(evaluation_expires_at, run_status);
        CREATE INDEX IF NOT EXISTS idx_counterfactual_learning_slice ON recommendation_counterfactual_evaluations(evaluation_status, time_horizon, side, analysis_at);
        CREATE INDEX IF NOT EXISTS idx_counterfactual_engine ON recommendation_counterfactual_evaluations(source_engine_version, evaluation_status);
        CREATE INDEX IF NOT EXISTS idx_counterfactual_user ON recommendation_counterfactual_evaluations(user_id);
        CREATE INDEX IF NOT EXISTS idx_counterfactual_episode_evaluation ON counterfactual_episode_memberships(evaluation_id);
        CREATE INDEX IF NOT EXISTS idx_counterfactual_episode_market ON counterfactual_episode_memberships(run_id, market_episode_key);
        CREATE INDEX IF NOT EXISTS idx_counterfactual_episode_horizon ON counterfactual_episode_memberships(run_id, formal_metric_eligible, time_horizon, formal_horizon_episode_key);
        CREATE INDEX IF NOT EXISTS idx_limit_learning_study ON limit_learning_snapshots(snapshot_type, symbol, side, time_horizon, event_at);
        CREATE UNIQUE INDEX IF NOT EXISTS idx_limit_learning_daily_slot ON limit_learning_snapshots(selected_case_day, daily_slot) WHERE snapshot_type = 'placement';
        CREATE INDEX IF NOT EXISTS idx_limit_learning_recommendation ON limit_learning_snapshots(recommendation_id) WHERE recommendation_id IS NOT NULL;
        """
    )


def secure_internal_learning_tables(db: DbSession) -> None:
    db.executescript(
        """
        ALTER TABLE learning_evidence_reconstructions ENABLE ROW LEVEL SECURITY;
        ALTER TABLE learning_economic_normalizations ENABLE ROW LEVEL SECURITY;
        ALTER TABLE learning_legacy_reevaluations ENABLE ROW LEVEL SECURITY;
        ALTER TABLE challenger_model_artifacts ENABLE ROW LEVEL SECURITY;
        ALTER TABLE challenger_shadow_config_events ENABLE ROW LEVEL SECURITY;
        ALTER TABLE challenger_shadow_runs ENABLE ROW LEVEL SECURITY;
        ALTER TABLE m6_prospective_runs ENABLE ROW LEVEL SECURITY;
        ALTER TABLE recommendation_counterfactual_evaluations ENABLE ROW LEVEL SECURITY;
        ALTER TABLE counterfactual_episode_grouping_runs ENABLE ROW LEVEL SECURITY;
        ALTER TABLE counterfactual_episode_memberships ENABLE ROW LEVEL SECURITY;
        ALTER TABLE limit_learning_snapshots ENABLE ROW LEVEL SECURITY;
        REVOKE ALL PRIVILEGES ON TABLE learning_evidence_reconstructions FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE learning_economic_normalizations FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE learning_legacy_reevaluations FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE challenger_model_artifacts FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE challenger_shadow_config_events FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE challenger_shadow_runs FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE m6_prospective_runs FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE recommendation_counterfactual_evaluations FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE counterfactual_episode_grouping_runs FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE counterfactual_episode_memberships FROM anon, authenticated;
        REVOKE ALL PRIVILEGES ON TABLE limit_learning_snapshots FROM anon, authenticated;
        REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON TABLE learning_legacy_reevaluations FROM service_role;
        REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON TABLE challenger_model_artifacts FROM service_role;
        REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON TABLE challenger_shadow_config_events FROM service_role;
        REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON TABLE challenger_shadow_runs FROM service_role;
        REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON TABLE m6_prospective_runs FROM service_role;
        REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON TABLE recommendation_counterfactual_evaluations FROM service_role;
        REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON TABLE counterfactual_episode_grouping_runs FROM service_role;
        REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON TABLE counterfactual_episode_memberships FROM service_role;
        REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
            ON TABLE limit_learning_snapshots FROM service_role;
        GRANT SELECT, INSERT ON TABLE learning_legacy_reevaluations TO service_role;
        GRANT SELECT, INSERT ON TABLE challenger_model_artifacts TO service_role;
        GRANT SELECT, INSERT ON TABLE challenger_shadow_config_events TO service_role;
        GRANT SELECT, INSERT ON TABLE challenger_shadow_runs TO service_role;
        GRANT SELECT, INSERT ON TABLE m6_prospective_runs TO service_role;
        GRANT SELECT, INSERT ON TABLE recommendation_counterfactual_evaluations TO service_role;
        GRANT SELECT, INSERT ON TABLE counterfactual_episode_grouping_runs TO service_role;
        GRANT SELECT, INSERT ON TABLE counterfactual_episode_memberships TO service_role;
        GRANT SELECT, INSERT ON TABLE limit_learning_snapshots TO service_role;
        GRANT USAGE, SELECT
            ON SEQUENCE learning_legacy_reevaluations_id_seq TO service_role;
        GRANT USAGE, SELECT
            ON SEQUENCE challenger_model_artifacts_id_seq TO service_role;
        GRANT USAGE, SELECT
            ON SEQUENCE challenger_shadow_config_events_id_seq TO service_role;
        GRANT USAGE, SELECT
            ON SEQUENCE challenger_shadow_runs_id_seq TO service_role;
        GRANT USAGE, SELECT
            ON SEQUENCE m6_prospective_runs_id_seq TO service_role;
        GRANT USAGE, SELECT
            ON SEQUENCE recommendation_counterfactual_evaluations_id_seq TO service_role;
        GRANT USAGE, SELECT
            ON SEQUENCE counterfactual_episode_grouping_runs_id_seq TO service_role;
        GRANT USAGE, SELECT
            ON SEQUENCE counterfactual_episode_memberships_id_seq TO service_role;
        GRANT USAGE, SELECT
            ON SEQUENCE limit_learning_snapshots_id_seq TO service_role;
        """
    )


def ensure_legacy_reevaluations_append_only(db: DbSession) -> None:
    rules = {
        row_to_dict(row)["rulename"]
        for row in db.execute(
            """
            SELECT rulename
            FROM pg_rules
            WHERE schemaname = 'public'
              AND tablename = 'learning_legacy_reevaluations'
            """
        ).fetchall()
    }
    if "learning_legacy_reevaluations_no_update" not in rules:
        db.execute(
            """
            CREATE RULE learning_legacy_reevaluations_no_update AS
            ON UPDATE TO learning_legacy_reevaluations
            DO INSTEAD NOTHING
            """
        )
    if "learning_legacy_reevaluations_no_delete" not in rules:
        db.execute(
            """
            CREATE RULE learning_legacy_reevaluations_no_delete AS
            ON DELETE TO learning_legacy_reevaluations
            DO INSTEAD NOTHING
            """
        )


def ensure_challenger_shadow_append_only(db: DbSession) -> None:
    for table in (
        "challenger_model_artifacts",
        "challenger_shadow_config_events",
        "challenger_shadow_runs",
        "m6_prospective_runs",
        "limit_learning_snapshots",
    ):
        rules = {
            row_to_dict(row)["rulename"]
            for row in db.execute(
                """
                SELECT rulename
                FROM pg_rules
                WHERE schemaname = 'public'
                  AND tablename = ?
                """,
                (table,),
            ).fetchall()
        }
        for operation in ("update", "delete"):
            rule_name = f"{table}_no_{operation}"
            if rule_name in rules:
                continue
            db.execute(
                f"""
                CREATE RULE {rule_name} AS
                ON {operation.upper()} TO {table}
                DO INSTEAD NOTHING
                """
            )


def ensure_counterfactual_append_only(db: DbSession) -> None:
    """Protect counterfactual rows without blocking idempotent ON CONFLICT."""
    db.execute(
        "DROP RULE IF EXISTS recommendation_counterfactual_evaluations_no_update "
        "ON recommendation_counterfactual_evaluations"
    )
    db.execute(
        "DROP RULE IF EXISTS recommendation_counterfactual_evaluations_no_delete "
        "ON recommendation_counterfactual_evaluations"
    )
    db.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_counterfactual_evaluation_mutation()
        RETURNS TRIGGER
        LANGUAGE plpgsql
        SET search_path = ''
        AS $$
        BEGIN
            RETURN NULL;
        END;
        $$
        """
    )
    db.execute(
        """
        REVOKE ALL ON FUNCTION prevent_counterfactual_evaluation_mutation()
        FROM PUBLIC, anon, authenticated, service_role
        """
    )
    trigger_exists = db.execute(
        """
        SELECT 1
        FROM pg_trigger
        WHERE tgrelid = 'recommendation_counterfactual_evaluations'::regclass
          AND tgname = 'recommendation_counterfactual_evaluations_append_only'
          AND NOT tgisinternal
        """
    ).fetchone()
    if not trigger_exists:
        db.execute(
            """
            CREATE TRIGGER recommendation_counterfactual_evaluations_append_only
            BEFORE UPDATE OR DELETE
            ON recommendation_counterfactual_evaluations
            FOR EACH ROW
            EXECUTE FUNCTION prevent_counterfactual_evaluation_mutation()
            """
        )


def ensure_counterfactual_episode_append_only(db: DbSession) -> None:
    """Freeze each explicit dependency snapshot after it is inserted."""
    db.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_counterfactual_episode_mutation()
        RETURNS TRIGGER
        LANGUAGE plpgsql
        SET search_path = ''
        AS $$
        BEGIN
            RETURN NULL;
        END;
        $$
        """
    )
    db.execute(
        """
        REVOKE ALL ON FUNCTION prevent_counterfactual_episode_mutation()
        FROM PUBLIC, anon, authenticated, service_role
        """
    )
    for table in (
        "counterfactual_episode_grouping_runs",
        "counterfactual_episode_memberships",
    ):
        trigger_name = f"{table}_append_only"
        exists = db.execute(
            """
            SELECT 1
            FROM pg_trigger
            WHERE tgrelid = to_regclass(?)
              AND tgname = ?
              AND NOT tgisinternal
            """,
            (table, trigger_name),
        ).fetchone()
        if exists:
            continue
        db.execute(
            f"""
            CREATE TRIGGER {trigger_name}
            BEFORE UPDATE OR DELETE
            ON {table}
            FOR EACH ROW
            EXECUTE FUNCTION prevent_counterfactual_episode_mutation()
            """
        )


def ensure_challenger_shadow_baseline(db: DbSession) -> None:
    db.execute(
        """
        INSERT INTO challenger_shadow_config_events (
            action, enabled, selected_model_version, previous_event_id,
            previous_model_version, rollback_target_event_id, reason,
            requested_by, app_version, code_commit_sha
        )
        SELECT
            'initialize_disabled', FALSE, NULL, NULL, NULL, NULL,
            'Fase 6: estado seguro inicial sin artefacto aprobado',
            'system_migration', ?, NULL
        WHERE NOT EXISTS (
            SELECT 1 FROM challenger_shadow_config_events
        )
        """,
        (APP_VERSION,),
    )


def ensure_economic_metric_precision(db: DbSession) -> None:
    for column in (
        "notional_amount",
        "initial_risk_pct",
        "initial_risk_amount",
        "unleveraged_return_pct",
        "margin_return_pct",
        "r_multiple",
        "economic_final_pnl",
    ):
        current = db.execute(
            """
            SELECT data_type
            FROM information_schema.columns
            WHERE table_name = %s AND column_name = %s
            LIMIT 1
            """,
            ("learning_evaluations", column),
        ).fetchone()
        if current and current["data_type"] == "double precision":
            continue
        db.execute(
            f"""
            ALTER TABLE learning_evaluations
            ALTER COLUMN {column} TYPE DOUBLE PRECISION
            USING {column}::DOUBLE PRECISION
            """
        )


def ensure_market_price_precision(db: DbSession) -> None:
    price_columns = {
        "operations": (
            "entry",
            "stop_loss",
            "take_profit",
            "close_price",
            "requested_entry",
            "trigger_price",
        ),
        "price_ticks": ("price",),
    }
    for table, columns in price_columns.items():
        for column in columns:
            current = db.execute(
                """
                SELECT data_type
                FROM information_schema.columns
                WHERE table_name = ? AND column_name = ?
                LIMIT 1
                """,
                (table, column),
            ).fetchone()
            if not current or current["data_type"] == "double precision":
                continue
            db.execute(
                f"""
                ALTER TABLE {table}
                ALTER COLUMN {column} TYPE DOUBLE PRECISION
                USING {column}::DOUBLE PRECISION
                """
            )


# Legacy repair for operations created before the client sent recommendation_id.
# Only an analysis of the same plan made just before the operation may be linked:
# an old analysis or one for another horizon would give the operation a wrong
# evaluation deadline and wrong learning inputs.
RECOMMENDATION_LINK_MAX_AGE_MINUTES = 30


def backfill_recommendation_links(db: DbSession) -> None:
    operations = db.execute(
        """
        SELECT id, user_id, symbol, side, time_horizon, created_at
        FROM operations
        WHERE id NOT IN (
            SELECT operation_id FROM recommendations WHERE operation_id IS NOT NULL
        )
        """
    ).fetchall()
    for operation in operations:
        recommendation = db.execute(
            """
            SELECT id FROM recommendations
            WHERE user_id = ?
              AND symbol = ?
              AND side = ?
              AND operation_id IS NULL
              AND analysis_type = 'pre_trade'
              AND time_horizon = ?
              AND created_at <= ?
              AND created_at >= ?
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (
                operation["user_id"],
                operation["symbol"],
                operation["side"],
                operation["time_horizon"],
                operation["created_at"],
                _minutes_before(operation["created_at"], RECOMMENDATION_LINK_MAX_AGE_MINUTES),
            ),
        ).fetchone()
        if recommendation:
            db.execute(
                "UPDATE recommendations SET operation_id = ? WHERE id = ?",
                (operation["id"], recommendation["id"]),
            )


def _minutes_before(value, minutes: int):
    from datetime import datetime, timedelta, timezone
    moment = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment - timedelta(minutes=int(minutes))
