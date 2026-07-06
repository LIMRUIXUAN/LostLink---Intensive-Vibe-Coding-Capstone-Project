"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { StaffNav } from "./StaffNav";
import { Alert, AppButton, AppLink, Icon, PageHeader, SurfaceCard } from "./ui";

export function ReleaseReview({ itemId, claimId }: { itemId: string; claimId: string }) {
  const [verified, setVerified] = useState(false); const [released, setReleased] = useState(false); const [error, setError] = useState(""); const [pending, setPending] = useState(false);
  async function release(event: FormEvent) { event.preventDefault(); setPending(true); setError(""); try { await api(`/api/staff/items/${itemId}/release`, { method: "POST", body: JSON.stringify({ claim_id: claimId, physical_identity_verified: verified }) }, "staff"); setReleased(true); } catch (caught) { setError(caught instanceof Error ? caught.message : "The item was not released."); } finally { setPending(false); } }
  return <div className="dashboard-shell"><StaffNav /><div className="dashboard-main"><Link href="/staff/claims" className="back-link">Back to claims</Link><PageHeader eyebrow="Separate staff-only action" title="Release review" description="Release is unavailable from queues, bulk actions, and all AI tools." />{released ? <SurfaceCard><span className="metric-icon"><Icon name="verified_user" filled /></span><h2>Item released once</h2><p>The state is now RELEASED and the immutable receipt has been written to the audit log.</p><AppLink icon="history_edu" href="/staff/audit">View audit receipt</AppLink></SurfaceCard> : <form className="form-card narrow" onSubmit={release}><Alert tone="error"><strong>High-consequence action</strong><p>This action can succeed only once. It is unavailable from list rows, bulk actions, and all AI tools.</p></Alert><dl><dt>Item ID</dt><dd>{itemId}</dd><dt>Approved claim</dt><dd>{claimId}</dd></dl><label className="check-row"><input type="checkbox" checked={verified} onChange={(event) => setVerified(event.target.checked)} /> I physically checked the claimant&apos;s approved identity method and the item at the desk.</label>{error && <Alert tone="error" role="alert">{error}</Alert>}<AppButton variant="danger" icon="lock" disabled={!verified || pending}>{pending ? "Locking and releasing..." : "Confirm one-time release"}</AppButton></form>}</div></div>;
}
