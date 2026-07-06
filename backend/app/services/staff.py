import json
from datetime import UTC, datetime, timedelta

from ..db import audit_transition, connect, now_iso, transaction, transition_item
from ..models.states import ActorRole, ClaimStatus, CustodyState, RiskLevel
from .attachments import list_private_attachments


def _retention_days(db, risk_level: str) -> int:
    row = db.execute("SELECT retention_days FROM retention_policies WHERE risk_level = ?", (risk_level,)).fetchone()
    if row:
        return int(row["retention_days"])
    return 60 if risk_level == RiskLevel.RESTRICTED.value else 30


def confirm_custody(qr_id: str, storage: str, condition: str, staff_id: str) -> dict:
    with transaction(immediate=True) as db:
        item = db.execute("SELECT * FROM found_items WHERE handover_qr_id = ?", (qr_id,)).fetchone()
        if not item:
            raise LookupError("Handover code not found")
        if datetime.fromisoformat(item["handover_expires_at"]) < datetime.now(UTC):
            if item["custody_status"] == CustodyState.HANDOVER_PENDING.value:
                transition_item(db, item["id"], CustodyState.EXPIRED_UNVERIFIED, "system", ActorRole.SYSTEM,
                                "handover_expired")
            raise TimeoutError("Handover code expired; the item was not marked in custody")
        retention_days = _retention_days(db, item["risk_level"])
        deadline = (datetime.now(UTC) + timedelta(days=retention_days)).isoformat()
        previous = CustodyState(item["custody_status"])
        transition_item(db, item["id"], CustodyState.IN_CUSTODY, staff_id, ActorRole.STAFF,
                        "physical_custody_confirmed", {"storage_location": storage, "condition_notes": condition})
        db.execute("UPDATE found_items SET storage_location = ?, retention_deadline = ?, updated_at = ? WHERE id = ?",
                   (storage, deadline, now_iso(), item["id"]))
    return {"found_item_id": item["id"], "previous_state": previous.value,
            "new_state": CustodyState.IN_CUSTODY.value, "storage_location": storage, "actor_id": staff_id}


def update_storage(item_id: str, storage: str, staff_id: str) -> dict:
    with transaction(immediate=True) as db:
        row = db.execute("SELECT * FROM found_items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise LookupError("Item not found")
        old = row["storage_location"]
        db.execute("UPDATE found_items SET storage_location = ?, updated_at = ? WHERE id = ?", (storage, now_iso(), item_id))
        state = CustodyState(row["custody_status"])
        audit_transition(db, item_id, staff_id, ActorRole.STAFF, "storage_location_changed", state, state,
                         {"previous_storage": old, "new_storage": storage})
    return {"found_item_id": item_id, "storage_location": storage}


def decide_claim(claim_id: str, approve: bool, notes: str, staff_id: str) -> dict:
    with transaction(immediate=True) as db:
        claim = db.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone()
        if not claim:
            raise LookupError("Claim not found")
        current_claim_status = ClaimStatus(claim["claim_status"])
        if current_claim_status not in {ClaimStatus.PENDING, ClaimStatus.REVIEW_REQUIRED, ClaimStatus.APPROVED}:
            raise ValueError("Claim is not reviewable")
        if approve and not claim["proof_summary"]:
            raise PermissionError("Claim approval requires submitted proof in the staff evidence-review flow")
        status = ClaimStatus.APPROVED if approve else ClaimStatus.REJECTED
        db.execute("UPDATE claims SET claim_status = ?, staff_reviewer_id = ?, updated_at = ? WHERE id = ?",
                   (status.value, staff_id, now_iso(), claim_id))
        item = db.execute("SELECT custody_status FROM found_items WHERE id = ?", (claim["found_item_id"],)).fetchone()
        current = CustodyState(item["custody_status"])
        if approve and current is CustodyState.CLAIM_REVIEW_REQUIRED:
            transition_item(db, claim["found_item_id"], CustodyState.CLAIM_PENDING, staff_id, ActorRole.STAFF,
                            "claim_approved_for_desk_verification", {"claim_id": claim_id, "notes": notes})
        elif not approve and current in {CustodyState.CLAIM_PENDING, CustodyState.CLAIM_REVIEW_REQUIRED}:
            transition_item(db, claim["found_item_id"], CustodyState.IN_CUSTODY, staff_id, ActorRole.STAFF,
                            "claim_rejected", {"claim_id": claim_id, "notes": notes})
        else:
            audit_transition(db, claim["found_item_id"], staff_id, ActorRole.STAFF,
                             "claim_approved" if approve else "claim_rejected", current, current,
                             {"claim_id": claim_id, "notes": notes})
    return {"claim_id": claim_id, "claim_status": status.value, "release_completed": False}


def release_item(item_id: str, claim_id: str, identity_verified: bool, staff_id: str) -> dict:
    if not identity_verified:
        raise ValueError("Physical identity verification is required")
    with transaction(immediate=True) as db:
        claim = db.execute("SELECT * FROM claims WHERE id = ? AND found_item_id = ?", (claim_id, item_id)).fetchone()
        if not claim or claim["claim_status"] != ClaimStatus.APPROVED.value:
            raise PermissionError("An approved claim is required before release")
        row = db.execute("SELECT custody_status FROM found_items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            raise LookupError("Item not found")
        if row["custody_status"] == CustodyState.RELEASED.value:
            raise FileExistsError("This item has already been released")
        transition_item(db, item_id, CustodyState.RELEASED, staff_id, ActorRole.STAFF,
                        "item_released", {"claim_id": claim_id, "physical_identity_verified": True},
                        allowed_from={CustodyState.CLAIM_PENDING})
        db.execute("UPDATE lost_reports SET status = 'CLOSED' WHERE id = ?", (claim["lost_report_id"],))
    return {"found_item_id": item_id, "claim_id": claim_id, "state": CustodyState.RELEASED.value,
            "released_by": staff_id, "released_at": now_iso()}


def release_review_detail(item_id: str, claim_id: str) -> dict:
    with connect() as db:
        row = db.execute(
            """SELECT f.id AS found_item_id, f.custody_status, f.storage_location,
                      c.id AS claim_id, c.claimant_id, c.claim_status, c.match_score,
                      c.proof_summary, c.staff_reviewer_id
               FROM found_items f JOIN claims c ON c.found_item_id = f.id
               WHERE f.id = ? AND c.id = ?""",
            (item_id, claim_id),
        ).fetchone()
        if not row:
            raise LookupError("Release review not found")
        audit_rows = db.execute(
            "SELECT * FROM audit_logs WHERE found_item_id = ? ORDER BY timestamp DESC LIMIT 20",
            (item_id,),
        ).fetchall()
    audit_context = [{**dict(log), "metadata": json.loads(log["metadata"])} for log in audit_rows]
    approved = row["claim_status"] == ClaimStatus.APPROVED.value and row["custody_status"] == CustodyState.CLAIM_PENDING.value
    return {
        "found_item_id": row["found_item_id"],
        "item_state": row["custody_status"],
        "storage_location": row["storage_location"],
        "claimant_id": row["claimant_id"],
        "claim_id": row["claim_id"],
        "claim_status": row["claim_status"],
        "match_score": row["match_score"],
        "proof_summary": row["proof_summary"],
        "staff_reviewer_id": row["staff_reviewer_id"],
        "approved_for_release": approved,
        "audit_context": audit_context,
    }


def view_secret_evidence(item_id: str) -> dict:
    with connect() as db:
        row = db.execute("SELECT private_description, finder_contact FROM found_items WHERE id = ?", (item_id,)).fetchone()
    if not row:
        raise LookupError("Item not found")
    detail = dict(row)
    detail["attachments"] = list_private_attachments("found_item", item_id)
    return detail


def list_audit(limit: int = 200) -> list[dict]:
    with connect() as db:
        rows = db.execute("SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT ?", (limit,)).fetchall()
    return [{**dict(row), "metadata": json.loads(row["metadata"])} for row in rows]


def list_queue() -> dict:
    with connect() as db:
        handovers = [dict(row) for row in db.execute(
            "SELECT id, category, custody_status, risk_level, handover_qr_id, created_at FROM found_items WHERE custody_status = ?",
            (CustodyState.HANDOVER_PENDING.value,)).fetchall()]
        inventory = [dict(row) for row in db.execute(
            "SELECT id, category, public_description, custody_status, risk_level, storage_location, retention_deadline FROM found_items WHERE custody_status IN (?, ?, ?, ?)",
            tuple(state.value for state in (CustodyState.IN_CUSTODY, CustodyState.CLAIM_PENDING, CustodyState.CLAIM_REVIEW_REQUIRED, CustodyState.LOCKED_DISPUTE))).fetchall()]
        retention = [dict(row) for row in db.execute(
            "SELECT id, category, public_description, custody_status, risk_level, storage_location, retention_deadline FROM found_items WHERE custody_status = ?",
            (CustodyState.UNCLAIMED_RETENTION.value,)).fetchall()]
        claims = [dict(row) for row in db.execute(
            """SELECT id, lost_report_id, found_item_id, claimant_id, claim_status, match_score,
               proof_summary, staff_reviewer_id, created_at, updated_at FROM claims ORDER BY created_at DESC"""
        ).fetchall()]
        escalations = [dict(row) for row in db.execute(
            "SELECT id, category, risk_level, custody_status, created_at FROM found_items WHERE custody_status = ?",
            (CustodyState.ESCALATED_SECURITY.value,)).fetchall()]
        escalations.extend({**dict(row), "risk_level": "ESCALATION", "custody_status": "ESCALATED_SECURITY"}
                           for row in db.execute("SELECT id, category, trigger_category, route, created_at FROM escalations").fetchall())
    return {"pending_handovers": handovers, "inventory": inventory, "retention": retention,
            "claims": claims, "escalations": escalations}


def staff_claim_detail(claim_id: str) -> dict:
    """Human-only evidence bundle; this function is not present in agent_tools."""
    with connect() as db:
        row = db.execute(
            """SELECT c.id, c.lost_report_id, c.found_item_id, c.claimant_id, c.claim_status, c.match_score,
                      c.proof_summary, c.proof_evidence, c.created_at,
                      f.category, f.public_description, f.private_description,
                      f.storage_location, f.custody_status
               FROM claims c JOIN found_items f ON f.id = c.found_item_id WHERE c.id = ?""",
            (claim_id,),
        ).fetchone()
    if not row:
        raise LookupError("Claim not found")
    detail = dict(row)
    detail["found_item_attachments"] = list_private_attachments("found_item", detail["found_item_id"])
    detail["lost_report_attachments"] = list_private_attachments("lost_report", detail["lost_report_id"])
    return detail


def expire_overdue_handovers() -> int:
    """Expire unconfirmed handovers and create review-only user risk flags."""
    expired = 0
    with transaction(immediate=True) as db:
        rows = db.execute(
            "SELECT * FROM found_items WHERE custody_status = ? AND handover_expires_at < ?",
            (CustodyState.HANDOVER_PENDING.value, now_iso()),
        ).fetchall()
        for row in rows:
            transition_item(db, row["id"], CustodyState.EXPIRED_UNVERIFIED, "system", ActorRole.SYSTEM,
                            "handover_expired")
            if row["reported_by"]:
                existing = db.execute("SELECT * FROM user_risk WHERE user_id = ?", (row["reported_by"],)).fetchone()
                history = json.loads(existing["reason_history"]) if existing else []
                history.append({"reason": "expired_unverified", "item_id": row["id"], "at": now_iso()})
                score = (existing["score"] if existing else 0) + 1
                db.execute(
                    """INSERT INTO user_risk(user_id, score, reason_history) VALUES (?, ?, ?)
                    ON CONFLICT(user_id) DO UPDATE SET score = excluded.score, reason_history = excluded.reason_history""",
                    (row["reported_by"], score, json.dumps(history)),
                )
            expired += 1
    return expired


def flag_due_retention() -> int:
    flagged = 0
    with transaction(immediate=True) as db:
        rows = db.execute(
            "SELECT id FROM found_items WHERE custody_status = ? AND retention_deadline < ?",
            (CustodyState.IN_CUSTODY.value, now_iso()),
        ).fetchall()
        for row in rows:
            transition_item(db, row["id"], CustodyState.UNCLAIMED_RETENTION, "system", ActorRole.SYSTEM,
                            "retention_review_due")
            flagged += 1
    return flagged


def lock_item_dispute(item_id: str, notes: str, staff_id: str) -> dict:
    with transaction(immediate=True) as db:
        transition_item(db, item_id, CustodyState.LOCKED_DISPUTE, staff_id, ActorRole.STAFF,
                        "staff_dispute_lock", {"notes": notes})
    return {"found_item_id": item_id, "state": CustodyState.LOCKED_DISPUTE.value}


def merge_duplicate_records(primary_item_id: str, duplicate_item_id: str, notes: str, staff_id: str) -> dict:
    with transaction(immediate=True) as db:
        row = db.execute("SELECT custody_status FROM found_items WHERE id = ?", (duplicate_item_id,)).fetchone()
        if not row:
            raise LookupError("Duplicate item not found")
        primary = db.execute("SELECT id FROM found_items WHERE id = ?", (primary_item_id,)).fetchone()
        if not primary:
            raise LookupError("Primary item not found")
        state = CustodyState(row["custody_status"])
        audit_transition(db, duplicate_item_id, staff_id, ActorRole.STAFF, "duplicate_record_merged", state, state,
                         {"primary_item_id": primary_item_id, "notes": notes})
    return {"primary_item_id": primary_item_id, "duplicate_item_id": duplicate_item_id, "merged": True}


def mark_unclaimed_retention(item_id: str, notes: str, staff_id: str) -> dict:
    with transaction(immediate=True) as db:
        transition_item(db, item_id, CustodyState.UNCLAIMED_RETENTION, staff_id, ActorRole.STAFF,
                        "manual_retention_review_due", {"notes": notes})
    return {"found_item_id": item_id, "state": CustodyState.UNCLAIMED_RETENTION.value}


def dispose_or_donate(item_id: str, reason: str, staff_id: str, role: ActorRole) -> dict:
    with transaction(immediate=True) as db:
        transition_item(db, item_id, CustodyState.DISPOSED_OR_DONATED, staff_id, role,
                        "retention_disposition_confirmed", {"reason": reason})
    return {"found_item_id": item_id, "state": CustodyState.DISPOSED_OR_DONATED.value}
