import re
import sqlite3
from datetime import datetime

from ..models.schemas import MatchCandidate, PublicFoundItem
from ..models.states import MATCH_ELIGIBLE_STATES
from .privacy import approximate_location


STOP_WORDS = {"the", "a", "an", "and", "or", "my", "it", "is", "was", "near", "at", "in", "with"}


def keywords(value: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]+", value.casefold()) if len(word) > 2 and word not in STOP_WORDS}


def match_score(lost: sqlite3.Row, found: sqlite3.Row) -> int:
    if lost["category"] != found["category"]:
        return 0
    score = 0
    lost_location = lost["lost_location"].casefold()
    found_location = found["found_location"].casefold()
    if lost_location == found_location:
        score += 30
    elif keywords(lost_location) & keywords(found_location):
        score += 20
    else:
        score += 5  # Same-campus fallback for this one-campus MVP.
    found_time = datetime.fromisoformat(found["found_time"])
    start = datetime.fromisoformat(lost["lost_time_start"])
    end = datetime.fromisoformat(lost["lost_time_end"])
    if start <= found_time <= end:
        score += 20
    overlap = keywords(lost["description"]) & keywords(found["public_description"])
    union = keywords(lost["description"]) | keywords(found["public_description"])
    if union:
        score += min(30, round(30 * len(overlap) / len(union)))
    if lost["hidden_owner_proof_hash"] and lost["hidden_owner_proof_hash"] == found["hidden_evidence_hash"]:
        score += 20
    return min(score, 100)


def search_candidates(db: sqlite3.Connection, lost_report_id: str, limit: int = 3) -> list[MatchCandidate]:
    lost = db.execute("SELECT * FROM lost_reports WHERE id = ?", (lost_report_id,)).fetchone()
    if not lost:
        raise LookupError("Lost report not found")
    placeholders = ",".join("?" for _ in MATCH_ELIGIBLE_STATES)
    params = [lost["category"], *(state.value for state in MATCH_ELIGIBLE_STATES)]
    rows = db.execute(
        f"SELECT * FROM found_items WHERE category = ? AND custody_status IN ({placeholders})",
        params,
    ).fetchall()
    candidates: list[MatchCandidate] = []
    for row in rows:
        score = match_score(lost, row)
        if score < 40:
            continue
        item = PublicFoundItem(
            found_item_id=row["id"], category=row["category"],
            public_description=row["public_description"],
            approximate_location=approximate_location(row["found_location"]),
            broad_found_time=datetime.fromisoformat(row["found_time"]).strftime("%d %b %Y"),
            custody_status=row["custody_status"],
        )
        tier = "strong_possible" if score >= 70 else "possible"
        candidates.append(MatchCandidate(
            item=item, match_score=score, match_tier=tier,
            explanation="A possible match based on category, broad place, time, and safe description. Staff verification is still required.",
        ))
    return sorted(candidates, key=lambda candidate: candidate.match_score, reverse=True)[: min(limit, 3)]

