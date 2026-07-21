export type CustodyState = "FOUND_REPORTED" | "HANDOVER_PENDING" | "IN_CUSTODY" | "CLAIM_PENDING" | "CLAIM_REVIEW_REQUIRED" | "LOCKED_DISPUTE" | "RELEASED" | "ESCALATED_SECURITY" | "UNCLAIMED_RETENTION" | "EXPIRED_UNVERIFIED" | "DISPOSED_OR_DONATED";

export const statusLabels: Record<CustodyState, string> = {
  FOUND_REPORTED: "Found report", HANDOVER_PENDING: "Handover pending", IN_CUSTODY: "In custody", CLAIM_PENDING: "Claim pending", CLAIM_REVIEW_REQUIRED: "Staff review", LOCKED_DISPUTE: "Dispute locked", RELEASED: "Released", ESCALATED_SECURITY: "Security escalation", UNCLAIMED_RETENTION: "Retention period", EXPIRED_UNVERIFIED: "Expired unverified", DISPOSED_OR_DONATED: "Disposed or donated",
};

export type FoundReportReceipt = { found_item_id: string | null; category?: string; category_id?: string; custody_status: CustodyState | null; risk_level: string; escalation: object | null; not_accepted?: boolean; next_step: string; public_preview: string; handover_qr_id?: string | null };
