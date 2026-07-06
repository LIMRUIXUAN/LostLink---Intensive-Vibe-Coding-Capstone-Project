"""Human staff tools. Never register this mapping with an AI agent."""

from ..services.staff import (
    confirm_custody,
    decide_claim,
    dispose_or_donate,
    release_item,
    staff_claim_detail,
    update_storage,
    view_secret_evidence,
)


STAFF_TOOLS = {
    "confirm_physical_custody": confirm_custody,
    "assign_storage_location": update_storage,
    "view_secret_evidence": view_secret_evidence,
    "view_claim_evidence": staff_claim_detail,
    "approve_claim": decide_claim,
    "reject_claim": decide_claim,
    "release_item": release_item,
    "mark_disposed_or_donated": dispose_or_donate,
}
