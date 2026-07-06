import { StatusBadge } from "./StatusBadge";
import type { CustodyState } from "@/lib/domain";

export function CustodyBanner({ state }: { state: CustodyState }) {
  const held = state === "IN_CUSTODY" || state.startsWith("CLAIM") || state === "LOCKED_DISPUTE";
  return (
    <div className={`custody-banner ${held ? "held" : "not-held"}`} role="status">
      <StatusBadge state={state} />
      <strong>{held ? "Physically held at Campus Security" : "Report only — handover is not confirmed"}</strong>
      <span>{held ? "Staff will control verification and release." : "This item cannot appear as a recoverable match."}</span>
    </div>
  );
}
