import json
import uuid
from datetime import datetime, timezone

from ..agents.online_research_agent import has_private_term, sanitize_research_input
from ..db import connect


def run_research(payload: dict, requested_by: str) -> dict:
    if has_private_term(payload):
        raise ValueError("Research input contains private or unsafe fields.")
    sanitized = sanitize_research_input(payload)
    if not sanitized.get("source_urls"):
        raise ValueError("Research requires at least one allowlisted official source URL.")
    result = {"possible_brand": sanitized.get("possible_brand"), "possible_model": sanitized.get("possible_model"), "category": sanitized.get("category"), "source_urls": sanitized["source_urls"], "retrieved_at": datetime.now(timezone.utc).isoformat(), "confidence": 0.0}
    connection = connect()
    connection.execute("INSERT INTO research_runs VALUES (?, ?, ?, ?, ?)", (str(uuid.uuid4()), requested_by, json.dumps(sanitized), json.dumps(result), result["retrieved_at"]))
    connection.commit(); connection.close()
    return result
