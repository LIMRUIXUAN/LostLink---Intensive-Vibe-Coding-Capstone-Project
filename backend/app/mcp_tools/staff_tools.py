"""Human staff tools. Never register this mapping with an AI agent."""

from ..services.staff import (
    confirm_custody,
    decide_claim,
    dispose_or_donate,
    lock_item_dispute,
    mark_unclaimed_retention,
    merge_duplicate_records,
    release_item,
    staff_claim_detail,
    update_storage,
    view_secret_evidence,
)


def approve_claim(claim_id: str, notes: str, staff_id: str) -> dict:
    return decide_claim(claim_id, True, notes, staff_id)


def reject_claim(claim_id: str, notes: str, staff_id: str) -> dict:
    return decide_claim(claim_id, False, notes, staff_id)


def mark_disposed_or_donated(item_id: str, reason: str, staff_id: str, role: str = "staff") -> dict:
    from ..models.states import ActorRole
    return dispose_or_donate(item_id, reason, staff_id, ActorRole(role))


STAFF_TOOLS = {
    "confirm_physical_custody": confirm_custody,
    "assign_storage_location": update_storage,
    "view_secret_evidence": view_secret_evidence,
    "view_claim_evidence": staff_claim_detail,
    "approve_claim": approve_claim,
    "reject_claim": reject_claim,
    "release_item": release_item,
    "lock_item_dispute": lock_item_dispute,
    "merge_duplicate_records": merge_duplicate_records,
    "mark_unclaimed_retention": mark_unclaimed_retention,
    "mark_disposed_or_donated": mark_disposed_or_donated,
}
