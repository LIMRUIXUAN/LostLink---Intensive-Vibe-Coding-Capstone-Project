/* eslint-disable @next/next/no-img-element */
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, apiBlob } from "@/lib/api";
import type { CustodyState } from "@/lib/domain";
import { StatusBadge } from "./StatusBadge";
import { StaffNav } from "./StaffNav";
import { Alert, AppButton, AppLink, PageHeader, SurfaceCard } from "./ui";

type Attachment = {
  attachment_id: string;
  mime_type: string;
  size_bytes: number;
  created_at: string;
};
type Detail = {
  id: string;
  lost_report_id: string;
  found_item_id: string;
  claimant_id: string;
  claim_status: string;
  match_score: number;
  proof_evidence: string;
  category: string;
  public_description: string;
  private_description: string;
  storage_location: string;
  custody_status: CustodyState;
  found_item_attachments: Attachment[];
  lost_report_attachments: Attachment[];
};

export function ClaimReview({ claimId }: { claimId: string }) {
  const [detail, setDetail] = useState<Detail | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    api<Detail>(`/api/staff/claims/${claimId}`, {}, "staff")
      .then(setDetail)
      .catch((caught: Error) => setError(caught.message));
  }, [claimId]);

  async function decide(decision: "approve" | "reject") {
    try {
      await api(`/api/staff/claims/${claimId}/${decision}`, {
        method: "POST",
        body: JSON.stringify({ notes: `Evidence reviewed by staff: ${decision}` }),
      }, "staff");
      setNotice(decision === "approve" ? "Approved for physical desk verification. The item has not been released." : "Claim rejected and decision logged.");
      setDetail((current) => current ? { ...current, claim_status: decision === "approve" ? "APPROVED" : "REJECTED" } : null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Decision failed safely.");
    }
  }

  return (
    <div className="dashboard-shell">
      <StaffNav />
      <div className="dashboard-main">
        <Link href="/staff/claims" className="back-link">Back to claims</Link>
        <PageHeader eyebrow="Staff-only evidence boundary" title="Claim review" description="Compare private evidence manually. Approval only allows desk verification, it does not release the item." />
        {error && <Alert tone="error">{error}</Alert>}
        {notice && <Alert tone="info">{notice}</Alert>}
        {detail && (
          <div className="review-grid">
            <SurfaceCard>
              <StatusBadge state={detail.custody_status} />
              <h2>{detail.category}</h2>
              <p>{detail.public_description}</p>
              <dl>
                <dt>Item</dt><dd>{detail.found_item_id}</dd>
                <dt>Storage</dt><dd>{detail.storage_location}</dd>
                <dt>Match score</dt><dd>{detail.match_score} · prioritization only</dd>
              </dl>
            </SurfaceCard>
            <SurfaceCard tone="private" className="private-review">
              <p className="eyebrow">Authorized staff only</p>
              <h2>Compare private evidence</h2>
              <h3>Finder-held detail</h3>
              <p>{detail.private_description || "No detail supplied"}</p>
              <PrivateAttachmentGallery title="Finder private images" attachments={detail.found_item_attachments} />
              <h3>Claimant answer</h3>
              <p>{detail.proof_evidence || "No proof submitted"}</p>
              <PrivateAttachmentGallery title="Owner private images" attachments={detail.lost_report_attachments} />
              <p className="muted">These values are not available to the agent tool registry or public response models.</p>
            </SurfaceCard>
          </div>
        )}
        {detail && !["APPROVED", "REJECTED"].includes(detail.claim_status) && (
          <div className="sticky-actions">
            <AppButton variant="secondary" onClick={() => decide("reject")}>Reject claim</AppButton>
            <AppButton icon="fact_check" onClick={() => decide("approve")}>Approve for desk verification</AppButton>
          </div>
        )}
        {detail?.claim_status === "APPROVED" && <AppLink icon="lock_open" href={`/staff/release/${detail.found_item_id}?claim=${detail.id}`}>Continue to separate release review</AppLink>}
      </div>
    </div>
  );
}

function PrivateAttachmentGallery({ title, attachments }: { title: string; attachments: Attachment[] }) {
  if (!attachments.length) return <p className="muted">{title}: none attached.</p>;
  return (
    <div className="attachment-grid" aria-label={title}>
      {attachments.map((attachment) => <PrivateAttachment key={attachment.attachment_id} attachment={attachment} />)}
    </div>
  );
}

function PrivateAttachment({ attachment }: { attachment: Attachment }) {
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {
    let objectUrl: string | null = null;
    apiBlob(`/api/staff/attachments/${attachment.attachment_id}/content`, "staff")
      .then((blob) => {
        objectUrl = URL.createObjectURL(blob);
        setUrl(objectUrl);
      })
      .catch(() => setUrl(null));
    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [attachment.attachment_id]);

  return (
    <figure className="attachment-thumb">
      {url ? <img src={url} alt="Private staff-only evidence attachment" /> : <div>Private image</div>}
      <figcaption>{Math.ceil(attachment.size_bytes / 1024)} KB · staff only</figcaption>
    </figure>
  );
}
