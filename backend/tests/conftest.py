import os
from pathlib import Path

os.environ["LOSTLINK_DATABASE"] = str(Path(__file__).resolve().parent / "test-lostlink.db")
os.environ["LOSTLINK_AUTH_MODE"] = "test"
os.environ["LOSTLINK_ENV"] = "test"
os.environ["LOSTLINK_EVIDENCE_DIR"] = str(Path(__file__).resolve().parent / ".test-evidence")

import pytest
from fastapi.testclient import TestClient

from app.db import connect, init_db
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def reset_database():
    init_db()
    connection = connect()
    for table in ("audit_logs", "claims", "lost_reports", "found_items", "external_intakes", "connector_consents", "pre_custody_leads", "attachments", "auth_sessions", "oidc_transactions", "lens_runs", "research_runs", "risk_flags", "users"):
        connection.execute(f"DELETE FROM {table}")
    connection.commit()
    connection.close()


@pytest.fixture()
def client():
    return TestClient(app)
