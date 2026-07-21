"""Small database boundary supporting SQLite locally and PostgreSQL in production."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
LEGACY_CATEGORY_IDS = {
    "phone": "CAT-01", "laptop": "CAT-02", "earbuds": "CAT-04", "wallet": "CAT-09",
    "id_card": "CAT-11", "keys": "CAT-13", "notebook": "CAT-20", "umbrella": "CAT-17",
}


def database_url() -> str | None:
    configured = os.getenv("LOSTLINK_DATABASE_URL", "").strip()
    return configured or None


def using_postgres() -> bool:
    return bool(database_url() and database_url().startswith(("postgres://", "postgresql://")))


def database_path() -> str:
    configured = os.getenv("LOSTLINK_DATABASE", "lostlink.db")
    path = Path(configured)
    return str(path if path.is_absolute() else ROOT / path)


class PostgresConnection:
    dialect = "postgres"

    def __init__(self, url: str):
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as error:  # pragma: no cover - exercised only in deployment
            raise RuntimeError("PostgreSQL requires psycopg. Install backend requirements first.") from error
        self._connection = psycopg.connect(url, autocommit=True, row_factory=dict_row)

    @staticmethod
    def _sql(statement: str) -> str:
        if statement.strip().upper() == "BEGIN IMMEDIATE":
            return "BEGIN"
        return statement.replace("?", "%s")

    def execute(self, statement: str, params: tuple[Any, ...] | list[Any] | None = None):
        return self._connection.execute(self._sql(statement), params or ())

    def executescript(self, script: str) -> None:
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()

    def close(self) -> None:
        self._connection.close()


def connect():
    if using_postgres():
        return PostgresConnection(database_url() or "")
    connection = sqlite3.connect(database_path(), check_same_thread=False, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _production_database_guard() -> None:
    if os.getenv("LOSTLINK_ENV", "development").casefold() == "production" and not using_postgres():
        raise RuntimeError("Production LostLink requires LOSTLINK_DATABASE_URL with a PostgreSQL URL; SQLite is development/test only.")


def init_db() -> None:
    _production_database_guard()
    connection = connect()
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            role TEXT NOT NULL,
            name TEXT NOT NULL,
            email TEXT NOT NULL DEFAULT '',
            phone TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS found_items (
            id TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            taxonomy_version TEXT NOT NULL DEFAULT '',
            risk_level TEXT NOT NULL,
            public_description TEXT NOT NULL,
            private_description TEXT NOT NULL DEFAULT '',
            private_location_detail TEXT NOT NULL DEFAULT '',
            hidden_evidence_hash TEXT,
            found_location TEXT NOT NULL,
            found_time TEXT NOT NULL,
            reported_by TEXT,
            custody_status TEXT NOT NULL,
            handover_qr_id TEXT NOT NULL UNIQUE,
            handover_expires_at TEXT NOT NULL,
            storage_location TEXT,
            retention_deadline TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS lost_reports (
            id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            category TEXT NOT NULL,
            taxonomy_version TEXT NOT NULL DEFAULT '',
            description TEXT NOT NULL,
            lost_location TEXT NOT NULL,
            private_location_detail TEXT NOT NULL DEFAULT '',
            lost_time_start TEXT NOT NULL,
            lost_time_end TEXT NOT NULL,
            hidden_owner_proof_hash TEXT,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS claims (
            id TEXT PRIMARY KEY,
            lost_report_id TEXT NOT NULL,
            found_item_id TEXT NOT NULL,
            claimant_id TEXT NOT NULL,
            claim_status TEXT NOT NULL,
            match_score INTEGER NOT NULL,
            question TEXT NOT NULL,
            proof_hash TEXT,
            reviewer_id TEXT,
            attempts INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_logs (
            id TEXT PRIMARY KEY,
            found_item_id TEXT,
            actor_id TEXT NOT NULL,
            actor_role TEXT NOT NULL,
            action TEXT NOT NULL,
            previous_state TEXT,
            new_state TEXT,
            timestamp TEXT NOT NULL,
            metadata TEXT NOT NULL DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS risk_flags (
            id TEXT PRIMARY KEY, user_id TEXT NOT NULL, score INTEGER NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS connector_consents (
            id TEXT PRIMARY KEY, platform TEXT NOT NULL, group_id TEXT NOT NULL, notice_version TEXT NOT NULL,
            approved_by TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, activated_at TEXT NOT NULL, UNIQUE(platform, group_id)
        );
        CREATE TABLE IF NOT EXISTS external_intakes (
            id TEXT PRIMARY KEY, platform TEXT NOT NULL, group_id TEXT NOT NULL, message_id TEXT NOT NULL,
            received_at TEXT NOT NULL, redacted_text TEXT NOT NULL DEFAULT '', media_present INTEGER NOT NULL DEFAULT 0,
            consent_id TEXT NOT NULL, source_hash TEXT NOT NULL, classification TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'UNREVIEWED',
            created_found_item_id TEXT, created_at TEXT NOT NULL, UNIQUE(platform, message_id)
        );
        CREATE TABLE IF NOT EXISTS pre_custody_leads (
            id TEXT PRIMARY KEY, intake_id TEXT NOT NULL, found_item_id TEXT, lost_report_id TEXT NOT NULL,
            score INTEGER NOT NULL, explanation TEXT NOT NULL, custody_status TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attachments (
            id TEXT PRIMARY KEY, found_item_id TEXT NOT NULL, kind TEXT NOT NULL, source_hash TEXT NOT NULL,
            storage_key TEXT, content_type TEXT, byte_size INTEGER, status TEXT NOT NULL DEFAULT 'ACTIVE',
            uploaded_by TEXT, expires_at TEXT, deleted_at TEXT, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS auth_sessions (
            id_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL, role TEXT NOT NULL, csrf_token TEXT NOT NULL,
            expires_at TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS oidc_transactions (
            state_hash TEXT PRIMARY KEY, code_verifier TEXT NOT NULL, nonce TEXT NOT NULL, redirect_after TEXT NOT NULL,
            expires_at TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS lens_runs (
            id TEXT PRIMARY KEY, found_item_id TEXT NOT NULL, attachment_count INTEGER NOT NULL, status TEXT NOT NULL,
            normalized_json TEXT NOT NULL DEFAULT '{}', task_token_hash TEXT NOT NULL, expires_at TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS research_runs (
            id TEXT PRIMARY KEY, requested_by TEXT NOT NULL, input_json TEXT NOT NULL, result_json TEXT NOT NULL, created_at TEXT NOT NULL
        );
        """
    )
    _ensure_column(connection, "found_items", "private_location_detail", "private_location_detail TEXT NOT NULL DEFAULT ''")
    _ensure_column(connection, "lost_reports", "private_location_detail", "private_location_detail TEXT NOT NULL DEFAULT ''")
    _ensure_column(connection, "found_items", "taxonomy_version", "taxonomy_version TEXT NOT NULL DEFAULT ''")
    _ensure_column(connection, "lost_reports", "taxonomy_version", "taxonomy_version TEXT NOT NULL DEFAULT ''")
    _ensure_column(connection, "attachments", "storage_key", "storage_key TEXT")
    _ensure_column(connection, "attachments", "content_type", "content_type TEXT")
    _ensure_column(connection, "attachments", "byte_size", "byte_size INTEGER")
    _ensure_column(connection, "attachments", "status", "status TEXT NOT NULL DEFAULT 'ACTIVE'")
    _ensure_column(connection, "attachments", "uploaded_by", "uploaded_by TEXT")
    _ensure_column(connection, "attachments", "expires_at", "expires_at TEXT")
    _ensure_column(connection, "attachments", "deleted_at", "deleted_at TEXT")
    _migrate_legacy_categories(connection)
    connection.close()


def _ensure_column(connection, table: str, column: str, definition: str) -> None:
    if getattr(connection, "dialect", "sqlite") == "postgres":
        exists = connection.execute(
            "SELECT 1 FROM information_schema.columns WHERE table_name = ? AND column_name = ?", (table, column)
        ).fetchone()
        if not exists:
            connection.execute(f"ALTER TABLE {table} ADD COLUMN {definition}")
        return
    columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
    if column not in columns:
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {definition}")


def _migrate_legacy_categories(connection) -> None:
    for legacy, canonical in LEGACY_CATEGORY_IDS.items():
        for table in ("found_items", "lost_reports"):
            connection.execute(f"UPDATE {table} SET category = ? WHERE lower(category) = ?", (canonical, legacy))
