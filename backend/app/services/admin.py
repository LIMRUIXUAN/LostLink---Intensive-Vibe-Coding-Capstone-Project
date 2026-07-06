import json
from uuid import uuid4

from ..db import audit_transition, connect, now_iso, transaction
from ..models.states import ActorRole, CustodyState, RiskLevel


POLICY_KEYS = {
    "low_risk_days": RiskLevel.LOW_RISK,
    "restricted_days": RiskLevel.RESTRICTED,
    "escalation_days": RiskLevel.ESCALATION,
}


def _row_dict(row) -> dict:
    return dict(row) if row else {}


def list_staff_users() -> list[dict]:
    with connect() as db:
        rows = db.execute("SELECT * FROM staff_users ORDER BY display_name, user_id").fetchall()
    return [dict(row) for row in rows]


def create_staff_user(user_id: str, display_name: str, role: str, status: str, home_desk_id: str | None, admin_id: str) -> dict:
    if role not in {ActorRole.STAFF.value, ActorRole.ADMIN.value}:
        raise ValueError("Staff users must have staff or admin role")
    if status not in {"active", "disabled"}:
        raise ValueError("Unknown staff status")
    record_id = str(uuid4())
    now = now_iso()
    with transaction(immediate=True) as db:
        db.execute(
            """INSERT INTO staff_users
               (id, user_id, display_name, role, status, home_desk_id, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (record_id, user_id, display_name, role, status, home_desk_id, now, now),
        )
    return get_staff_user(user_id)


def get_staff_user(user_id: str) -> dict:
    with connect() as db:
        row = db.execute("SELECT * FROM staff_users WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        raise LookupError("Staff user not found")
    return dict(row)


def patch_staff_user(user_id: str, admin_id: str, **updates) -> dict:
    allowed = {"display_name", "role", "status", "home_desk_id"}
    changes = {key: value for key, value in updates.items() if key in allowed and value is not None}
    if "role" in changes and changes["role"] not in {ActorRole.STAFF.value, ActorRole.ADMIN.value}:
        raise ValueError("Staff users must have staff or admin role")
    if "status" in changes and changes["status"] not in {"active", "disabled"}:
        raise ValueError("Unknown staff status")
    if not changes:
        return get_staff_user(user_id)
    assignments = ", ".join(f"{key} = ?" for key in changes)
    values = [*changes.values(), now_iso(), user_id]
    with transaction(immediate=True) as db:
        result = db.execute(
            f"UPDATE staff_users SET {assignments}, updated_at = ? WHERE user_id = ?",
            values,
        )
        if result.rowcount != 1:
            raise LookupError("Staff user not found")
    return get_staff_user(user_id)


def list_security_desks() -> list[dict]:
    with connect() as db:
        rows = db.execute("SELECT * FROM security_desks ORDER BY active DESC, name").fetchall()
    return [{**dict(row), "active": bool(row["active"])} for row in rows]


def create_security_desk(name: str, location: str, active: bool, admin_id: str) -> dict:
    desk_id = str(uuid4())
    now = now_iso()
    with transaction(immediate=True) as db:
        db.execute(
            "INSERT INTO security_desks VALUES (?, ?, ?, ?, ?, ?)",
            (desk_id, name, location, int(active), now, now),
        )
    return get_security_desk(desk_id)


def get_security_desk(desk_id: str) -> dict:
    with connect() as db:
        row = db.execute("SELECT * FROM security_desks WHERE id = ?", (desk_id,)).fetchone()
    if not row:
        raise LookupError("Security desk not found")
    return {**dict(row), "active": bool(row["active"])}


def patch_security_desk(desk_id: str, admin_id: str, **updates) -> dict:
    changes = {key: value for key, value in updates.items() if key in {"name", "location", "active"} and value is not None}
    if "active" in changes:
        changes["active"] = int(changes["active"])
    if not changes:
        return get_security_desk(desk_id)
    assignments = ", ".join(f"{key} = ?" for key in changes)
    values = [*changes.values(), now_iso(), desk_id]
    with transaction(immediate=True) as db:
        result = db.execute(
            f"UPDATE security_desks SET {assignments}, updated_at = ? WHERE id = ?",
            values,
        )
        if result.rowcount != 1:
            raise LookupError("Security desk not found")
    return get_security_desk(desk_id)


def get_retention_policy() -> list[dict]:
    with connect() as db:
        rows = db.execute("SELECT * FROM retention_policies ORDER BY risk_level").fetchall()
    return [dict(row) for row in rows]


def configure_retention_policy(admin_id: str, **updates) -> list[dict]:
    changes = {key: value for key, value in updates.items() if value is not None}
    if not changes:
        return get_retention_policy()
    now = now_iso()
    with transaction(immediate=True) as db:
        for key, days in changes.items():
            if key not in POLICY_KEYS:
                raise ValueError(f"Unknown retention policy field: {key}")
            if int(days) < 1:
                raise ValueError("Retention days must be positive")
            db.execute(
                """INSERT INTO retention_policies(risk_level, retention_days, updated_by, updated_at)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(risk_level) DO UPDATE SET
                       retention_days = excluded.retention_days,
                       updated_by = excluded.updated_by,
                       updated_at = excluded.updated_at""",
                (POLICY_KEYS[key].value, int(days), admin_id, now),
            )
    return get_retention_policy()


def export_audit_log() -> list[dict]:
    from .staff import list_audit
    return list_audit(limit=10000)


def delete_record_where_permitted(record_id: str, record_type: str, reason: str, admin_id: str) -> dict:
    request_id = str(uuid4())
    now = now_iso()
    result = "No personal fields were deleted. Audit records are retained."
    with transaction(immediate=True) as db:
        if record_type == "found_item":
            row = db.execute("SELECT custody_status FROM found_items WHERE id = ?", (record_id,)).fetchone()
            if not row:
                raise LookupError("Record not found")
            state = CustodyState(row["custody_status"])
            db.execute(
                """UPDATE found_items
                   SET finder_contact = NULL, private_description = '[deleted by permitted admin request]',
                       hidden_evidence_hash = NULL, updated_at = ?
                   WHERE id = ?""",
                (now, record_id),
            )
            audit_transition(db, record_id, admin_id, ActorRole.ADMIN, "permitted_record_deletion", state, state,
                             {"request_id": request_id, "record_type": record_type, "reason": reason})
            result = "Deleted permitted found-item personal fields; audit trail retained."
        elif record_type == "lost_report":
            row = db.execute("SELECT id FROM lost_reports WHERE id = ?", (record_id,)).fetchone()
            if not row:
                raise LookupError("Record not found")
            db.execute(
                """UPDATE lost_reports
                   SET description = '[deleted by permitted admin request]', hidden_owner_proof_hash = NULL
                   WHERE id = ?""",
                (record_id,),
            )
            result = "Deleted permitted lost-report personal fields; audit trail retained."
        elif record_type == "claim":
            row = db.execute("SELECT id FROM claims WHERE id = ?", (record_id,)).fetchone()
            if not row:
                raise LookupError("Record not found")
            db.execute(
                """UPDATE claims
                   SET proof_evidence = '[deleted by permitted admin request]', proof_summary = 'Private proof deleted by permitted admin request.'
                   WHERE id = ?""",
                (record_id,),
            )
            result = "Deleted permitted claim proof fields; audit trail retained."
        else:
            raise ValueError("Unsupported record type")
        db.execute(
            "INSERT INTO deletion_requests VALUES (?, ?, ?, ?, ?, 'completed', ?, ?, ?)",
            (request_id, record_id, record_type, admin_id, reason, result, now, now_iso()),
        )
    return get_deletion_request(request_id)


def get_deletion_request(request_id: str) -> dict:
    with connect() as db:
        row = db.execute("SELECT * FROM deletion_requests WHERE id = ?", (request_id,)).fetchone()
    if not row:
        raise LookupError("Deletion request not found")
    return dict(row)


def view_system_risk_flags() -> dict:
    with connect() as db:
        rows = db.execute("SELECT * FROM user_risk WHERE score > 0 ORDER BY score DESC").fetchall()
    return {"flags": [{**dict(row), "reason_history": json.loads(row["reason_history"])} for row in rows],
            "effect": "staff_review_only; never auto-ban"}


def manage_staff_users(action: str = "list", **kwargs):
    if action == "list":
        return list_staff_users()
    if action == "create":
        return create_staff_user(**kwargs)
    if action == "patch":
        return patch_staff_user(**kwargs)
    raise ValueError("Unknown staff management action")


def manage_security_desks(action: str = "list", **kwargs):
    if action == "list":
        return list_security_desks()
    if action == "create":
        return create_security_desk(**kwargs)
    if action == "patch":
        return patch_security_desk(**kwargs)
    raise ValueError("Unknown desk management action")
