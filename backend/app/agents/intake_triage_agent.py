from typing import TypedDict

from ..services.risk import classify_risk


class TriageResult(TypedDict):
    risk_level: str
    trigger_category: str | None


class IntakeTriageAgent:
    """Deterministic MVP classifier; user text is always a data argument."""

    def run(self, category: str, user_text: str, private_text: str = "") -> TriageResult:
        risk, trigger = classify_risk(category, user_text, private_text)
        return {"risk_level": risk.value, "trigger_category": trigger}

