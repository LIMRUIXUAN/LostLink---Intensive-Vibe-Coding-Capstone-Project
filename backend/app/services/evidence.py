"""Staff-only encrypted attachment storage.

Attachments never enter agent prompts, matching data, public serializers, or
the Lens bridge.  Object bytes are held outside the database; SQLite/Postgres
only retain an opaque storage key and integrity metadata.
"""

from __future__ import annotations

import base64
import hashlib
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from ..db import ROOT, connect
from ..models.states import CustodyState
from ..security import Actor
from .taxonomy import require_category
from .workflows import _audit, now_iso


MAX_IMAGE_BYTES = 10 * 1024 * 1024
ALLOWED_KINDS = {"found_photo", "staff_corroboration"}
ACTIVE_ATTACHMENT_STATES = {
    CustodyState.IN_CUSTODY.value,
    CustodyState.CLAIM_PENDING.value,
    CustodyState.CLAIM_REVIEW_REQUIRED.value,
    CustodyState.LOCKED_DISPUTE.value,
}


def _environment() -> str:
    return os.getenv("LOSTLINK_ENV", "development").casefold()


def _detected_content_type(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


class LocalEncryptedStore:
    """Development/test fallback. Production must use KMS-backed object storage."""

    def __init__(self) -> None:
        encoded = os.getenv("LOSTLINK_EVIDENCE_KEY", "")
        if encoded:
            try:
                key = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
            except ValueError as error:
                raise ValueError("LOSTLINK_EVIDENCE_KEY must be URL-safe base64.") from error
        else:
            # This deterministic fallback is test-only; startup is rejected for
            # production before this backend is selected.
            key = hashlib.sha256(b"lostlink-test-evidence-key-not-for-production").digest()
        if len(key) != 32:
            raise ValueError("LOSTLINK_EVIDENCE_KEY must decode to 32 bytes.")
        self._cipher = AESGCM(key)
        self._root = Path(os.getenv("LOSTLINK_EVIDENCE_DIR", str(ROOT / ".evidence")))
        self._root.mkdir(parents=True, exist_ok=True)

    def put(self, key: str, data: bytes, associated_data: bytes) -> None:
        nonce = secrets.token_bytes(12)
        encrypted = nonce + self._cipher.encrypt(nonce, data, associated_data)
        target = self._root / key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(encrypted)

    def get(self, key: str, associated_data: bytes) -> bytes:
        encrypted = (self._root / key).read_bytes()
        return self._cipher.decrypt(encrypted[:12], encrypted[12:], associated_data)

    def delete(self, key: str) -> None:
        (self._root / key).unlink(missing_ok=True)


class S3KmsStore:
    def __init__(self) -> None:  # pragma: no cover - requires school infrastructure
        try:
            import boto3
        except ImportError as error:
            raise RuntimeError("S3 evidence storage requires boto3.") from error
        self.bucket = os.environ["LOSTLINK_EVIDENCE_BUCKET"]
        self.kms_key_id = os.environ["LOSTLINK_EVIDENCE_KMS_KEY_ID"]
        self.client = boto3.client(
            "s3",
            endpoint_url=os.getenv("LOSTLINK_EVIDENCE_S3_ENDPOINT") or None,
            region_name=os.getenv("LOSTLINK_EVIDENCE_REGION") or None,
        )

    def put(self, key: str, data: bytes, associated_data: bytes) -> None:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType="application/octet-stream", ServerSideEncryption="aws:kms", SSEKMSKeyId=self.kms_key_id, Metadata={"lostlink-aad-sha256": hashlib.sha256(associated_data).hexdigest()})

    def get(self, key: str, associated_data: bytes) -> bytes:
        return self.client.get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def delete(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)


def _store():
    backend = os.getenv("LOSTLINK_EVIDENCE_BACKEND", "local").casefold()
    if backend == "s3":
        return S3KmsStore()
    if _environment() == "production":
        raise RuntimeError("Production evidence storage requires LOSTLINK_EVIDENCE_BACKEND=s3 and a KMS key.")
    return LocalEncryptedStore()


def upload_attachment(found_item_id: str, kind: str, filename: str, content_type: str | None, data: bytes, actor: Actor, privacy_confirmed: bool) -> dict:
    if kind not in ALLOWED_KINDS:
        raise ValueError("Unsupported evidence type.")
    if not privacy_confirmed:
        raise ValueError("Staff must confirm that the image contains no public screen, tag, ID, contact, or exact-location detail.")
    if not data or len(data) > MAX_IMAGE_BYTES:
        raise ValueError("Evidence must be an image no larger than 10 MB.")
    detected_type = _detected_content_type(data)
    if not detected_type or (content_type and content_type.split(";", 1)[0].casefold() != detected_type):
        raise ValueError("Only verified JPEG, PNG, or WebP image uploads are allowed.")
    connection = connect()
    item = connection.execute("SELECT id, category, custody_status FROM found_items WHERE id = ?", (found_item_id,)).fetchone()
    if not item:
        connection.close()
        raise ValueError("Found item not found.")
    if item["custody_status"] not in ACTIVE_ATTACHMENT_STATES:
        connection.close()
        raise ValueError("Staff can attach evidence only after physical custody is confirmed.")
    policy = require_category(item["category"])
    if not policy.photo_allowed:
        connection.close()
        raise ValueError("This category does not allow photo evidence in LostLink.")
    attachment_id = str(uuid.uuid4())
    storage_key = f"attachments/{attachment_id}"
    expires = (datetime.now(timezone.utc) + timedelta(days=int(os.getenv("LOSTLINK_EVIDENCE_RETENTION_DAYS", "30")))).isoformat()
    digest = hashlib.sha256(data).hexdigest()
    store = _store()
    try:
        store.put(storage_key, data, attachment_id.encode())
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "INSERT INTO attachments (id, found_item_id, kind, source_hash, storage_key, content_type, byte_size, status, uploaded_by, expires_at, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?, ?)",
            (attachment_id, found_item_id, kind, digest, storage_key, detected_type, len(data), actor.id, expires, now_iso()),
        )
        _audit(connection, found_item_id, actor, "EVIDENCE_UPLOADED", None, None, {"attachment_id": attachment_id, "kind": kind, "content_type": detected_type, "byte_size": len(data), "filename": Path(filename).name[:120], "privacy_confirmed": True})
        connection.commit()
    except Exception:
        connection.rollback()
        try:
            store.delete(storage_key)
        finally:
            connection.close()
        raise
    connection.close()
    return {"id": attachment_id, "kind": kind, "content_type": detected_type, "byte_size": len(data), "expires_at": expires}


def list_attachments(found_item_id: str) -> list[dict]:
    connection = connect()
    rows = connection.execute("SELECT id, found_item_id, kind, content_type, byte_size, status, uploaded_by, expires_at, created_at FROM attachments WHERE found_item_id = ? AND status = 'ACTIVE' ORDER BY created_at DESC", (found_item_id,)).fetchall()
    connection.close()
    return [dict(row) for row in rows]


def read_attachment(attachment_id: str, actor: Actor) -> tuple[bytes, str]:
    connection = connect()
    row = connection.execute("SELECT * FROM attachments WHERE id = ? AND status = 'ACTIVE'", (attachment_id,)).fetchone()
    if not row:
        connection.close()
        raise ValueError("Evidence attachment not found.")
    try:
        data = _store().get(row["storage_key"], attachment_id.encode())
    except FileNotFoundError as error:
        connection.close()
        raise ValueError("Evidence attachment is unavailable.") from error
    _audit(connection, row["found_item_id"], actor, "EVIDENCE_VIEWED", None, None, {"attachment_id": attachment_id})
    connection.commit()
    connection.close()
    return data, row["content_type"]


def delete_attachment(attachment_id: str, actor: Actor) -> None:
    connection = connect()
    row = connection.execute("SELECT * FROM attachments WHERE id = ? AND status = 'ACTIVE'", (attachment_id,)).fetchone()
    if not row:
        connection.close()
        raise ValueError("Evidence attachment not found.")
    _store().delete(row["storage_key"])
    connection.execute("UPDATE attachments SET status = 'DELETED', deleted_at = ? WHERE id = ?", (now_iso(), attachment_id))
    _audit(connection, row["found_item_id"], actor, "EVIDENCE_DELETED", None, None, {"attachment_id": attachment_id})
    connection.commit()
    connection.close()


def purge_expired_attachments(actor: Actor) -> int:
    connection = connect()
    rows = connection.execute("SELECT * FROM attachments WHERE status = 'ACTIVE' AND expires_at <= ?", (now_iso(),)).fetchall()
    purged = 0
    for row in rows:
        try:
            _store().delete(row["storage_key"])
        except FileNotFoundError:
            pass
        connection.execute("UPDATE attachments SET status = 'DELETED', deleted_at = ? WHERE id = ?", (now_iso(), row["id"]))
        _audit(connection, row["found_item_id"], actor, "EVIDENCE_RETENTION_PURGED", None, None, {"attachment_id": row["id"]})
        purged += 1
    connection.commit()
    connection.close()
    return purged
