"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type { CustodyState } from "@/lib/domain";
import { StatusBadge } from "./StatusBadge";
import { StaffNav } from "./StaffNav";

type Detail = { id: string; found_item_id: string; claimant_id: string; claim_status: string; match_score: number; proof_evidence: string; category: string; public_description: string; private_description: string; storage_location: string; custody_status: CustodyState };

export function ClaimReview({ claimId }: { claimId: string }) {
  const [detail, setDetail] = useState<Detail | null>(null); const [error, setError] = useState(""); const [notice, setNotice] = useState("");
  useEffect(() => { api<Detail>(`/api/staff/claims/${claimId}`, {}, "staff").then(setDetail).catch((caught: Error) => setError(caught.message)); }, [claimId]);
  async function decide(decision: "approve" | "reject") { try { await api(`/api/staff/claims/${claimId}/${decision}`, { method: "POST", body: JSON.stringify({ notes: `Evidence reviewed by staff: ${decision}` }) }, "staff"); setNotice(decision === "approve" ? "Approved for physical desk verification. The item has not been released." : "Claim rejected and decision logged."); setDetail((current) => current ? { ...current, claim_status: decision === "approve" ? "APPROVED" : "REJECTED" } : null); } catch (caught) { setError(caught instanceof Error ? caught.message : "Decision failed safely."); } }
  return <div className="dashboard-shell"><StaffNav /><div className="dashboard-main"><Link href="/staff/claims" className="back-link">← Back to claims</Link><p className="eyebrow">Staff-only evidence boundary</p><h1>Claim review</h1>{error && <div className="alert error">{error}</div>}{notice && <div className="alert info">{notice}</div>}{detail && <div className="review-grid"><section className="content-card"><StatusBadge state={detail.custody_status} /><h2>{detail.category}</h2><p>{detail.public_description}</p><dl><dt>Item</dt><dd>{detail.found_item_id}</dd><dt>Storage</dt><dd>{detail.storage_location}</dd><dt>Match score</dt><dd>{detail.match_score} · prioritization only</dd></dl></section><section className="content-card private-review"><p className="eyebrow">🔒 Authorized staff only</p><h2>Compare private evidence</h2><h3>Finder-held detail</h3><p>{detail.private_description || "No detail supplied"}</p><h3>Claimant answer</h3><p>{detail.proof_evidence || "No proof submitted"}</p><p className="muted">These values are not available to the agent tool registry or public response models.</p></section></div>}{detail && !["APPROVED", "REJECTED"].includes(detail.claim_status) && <div className="sticky-actions"><button className="button secondary" onClick={() => decide("reject")}>Reject claim</button><button className="button primary" onClick={() => decide("approve")}>Approve for desk verification</button></div>}{detail?.claim_status === "APPROVED" && <Link className="button primary" href={`/staff/release/${detail.found_item_id}?claim=${detail.id}`}>Continue to separate release review</Link>}</div></div>;
}
