from contextlib import asynccontextmanager
from io import BytesIO

import qrcode
from fastapi import Depends, FastAPI, File, HTTPException, Query, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware

from .db import connect, init_db
from .models.schemas import (
    ClaimCreate, ClaimProofSubmit, CustodyConfirm, DeletionRequestCreate, FoundReportCreate,
    FoundReportReceipt, LostReportCreate, LostReportReceipt, PublicPreviewRequest, ReleaseRequest,
    RetentionPolicyPatch, SecurityDeskCreate, SecurityDeskPatch, StaffDecision, StaffUserCreate,
    StaffUserPatch, StorageUpdate,
)
from .models.states import ActorRole
from .security import Principal, current_principal, require_roles
from .services.admin import (
    configure_retention_policy, create_security_desk, create_staff_user, delete_record_where_permitted,
    get_retention_policy, list_security_desks, list_staff_users, patch_security_desk, patch_staff_user,
    view_system_risk_flags,
)
from .services.attachments import list_private_attachments, read_private_attachment, save_private_attachment
from .services.claims import create_claim, public_claim_status, submit_proof
from .services.matching import search_candidates
from .services.privacy import redact_public_text
from .services.staff import (
    confirm_custody, decide_claim, dispose_or_donate, expire_overdue_handovers, flag_due_retention,
    list_audit, list_queue, release_item, release_review_detail, staff_claim_detail, update_storage,
    view_secret_evidence,
)
from .services.workflows import create_found_report, create_lost_report


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="LostLink API",
    version="0.1.0",
    description="Custody-first campus lost-property recovery API",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def domain_error(exc: Exception):
    if isinstance(exc, LookupError):
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    if isinstance(exc, PermissionError):
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    if isinstance(exc, (FileExistsError, RuntimeError)):
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    if isinstance(exc, OverflowError):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, str(exc), headers={"Retry-After": "3600"}) from exc
    if isinstance(exc, TimeoutError):
        raise HTTPException(status.HTTP_410_GONE, str(exc)) from exc
    if isinstance(exc, ValueError):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    raise exc


@app.get("/health")
async def health():
    return {"status": "ok", "service": "lostlink"}


@app.post("/api/found-reports", response_model=FoundReportReceipt, status_code=status.HTTP_201_CREATED)
async def post_found_report(payload: FoundReportCreate, principal: Principal = Depends(current_principal)):
    try:
        return create_found_report(payload, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.post("/api/public-preview")
async def public_preview(payload: PublicPreviewRequest):
    return {"public_preview": redact_public_text(payload.description, payload.category)}


@app.get("/api/public/landing-stats")
async def public_landing_stats():
    with connect() as db:
        returned_count = db.execute(
            "SELECT COUNT(*) as count FROM found_items WHERE custody_status = 'RELEASED'"
        ).fetchone()["count"]
        recent_row = db.execute(
            "SELECT id, category, public_description, custody_status FROM found_items WHERE custody_status = 'IN_CUSTODY' ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
    return {"total_returned": returned_count, "recent_item": dict(recent_row) if recent_row else None}


@app.get("/api/found-reports/{item_id}")
async def get_found_report(item_id: str, principal: Principal = Depends(current_principal)):
    with connect() as db:
        row = db.execute(
            "SELECT id, category, public_description, custody_status, handover_qr_id, handover_expires_at, reported_by FROM found_items WHERE id = ?",
            (item_id,),
        ).fetchone()
    if not row or (principal.role not in {ActorRole.STAFF, ActorRole.ADMIN} and row["reported_by"] != principal.user_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    result = {key: row[key] for key in ("id", "category", "public_description", "custody_status", "handover_qr_id", "handover_expires_at")}
    if principal.role in {ActorRole.STAFF, ActorRole.ADMIN}:
        result["attachments"] = list_private_attachments("found_item", item_id)
    return result


@app.get("/api/found-reports/{item_id}/qr")
async def handover_qr(item_id: str, principal: Principal = Depends(current_principal)):
    with connect() as db:
        row = db.execute("SELECT handover_qr_id, reported_by FROM found_items WHERE id = ?", (item_id,)).fetchone()
    if not row or (principal.role not in {ActorRole.STAFF, ActorRole.ADMIN} and row["reported_by"] != principal.user_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    if not row["handover_qr_id"]:
        raise HTTPException(status.HTTP_409_CONFLICT, "Escalated reports do not receive a handover QR")
    image = qrcode.make(f"lostlink:handover:{row['handover_qr_id']}")
    output = BytesIO()
    image.save(output, format="PNG")
    return Response(output.getvalue(), media_type="image/png")


@app.post("/api/found-reports/{item_id}/attachments", status_code=status.HTTP_201_CREATED)
async def post_found_attachment(
    item_id: str,
    file: UploadFile = File(...),
    principal: Principal = Depends(current_principal),
):
    try:
        raw = await file.read(5 * 1024 * 1024 + 1)
        return save_private_attachment("found_item", item_id, principal, raw, file.content_type)
    except Exception as exc:
        return domain_error(exc)


@app.post("/api/lost-reports", response_model=LostReportReceipt, status_code=status.HTTP_201_CREATED)
async def post_lost_report(payload: LostReportCreate, principal: Principal = Depends(current_principal)):
    try:
        return create_lost_report(payload, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.post("/api/lost-reports/{report_id}/attachments", status_code=status.HTTP_201_CREATED)
async def post_lost_attachment(
    report_id: str,
    file: UploadFile = File(...),
    principal: Principal = Depends(current_principal),
):
    try:
        raw = await file.read(5 * 1024 * 1024 + 1)
        return save_private_attachment("lost_report", report_id, principal, raw, file.content_type)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/lost-reports/{report_id}/matches")
async def get_matches(report_id: str, principal: Principal = Depends(current_principal)):
    with connect() as db:
        report = db.execute("SELECT owner_id FROM lost_reports WHERE id = ?", (report_id,)).fetchone()
        if not report or (principal.role not in {ActorRole.STAFF, ActorRole.ADMIN} and report["owner_id"] != principal.user_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Lost report not found")
        try:
            return {"lost_report_id": report_id, "matches": search_candidates(db, report_id)}
        except Exception as exc:
            return domain_error(exc)


@app.post("/api/claims", status_code=status.HTTP_201_CREATED)
async def post_claim(payload: ClaimCreate, principal: Principal = Depends(current_principal)):
    try:
        return create_claim(payload.lost_report_id, payload.found_item_id, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.post("/api/claims/{claim_id}/proof")
async def post_claim_proof(claim_id: str, payload: ClaimProofSubmit, principal: Principal = Depends(current_principal)):
    try:
        return submit_proof(claim_id, principal.user_id, payload.proof)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/claims/{claim_id}/status")
async def get_claim_status(claim_id: str, principal: Principal = Depends(current_principal)):
    try:
        return public_claim_status(claim_id, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/my/reports")
async def my_reports(principal: Principal = Depends(current_principal)):
    with connect() as db:
        found = [dict(row) for row in db.execute(
            """SELECT id, category, public_description, custody_status, handover_expires_at, created_at
               FROM found_items WHERE reported_by = ? ORDER BY created_at DESC""", (principal.user_id,)).fetchall()]
        lost = [dict(row) for row in db.execute(
            """SELECT id, category, description, lost_location, status, created_at
               FROM lost_reports WHERE owner_id = ? ORDER BY created_at DESC""", (principal.user_id,)).fetchall()]
        claims = [dict(row) for row in db.execute(
            """SELECT id, found_item_id, claim_status, created_at FROM claims
               WHERE claimant_id = ? ORDER BY created_at DESC""", (principal.user_id,)).fetchall()]
    return {"found": found, "lost": lost, "claims": claims}


staff_dependency = require_roles(ActorRole.STAFF, ActorRole.ADMIN)
admin_dependency = require_roles(ActorRole.ADMIN)


@app.get("/api/staff/overview")
async def staff_overview(_: Principal = Depends(staff_dependency)):
    expire_overdue_handovers()
    flag_due_retention()
    return list_queue()


@app.post("/api/staff/custody/confirm")
async def post_custody(payload: CustodyConfirm, principal: Principal = Depends(staff_dependency)):
    try:
        return confirm_custody(payload.handover_qr_id, payload.storage_location, payload.condition_notes, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.post("/api/staff/items/{item_id}/storage")
async def post_storage(item_id: str, payload: StorageUpdate, principal: Principal = Depends(staff_dependency)):
    try:
        return update_storage(item_id, payload.storage_location, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/staff/items/{item_id}/secret-evidence")
async def get_secret_evidence(item_id: str, _: Principal = Depends(staff_dependency)):
    try:
        return view_secret_evidence(item_id)
    except Exception as exc:
        return domain_error(exc)


@app.post("/api/staff/claims/{claim_id}/approve")
async def approve_claim(claim_id: str, payload: StaffDecision, principal: Principal = Depends(staff_dependency)):
    try:
        return decide_claim(claim_id, True, payload.notes, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/staff/claims/{claim_id}")
async def get_staff_claim(claim_id: str, _: Principal = Depends(staff_dependency)):
    try:
        return staff_claim_detail(claim_id)
    except Exception as exc:
        return domain_error(exc)


@app.post("/api/staff/claims/{claim_id}/reject")
async def reject_claim(claim_id: str, payload: StaffDecision, principal: Principal = Depends(staff_dependency)):
    try:
        return decide_claim(claim_id, False, payload.notes, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/staff/items/{item_id}/release-review")
async def get_release_review(item_id: str, claim_id: str = Query(...), _: Principal = Depends(staff_dependency)):
    try:
        return release_review_detail(item_id, claim_id)
    except Exception as exc:
        return domain_error(exc)


@app.post("/api/staff/items/{item_id}/release")
async def post_release(item_id: str, payload: ReleaseRequest, principal: Principal = Depends(staff_dependency)):
    try:
        return release_item(item_id, payload.claim_id, payload.physical_identity_verified, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/staff/attachments/{attachment_id}/content")
async def get_staff_attachment_content(attachment_id: str, _: Principal = Depends(staff_dependency)):
    try:
        content, mime_type = read_private_attachment(attachment_id)
        return Response(content, media_type=mime_type)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/staff/audit-log")
async def get_audit(limit: int = Query(default=200, ge=1, le=1000), _: Principal = Depends(staff_dependency)):
    return {"entries": list_audit(limit)}


@app.post("/api/staff/items/{item_id}/dispose")
async def post_disposition(item_id: str, payload: StaffDecision, principal: Principal = Depends(staff_dependency)):
    try:
        return dispose_or_donate(item_id, payload.notes, principal.user_id, principal.role)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/admin/staff")
async def admin_list_staff(_: Principal = Depends(admin_dependency)):
    return {"staff": list_staff_users()}


@app.post("/api/admin/staff", status_code=status.HTTP_201_CREATED)
async def admin_create_staff(payload: StaffUserCreate, principal: Principal = Depends(admin_dependency)):
    try:
        return create_staff_user(payload.user_id, payload.display_name, payload.role, payload.status, payload.home_desk_id, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.patch("/api/admin/staff")
async def admin_patch_staff(payload: StaffUserPatch, principal: Principal = Depends(admin_dependency)):
    try:
        return patch_staff_user(payload.user_id, principal.user_id, display_name=payload.display_name,
                                role=payload.role, status=payload.status, home_desk_id=payload.home_desk_id)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/admin/security-desks")
async def admin_list_desks(_: Principal = Depends(admin_dependency)):
    return {"desks": list_security_desks()}


@app.post("/api/admin/security-desks", status_code=status.HTTP_201_CREATED)
async def admin_create_desk(payload: SecurityDeskCreate, principal: Principal = Depends(admin_dependency)):
    try:
        return create_security_desk(payload.name, payload.location, payload.active, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.patch("/api/admin/security-desks")
async def admin_patch_desk(payload: SecurityDeskPatch, principal: Principal = Depends(admin_dependency)):
    try:
        return patch_security_desk(payload.desk_id, principal.user_id, name=payload.name,
                                   location=payload.location, active=payload.active)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/admin/policies/retention")
async def admin_retention_policy(_: Principal = Depends(admin_dependency)):
    return {"policies": get_retention_policy()}


@app.patch("/api/admin/policies/retention")
async def admin_patch_retention(payload: RetentionPolicyPatch, principal: Principal = Depends(admin_dependency)):
    try:
        return {"policies": configure_retention_policy(principal.user_id, **payload.model_dump())}
    except Exception as exc:
        return domain_error(exc)


@app.post("/api/admin/records/{record_id}/delete-request", status_code=status.HTTP_201_CREATED)
async def admin_delete_request(record_id: str, payload: DeletionRequestCreate, principal: Principal = Depends(admin_dependency)):
    try:
        return delete_record_where_permitted(record_id, payload.record_type, payload.reason, principal.user_id)
    except Exception as exc:
        return domain_error(exc)


@app.get("/api/admin/risk-flags")
async def risk_flags(_: Principal = Depends(admin_dependency)):
    return view_system_risk_flags()


@app.get("/api/admin/audit-export")
async def audit_export(_: Principal = Depends(admin_dependency)):
    return {"entries": list_audit(10000)}
