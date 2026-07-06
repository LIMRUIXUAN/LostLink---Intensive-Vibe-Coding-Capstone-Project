from datetime import UTC, datetime, timedelta
from uuid import uuid4

from ..db import audit_transition, now_iso, transaction, transition_item
from ..models.schemas import FoundReportCreate, FoundReportReceipt, LostReportCreate, LostReportReceipt
from ..models.states import ActorRole, CustodyState, LostReportStatus, RiskLevel
from .matching import search_candidates
from .privacy import hash_secret, redact_public_text
from .risk import classify_risk, escalation_guidance


def create_found_report(payload: FoundReportCreate, actor_id: str) -> FoundReportReceipt:
    risk, trigger = classify_risk(payload.category, payload.description, payload.private_details)
    item_id = str(uuid4())
    created = now_iso()
    public = redact_public_text(payload.description, payload.category)
    state = CustodyState.ESCALATED_SECURITY if risk is RiskLevel.ESCALATION else CustodyState.FOUND_REPORTED
    qr_id = None if risk is RiskLevel.ESCALATION else str(uuid4())
    expires = None if risk is RiskLevel.ESCALATION else datetime.now(UTC) + timedelta(hours=2)
    with transaction(immediate=True) as db:
        db.execute(
            """INSERT INTO found_items
            (id, category, risk_level, public_description, private_description, hidden_evidence_hash,
             found_location, found_time, reported_by, finder_contact, custody_status, handover_qr_id,
             handover_expires_at, storage_location, retention_deadline, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?)""",
            (item_id, payload.category, risk.value, public, payload.private_details,
             hash_secret(payload.private_details), payload.found_location, payload.found_time.isoformat(),
             actor_id, payload.finder_contact, state.value, qr_id,
             expires.isoformat() if expires else None, created, created),
        )
        audit_transition(db, item_id, actor_id, ActorRole.FINDER, "found_report_created", None, state,
                         {"risk_level": risk.value, "trigger_category": trigger})
        if state is CustodyState.FOUND_REPORTED:
            transition_item(db, item_id, CustodyState.HANDOVER_PENDING, "system", ActorRole.SYSTEM,
                            "handover_requested", {"expires_at": expires.isoformat()})
            state = CustodyState.HANDOVER_PENDING
    guidance = escalation_guidance(trigger) if trigger else None
    return FoundReportReceipt(
        found_item_id=item_id, risk_level=risk, custody_status=state, public_preview=public,
        handover_qr_id=qr_id, handover_expires_at=expires,
        next_step=("Stop the ordinary flow and follow the official safety guidance."
                   if guidance else "Hand the item to Campus Security before the deadline."),
        escalation=guidance,
    )


def create_lost_report(payload: LostReportCreate, owner_id: str) -> LostReportReceipt:
    risk, trigger = classify_risk(payload.category, payload.description, payload.private_proof)
    report_id = str(uuid4())
    if risk is RiskLevel.ESCALATION:
        guidance = escalation_guidance(trigger)
        with transaction(immediate=True) as db:
            db.execute(
                "INSERT INTO escalations VALUES (?, ?, 'lost_report', ?, ?, ?, ?)",
                (report_id, owner_id, payload.category, trigger, guidance["route"], now_iso()),
            )
        return LostReportReceipt(lost_report_id=report_id, status=LostReportStatus.CLOSED,
                                 escalation=guidance, matches=[])
    with transaction() as db:
        db.execute(
            """INSERT INTO lost_reports VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (report_id, owner_id, payload.category, payload.description, payload.lost_location,
             payload.lost_time_start.isoformat(), payload.lost_time_end.isoformat(),
             hash_secret(payload.private_proof), LostReportStatus.OPEN.value, now_iso()),
        )
        matches = search_candidates(db, report_id)
        if matches:
            db.execute("UPDATE lost_reports SET status = ? WHERE id = ?", (LostReportStatus.MATCH_FOUND.value, report_id))
    return LostReportReceipt(
        lost_report_id=report_id,
        status=LostReportStatus.MATCH_FOUND if matches else LostReportStatus.OPEN,
        matches=matches,
    )
