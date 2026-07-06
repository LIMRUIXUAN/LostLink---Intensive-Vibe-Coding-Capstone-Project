import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .models.states import ActorRole, CustodyState, LEGAL_TRANSITIONS


DEFAULT_DB = Path(__file__).resolve().parents[1] / "lostlink.db"
_schema_lock = threading.Lock()


def database_path() -> str:
    url = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB}")
    if url == "sqlite:///:memory:":
        return ":memory:"
    return url.removeprefix("sqlite:///")


def connect() -> sqlite3.Connection:
    connection = sqlite3.connect(database_path(), timeout=30, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


@contextmanager
def transaction(immediate: bool = False):
    connection = connect()
    try:
        connection.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    with _schema_lock, connect() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL
            )
            """
        )
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS found_items (
                id TEXT PRIMARY KEY, category TEXT NOT NULL, risk_level TEXT NOT NULL,
                public_description TEXT NOT NULL, private_description TEXT NOT NULL,
                hidden_evidence_hash TEXT, found_location TEXT NOT NULL, found_time TEXT NOT NULL,
                reported_by TEXT, finder_contact TEXT, custody_status TEXT NOT NULL,
                handover_qr_id TEXT UNIQUE, handover_expires_at TEXT, storage_location TEXT,
                retention_deadline TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS lost_reports (
                id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, category TEXT NOT NULL,
                description TEXT NOT NULL, lost_location TEXT NOT NULL,
                lost_time_start TEXT NOT NULL, lost_time_end TEXT NOT NULL,
                hidden_owner_proof_hash TEXT, status TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS claims (
                id TEXT PRIMARY KEY, lost_report_id TEXT NOT NULL, found_item_id TEXT NOT NULL,
                claimant_id TEXT NOT NULL, claim_status TEXT NOT NULL, match_score INTEGER NOT NULL,
                proof_summary TEXT NOT NULL DEFAULT '', proof_evidence TEXT NOT NULL DEFAULT '', staff_reviewer_id TEXT,
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                FOREIGN KEY(lost_report_id) REFERENCES lost_reports(id),
                FOREIGN KEY(found_item_id) REFERENCES found_items(id)
            );
            CREATE TABLE IF NOT EXISTS proof_attempts (
                id TEXT PRIMARY KEY, claim_id TEXT NOT NULL, claimant_id TEXT NOT NULL,
                attempted_at TEXT NOT NULL, passed INTEGER NOT NULL,
                FOREIGN KEY(claim_id) REFERENCES claims(id)
            );
            CREATE TABLE IF NOT EXISTS audit_logs (
                id TEXT PRIMARY KEY, found_item_id TEXT NOT NULL, actor_id TEXT NOT NULL,
                actor_role TEXT NOT NULL, action TEXT NOT NULL, previous_state TEXT,
                new_state TEXT NOT NULL, timestamp TEXT NOT NULL, metadata TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS user_risk (
                user_id TEXT PRIMARY KEY, score INTEGER NOT NULL DEFAULT 0,
                reason_history TEXT NOT NULL DEFAULT '[]', contest_contact TEXT
            );
            CREATE TABLE IF NOT EXISTS escalations (
                id TEXT PRIMARY KEY, reporter_id TEXT NOT NULL, source_type TEXT NOT NULL,
                category TEXT NOT NULL, trigger_category TEXT NOT NULL, route TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS attachments (
                id TEXT PRIMARY KEY, owner_type TEXT NOT NULL, owner_id TEXT NOT NULL,
                uploaded_by TEXT NOT NULL, visibility TEXT NOT NULL, mime_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL, sha256 TEXT NOT NULL, storage_path TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_by TEXT, updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_found_candidate
                ON found_items(category, custody_status, found_time);
            CREATE INDEX IF NOT EXISTS idx_attempt_rate
                ON proof_attempts(claimant_id, attempted_at);
            CREATE INDEX IF NOT EXISTS idx_attachments_owner
                ON attachments(owner_type, owner_id);
            CREATE UNIQUE INDEX IF NOT EXISTS idx_release_once
                ON audit_logs(found_item_id, action) WHERE action = 'item_released';
            """
        )
        run_migrations(db)


def _table_exists(db: sqlite3.Connection, table: str) -> bool:
    return db.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)
    ).fetchone() is not None


def _column_exists(db: sqlite3.Connection, table: str, column: str) -> bool:
    if not _table_exists(db, table):
        return False
    return any(row["name"] == column for row in db.execute(f"PRAGMA table_info({table})").fetchall())


def _add_column(db: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    if not _column_exists(db, table, column):
        db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _migration_applied(db: sqlite3.Connection, version: str) -> bool:
    return db.execute("SELECT 1 FROM schema_migrations WHERE version = ?", (version,)).fetchone() is not None


def _record_migration(db: sqlite3.Connection, version: str) -> None:
    db.execute("INSERT OR IGNORE INTO schema_migrations VALUES (?, ?)", (version, now_iso()))


def run_migrations(db: sqlite3.Connection) -> None:
    """Small additive SQLite migrations for existing local/demo databases."""
    if not _migration_applied(db, "0001_additive_baseline"):
        _add_column(db, "found_items", "retention_deadline", "TEXT")
        _add_column(db, "claims", "proof_summary", "TEXT NOT NULL DEFAULT ''")
        _add_column(db, "claims", "proof_evidence", "TEXT NOT NULL DEFAULT ''")
        _add_column(db, "claims", "staff_reviewer_id", "TEXT")
        _record_migration(db, "0001_additive_baseline")

    if not _migration_applied(db, "0002_admin_backend"):
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS staff_users (
                id TEXT PRIMARY KEY, user_id TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL,
                role TEXT NOT NULL, status TEXT NOT NULL, home_desk_id TEXT,
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS security_desks (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, location TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS retention_policies (
                risk_level TEXT PRIMARY KEY, retention_days INTEGER NOT NULL,
                updated_by TEXT, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS deletion_requests (
                id TEXT PRIMARY KEY, record_id TEXT NOT NULL, record_type TEXT NOT NULL,
                requested_by TEXT NOT NULL, reason TEXT NOT NULL, status TEXT NOT NULL,
                result TEXT NOT NULL, created_at TEXT NOT NULL, processed_at TEXT
            );
            """
        )
        for risk_level, days in (("LOW_RISK", 30), ("RESTRICTED", 60), ("ESCALATION", 60)):
            db.execute(
                """INSERT OR IGNORE INTO retention_policies
                   (risk_level, retention_days, updated_by, updated_at) VALUES (?, ?, 'system', ?)""",
                (risk_level, days, now_iso()),
            )
        _record_migration(db, "0002_admin_backend")


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def audit_transition(
    db: sqlite3.Connection,
    item_id: str,
    actor_id: str,
    actor_role: ActorRole,
    action: str,
    previous: CustodyState | None,
    new: CustodyState,
    metadata: dict | None = None,
) -> None:
    db.execute(
        "INSERT INTO audit_logs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (str(uuid4()), item_id, actor_id, actor_role.value, action,
         previous.value if previous else None, new.value, now_iso(), json.dumps(metadata or {})),
    )


def transition_item(
    db: sqlite3.Connection,
    item_id: str,
    new_state: CustodyState,
    actor_id: str,
    actor_role: ActorRole,
    action: str,
    metadata: dict | None = None,
    allowed_from: set[CustodyState] | None = None,
) -> CustodyState:
    row = db.execute("SELECT custody_status FROM found_items WHERE id = ?", (item_id,)).fetchone()
    if not row:
        raise LookupError("Item not found")
    previous = CustodyState(row["custody_status"])
    valid_sources = allowed_from if allowed_from is not None else {
        source for source, targets in LEGAL_TRANSITIONS.items() if new_state in targets
    }
    if previous not in valid_sources or new_state not in LEGAL_TRANSITIONS[previous]:
        raise ValueError(f"Illegal state transition: {previous.value} -> {new_state.value}")
    result = db.execute(
        "UPDATE found_items SET custody_status = ?, updated_at = ? WHERE id = ? AND custody_status = ?",
        (new_state.value, now_iso(), item_id, previous.value),
    )
    if result.rowcount != 1:
        raise RuntimeError("Item state changed concurrently")
    audit_transition(db, item_id, actor_id, actor_role, action, previous, new_state, metadata)
    return previous
