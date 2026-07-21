"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { CustodyState } from "@/lib/types";
import { Alert, AppButton, PageHeader, Surface } from "./ui";
import { StatusBadge } from "./StatusBadge";

type Match = { found_item_id: string; category: string; public_description: string; found_location: string; found_time: string; custody_status: CustodyState };
export function MatchDetail({ id, reportId }: { id: string; reportId: string }) {
  const router = useRouter();
  const [match, setMatch] = useState<Match | null>(null);
  const [error, setError] = useState("");
  const missingReport = !reportId;
  useEffect(() => {
    if (missingReport) return;
    api<Match>(`/api/lost-reports/${reportId}/matches/${id}`).then(setMatch).catch((caught: Error) => setError(caught.message));
  }, [id, missingReport, reportId]);
  async function startClaim() {
    try {
      const result = await api<{ claim_id: string }>("/api/claims", { method: "POST", body: JSON.stringify({ lost_report_id: reportId, found_item_id: id, match_score: 60 }) });
      router.push(`/claims/${result.claim_id}`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Claim could not be created safely.");
    }
  }
  const visibleError = missingReport ? "Open this item from one of your lost reports so LostLink can verify the safe match." : error;
  return <div className="receipt"><PageHeader eyebrow="Owner claim" title="Review possible match" description="This item is only a possible match. Staff verification is still required before release." />{visibleError && <Alert tone="danger">{visibleError}</Alert>}{match && <Surface><StatusBadge state={match.custody_status} /><h2>{match.category}</h2><p>{match.public_description}</p><p className="muted">{match.found_location} · {new Date(match.found_time).toLocaleString()}</p><Alert tone="info">This summary is redacted. Hidden evidence and finder contact details are not shown.</Alert><AppButton icon="list" onClick={startClaim}>Start staff-reviewed claim</AppButton></Surface>}{!match && !visibleError && <Surface>Loading custody-safe summary...</Surface>}</div>;
}
