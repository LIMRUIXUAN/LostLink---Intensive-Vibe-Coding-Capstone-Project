import { Icon } from "./ui";
import type { CustodyState } from "@/lib/types";
import { statusLabels } from "@/lib/types";

export function StatusBadge({ state }: { state: CustodyState }) { const tone = state === "IN_CUSTODY" || state === "RELEASED" ? "success" : state === "HANDOVER_PENDING" || state === "CLAIM_REVIEW_REQUIRED" || state === "UNCLAIMED_RETENTION" ? "warning" : state === "ESCALATED_SECURITY" || state === "LOCKED_DISPUTE" || state === "EXPIRED_UNVERIFIED" ? "danger" : "info"; return <span className={`status status-${tone}`}><Icon name={tone === "success" ? "check_circle" : tone === "danger" ? "alert" : "schedule"} size={15} />{statusLabels[state]}</span>; }
