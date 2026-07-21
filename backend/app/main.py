import json
import os
import re
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .db import connect, init_db
from .models.states import ClaimStatus, CustodyState, Role
from .security import Actor, SESSION_COOKIE, admin_actor, create_session, get_actor, require_roles, revoke_session, session_profile, staff_actor
from .services.evidence import delete_attachment, list_attachments, purge_expired_attachments, read_attachment, upload_attachment
from .services.external_intake import ingest, verify_signature
from .services.lens import create_task, save_result
from .services.oidc import complete_login, login_url
from .services.research import run_research
from .services.taxonomy import display_category, public_categories
from .services.workflows import (
    build_safe_candidates,
    confirm_custody,
    create_claim,
    create_found,
    create_lost,
    decide_claim,
    now_iso,
    release_item,
    submit_claim_proof,
)


init_db()
app = FastAPI(title="LostLink API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=[origin.strip() for origin in os.getenv("LOSTLINK_FRONTEND_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if origin.strip()], allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Content-Type", "X-CSRF-Token", "X-LostLink-Task-Token", "X-Platform-Signature", "X-LostLink-Test-Principal"])


class FoundReportInput(BaseModel):
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=2, max_length=1000)
    private_details: str = Field(default="", max_length=1000)
    private_location_detail: str = Field(default="", max_length=300)
    found_location: str = Field(min_length=2, max_length=160)
    found_time: datetime

    @field_validator("category")
    @classmethod
    def canonical_category(cls, value: str) -> str:
        if not re.fullmatch(r"CAT-\d{2}", value):
            raise ValueError("Use a canonical LostLink category ID from /api/reference/intake-categories.")
        return value


class LostReportInput(BaseModel):
    category: str = Field(min_length=2, max_length=80)
    description: str = Field(min_length=2, max_length=1000)
    private_proof: str = Field(default="", max_length=1000)
    private_location_detail: str = Field(default="", max_length=300)
    lost_location: str = Field(min_length=2, max_length=160)
    lost_time_start: datetime
    lost_time_end: datetime

    @field_validator("category")
    @classmethod
    def canonical_category(cls, value: str) -> str:
        if not re.fullmatch(r"CAT-\d{2}", value):
            raise ValueError("Use a canonical LostLink category ID from /api/reference/intake-categories.")
        return value


class ClaimInput(BaseModel):
    lost_report_id: str
    found_item_id: str
    match_score: int = Field(default=0, ge=0, le=100)


class ProofInput(BaseModel):
    proof: str = Field(min_length=1, max_length=1000)


class CustodyInput(BaseModel):
    handover_qr_id: str
    storage_location: str = Field(min_length=1, max_length=100)
    condition_notes: str = Field(default="", max_length=500)


class DecisionInput(BaseModel):
    notes: str = Field(default="", max_length=500)


class ConnectorInput(BaseModel):
    platform: str
    group_id: str
    notice_version: str


class LensTaskInput(BaseModel):
    found_item_id: str
    attachment_count: int = Field(ge=2, le=5)


class ResearchInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str | None = None
    possible_brand: str | None = None
    possible_model: str | None = None
    color: str | None = None
    material: str | None = None
    source_urls: list[str] = Field(default_factory=list)


def _fail(message: str, status: int = 400) -> HTTPException:
    return HTTPException(status_code=status, detail=message)


def _row(row) -> dict[str, Any] | None:
    return dict(row) if row else None


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "lostlink"}


@app.get("/api/reference/intake-categories")
def intake_categories() -> dict[str, object]:
    return {"categories": public_categories()}


@app.get("/api/auth/login")
async def auth_login(return_to: str = "/"):
    try:
        return RedirectResponse(await login_url(return_to), status_code=302)
    except ValueError as error:
        raise _fail(str(error), 503) from error


@app.get("/api/auth/callback")
async def auth_callback(code: str, state: str):
    try:
        profile, return_to = await complete_login(code, state)
        session_id, _, expires = create_session(profile["id"], profile["role"], profile["name"], profile["email"])
    except Exception as error:
        raise _fail("School sign-in could not be verified. No LostLink session was created.", 401) from error
    frontend = os.getenv("LOSTLINK_FRONTEND_ORIGIN", "http://localhost:3000").rstrip("/")
    response = RedirectResponse(f"{frontend}{return_to}", status_code=303)
    response.set_cookie(SESSION_COOKIE, session_id, httponly=True, secure=os.getenv("LOSTLINK_ENV", "development").casefold() == "production", samesite="lax", max_age=max(1, int((datetime.fromisoformat(expires) - datetime.now(timezone.utc)).total_seconds())), path="/")
    return response


@app.get("/api/auth/me")
def auth_me(request: Request, actor: Actor = Depends(get_actor)) -> dict[str, str]:
    return session_profile(actor, request)


@app.post("/api/auth/logout")
def auth_logout(request: Request, actor: Actor = Depends(require_roles(Role.MEMBER, Role.STAFF, Role.ADMIN, csrf=True))):
    revoke_session(request)
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


@app.get("/api/public/landing-stats")
def landing_stats() -> dict[str, Any]:
    connection = connect()
    released = connection.execute("SELECT COUNT(*) AS count FROM found_items WHERE custody_status = 'RELEASED'").fetchone()["count"]
    recent = connection.execute("SELECT * FROM found_items WHERE custody_status IN ('IN_CUSTODY', 'CLAIM_PENDING', 'CLAIM_REVIEW_REQUIRED') ORDER BY created_at DESC LIMIT 1").fetchone()
    connection.close()
    return {"total_returned": released, "recent_item": {"id": recent["id"], "category": display_category(recent["category"]), "category_id": recent["category"], "public_description": recent["public_description"], "custody_status": recent["custody_status"]} if recent else None}


@app.post("/api/found-reports")
def found_report(payload: FoundReportInput, actor: Actor = Depends(require_roles(Role.MEMBER, Role.STAFF, Role.ADMIN, csrf=True))):
    try:
        return create_found({**payload.model_dump(), "found_time": payload.found_time.isoformat()}, actor)
    except Exception as error:
        raise _fail(str(error)) from error


@app.post("/api/lost-reports")
def lost_report(payload: LostReportInput, actor: Actor = Depends(require_roles(Role.MEMBER, Role.STAFF, Role.ADMIN, csrf=True))):
    try:
        return create_lost({**payload.model_dump(), "lost_time_start": payload.lost_time_start.isoformat(), "lost_time_end": payload.lost_time_end.isoformat()}, actor)
    except Exception as error:
        raise _fail(str(error)) from error


@app.get("/api/lost-reports/{report_id}/matches")
def lost_matches(report_id: str, actor: Actor = Depends(require_roles(Role.MEMBER, Role.STAFF, Role.ADMIN))):
    connection = connect()
    report = connection.execute("SELECT owner_id FROM lost_reports WHERE id = ?", (report_id,)).fetchone()
    connection.close()
    if not report or (actor.role == Role.MEMBER and report["owner_id"] != actor.id):
        raise _fail("Report not found.", 404)
    return {"matches": build_safe_candidates(report_id)}


@app.get("/api/lost-reports/{report_id}/matches/{found_item_id}")
def public_match(report_id: str, found_item_id: str, actor: Actor = Depends(require_roles(Role.MEMBER, Role.STAFF, Role.ADMIN))):
    connection = connect()
    report = connection.execute("SELECT owner_id FROM lost_reports WHERE id = ?", (report_id,)).fetchone()
    connection.close()
    if not report or (actor.role == Role.MEMBER and report["owner_id"] != actor.id):
        raise _fail("Report not found.", 404)
    candidate = next((entry for entry in build_safe_candidates(report_id) if entry["item"]["found_item_id"] == found_item_id), None)
    if not candidate:
        raise _fail("This item is not available as a possible match for this report.", 404)
    item = candidate["item"]
    return {"found_item_id": item["found_item_id"], "category": item["category"], "public_description": item["public_description"], "found_location": item["approximate_location"], "found_time": item["broad_found_time"], "custody_status": item["custody_status"]}


@app.post("/api/claims")
def claim(payload: ClaimInput, actor: Actor = Depends(require_roles(Role.MEMBER, Role.STAFF, Role.ADMIN, csrf=True))):
    try:
        return create_claim(payload.model_dump(), actor)
    except Exception as error:
        raise _fail(str(error)) from error


@app.post("/api/claims/{claim_id}/proof")
def proof(claim_id: str, payload: ProofInput, actor: Actor = Depends(require_roles(Role.MEMBER, Role.STAFF, Role.ADMIN, csrf=True))):
    try:
        return submit_claim_proof(claim_id, payload.proof, actor)
    except Exception as error:
        raise _fail(str(error)) from error


@app.get("/api/claims/{claim_id}/status")
def claim_status(claim_id: str, actor: Actor = Depends(get_actor)):
    connection = connect()
    claim_row = connection.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone()
    if not claim_row:
        connection.close(); raise _fail("Claim not found.", 404)
    if actor.role == Role.MEMBER and claim_row["claimant_id"] != actor.id:
        connection.close(); raise _fail("Claim not found.", 404)
    item = connection.execute("SELECT custody_status, category FROM found_items WHERE id = ?", (claim_row["found_item_id"],)).fetchone()
    connection.close()
    return {"claim_id": claim_row["id"], "claim_status": claim_row["claim_status"], "item_state": item["custody_status"] if item else None, "category": display_category(item["category"]) if item else None, "question": claim_row["question"], "attempts": claim_row["attempts"], "next_step": "Campus staff control verification and release. Do not contact a finder directly."}


@app.get("/api/my/reports")
def my_reports(actor: Actor = Depends(get_actor)):
    connection = connect()
    found = connection.execute("SELECT id, category, public_description, custody_status, created_at FROM found_items WHERE reported_by = ? ORDER BY created_at DESC", (actor.id,)).fetchall()
    lost = connection.execute("SELECT id, category, description, status, created_at FROM lost_reports WHERE owner_id = ? ORDER BY created_at DESC", (actor.id,)).fetchall()
    claims = connection.execute("SELECT id, found_item_id, claim_status, created_at FROM claims WHERE claimant_id = ? ORDER BY created_at DESC", (actor.id,)).fetchall()
    connection.close()
    def present(row):
        value = dict(row)
        value["category_id"] = value["category"]
        value["category"] = display_category(value["category"])
        return value
    return {"found": [present(row) for row in found], "lost": [present(row) for row in lost], "claims": [dict(row) for row in claims]}


@app.get("/api/staff/overview")
def staff_overview(actor: Actor = Depends(staff_actor)):
    connection = connect()
    pending = connection.execute("SELECT * FROM found_items WHERE custody_status IN ('FOUND_REPORTED', 'HANDOVER_PENDING') ORDER BY created_at DESC").fetchall()
    inventory = connection.execute("SELECT * FROM found_items WHERE custody_status IN ('IN_CUSTODY', 'CLAIM_PENDING', 'CLAIM_REVIEW_REQUIRED', 'LOCKED_DISPUTE') ORDER BY created_at DESC").fetchall()
    claims = connection.execute("SELECT id, found_item_id, claimant_id, claim_status, match_score, created_at FROM claims ORDER BY created_at DESC").fetchall()
    escalations = connection.execute("SELECT * FROM found_items WHERE custody_status = 'ESCALATED_SECURITY' ORDER BY created_at DESC").fetchall()
    retention = connection.execute("SELECT * FROM found_items WHERE custody_status = 'UNCLAIMED_RETENTION' ORDER BY retention_deadline").fetchall()
    connection.close()
    def compact(row):
        return {"id": row["id"], "category": display_category(row["category"]), "category_id": row["category"], "custody_status": row["custody_status"], "risk_level": row["risk_level"], "handover_qr_id": row["handover_qr_id"], "storage_location": row["storage_location"], "private_location_detail": row["private_location_detail"], "created_at": row["created_at"]}
    return {"pending_handovers": [compact(row) for row in pending], "inventory": [compact(row) for row in inventory], "claims": [dict(row) for row in claims], "escalations": [compact(row) for row in escalations], "retention": [compact(row) for row in retention]}


@app.post("/api/staff/custody/confirm")
def custody(payload: CustodyInput, actor: Actor = Depends(require_roles(Role.STAFF, Role.ADMIN, csrf=True))):
    try:
        return confirm_custody(payload.model_dump(), actor)
    except Exception as error:
        raise _fail(str(error)) from error


@app.post("/api/staff/claims/{claim_id}/approve")
def approve(claim_id: str, payload: DecisionInput, actor: Actor = Depends(require_roles(Role.STAFF, Role.ADMIN, csrf=True))):
    try:
        return decide_claim(claim_id, ClaimStatus.APPROVED, actor)
    except Exception as error:
        raise _fail(str(error)) from error


@app.post("/api/staff/claims/{claim_id}/reject")
def reject(claim_id: str, payload: DecisionInput, actor: Actor = Depends(require_roles(Role.STAFF, Role.ADMIN, csrf=True))):
    try:
        return decide_claim(claim_id, ClaimStatus.REJECTED, actor)
    except Exception as error:
        raise _fail(str(error)) from error


@app.post("/api/staff/items/{item_id}/release")
def release(item_id: str, payload: dict, actor: Actor = Depends(require_roles(Role.STAFF, Role.ADMIN, csrf=True))):
    if not payload.get("claim_id") or not payload.get("verified_identity"):
        raise _fail("Staff must verify the claimant and provide the approved claim ID.")
    try:
        return release_item(item_id, payload["claim_id"], actor)
    except Exception as error:
        raise _fail(str(error), 409) from error


@app.get("/api/staff/audit-log")
def audit_log(actor: Actor = Depends(staff_actor)):
    connection = connect(); rows = connection.execute("SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT 200").fetchall(); connection.close()
    return {"entries": [dict(row) for row in rows]}


@app.get("/api/staff/external-intakes")
def external_intakes(actor: Actor = Depends(staff_actor)):
    connection = connect(); intakes = connection.execute("SELECT * FROM external_intakes ORDER BY created_at DESC").fetchall(); leads = connection.execute("SELECT * FROM pre_custody_leads ORDER BY created_at DESC").fetchall(); connection.close()
    return {"intakes": [dict(row) for row in intakes], "pre_custody_leads": [dict(row) for row in leads]}


@app.get("/api/staff/items/{item_id}/attachments")
def staff_attachments(item_id: str, actor: Actor = Depends(staff_actor)):
    return {"attachments": list_attachments(item_id)}


@app.post("/api/staff/items/{item_id}/attachments")
async def upload_staff_attachment(item_id: str, file: UploadFile = File(...), kind: str = Form("found_photo"), privacy_confirmed: bool = Form(False), actor: Actor = Depends(require_roles(Role.STAFF, Role.ADMIN, csrf=True))):
    try:
        # Read one extra byte to make the limit deterministic for streamed forms.
        data = await file.read(10 * 1024 * 1024 + 1)
        return upload_attachment(item_id, kind, file.filename or "evidence", file.content_type, data, actor, privacy_confirmed)
    except Exception as error:
        raise _fail(str(error)) from error


@app.get("/api/staff/attachments/{attachment_id}/content")
def attachment_content(attachment_id: str, actor: Actor = Depends(staff_actor)):
    try:
        content, content_type = read_attachment(attachment_id, actor)
        return Response(content=content, media_type=content_type, headers={"Cache-Control": "no-store", "Content-Disposition": "inline"})
    except Exception as error:
        raise _fail(str(error), 404) from error


@app.delete("/api/staff/attachments/{attachment_id}")
def remove_attachment(attachment_id: str, actor: Actor = Depends(require_roles(Role.STAFF, Role.ADMIN, csrf=True))):
    try:
        delete_attachment(attachment_id, actor)
        return Response(status_code=204)
    except Exception as error:
        raise _fail(str(error), 404) from error


def _lens_bridge_enabled() -> bool:
    # Test mode retains the threshold-abstention contract. A live bridge stays
    # unavailable until a later, task-bound selected-photo implementation.
    return os.getenv("LOSTLINK_AUTH_MODE", "").casefold() == "test" or os.getenv("LOSTLINK_ENABLE_LENS_BRIDGE", "").casefold() == "true"


@app.post("/api/staff/lens/tasks")
def lens_task(payload: LensTaskInput, actor: Actor = Depends(require_roles(Role.STAFF, Role.ADMIN, csrf=True))):
    if not _lens_bridge_enabled():
        raise _fail("The Lens bridge is disabled until task-bound selected-photo download is implemented.", 409)
    try:
        return create_task(payload.found_item_id, payload.attachment_count)
    except Exception as error:
        raise _fail(str(error)) from error


@app.post("/api/staff/lens/results")
def lens_result(task_id: str, bundle: dict, token: str | None = Header(default=None, alias="X-LostLink-Task-Token"), actor: Actor = Depends(require_roles(Role.STAFF, Role.ADMIN, csrf=True))):
    if not _lens_bridge_enabled():
        raise _fail("The Lens bridge is disabled until task-bound selected-photo download is implemented.", 409)
    if not token:
        raise _fail("A short-lived Lens task token is required.", 401)
    try:
        return save_result(task_id, token, bundle)
    except Exception as error:
        raise _fail(str(error), 401) from error


@app.post("/api/staff/research")
def research(payload: ResearchInput, actor: Actor = Depends(require_roles(Role.STAFF, Role.ADMIN, csrf=True))):
    try:
        return run_research(payload.model_dump(), actor.id)
    except Exception as error:
        raise _fail(str(error)) from error


@app.post("/api/webhooks/{platform}")
async def webhook(platform: str, request: Request, x_platform_signature: str | None = Header(default=None, alias="X-Platform-Signature")):
    if platform not in {"telegram", "whatsapp", "facebook", "instagram"}:
        raise _fail("Unsupported connector.", 404)
    body = await request.body()
    if not verify_signature(platform, body, x_platform_signature):
        raise _fail("Invalid webhook signature.", 401)
    try:
        return ingest(platform, json.loads(body))
    except PermissionError as error:
        raise _fail(str(error), 403) from error
    except Exception as error:
        raise _fail(str(error)) from error


@app.get("/api/admin/connectors/consents")
def consents(actor: Actor = Depends(admin_actor)):
    connection = connect(); rows = connection.execute("SELECT * FROM connector_consents ORDER BY activated_at DESC").fetchall(); connection.close()
    return {"consents": [dict(row) for row in rows]}


@app.post("/api/admin/connectors/consents")
def create_consent(payload: ConnectorInput, actor: Actor = Depends(require_roles(Role.ADMIN, csrf=True))):
    connection = connect(); consent_id = str(uuid.uuid4()); activated = now_iso()
    try:
        connection.execute("INSERT INTO connector_consents VALUES (?, ?, ?, ?, ?, 1, ?)", (consent_id, payload.platform, payload.group_id, payload.notice_version, actor.id, activated)); connection.commit()
    except Exception as error:
        connection.rollback(); connection.close(); raise _fail("A consent record already exists for this platform and group.") from error
    connection.close(); return {"id": consent_id, "platform": payload.platform, "group_id": payload.group_id, "notice_version": payload.notice_version, "active": True, "activated_at": activated}


@app.patch("/api/admin/connectors/consents/{consent_id}")
def update_consent(consent_id: str, active: bool, actor: Actor = Depends(require_roles(Role.ADMIN, csrf=True))):
    connection = connect(); connection.execute("UPDATE connector_consents SET active = ? WHERE id = ?", (int(active), consent_id)); connection.commit(); connection.close(); return {"id": consent_id, "active": active}


@app.get("/api/admin/risk-flags")
def risk_flags(actor: Actor = Depends(admin_actor)):
    connection = connect(); rows = connection.execute("SELECT * FROM risk_flags ORDER BY created_at DESC").fetchall(); connection.close(); return {"flags": [dict(row) for row in rows]}


@app.get("/api/admin/audit-export")
def audit_export(actor: Actor = Depends(admin_actor)):
    return audit_log(actor)


@app.post("/api/admin/evidence/purge-expired")
def purge_evidence(actor: Actor = Depends(require_roles(Role.ADMIN, csrf=True))):
    return {"purged": purge_expired_attachments(actor)}
