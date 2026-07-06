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
