"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { CustodyBanner } from "./CustodyBanner";
import type { CustodyState } from "@/lib/domain";

type Match = { item: { found_item_id: string; category: string; public_description: string; approximate_location: string; broad_found_time: string; custody_status: CustodyState }; match_tier: string; explanation: string };
type Claim = { claim_id: string; claim_status: string; item_state: CustodyState; question: string; next_step: string };

export function ClaimFlow({ itemId, reportId }: { itemId: string; reportId: string }) {
  const [match, setMatch] = useState<Match | null>(null);
  const [claim, setClaim] = useState<Claim | null>(null);
  const [proof, setProof] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    api<{ matches: Match[] }>(`/api/lost-reports/${reportId}/matches`)
      .then((result) => setMatch(result.matches.find((candidate) => candidate.item.found_item_id === itemId) ?? null))
      .catch((caught: Error) => setError(caught.message));
  }, [itemId, reportId]);

  async function startClaim() {
    setPending(true); setError("");
    try { setClaim(await api<Claim>("/api/claims", { method: "POST", body: JSON.stringify({ lost_report_id: reportId, found_item_id: itemId }) })); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "Claim could not be created."); }
    finally { setPending(false); }
  }

  async function submitProof(event: FormEvent) {
    event.preventDefault(); if (!claim) return; setPending(true); setError("");
    try { setClaim(await api<Claim>(`/api/claims/${claim.claim_id}/proof`, { method: "POST", body: JSON.stringify({ proof }) })); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "Proof could not be submitted."); }
    finally { setPending(false); }
  }

  return <div className="form-shell"><Link href="/lost/new" className="back-link">← Back to report</Link><p className="eyebrow">Owner claim</p><h1>Review possible match</h1>{error && <div className="alert error" role="alert">{error}</div>}{!match && !error && <div className="content-card">Loading the custody-safe summary…</div>}{match && <div className="content-card"><CustodyBanner state={match.item.custody_status} /><h2>{match.item.category}</h2><p>{match.item.public_description}</p><p className="muted">{match.item.approximate_location} · {match.item.broad_found_time}</p><p>{match.explanation}</p>{!claim && <button className="button primary" disabled={pending} onClick={startClaim}>{pending ? "Creating claim…" : "Start staff-reviewed claim"}</button>}{claim && claim.claim_status === "PENDING" && <form onSubmit={submitProof}><hr /><p className="eyebrow">Private proof question</p><h2>{claim.question}</h2><div className="field"><label htmlFor="proof">Your private answer</label><textarea id="proof" required value={proof} onChange={(event) => setProof(event.target.value)} /><small>This answer is not shown back to you or other owners.</small></div><button className="button primary" disabled={pending}>{pending ? "Submitting…" : "Submit for staff review"}</button></form>}{claim && claim.claim_status !== "PENDING" && <div className="alert info" role="status"><strong>{claim.claim_status === "REVIEW_REQUIRED" ? "Staff review needed" : "Claim submitted"}</strong><p>{claim.next_step}</p></div>}</div>}</div>;
}
