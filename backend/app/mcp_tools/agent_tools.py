AGENT_TOOLS = frozenset({
    "create_found_report",
    "create_lost_report",
    "classify_item_risk",
    "redact_public_listing",
    "search_safe_candidates",
    "create_claim_ticket",
    "submit_claim_proof",
    "route_to_security",
    "get_public_custody_status",
    "create_notification",
})

# Deliberately absent: release_item, confirm_physical_custody, view_secret_evidence,
# approve_claim, reject_claim, lens results, and official-source research.
