import re

from ..models.states import RiskLevel


RESTRICTED = {"wallet", "keys", "phone"}
ESCALATION_PATTERNS: dict[str, re.Pattern] = {
    "reported_theft": re.compile(r"(?i)\b(stolen|theft|robbed)\b"),
    "tracked_to_person": re.compile(r"(?i)\b(track(?:ed|ing)?|find my)\b.{0,50}\b(person|someone|house|location)\b"),
    "weapon_or_danger": re.compile(r"(?i)\b(weapon|gun|knife|bomb|suspicious package|dangerous substance)\b"),
    "threat_or_harassment": re.compile(r"(?i)\b(threat|harass(?:ment|ed)?|blackmail|fraud)\b"),
}


def classify_risk(category: str, description: str, private_details: str = "") -> tuple[RiskLevel, str | None]:
    combined = f"{description} {private_details}"
    for category_name, pattern in ESCALATION_PATTERNS.items():
        if pattern.search(combined):
            return RiskLevel.ESCALATION, category_name
    if category in RESTRICTED:
        return RiskLevel.RESTRICTED, None
    if category == "earbuds" and re.search(r"(?i)\b(serial|personal|initial|unique)\b", combined):
        return RiskLevel.RESTRICTED, None
    if category == "notebook" and re.search(r"(?i)\b(private|personal|medical|diary|confidential)\b", combined):
        return RiskLevel.RESTRICTED, None
    return RiskLevel.LOW_RISK, None


def escalation_guidance(trigger: str) -> dict[str, str]:
    if trigger in {"reported_theft", "weapon_or_danger"}:
        service = "University Police"
    elif trigger == "threat_or_harassment":
        service = "HEP / Campus Security"
    else:
        service = "Campus Security"
    return {
        "trigger_category": trigger,
        "route": service,
        "guidance": "Do not confront anyone or handle a suspicious item. Contact the official service shown here.",
    }

