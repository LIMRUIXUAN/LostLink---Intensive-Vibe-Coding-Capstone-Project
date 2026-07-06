export const CUSTODY_LABELS = {
  FOUND_REPORTED: "Report received",
  HANDOVER_PENDING: "Awaiting handover",
  EXPIRED_UNVERIFIED: "Handover not confirmed",
  IN_CUSTODY: "Held at Campus Security",
  CLAIM_PENDING: "Claim under review",
  CLAIM_REVIEW_REQUIRED: "Staff review needed",
  LOCKED_DISPUTE: "Claim temporarily locked",
  ESCALATED_SECURITY: "Routed to Campus Security",
  RELEASED: "Released by staff",
  UNCLAIMED_RETENTION: "Retention review due",
  DISPOSED_OR_DONATED: "Closed under retention policy",
} as const;

export type CustodyState = keyof typeof CUSTODY_LABELS;

export const CUSTODY_TONES: Record<CustodyState, string> = {
  FOUND_REPORTED: "neutral",
  HANDOVER_PENDING: "warning",
  EXPIRED_UNVERIFIED: "danger",
  IN_CUSTODY: "success",
  CLAIM_PENDING: "info",
  CLAIM_REVIEW_REQUIRED: "warning",
  LOCKED_DISPUTE: "danger",
  ESCALATED_SECURITY: "danger",
  RELEASED: "success",
  UNCLAIMED_RETENTION: "warning",
  DISPOSED_OR_DONATED: "neutral",
};

export const MATCH_ELIGIBLE_STATES: CustodyState[] = [
  "IN_CUSTODY", "CLAIM_PENDING", "CLAIM_REVIEW_REQUIRED", "LOCKED_DISPUTE",
];

export function isMatchEligible(state: CustodyState): boolean {
  return MATCH_ELIGIBLE_STATES.includes(state);
}
