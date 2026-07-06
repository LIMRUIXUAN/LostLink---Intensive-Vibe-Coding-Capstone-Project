import { CUSTODY_LABELS, CUSTODY_TONES, type CustodyState } from "@/lib/domain";

export function StatusBadge({ state }: { state: CustodyState }) {
  return <span className={`status status-${CUSTODY_TONES[state]}`}>● {CUSTODY_LABELS[state]}</span>;
}
