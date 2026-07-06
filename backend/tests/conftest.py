import asyncio
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient


BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))


class LocalClient:
    def __init__(self, app):
        self.app = app

    def request(self, method: str, path: str, **kwargs):
        async def send():
            async with AsyncClient(transport=ASGITransport(app=self.app), base_url="http://test") as client:
                return await client.request(method, path, **kwargs)
        return asyncio.run(send())

    def get(self, path: str, **kwargs):
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs):
        return self.request("POST", path, **kwargs)

    def patch(self, path: str, **kwargs):
        return self.request("PATCH", path, **kwargs)


def auth(user_id: str = "owner-1", role: str = "owner") -> dict[str, str]:
    return {"X-User-Id": user_id, "X-User-Role": role}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("PRIVATE_UPLOAD_DIR", str(tmp_path / "uploads"))
    from app.main import app
    from app.db import init_db
    init_db()
    yield LocalClient(app)


@pytest.fixture()
def helpers(client):
    def found(**overrides):
        payload = {
            "category": "wallet",
            "description": "Black leather wallet near library",
            "private_details": "inside code ALPHA-4421",
            "found_location": "Main Library",
            "found_time": datetime.now(UTC).isoformat(),
            "finder_contact": "finder@example.test",
        } | overrides
        response = client.post("/api/found-reports", json=payload, headers=auth("finder-1", "finder"))
        assert response.status_code == 201, response.text
        return response.json()

    def custody(receipt):
        response = client.post("/api/staff/custody/confirm", json={
            "handover_qr_id": receipt["handover_qr_id"],
            "storage_location": "Locker A-12",
            "condition_notes": "Received sealed",
        }, headers=auth("staff-1", "staff"))
        assert response.status_code == 200, response.text
        return response.json()

    def lost(user="owner-1", **overrides):
        now = datetime.now(UTC)
        payload = {
            "category": "wallet",
            "description": "Black leather wallet",
            "lost_location": "Main Library",
            "lost_time_start": (now - timedelta(hours=2)).isoformat(),
            "lost_time_end": (now + timedelta(hours=2)).isoformat(),
            "private_proof": "inside code ALPHA-4421",
        } | overrides
        response = client.post("/api/lost-reports", json=payload, headers=auth(user, "owner"))
        assert response.status_code == 201, response.text
        return response.json()

    def claim(lost_receipt, item_id, user="owner-1"):
        response = client.post("/api/claims", json={
            "lost_report_id": lost_receipt["lost_report_id"],
            "found_item_id": item_id,
        }, headers=auth(user, "owner"))
        assert response.status_code == 201, response.text
        return response.json()

    return {"found": found, "custody": custody, "lost": lost, "claim": claim, "auth": auth}
