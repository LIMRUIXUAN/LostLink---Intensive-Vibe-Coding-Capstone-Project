import hashlib
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from ..agents.lens_normalization_agent import normalize_lens_bundle
from ..db import connect


def create_task(found_item_id: str, attachment_count: int) -> dict:
    if attachment_count < 2:
        raise ValueError("Two staff-selected found-item photos are required before Lens analysis.")
    token = secrets.token_urlsafe(24)
    expires = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
    task_id = str(uuid.uuid4())
    connection = connect()
    connection.execute("INSERT INTO lens_runs (id, found_item_id, attachment_count, status, normalized_json, task_token_hash, expires_at, created_at) VALUES (?, ?, ?, 'PENDING', '{}', ?, ?, ?)", (task_id, found_item_id, attachment_count, hashlib.sha256(token.encode()).hexdigest(), expires, datetime.now(timezone.utc).isoformat()))
    connection.commit(); connection.close()
    return {"task_id": task_id, "task_token": token, "expires_at": expires, "status": "PENDING"}


def save_result(task_id: str, token: str, bundle: dict) -> dict:
    connection = connect()
    row = connection.execute("SELECT * FROM lens_runs WHERE id = ?", (task_id,)).fetchone()
    if not row or row["task_token_hash"] != hashlib.sha256(token.encode()).hexdigest() or datetime.fromisoformat(row["expires_at"]) < datetime.now(timezone.utc):
        connection.close(); raise ValueError("Lens task token is invalid or expired.")
    normalized = normalize_lens_bundle(bundle)
    status = normalized["status"]
    connection.execute("UPDATE lens_runs SET normalized_json = ?, status = ? WHERE id = ?", (json.dumps(normalized), status, task_id))
    connection.commit(); connection.close()
    return {"task_id": task_id, "status": status, "normalized": normalized}
