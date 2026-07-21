import hashlib
import json
import secrets
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

from ..agents.claim_assistant_agent import question_for_category
from ..agents.intake_triage_agent import classify_item_risk
from ..agents.matching_agent import score_candidate
from ..agents.redaction_agent import redact_public_text, secret_hash
from ..db import connect
from ..models.states import ClaimStatus, CustodyState, LostReportStatus, Role, is_match_eligible, transition_allowed
from ..security import Actor
from .taxonomy import display_category, require_category, taxonomy_version


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _audit(connection, item_id: str | None, actor: Actor, action: str, previous: str | None, new: str | None, metadata: dict | None = None) -> None:
    connection.execute("INSERT INTO audit_logs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (str(uuid.uuid4()), item_id, actor.id, actor.role.value, action, previous, new, now_iso(), json.dumps(metadata or {})))


def create_found(payload: dict, actor: Actor) -> dict:
    policy = require_category(payload["category"])
    if policy.acceptance == "EXCLUDE":
        return {"found_item_id": None, "category": policy.label, "category_id": policy.id, "custody_status": None, "risk_level": policy.risk, "public_preview": "This item is not accepted into ordinary LostLink inventory.", "handover_qr_id": None, "handover_expires_at": None, "next_step": "Follow the campus sanitation or disposal policy. No public match or claim was created.", "escalation": None, "not_accepted": True}
    description = payload["description"].strip()
    triage = classify_item_risk(policy.id, f"{description} {payload.get('private_details', '')}")
    status = CustodyState.ESCALATED_SECURITY if triage.escalation_reason else CustodyState.HANDOVER_PENDING
    item_id = str(uuid.uuid4())
    qr_id = f"lostlink:handover:{secrets.token_urlsafe(10)}"
    created = now_iso()
    expires = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
    connection = connect()
    connection.execute("BEGIN IMMEDIATE")
    connection.execute("INSERT INTO found_items (id, category, taxonomy_version, risk_level, public_description, private_description, private_location_detail, hidden_evidence_hash, found_location, found_time, reported_by, custody_status, handover_qr_id, handover_expires_at, storage_location, retention_deadline, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (item_id, policy.id, taxonomy_version(), triage.risk_level.value, redact_public_text(description), payload.get("private_details", ""), payload.get("private_location_detail", "").strip(), secret_hash(payload.get("private_details")), payload["found_location"], payload["found_time"], actor.id, status.value, qr_id, expires, None, None, created, created))
    _audit(connection, item_id, actor, "FOUND_REPORT_CREATED", None, status.value, {"risk_level": triage.risk_level.value, "category_id": policy.id, "taxonomy_version": taxonomy_version()})
    connection.commit()
    connection.close()
    return {"found_item_id": item_id, "category": policy.label, "category_id": policy.id, "custody_status": status.value, "risk_level": triage.risk_level.value, "public_preview": redact_public_text(description), "handover_qr_id": None if status == CustodyState.ESCALATED_SECURITY else qr_id, "handover_expires_at": None if status == CustodyState.ESCALATED_SECURITY else expires, "next_step": "Contact Campus Security using the official route." if status == CustodyState.ESCALATED_SECURITY else "Show the handover code at Campus Security. The item is not recoverable until staff confirm physical custody.", "escalation": {"reason": triage.escalation_reason} if triage.escalation_reason else None}


def create_lost(payload: dict, actor: Actor) -> dict:
    policy = require_category(payload["category"])
    if policy.acceptance != "ACCEPT":
        message = "Use the official campus safety route; this category is not eligible for LostLink ownership matching." if policy.acceptance == "ESCALATE" else "This item is not accepted into ordinary LostLink inventory."
        return {"lost_report_id": None, "status": "NOT_ACCEPTED", "matches": [], "next_step": message, "escalation": {"reason": policy.label} if policy.acceptance == "ESCALATE" else None}
    description = payload["description"].strip()
    triage = classify_item_risk(policy.id, f"{description} {payload.get('private_proof', '')}")
    report_id = str(uuid.uuid4())
    created = now_iso()
    connection = connect()
    connection.execute("INSERT INTO lost_reports (id, owner_id, category, taxonomy_version, description, lost_location, private_location_detail, lost_time_start, lost_time_end, hidden_owner_proof_hash, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (report_id, actor.id, policy.id, taxonomy_version(), redact_public_text(description), payload["lost_location"], payload.get("private_location_detail", "").strip(), payload["lost_time_start"], payload["lost_time_end"], secret_hash(payload.get("private_proof")), LostReportStatus.OPEN.value, created, created))
    connection.commit()
    connection.close()
    return {"lost_report_id": report_id, "status": LostReportStatus.OPEN.value, "matches": build_safe_candidates(report_id), "escalation": {"reason": triage.escalation_reason} if triage.escalation_reason else None}


def build_safe_candidates(report_id: str) -> list[dict]:
    connection = connect()
    report = connection.execute("SELECT * FROM lost_reports WHERE id = ?", (report_id,)).fetchone()
    if not report:
        connection.close()
        return []
    rows = connection.execute("SELECT * FROM found_items WHERE category = ?", (report["category"],)).fetchall()
    candidates = []
    for item in rows:
        if not is_match_eligible(item["custody_status"]) or not require_category(item["category"]).matchable:
            continue
        score, explanation = score_candidate(report["description"], report["lost_location"], report["lost_time_start"], report["lost_time_end"], item["public_description"], item["found_location"], item["found_time"])
        if score >= 40:
            candidates.append({"item": {"found_item_id": item["id"], "category": display_category(item["category"]), "category_id": item["category"], "public_description": item["public_description"], "approximate_location": item["found_location"], "broad_found_time": item["found_time"], "custody_status": item["custody_status"]}, "match_score": score, "match_tier": "strong_possible" if score >= 60 else "possible", "explanation": explanation})
    connection.close()
    return sorted(candidates, key=lambda candidate: candidate["match_score"], reverse=True)[:3]


def create_pre_custody_leads(intake_id: str, found_item_id: str) -> list[dict]:
    """Create staff-only suggestions for an external found signal.

    This deliberately does not call ``build_safe_candidates``.  The item is
    still awaiting handover, so a lead must never become an owner-facing
    match, notification, claim, or lost-report status change.
    """
    connection = connect()
    item = connection.execute("SELECT * FROM found_items WHERE id = ?", (found_item_id,)).fetchone()
    if not item:
        connection.close()
        return []
    if not require_category(item["category"]).matchable:
        connection.close()
        return []
    reports = connection.execute(
        "SELECT * FROM lost_reports WHERE category = ? AND status = ?",
        (item["category"], LostReportStatus.OPEN.value),
    ).fetchall()
    leads: list[dict] = []
    for report in reports:
        score, explanation = score_candidate(
            report["description"],
            report["lost_location"],
            report["lost_time_start"],
            report["lost_time_end"],
            item["public_description"],
            item["found_location"],
            item["found_time"],
        )
        if score >= 40:
            leads.append({"lost_report_id": report["id"], "score": score, "explanation": explanation})
    for lead in sorted(leads, key=lambda candidate: candidate["score"], reverse=True)[:3]:
        connection.execute(
            "INSERT INTO pre_custody_leads VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                str(uuid.uuid4()),
                intake_id,
                found_item_id,
                lead["lost_report_id"],
                lead["score"],
                lead["explanation"],
                item["custody_status"],
                now_iso(),
            ),
        )
    connection.commit()
    connection.close()
    return sorted(leads, key=lambda candidate: candidate["score"], reverse=True)[:3]


def confirm_custody(payload: dict, actor: Actor) -> dict:
    connection = connect()
    connection.execute("BEGIN IMMEDIATE")
    item = connection.execute("SELECT * FROM found_items WHERE handover_qr_id = ?", (payload["handover_qr_id"],)).fetchone()
    if not item:
        connection.rollback(); connection.close(); raise ValueError("Handover code not found.")
    previous = CustodyState(item["custody_status"])
    if previous != CustodyState.HANDOVER_PENDING or not transition_allowed(previous, CustodyState.IN_CUSTODY):
        connection.rollback(); connection.close(); raise ValueError("This item cannot enter custody from its current state.")
    updated = now_iso()
    deadline = (datetime.now(timezone.utc) + timedelta(days=30 if item["risk_level"] == "LOW_RISK" else 60)).isoformat()
    connection.execute("UPDATE found_items SET custody_status = ?, storage_location = ?, retention_deadline = ?, updated_at = ? WHERE id = ?", (CustodyState.IN_CUSTODY.value, payload["storage_location"], deadline, updated, item["id"]))
    _audit(connection, item["id"], actor, "CUSTODY_CONFIRMED", previous.value, CustodyState.IN_CUSTODY.value, {"storage_location": payload["storage_location"], "condition_notes": payload.get("condition_notes", "")})
    connection.commit(); connection.close()
    return {"found_item_id": item["id"], "previous_state": previous.value, "new_state": CustodyState.IN_CUSTODY.value, "confirmed_at": updated, "storage_location": payload["storage_location"]}


def create_claim(payload: dict, actor: Actor) -> dict:
    connection = connect()
    item = connection.execute("SELECT * FROM found_items WHERE id = ?", (payload["found_item_id"],)).fetchone()
    report = connection.execute("SELECT * FROM lost_reports WHERE id = ? AND owner_id = ?", (payload["lost_report_id"], actor.id)).fetchone()
    if not item or not report or not is_match_eligible(item["custody_status"]):
        connection.close(); raise ValueError("This possible match is no longer available for a claim.")
    active = connection.execute("SELECT COUNT(*) AS count FROM claims WHERE found_item_id = ? AND claim_status NOT IN ('REJECTED', 'EXPIRED')", (item["id"],)).fetchone()["count"]
    claim_status = ClaimStatus.REVIEW_REQUIRED if active else ClaimStatus.PENDING
    if active:
        connection.execute("UPDATE found_items SET custody_status = ? WHERE id = ?", (CustodyState.LOCKED_DISPUTE.value, item["id"]))
    claim_id = str(uuid.uuid4())
    now = now_iso()
    connection.execute("INSERT INTO claims (id, lost_report_id, found_item_id, claimant_id, claim_status, match_score, question, proof_hash, reviewer_id, attempts, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (claim_id, report["id"], item["id"], actor.id, claim_status.value, payload.get("match_score", 0), question_for_category(item["category"]), None, None, 0, now, now))
    connection.execute("UPDATE lost_reports SET status = ?, updated_at = ? WHERE id = ?", (LostReportStatus.CLAIM_PENDING.value, now, report["id"]))
    _audit(connection, item["id"], actor, "CLAIM_CREATED", item["custody_status"], CustodyState.LOCKED_DISPUTE.value if active else CustodyState.CLAIM_PENDING.value, {"claim_id": claim_id})
    connection.commit(); connection.close()
    return {"claim_id": claim_id, "claim_status": claim_status.value, "question": question_for_category(item["category"]), "next_step": "Answer the private question without repeating public listing details."}


def submit_claim_proof(claim_id: str, proof: str, actor: Actor) -> dict:
    connection = connect()
    connection.execute("BEGIN IMMEDIATE")
    claim = connection.execute("SELECT * FROM claims WHERE id = ? AND claimant_id = ?", (claim_id, actor.id)).fetchone()
    if not claim:
        connection.rollback(); connection.close(); raise ValueError("Claim not found.")
    if claim["attempts"] >= 3:
        connection.rollback(); connection.close(); raise ValueError("Too many attempts. Please contact Campus Security for manual review.")
    attempts = claim["attempts"] + 1
    report = connection.execute("SELECT hidden_owner_proof_hash FROM lost_reports WHERE id = ?", (claim["lost_report_id"],)).fetchone()
    proof_hash = secret_hash(proof)
    correct = bool(report and report["hidden_owner_proof_hash"] and proof_hash == report["hidden_owner_proof_hash"])
    status = ClaimStatus.PENDING if correct else ClaimStatus.REVIEW_REQUIRED
    connection.execute("UPDATE claims SET claim_status = ?, proof_hash = ?, attempts = ?, updated_at = ? WHERE id = ?", (status.value, proof_hash, attempts, now_iso(), claim_id))
    if not correct and attempts >= 3:
        connection.execute("UPDATE claims SET claim_status = ? WHERE id = ?", (ClaimStatus.REVIEW_REQUIRED.value, claim_id))
    connection.commit(); connection.close()
    return {"claim_id": claim_id, "claim_status": status.value, "attempts_remaining": max(0, 3 - attempts), "next_step": "Staff will review the claim without exposing the stored answer." if correct else "We couldn't verify this answer. Staff review is required; the private answer is never revealed."}


def decide_claim(claim_id: str, decision: ClaimStatus, actor: Actor) -> dict:
    connection = connect()
    connection.execute("BEGIN IMMEDIATE")
    claim = connection.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone()
    if not claim:
        connection.rollback(); connection.close(); raise ValueError("Claim not found.")
    item = connection.execute("SELECT * FROM found_items WHERE id = ?", (claim["found_item_id"],)).fetchone()
    if not item or decision not in {ClaimStatus.APPROVED, ClaimStatus.REJECTED}:
        connection.rollback(); connection.close(); raise ValueError("Claim decision is not available.")
    new_item_state = CustodyState.CLAIM_PENDING if decision == ClaimStatus.APPROVED else CustodyState.IN_CUSTODY
    if decision == ClaimStatus.APPROVED and item["custody_status"] == CustodyState.LOCKED_DISPUTE.value:
        new_item_state = CustodyState.LOCKED_DISPUTE
    connection.execute("UPDATE claims SET claim_status = ?, reviewer_id = ?, updated_at = ? WHERE id = ?", (decision.value, actor.id, now_iso(), claim_id))
    if transition_allowed(item["custody_status"], new_item_state) or item["custody_status"] == new_item_state.value:
        connection.execute("UPDATE found_items SET custody_status = ?, updated_at = ? WHERE id = ?", (new_item_state.value, now_iso(), item["id"]))
        _audit(connection, item["id"], actor, f"CLAIM_{decision.value}", item["custody_status"], new_item_state.value, {"claim_id": claim_id})
    connection.commit(); connection.close()
    return {"claim_id": claim_id, "claim_status": decision.value, "item_state": new_item_state.value}


def release_item(item_id: str, claim_id: str, actor: Actor) -> dict:
    connection = connect()
    connection.execute("BEGIN IMMEDIATE")
    item = connection.execute("SELECT * FROM found_items WHERE id = ?", (item_id,)).fetchone()
    claim = connection.execute("SELECT * FROM claims WHERE id = ? AND found_item_id = ? AND claim_status = 'APPROVED'", (claim_id, item_id)).fetchone()
    if not item or not claim or item["custody_status"] == CustodyState.RELEASED.value:
        connection.rollback(); connection.close(); raise ValueError("Release unavailable. The item may already be released or the claim is not approved.")
    if item["custody_status"] not in {CustodyState.CLAIM_PENDING.value, CustodyState.CLAIM_REVIEW_REQUIRED.value}:
        connection.rollback(); connection.close(); raise ValueError("Item is not in a releasable custody state.")
    timestamp = now_iso()
    connection.execute("UPDATE found_items SET custody_status = ?, updated_at = ? WHERE id = ? AND custody_status != ?", (CustodyState.RELEASED.value, timestamp, item_id, CustodyState.RELEASED.value))
    if connection.execute("SELECT changes() AS count").fetchone()["count"] != 1:
        connection.rollback(); connection.close(); raise ValueError("Release was already completed by another staff action.")
    connection.execute("UPDATE claims SET updated_at = ? WHERE id = ?", (timestamp, claim_id))
    connection.execute("UPDATE lost_reports SET status = ?, updated_at = ? WHERE id = ?", (LostReportStatus.CLOSED.value, timestamp, claim["lost_report_id"]))
    _audit(connection, item_id, actor, "ITEM_RELEASED", item["custody_status"], CustodyState.RELEASED.value, {"claim_id": claim_id, "exactly_once": True})
    connection.commit(); connection.close()
    return {"found_item_id": item_id, "claim_id": claim_id, "released_at": timestamp, "state": CustodyState.RELEASED.value}
