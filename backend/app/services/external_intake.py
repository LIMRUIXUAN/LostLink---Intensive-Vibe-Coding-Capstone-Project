import hashlib
import hmac
import json
import os
import uuid
from datetime import datetime, timezone

from ..agents.external_intake_agent import ExternalClassification, classify_external_text
from ..agents.redaction_agent import redact_public_text
from ..db import connect
from ..models.states import CustodyState, Role
from ..security import Actor
from .taxonomy import resolve_category
from .workflows import create_found, create_pre_custody_leads, now_iso


SECRETS = {
    "telegram": "TELEGRAM_WEBHOOK_SECRET",
    "whatsapp": "META_APP_SECRET",
    "facebook": "META_APP_SECRET",
    "instagram": "META_APP_SECRET",
}


def verify_signature(platform: str, body: bytes, signature: str | None) -> bool:
    secret = os.getenv(SECRETS[platform], f"dev-{platform}-secret").encode()
    provided = (signature or "").removeprefix("sha256=")
    expected = hmac.new(secret, body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(provided, expected)


def active_consent(platform: str, group_id: str):
    connection = connect()
    row = connection.execute("SELECT * FROM connector_consents WHERE platform = ? AND group_id = ? AND active = 1", (platform, group_id)).fetchone()
    connection.close()
    return row


def ingest(platform: str, payload: dict) -> dict:
    group_id = str(payload.get("group_id", ""))
    message_id = str(payload.get("message_id", ""))
    if not group_id or not message_id:
        raise ValueError("A consented group and platform message ID are required.")
    consent = active_consent(platform, group_id)
    if not consent:
        raise PermissionError("This group or channel has not activated LostLink consent.")
    redacted_text = redact_public_text(str(payload.get("text", "")))
    classification = classify_external_text(redacted_text)
    intake_id = str(uuid.uuid4())
    created = now_iso()
    source_hash = hashlib.sha256(json.dumps({"platform": platform, "group_id": group_id, "message_id": message_id, "text": redacted_text}, sort_keys=True).encode()).hexdigest()
    connection = connect()
    try:
        connection.execute("INSERT INTO external_intakes (id, platform, group_id, message_id, received_at, redacted_text, media_present, consent_id, source_hash, classification, status, created_found_item_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (intake_id, platform, group_id, message_id, payload.get("received_at", created), redacted_text, int(bool(payload.get("media_present"))), consent["id"], source_hash, classification.value, "UNREVIEWED", None, created))
        connection.commit()
    except Exception as error:
        connection.rollback()
        existing = connection.execute("SELECT id, classification, created_found_item_id FROM external_intakes WHERE platform = ? AND message_id = ?", (platform, message_id)).fetchone()
        connection.close()
        if existing:
            return {"duplicate": True, "intake_id": existing["id"], "classification": existing["classification"], "created_found_item_id": existing["created_found_item_id"]}
        raise error
    connection.close()
    created_found_item_id = None
    pre_custody_lead_count = 0
    if classification == ExternalClassification.FOUND_SIGNAL:
        # An unrecognised platform category remains a staff-only intake. It
        # cannot become an item, lead, match, notification, or claim.
        category = resolve_category(str(payload.get("category", "")))
        connection = connect()
        if not category:
            connection.execute("UPDATE external_intakes SET status = 'UNCLASSIFIED' WHERE id = ?", (intake_id,))
            connection.commit(); connection.close()
            return {"duplicate": False, "intake_id": intake_id, "classification": classification.value, "created_found_item_id": None, "pre_custody_lead_count": 0, "raw_payload_retained": False, "unclassified": True}
        actor = Actor(id=f"connector:{platform}", role=Role.SYSTEM)
        result = create_found({"category": category.id, "description": redacted_text or "Found item reported through an approved channel.", "private_details": "", "found_location": payload.get("found_location", "Campus zone not provided"), "found_time": payload.get("found_time", created)}, actor)
        created_found_item_id = result["found_item_id"]
        if not created_found_item_id:
            connection.execute("UPDATE external_intakes SET status = 'NOT_ACCEPTED' WHERE id = ?", (intake_id,))
            connection.commit(); connection.close()
            return {"duplicate": False, "intake_id": intake_id, "classification": classification.value, "created_found_item_id": None, "pre_custody_lead_count": 0, "raw_payload_retained": False, "not_accepted": True}
        connection.execute("UPDATE external_intakes SET created_found_item_id = ?, status = 'FOUND_REPORTED' WHERE id = ?", (created_found_item_id, intake_id))
        connection.commit(); connection.close()
        pre_custody_lead_count = len(create_pre_custody_leads(intake_id, created_found_item_id))
    return {"duplicate": False, "intake_id": intake_id, "classification": classification.value, "created_found_item_id": created_found_item_id, "pre_custody_lead_count": pre_custody_lead_count, "raw_payload_retained": False}
