from enum import StrEnum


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


class RiskLevel(StrEnum):
    LOW_RISK = "LOW_RISK"
    RESTRICTED = "RESTRICTED"
    ESCALATION = "ESCALATION"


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


class ActorRole(StrEnum):
    FINDER = "finder"
    OWNER = "owner"
    STAFF = "staff"
    ADMIN = "admin"
    SYSTEM = "system"
    AI_AGENT = "ai_agent"


LEGAL_TRANSITIONS: dict[CustodyState, frozenset[CustodyState]] = {
    CustodyState.FOUND_REPORTED: frozenset({CustodyState.HANDOVER_PENDING, CustodyState.ESCALATED_SECURITY}),
    CustodyState.HANDOVER_PENDING: frozenset({CustodyState.IN_CUSTODY, CustodyState.EXPIRED_UNVERIFIED, CustodyState.ESCALATED_SECURITY}),
    CustodyState.IN_CUSTODY: frozenset({CustodyState.CLAIM_PENDING, CustodyState.LOCKED_DISPUTE, CustodyState.ESCALATED_SECURITY, CustodyState.UNCLAIMED_RETENTION}),
    CustodyState.CLAIM_PENDING: frozenset({CustodyState.IN_CUSTODY, CustodyState.CLAIM_REVIEW_REQUIRED, CustodyState.LOCKED_DISPUTE, CustodyState.RELEASED}),
    CustodyState.CLAIM_REVIEW_REQUIRED: frozenset({CustodyState.CLAIM_PENDING, CustodyState.IN_CUSTODY, CustodyState.LOCKED_DISPUTE}),
    CustodyState.LOCKED_DISPUTE: frozenset({CustodyState.CLAIM_PENDING, CustodyState.IN_CUSTODY}),
    CustodyState.UNCLAIMED_RETENTION: frozenset({CustodyState.DISPOSED_OR_DONATED, CustodyState.IN_CUSTODY}),
    CustodyState.ESCALATED_SECURITY: frozenset(),
    CustodyState.EXPIRED_UNVERIFIED: frozenset(),
    CustodyState.RELEASED: frozenset(),
    CustodyState.DISPOSED_OR_DONATED: frozenset(),
}

# A single definition consumed by the candidate query. Terminal and escalation states are
# deliberately excluded even though they occur "later" in the lifecycle.
MATCH_ELIGIBLE_STATES = frozenset({
    CustodyState.IN_CUSTODY,
    CustodyState.CLAIM_PENDING,
    CustodyState.CLAIM_REVIEW_REQUIRED,
    CustodyState.LOCKED_DISPUTE,
})

