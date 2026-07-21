import re
from datetime import datetime


def _tokens(value: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9]+", value.casefold()) if len(token) > 2}


def score_candidate(
    owner_description: str,
    owner_location: str,
    owner_start: str,
    owner_end: str,
    item_description: str,
    item_location: str,
    item_time: str,
) -> tuple[int, str]:
    score = 0
    reasons: list[str] = []
    if owner_location.casefold() == item_location.casefold():
        score += 30
        reasons.append("same campus zone")
    elif owner_location.casefold() in item_location.casefold() or item_location.casefold() in owner_location.casefold():
        score += 18
        reasons.append("nearby campus zone")
    try:
        start = datetime.fromisoformat(owner_start.replace("Z", "+00:00"))
        end = datetime.fromisoformat(owner_end.replace("Z", "+00:00"))
        found = datetime.fromisoformat(item_time.replace("Z", "+00:00"))
        if start <= found <= end:
            score += 20
            reasons.append("time window overlaps")
    except ValueError:
        pass
    overlap = _tokens(owner_description) & _tokens(item_description)
    if overlap:
        score += min(30, 10 + len(overlap) * 5)
        reasons.append("description details overlap")
    tier = "Strong possible match" if score >= 60 else "Possible match" if score >= 40 else "Not shown"
    return score, f"{tier}. " + (", ".join(reasons) if reasons else "No safe matching signals were strong enough.")
