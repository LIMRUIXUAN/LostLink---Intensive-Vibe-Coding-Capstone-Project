from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .states import ClaimStatus, CustodyState, LostReportStatus, RiskLevel


Category = Literal["earbuds", "wallet", "keys", "notebook", "phone"]


class FoundReportCreate(BaseModel):
    category: Category
    description: str = Field(min_length=2, max_length=1000)
    private_details: str = Field(default="", max_length=1000)
    found_location: str = Field(min_length=2, max_length=200)
    found_time: datetime
    finder_contact: str | None = Field(default=None, max_length=200)


class LostReportCreate(BaseModel):
    category: Category
    description: str = Field(min_length=2, max_length=1000)
    lost_location: str = Field(min_length=2, max_length=200)
    lost_time_start: datetime
    lost_time_end: datetime
    private_proof: str = Field(default="", max_length=1000)

    @field_validator("lost_time_end")
    @classmethod
    def valid_range(cls, value: datetime, info):
        start = info.data.get("lost_time_start")
        if start and value < start:
            raise ValueError("lost_time_end must be after lost_time_start")
        return value


class PublicPreviewRequest(BaseModel):
    category: Category
    description: str = Field(min_length=2, max_length=1000)


class PublicFoundItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    found_item_id: str
    category: str
    public_description: str
    approximate_location: str
    broad_found_time: str
    custody_status: CustodyState


class FoundReportReceipt(BaseModel):
    found_item_id: str
    risk_level: RiskLevel
    custody_status: CustodyState
    public_preview: str
    handover_qr_id: str | None
    handover_expires_at: datetime | None
    next_step: str
    escalation: dict[str, str] | None = None


class MatchCandidate(BaseModel):
    item: PublicFoundItem
    match_score: int
    match_tier: Literal["possible", "strong_possible"]
    explanation: str


class LostReportReceipt(BaseModel):
    lost_report_id: str
    status: LostReportStatus
    matches: list[MatchCandidate] = Field(default_factory=list)
    escalation: dict[str, str] | None = None


class ClaimCreate(BaseModel):
    lost_report_id: str
    found_item_id: str


class ClaimProofSubmit(BaseModel):
    proof: str = Field(min_length=1, max_length=1000)


class ClaimPublicStatus(BaseModel):
    claim_id: str
    claim_status: ClaimStatus
    item_state: CustodyState
    question: str
    next_step: str
    created_at: datetime


class CustodyConfirm(BaseModel):
    handover_qr_id: str
    storage_location: str = Field(min_length=2, max_length=100)
    condition_notes: str = Field(default="", max_length=500)


class StorageUpdate(BaseModel):
    storage_location: str = Field(min_length=2, max_length=100)


class StaffDecision(BaseModel):
    notes: str = Field(default="", max_length=1000)


class ReleaseRequest(BaseModel):
    claim_id: str
    physical_identity_verified: bool


class AuditEntry(BaseModel):
    log_id: str
    found_item_id: str
    actor_id: str
    actor_role: str
    action: str
    previous_state: str | None
    new_state: str
    timestamp: datetime
    metadata: dict[str, Any]


class AttachmentReceipt(BaseModel):
    attachment_id: str
    owner_type: Literal["found_item", "lost_report"]
    owner_id: str
    visibility: Literal["staff_private"]
    mime_type: str
    size_bytes: int
    created_at: datetime
class StaffUserCreate(BaseModel):
    user_id: str = Field(min_length=1, max_length=100)
    display_name: str = Field(min_length=1, max_length=120)
    role: Literal["staff", "admin"] = "staff"
    status: Literal["active", "disabled"] = "active"
    home_desk_id: str | None = None


class StaffUserPatch(BaseModel):
    user_id: str = Field(min_length=1, max_length=100)
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    role: Literal["staff", "admin"] | None = None
    status: Literal["active", "disabled"] | None = None
    home_desk_id: str | None = None


class StaffUserRecord(BaseModel):
    id: str
    user_id: str
    display_name: str
    role: str
    status: str
    home_desk_id: str | None
    created_at: datetime
    updated_at: datetime


class SecurityDeskCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    location: str = Field(min_length=1, max_length=200)
    active: bool = True


class SecurityDeskPatch(BaseModel):
    desk_id: str = Field(min_length=1)
    name: str | None = Field(default=None, min_length=1, max_length=120)
    location: str | None = Field(default=None, min_length=1, max_length=200)
    active: bool | None = None


class SecurityDeskRecord(BaseModel):
    id: str
    name: str
    location: str
    active: bool
    created_at: datetime
    updated_at: datetime


class RetentionPolicyPatch(BaseModel):
    low_risk_days: int | None = Field(default=None, ge=1, le=3650)
    restricted_days: int | None = Field(default=None, ge=1, le=3650)
    escalation_days: int | None = Field(default=None, ge=1, le=3650)


class RetentionPolicyRecord(BaseModel):
    risk_level: RiskLevel
    retention_days: int
    updated_by: str | None
    updated_at: datetime


class DeletionRequestCreate(BaseModel):
    record_type: Literal["found_item", "lost_report", "claim"]
    reason: str = Field(min_length=2, max_length=500)


class DeletionRequestRecord(BaseModel):
    id: str
    record_id: str
    record_type: str
    requested_by: str
    reason: str
    status: str
    result: str
    created_at: datetime
    processed_at: datetime | None


class MCPToolResponse(BaseModel):
    ok: bool
    result: Any | None = None
    error: str | None = None


class ReleaseReviewDetail(BaseModel):
    found_item_id: str
    item_state: CustodyState
    storage_location: str | None
    claimant_id: str
    claim_id: str
    claim_status: ClaimStatus
    match_score: int
    proof_summary: str
    staff_reviewer_id: str | None
    approved_for_release: bool
    audit_context: list[AuditEntry]
