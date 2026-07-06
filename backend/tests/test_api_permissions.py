def test_owner_cannot_confirm_custody(client, helpers):
    item = helpers["found"]()
    response = client.post("/api/staff/custody/confirm", json={
        "handover_qr_id": item["handover_qr_id"],
        "storage_location": "Locker 2",
        "condition_notes": "",
    }, headers=helpers["auth"]("owner-1", "owner"))
    assert response.status_code == 403


def test_owner_cannot_view_secret_evidence(client, helpers):
    item = helpers["found"]()
    response = client.get(
        f"/api/staff/items/{item['found_item_id']}/secret-evidence",
        headers=helpers["auth"]("owner-1", "owner"),
    )
    assert response.status_code == 403


def test_audit_log_is_staff_only(client, helpers):
    helpers["found"]()
    assert client.get("/api/staff/audit-log", headers=helpers["auth"]()).status_code == 403
    response = client.get("/api/staff/audit-log", headers=helpers["auth"]("staff-1", "staff"))
    assert response.status_code == 200 and response.json()["entries"]
