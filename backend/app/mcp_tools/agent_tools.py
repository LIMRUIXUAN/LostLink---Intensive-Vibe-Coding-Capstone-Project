"""AI-callable tools. This module must never import staff_tools."""

from ..db import connect
from ..services.claims import NON_LEADING_QUESTION, create_claim, submit_proof
from ..services.matching import search_candidates
from ..services.privacy import redact_public_text
from ..services.risk import classify_risk as _classify_risk
from ..services.workflows import create_found_report, create_lost_report


def classify_item_risk(category: str, user_text: str, private_text: str = "") -> dict[str, str | None]:
    risk, trigger = _classify_risk(category, user_text, private_text)
    return {"risk_level": risk.value, "trigger_category": trigger}


def get_public_custody_status(item_id: str) -> str | None:
    with connect() as db:
        row = db.execute("SELECT custody_status FROM found_items WHERE id = ?", (item_id,)).fetchone()
    return row["custody_status"] if row else None


def search_safe_candidates(lost_report_id: str):
    with connect() as db:
        return search_candidates(db, lost_report_id)


def route_to_security(trigger_category: str) -> dict[str, str]:
    from ..services.risk import escalation_guidance
    return escalation_guidance(trigger_category)


def get_claim_question() -> str:
    return NON_LEADING_QUESTION


def create_notification(recipient_id: str, state: str) -> dict[str, str]:
    """Status-only DTO; it has no finder or owner contact field."""
    return {"recipient_id": recipient_id,
            "message": f"Your LostLink status changed to {state}. Contact Campus Security for help."}


AGENT_TOOLS = {
    "create_found_report": create_found_report,
    "create_lost_report": create_lost_report,
    "classify_item_risk": classify_item_risk,
    "redact_public_listing": redact_public_text,
    "search_safe_candidates": search_safe_candidates,
    "create_claim_ticket": create_claim,
    "submit_claim_proof": submit_proof,
    "get_claim_question": get_claim_question,
    "get_public_custody_status": get_public_custody_status,
    "route_to_security": route_to_security,
    "create_notification": create_notification,
}
