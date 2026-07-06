"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type { CustodyState } from "@/lib/domain";
import { StatusBadge } from "./StatusBadge";
import { StaffNav } from "./StaffNav";
import { Alert, AppButton, AppLink, FieldIcon, MetricCard, PageHeader, SurfaceCard } from "./ui";

type Item = { id: string; category: string; custody_status: CustodyState; risk_level: string; handover_qr_id?: string; public_description?: string; storage_location?: string; retention_deadline?: string; created_at?: string };
type Claim = { id: string; found_item_id: string; claimant_id: string; claim_status: string; match_score: number; created_at: string };
type Overview = { pending_handovers: Item[]; inventory: Item[]; retention: Item[]; claims: Claim[]; escalations: Item[] };
type View = "overview" | "handovers" | "inventory" | "claims" | "escalations" | "retention" | "custody";

export function StaffWorkspace({ view }: { view: View }) {
  const [data, setData] = useState<Overview | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [qr, setQr] = useState("");
  const [storage, setStorage] = useState("");
  const load = () => api<Overview>("/api/staff/overview", {}, "staff").then(setData).catch((caught: Error) => setError(caught.message));
  useEffect(() => {
    void api<Overview>("/api/staff/overview", {}, "staff")
      .then(setData)
      .catch((caught: Error) => setError(caught.message));
  }, []);

  async function confirm(event: FormEvent) {
    event.preventDefault(); setError(""); setNotice("");
    try {
      const result = await api<{ found_item_id: string }>("/api/staff/custody/confirm", {
        method: "POST", body: JSON.stringify({ handover_qr_id: qr.replace("lostlink:handover:", ""), storage_location: storage, condition_notes: "Confirmed during physical desk inspection" }),
      }, "staff");
      setNotice(`Custody confirmed for ${result.found_item_id}. The audit entry is immutable.`); setQr(""); setStorage(""); load();
    } catch (caught) { setError(caught instanceof Error ? caught.message : "Custody was not changed."); }
  }

  async function decide(claimId: string, decision: "approve" | "reject") {
    setError("");
    try { await api(`/api/staff/claims/${claimId}/${decision}`, { method: "POST", body: JSON.stringify({ notes: `${decision}d in staff workspace` }) }, "staff"); setNotice(`Claim ${decision}d. Approval does not release the item.`); load(); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "Decision was not saved."); }
  }

  const title = { overview: "Operations overview", handovers: "Pending handovers", inventory: "Items in custody", claims: "Claims queue", escalations: "Escalations", retention: "Retention queue", custody: "Confirm physical custody" }[view];
  return <div className="dashboard-shell"><StaffNav /><div className="dashboard-main"><div className="staff-topbar"><PageHeader eyebrow="Campus Security · Main Desk" title={title} description="Operational actions are staff-controlled and written to the audit trail." /><div className="staff-profile"><div><strong>Demo staff</strong><p className="muted">Authorized desk role</p></div><span className="staff-avatar">CS</span></div></div>{error && <Alert tone="error" role="alert">{error}</Alert>}{notice && <Alert tone="info" role="status">{notice}</Alert>}{!data && !error && <SurfaceCard>Loading operational data...</SurfaceCard>}{data && view === "overview" && <><div className="metric-grid"><MetricCard icon="pending_actions" value={data.pending_handovers.length} label="Awaiting handover" meta="Action required" /><MetricCard icon="inventory_2" value={data.inventory.length} label="Held inventory" meta="Stored safely" /><MetricCard icon="fact_check" value={data.claims.filter((claim) => claim.claim_status !== "REJECTED").length} label="Open claims" meta="Staff review" /><MetricCard icon="emergency_home" value={data.escalations.length} label="Escalations" meta="Safety route" /></div><Queue title="Recent claims" claims={data.claims.slice(0, 6)} onDecide={decide} /></>}{data && view === "handovers" && <ItemsTable items={data.pending_handovers} empty="No handovers are waiting. Reports here are not held inventory." />}{data && view === "inventory" && <ItemsTable items={data.inventory} empty="No items are currently held at this desk." />}{data && view === "claims" && <Queue title="Staff decisions" claims={data.claims} onDecide={decide} />}{data && view === "escalations" && <ItemsTable items={data.escalations} empty="No active escalations." />}{data && view === "retention" && <ItemsTable items={data.retention} empty="No items require retention review. Disposal always requires a human action." />}{view === "custody" && <form className="form-card narrow" onSubmit={confirm}><Alert tone="info">Inspect the physical item before confirming. This action changes the custody state and writes an audit entry.</Alert><div className="field"><label htmlFor="qr"><FieldIcon name="qr_code_scanner" />Handover QR or code</label><input id="qr" required value={qr} onChange={(event) => setQr(event.target.value)} placeholder="Paste handover code" /></div><div className="field"><label htmlFor="storage"><FieldIcon name="inventory_2" />Storage location</label><input id="storage" required value={storage} onChange={(event) => setStorage(event.target.value)} placeholder="Example: Locker A-12" /></div><AppButton icon="verified_user">Confirm item is physically in custody</AppButton></form>}</div></div>;
}

function ItemsTable({ items, empty }: { items: Item[]; empty: string }) { if (!items.length) return <div className="content-card empty-state">{empty}</div>; return <div className="table-wrap"><table><thead><tr><th>Item ID</th><th>Category</th><th>State</th><th>Risk</th><th>Storage / handover</th></tr></thead><tbody>{items.map((item) => <tr key={item.id}><td className="mono">{item.id.slice(0, 8)}</td><td>{item.category}</td><td><StatusBadge state={item.custody_status} /></td><td>{item.risk_level}</td><td>{item.storage_location ?? item.handover_qr_id ?? "—"}</td></tr>)}</tbody></table></div>; }
function Queue({ title, claims, onDecide }: { title: string; claims: Claim[]; onDecide: (id: string, decision: "approve" | "reject") => void }) { return <section><h2 className="queue-title">{title}</h2>{!claims.length ? <div className="content-card empty-state">No claims are waiting.</div> : <div className="table-wrap"><table><thead><tr><th>Claim</th><th>Item</th><th>Status</th><th>Match score</th><th>Staff decision</th></tr></thead><tbody>{claims.map((claim) => <tr key={claim.id}><td className="mono"><Link href={`/staff/claims/${claim.id}`}>{claim.id.slice(0, 8)}</Link></td><td className="mono">{claim.found_item_id.slice(0, 8)}</td><td>{claim.claim_status}</td><td>{claim.match_score} · possible match</td><td>{claim.claim_status === "APPROVED" ? <AppLink variant="primary" icon="lock_open" href={`/staff/release/${claim.found_item_id}?claim=${claim.id}`}>Open release review</AppLink> : claim.claim_status === "REJECTED" ? "Decision recorded" : <div className="row-actions"><AppButton variant="secondary" type="button" onClick={() => onDecide(claim.id, "reject")}>Reject</AppButton><AppButton type="button" onClick={() => onDecide(claim.id, "approve")}>Approve for desk verification</AppButton></div>}</td></tr>)}</tbody></table></div>}</section>; }
