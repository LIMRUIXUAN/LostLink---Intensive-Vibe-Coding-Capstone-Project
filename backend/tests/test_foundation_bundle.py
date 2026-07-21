import os
import asyncio
from types import SimpleNamespace

import pytest

from app.db import _production_database_guard, connect
from app.mcp_tools.agent_tools import AGENT_TOOLS
from app.services.taxonomy import all_categories, resolve_category
from app.services import oidc


def principal(user_id: str, role: str = "member") -> dict[str, str]:
    return {"X-LostLink-Test-Principal": f"{user_id}:{role}"}


def found_payload(category: str = "CAT-17") -> dict:
    return {
        "category": category,
        "description": "Blue umbrella with a curved handle",
        "private_details": "small silver badge",
        "found_location": "Library",
        "found_time": "2026-07-21T09:00:00+00:00",
    }


def make_in_custody_item(client, category: str = "CAT-17") -> str:
    found = client.post("/api/found-reports", headers=principal("finder"), json=found_payload(category))
    assert found.status_code == 200
    receipt = found.json()
    assert client.post("/api/staff/custody/confirm", headers=principal("staff", "staff"), json={"handover_qr_id": receipt["handover_qr_id"], "storage_location": "Locker A-12", "condition_notes": "Checked"}).status_code == 200
    return receipt["found_item_id"]


def test_taxonomy_has_all_reviewed_categories_and_legacy_aliases(client):
    categories = all_categories()
    assert len(categories) == 27
    assert len({category.id for category in categories}) == 27
    assert resolve_category("phone").id == "CAT-01"
    assert resolve_category("id_card").id == "CAT-11"
    response = client.get("/api/reference/intake-categories")
    assert response.status_code == 200
    assert len(response.json()["categories"]) == 27
    assert {row["id"] for row in response.json()["categories"]} == {category.id for category in categories}


def test_canonical_categories_route_excluded_and_escalated_items_safely(client):
    legacy = client.post("/api/found-reports", headers=principal("finder-legacy"), json=found_payload("umbrella"))
    assert legacy.status_code == 422
    excluded = client.post("/api/found-reports", headers=principal("finder-excluded"), json=found_payload("CAT-27"))
    assert excluded.status_code == 200
    assert excluded.json()["not_accepted"] is True
    escalated = client.post("/api/found-reports", headers=principal("finder-escalated"), json=found_payload("CAT-25"))
    assert escalated.status_code == 200
    assert escalated.json()["custody_status"] == "ESCALATED_SECURITY"
    connection = connect()
    row = connection.execute("SELECT category, taxonomy_version, custody_status FROM found_items WHERE id = ?", (escalated.json()["found_item_id"],)).fetchone()
    connection.close()
    assert row["category"] == "CAT-25" and row["taxonomy_version"] and row["custody_status"] == "ESCALATED_SECURITY"


def test_old_role_headers_cannot_create_a_session_or_privilege(client):
    response = client.post("/api/found-reports", headers={"X-User-Id": "attacker", "X-User-Role": "admin"}, json=found_payload())
    assert response.status_code == 401


def test_staff_only_evidence_is_encrypted_metadata_and_never_an_agent_tool(client):
    item_id = make_in_custody_item(client)
    png = b"\x89PNG\r\n\x1a\n" + b"safe-photo"
    uploaded = client.post(f"/api/staff/items/{item_id}/attachments", headers=principal("staff-evidence", "staff"), data={"kind": "found_photo", "privacy_confirmed": "true"}, files={"file": ("item.png", png, "image/png")})
    assert uploaded.status_code == 200
    attachment = uploaded.json()
    assert attachment["content_type"] == "image/png"
    listed = client.get(f"/api/staff/items/{item_id}/attachments", headers=principal("staff-evidence", "staff"))
    assert listed.status_code == 200
    assert "storage_key" not in listed.text and "source_hash" not in listed.text
    denied = client.get(f"/api/staff/attachments/{attachment['id']}/content", headers=principal("member-evidence"))
    assert denied.status_code == 403
    viewed = client.get(f"/api/staff/attachments/{attachment['id']}/content", headers=principal("staff-evidence", "staff"))
    assert viewed.status_code == 200 and viewed.content == png
    assert "view_secret_evidence" not in AGENT_TOOLS
    assert "read_attachment" not in AGENT_TOOLS


def test_attachment_rejects_disallowed_category_and_invalid_content(client):
    credential = make_in_custody_item(client, "CAT-11")
    png = b"\x89PNG\r\n\x1a\n" + b"not-an-id-image"
    denied = client.post(f"/api/staff/items/{credential}/attachments", headers=principal("staff-credential", "staff"), data={"kind": "found_photo", "privacy_confirmed": "true"}, files={"file": ("credential.png", png, "image/png")})
    assert denied.status_code == 400
    normal = make_in_custody_item(client, "CAT-17")
    invalid = client.post(f"/api/staff/items/{normal}/attachments", headers=principal("staff-invalid", "staff"), data={"kind": "found_photo", "privacy_confirmed": "true"}, files={"file": ("not-image.txt", b"not an image", "image/png")})
    assert invalid.status_code == 400
    missing_attestation = client.post(f"/api/staff/items/{normal}/attachments", headers=principal("staff-unconfirmed", "staff"), data={"kind": "found_photo"}, files={"file": ("item.png", png, "image/png")})
    assert missing_attestation.status_code == 400


def test_production_database_guard_rejects_sqlite(monkeypatch):
    monkeypatch.setenv("LOSTLINK_ENV", "production")
    monkeypatch.delenv("LOSTLINK_DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        _production_database_guard()
    monkeypatch.setenv("LOSTLINK_ENV", "test")


def test_oidc_rejects_missing_state_and_validates_claim_constraints(monkeypatch):
    monkeypatch.setenv("OIDC_ISSUER", "https://idp.example.edu")
    monkeypatch.setenv("OIDC_CLIENT_ID", "lostlink")
    monkeypatch.setenv("OIDC_CLIENT_SECRET", "not-a-real-secret")
    monkeypatch.setenv("OIDC_REDIRECT_URI", "https://lostlink.example.edu/api/auth/callback")
    with pytest.raises(ValueError, match="expired"):
        asyncio.run(oidc.complete_login("code", "missing-state"))

    seen = {}
    monkeypatch.setattr(oidc.jwt, "get_unverified_header", lambda _: {"alg": "RS256"})
    monkeypatch.setattr(oidc.jwt, "PyJWKClient", lambda _: SimpleNamespace(get_signing_key_from_jwt=lambda _: SimpleNamespace(key="verified-key")))
    def decode(_token, _key, **kwargs):
        seen.update(kwargs)
        return {"sub": "member", "nonce": "expected"}
    monkeypatch.setattr(oidc.jwt, "decode", decode)
    assert oidc._validate_id_token("signed-token", "https://idp.example.edu/jwks", "https://idp.example.edu", "lostlink", "expected")["sub"] == "member"
    assert seen == {"algorithms": ["RS256"], "audience": "lostlink", "issuer": "https://idp.example.edu"}
    with pytest.raises(ValueError, match="could not be verified"):
        oidc._validate_id_token("signed-token", "https://idp.example.edu/jwks", "https://idp.example.edu", "lostlink", "other-nonce")
