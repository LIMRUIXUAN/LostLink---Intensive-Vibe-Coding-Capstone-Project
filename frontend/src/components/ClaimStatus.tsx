"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { CustodyState } from "@/lib/domain";
import { StatusBadge } from "./StatusBadge";
import { Alert, PageHeader, SurfaceCard } from "./ui";
type Status = { claim_id: string; claim_status: string; item_state: CustodyState; next_step: string; created_at: string };
export function ClaimStatus({ claimId }: { claimId: string }) { const [status, setStatus] = useState<Status | null>(null); const [error, setError] = useState(""); useEffect(() => { api<Status>(`/api/claims/${claimId}/status`).then(setStatus).catch((caught: Error) => setError(caught.message)); }, [claimId]); return <div className="receipt"><PageHeader eyebrow="Private claim status" title="Claim timeline" description="Staff control verification and release. The timeline never exposes hidden evidence." />{error && <Alert tone="error">{error}</Alert>}{status && <SurfaceCard><StatusBadge state={status.item_state} /><h2>{status.claim_status.replaceAll("_", " ")}</h2><p>{status.next_step}</p><div className="timeline"><article><span className="timeline-dot" /><div><strong>Claim created for staff review</strong><p>No ownership or release decision was made automatically.</p><small>{new Date(status.created_at).toLocaleString()}</small></div></article></div></SurfaceCard>}</div>; }
