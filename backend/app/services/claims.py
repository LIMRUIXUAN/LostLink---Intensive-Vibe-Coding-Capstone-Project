import sqlite3
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from ..db import now_iso, transaction, transition_item
from ..models.schemas import ClaimPublicStatus, MatchCandidate
from ..models.states import ActorRole, ClaimStatus, CustodyState, LostReportStatus, MATCH_ELIGIBLE_STATES
from .matching import search_candidates
from .privacy import hash_secret


NON_LEADING_QUESTION = "Describe a unique mark, feature, or private detail that is not visible in the summary."
MAX_ATTEMPTS_PER_HOUR = 5


def _candidate_for(db: sqlite3.Connection, lost_id: str, item_id: str) -> MatchCandidate:
    candidate = next((entry for entry in search_candidates(db, lost_id) if entry.item.found_item_id == item_id), None)
    if not candidate:
        raise ValueError("This item is not an eligible possible match")
    return candidate


def create_claim(lost_id: str, item_id: str, claimant_id: str) -> ClaimPublicStatus:
    with transaction(immediate=True) as db:
        candidate = _candidate_for(db, lost_id, item_id)
        lost = db.execute("SELECT * FROM lost_reports WHERE id = ?", (lost_id,)).fetchone()
        if not lost or lost["owner_id"] != claimant_id:
            raise PermissionError("Only the report owner can create this claim")
        active = db.execute(
            "SELECT COUNT(*) AS count FROM claims WHERE found_item_id = ? AND claim_status IN (?, ?, ?)",
            (item_id, ClaimStatus.PENDING.value, ClaimStatus.REVIEW_REQUIRED.value, ClaimStatus.APPROVED.value),
        ).fetchone()["count"]
        claim_id = str(uuid4())
        created = now_iso()
        db.execute(
            """INSERT INTO claims
            (id, lost_report_id, found_item_id, claimant_id, claim_status, match_score,
             proof_summary, proof_evidence, staff_reviewer_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, '', '', NULL, ?, ?)""",
            (claim_id, lost_id, item_id, claimant_id, ClaimStatus.PENDING.value, candidate.match_score, created, created),
        )
        item = db.execute("SELECT custody_status FROM found_items WHERE id = ?", (item_id,)).fetchone()
        current = CustodyState(item["custody_status"])
        if active:
            if current is not CustodyState.LOCKED_DISPUTE:
                transition_item(db, item_id, CustodyState.LOCKED_DISPUTE, "system", ActorRole.SYSTEM,
                                "multiple_claims_locked", {"new_claim_id": claim_id})
            new_state = CustodyState.LOCKED_DISPUTE
        elif current is CustodyState.IN_CUSTODY:
            transition_item(db, item_id, CustodyState.CLAIM_PENDING, claimant_id, ActorRole.OWNER,
                            "claim_created", {"claim_id": claim_id})
            new_state = CustodyState.CLAIM_PENDING
        else:
            new_state = current
        db.execute("UPDATE lost_reports SET status = ? WHERE id = ?", (LostReportStatus.CLAIM_PENDING.value, lost_id))
    return ClaimPublicStatus(
        claim_id=claim_id, claim_status=ClaimStatus.PENDING, item_state=new_state,
        question=NON_LEADING_QUESTION,
        next_step="Submit private proof for staff review. The question does not reveal the expected answer.",
        created_at=created,
    )


def submit_proof(claim_id: str, claimant_id: str, proof: str) -> ClaimPublicStatus:
    cutoff = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    with transaction(immediate=True) as db:
        claim = db.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone()
        if not claim or claim["claimant_id"] != claimant_id:
            raise LookupError("Claim not found")
        attempts = db.execute(
            "SELECT COUNT(*) AS count FROM proof_attempts WHERE claimant_id = ? AND attempted_at >= ?",
            (claimant_id, cutoff),
        ).fetchone()["count"]
        if attempts >= MAX_ATTEMPTS_PER_HOUR:
            raise OverflowError("Too many proof attempts. Try again after the one-hour safety window.")
        item = db.execute("SELECT * FROM found_items WHERE id = ?", (claim["found_item_id"],)).fetchone()
        passed = bool(item["hidden_evidence_hash"] and hash_secret(proof) == item["hidden_evidence_hash"])
        new_status = ClaimStatus.PENDING if passed else ClaimStatus.REVIEW_REQUIRED
        db.execute("INSERT INTO proof_attempts VALUES (?, ?, ?, ?, ?)",
                   (str(uuid4()), claim_id, claimant_id, now_iso(), int(passed)))
        db.execute("UPDATE claims SET claim_status = ?, proof_summary = ?, proof_evidence = ?, updated_at = ? WHERE id = ?",
                   (new_status.value, "Private proof submitted; contents restricted to staff.", proof, now_iso(), claim_id))
        state = CustodyState(item["custody_status"])
        if not passed and state is CustodyState.CLAIM_PENDING:
            transition_item(db, item["id"], CustodyState.CLAIM_REVIEW_REQUIRED, "system", ActorRole.SYSTEM,
                            "claim_proof_needs_review", {"claim_id": claim_id})
            state = CustodyState.CLAIM_REVIEW_REQUIRED
        created = claim["created_at"]
    return ClaimPublicStatus(
        claim_id=claim_id, claim_status=new_status, item_state=state,
        question=NON_LEADING_QUESTION,
        next_step="Campus Security will review the claim. No ownership decision was made automatically.",
        created_at=created,
    )


def public_claim_status(claim_id: str, claimant_id: str) -> ClaimPublicStatus:
    from ..db import connect
    with connect() as db:
        row = db.execute(
            """SELECT c.*, f.custody_status FROM claims c JOIN found_items f ON f.id = c.found_item_id
               WHERE c.id = ? AND c.claimant_id = ?""", (claim_id, claimant_id)
        ).fetchone()
    if not row:
        raise LookupError("Claim not found")
    return ClaimPublicStatus(
        claim_id=row["id"], claim_status=row["claim_status"], item_state=row["custody_status"],
        question=NON_LEADING_QUESTION,
        next_step="Campus Security controls the next decision and any eventual release.", created_at=row["created_at"],
    )
