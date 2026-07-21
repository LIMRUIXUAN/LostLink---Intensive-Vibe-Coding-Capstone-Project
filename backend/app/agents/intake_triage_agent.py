from dataclasses import dataclass

from ..models.states import RiskLevel


@dataclass(frozen=True)
class TriageResult:
    risk_level: RiskLevel
    escalation_reason: str | None


ESCALATION_TERMS = ("weapon", "suspicious package", "explosive", "threat", "stolen", "tracking to", "violence")
RESTRICTED_TERMS = ("phone", "laptop", "wallet", "cash", "bank card", "student id", "mykad", "passport", "keys", "medicine")


def classify_item_risk(category: str, text: str) -> TriageResult:
    # Reviewed policy is a routing floor. User text can elevate but never
    # downgrade a restricted or emergency category.
    from ..services.taxonomy import resolve_category

    policy = resolve_category(category)
    if policy and policy.risk == RiskLevel.ESCALATION.value:
        return TriageResult(RiskLevel.ESCALATION, policy.label)
    data = f"{category} {text}".casefold()
    for term in ESCALATION_TERMS:
        if term in data:
            return TriageResult(RiskLevel.ESCALATION, term)
    if (policy and policy.risk == RiskLevel.RESTRICTED.value) or any(term in data for term in RESTRICTED_TERMS):
        return TriageResult(RiskLevel.RESTRICTED, None)
    return TriageResult(RiskLevel.LOW_RISK, None)
