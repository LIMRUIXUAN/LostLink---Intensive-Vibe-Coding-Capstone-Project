import hashlib
import os
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, UnidentifiedImageError

from ..db import connect, now_iso, transaction
from ..models.states import ActorRole
from ..security import Principal


MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024
MAX_ATTACHMENTS_PER_OWNER = 3
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


def private_upload_root() -> Path:
    configured = os.getenv("PRIVATE_UPLOAD_DIR")
    if configured:
        path = Path(configured)
        if not path.is_absolute():
            path = Path(__file__).resolve().parents[2] / path
        return path.resolve()
    return (Path(__file__).resolve().parents[2] / "uploads" / "private").resolve()


def _normalize_image(raw: bytes) -> bytes:
    try:
        image = Image.open(BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Uploaded file must be a readable image") from exc

    # Re-encoding from pixel data strips EXIF and other metadata.
    normalized = Image.new("RGB", image.size, "white")
    normalized.paste(image.convert("RGB"))
    output = BytesIO()
    normalized.save(output, format="JPEG", quality=85, optimize=True)
    return output.getvalue()


def _authorize_owner(db, owner_type: str, owner_id: str, principal: Principal) -> None:
    if principal.role in {ActorRole.STAFF, ActorRole.ADMIN}:
        return
    if owner_type == "found_item":
        row = db.execute("SELECT reported_by FROM found_items WHERE id = ?", (owner_id,)).fetchone()
        if not row or row["reported_by"] != principal.user_id:
            raise LookupError("Report not found")
        return
    if owner_type == "lost_report":
        row = db.execute("SELECT owner_id FROM lost_reports WHERE id = ?", (owner_id,)).fetchone()
        if not row or row["owner_id"] != principal.user_id:
            raise LookupError("Report not found")
        return
    raise ValueError("Unknown attachment owner")


def save_private_attachment(
    owner_type: str,
    owner_id: str,
    principal: Principal,
    raw: bytes,
    content_type: str | None,
) -> dict:
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise ValueError("Only JPEG, PNG, or WebP images are accepted")
    if not raw:
        raise ValueError("Uploaded image is empty")
    if len(raw) > MAX_ATTACHMENT_BYTES:
        raise ValueError("Uploaded image exceeds the 5 MB limit")

    stored = _normalize_image(raw)
    if len(stored) > MAX_ATTACHMENT_BYTES:
        raise ValueError("Normalized image exceeds the 5 MB limit")

    root = private_upload_root()
    root.mkdir(parents=True, exist_ok=True)
    attachment_id = str(uuid4())
    storage_name = f"{attachment_id}.jpg"
    storage_path = root / storage_name
    digest = hashlib.sha256(stored).hexdigest()
    created = now_iso()

    with transaction(immediate=True) as db:
        _authorize_owner(db, owner_type, owner_id, principal)
        count = db.execute(
            "SELECT COUNT(*) FROM attachments WHERE owner_type = ? AND owner_id = ?",
            (owner_type, owner_id),
        ).fetchone()[0]
        if count >= MAX_ATTACHMENTS_PER_OWNER:
            raise ValueError("A report can have at most 3 private image attachments")
        storage_path.write_bytes(stored)
        db.execute(
            """INSERT INTO attachments
               (id, owner_type, owner_id, uploaded_by, visibility, mime_type, size_bytes, sha256, storage_path, created_at)
               VALUES (?, ?, ?, ?, 'staff_private', 'image/jpeg', ?, ?, ?, ?)""",
            (attachment_id, owner_type, owner_id, principal.user_id, len(stored), digest, storage_name, created),
        )

    return {
        "attachment_id": attachment_id,
        "owner_type": owner_type,
        "owner_id": owner_id,
        "visibility": "staff_private",
        "mime_type": "image/jpeg",
        "size_bytes": len(stored),
        "created_at": created,
    }


def list_private_attachments(owner_type: str, owner_id: str) -> list[dict]:
    with connect() as db:
        rows = db.execute(
            """SELECT id AS attachment_id, owner_type, owner_id, visibility, mime_type, size_bytes, created_at
               FROM attachments WHERE owner_type = ? AND owner_id = ? ORDER BY created_at DESC""",
            (owner_type, owner_id),
        ).fetchall()
    return [dict(row) for row in rows]


def read_private_attachment(attachment_id: str) -> tuple[bytes, str]:
    with connect() as db:
        row = db.execute(
            "SELECT storage_path, mime_type FROM attachments WHERE id = ? AND visibility = 'staff_private'",
            (attachment_id,),
        ).fetchone()
    if not row:
        raise LookupError("Attachment not found")
    root = private_upload_root()
    path = (root / row["storage_path"]).resolve()
    if not path.is_relative_to(root):
        raise PermissionError("Attachment path is outside private storage")
    return path.read_bytes(), row["mime_type"]