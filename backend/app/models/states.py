from enum import StrEnum


class Role(StrEnum):
    MEMBER = "member"
    FINDER = "finder"
    OWNER = "owner"
    STAFF = "staff"
    ADMIN = "admin"
    SYSTEM = "system"
    AI_AGENT = "ai_agent"


class RiskLevel(StrEnum):
    LOW_RISK = "LOW_RISK"
    RESTRICTED = "RESTRICTED"
    ESCALATION = "ESCALATION"


class CustodyState(StrEnum):
    FOUND_REPORTED = "FOUND_REPORTED"
    HANDOVER_PENDING = "HANDOVER_PENDING"
    EXPIRED_UNVERIFIED = "EXPIRED_UNVERIFIED"
    IN_CUSTODY = "IN_CUSTODY"
    CLAIM_PENDING = "CLAIM_PENDING"
    CLAIM_REVIEW_REQUIRED = "CLAIM_REVIEW_REQUIRED"
    LOCKED_DISPUTE = "LOCKED_DISPUTE"
    ESCALATED_SECURITY = "ESCALATED_SECURITY"
    RELEASED = "RELEASED"
    UNCLAIMED_RETENTION = "UNCLAIMED_RETENTION"
    DISPOSED_OR_DONATED = "DISPOSED_OR_DONATED"


class LostReportStatus(StrEnum):
    OPEN = "OPEN"
    MATCH_FOUND = "MATCH_FOUND"
    CLAIM_PENDING = "CLAIM_PENDING"
    CLOSED = "CLOSED"


class ClaimStatus(StrEnum):
    PENDING = "PENDING"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


MATCH_ELIGIBLE_STATES = {
    CustodyState.IN_CUSTODY,
    CustodyState.CLAIM_PENDING,
    CustodyState.CLAIM_REVIEW_REQUIRED,
    CustodyState.LOCKED_DISPUTE,
    CustodyState.RELEASED,
}

ALLOWED_TRANSITIONS: dict[CustodyState, set[CustodyState]] = {
    CustodyState.FOUND_REPORTED: {CustodyState.HANDOVER_PENDING, CustodyState.ESCALATED_SECURITY},
    CustodyState.HANDOVER_PENDING: {CustodyState.IN_CUSTODY, CustodyState.EXPIRED_UNVERIFIED, CustodyState.ESCALATED_SECURITY},
    CustodyState.EXPIRED_UNVERIFIED: set(),
    CustodyState.IN_CUSTODY: {
        CustodyState.CLAIM_PENDING,
        CustodyState.CLAIM_REVIEW_REQUIRED,
        CustodyState.ESCALATED_SECURITY,
        CustodyState.UNCLAIMED_RETENTION,
    },
    CustodyState.CLAIM_PENDING: {CustodyState.CLAIM_REVIEW_REQUIRED, CustodyState.LOCKED_DISPUTE, CustodyState.RELEASED},
    CustodyState.CLAIM_REVIEW_REQUIRED: {CustodyState.CLAIM_PENDING, CustodyState.LOCKED_DISPUTE, CustodyState.RELEASED},
    CustodyState.LOCKED_DISPUTE: {CustodyState.CLAIM_REVIEW_REQUIRED, CustodyState.RELEASED},
    CustodyState.ESCALATED_SECURITY: set(),
    CustodyState.RELEASED: set(),
    CustodyState.UNCLAIMED_RETENTION: {CustodyState.DISPOSED_OR_DONATED},
    CustodyState.DISPOSED_OR_DONATED: set(),
}


def is_match_eligible(state: str | CustodyState) -> bool:
    try:
        return CustodyState(state) in MATCH_ELIGIBLE_STATES
    except ValueError:
        return False


def transition_allowed(previous: str | CustodyState, new: str | CustodyState) -> bool:
    try:
        return CustodyState(new) in ALLOWED_TRANSITIONS[CustodyState(previous)]
    except ValueError:
        return False
