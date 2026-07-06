"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { api, apiForm } from "@/lib/api";
import { PrivacyBoundary } from "./PrivacyBoundary";
import { CustodyBanner } from "./CustodyBanner";
import { isMatchEligible, type CustodyState } from "@/lib/domain";

type Mode = "found" | "lost";
type FormState = {
  category: string;
  description: string;
  location: string;
  dateTime: string;
  endDateTime: string;
  privateDetail: string;
  contact: string;
};
type FoundReceipt = {
  found_item_id: string;
  risk_level: string;
  custody_status: CustodyState;
  public_preview: string;
  handover_qr_id: string | null;
  handover_expires_at: string | null;
  next_step: string;
  escalation: { route: string; guidance: string } | null;
};
type Match = {
  item: {
    found_item_id: string;
    category: string;
    public_description: string;
    approximate_location: string;
    broad_found_time: string;
    custody_status: CustodyState;
  };
  match_score: number;
  match_tier: string;
  explanation: string;
};
type LostReceipt = {
  lost_report_id: string;
  status: string;
  matches: Match[];
  escalation: { route: string; guidance: string } | null;
};
type AttachmentStatus = "none" | "saved" | "failed";

const steps = ["Item", "Where and when", "Private proof", "Review"];
const initial: FormState = {
  category: "",
  description: "",
  location: "",
  dateTime: "",
  endDateTime: "",
  privateDetail: "",
  contact: "",
};

export function ReportWizard({ mode }: { mode: Mode }) {
  const [step, setStep] = useState(0);
  const [form, setForm] = useState<FormState>(initial);
  const [privatePhoto, setPrivatePhoto] = useState<File | null>(null);
  const [attachmentStatus, setAttachmentStatus] = useState<AttachmentStatus>("none");
  const [result, setResult] = useState<FoundReceipt | LostReceipt | null>(null);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const [publicPreview, setPublicPreview] = useState("");
  const isFound = mode === "found";
  const title = isFound ? "Report a found item" : "Report a lost item";
  const description = isFound
    ? "Submit the report first, then hand the item to Campus Security. It is not recoverable until staff confirm custody."
    : "Create a private report and check only items already held by Campus Security.";
  const update = (key: keyof FormState, value: string) => setForm((current) => ({ ...current, [key]: value }));
  const canContinue = (() => {
    if (step === 0) return Boolean(form.category && form.description.trim().length >= 2);
    if (step === 1) return Boolean(form.location && form.dateTime && (isFound || form.endDateTime));
    return true;
  })();

  async function uploadPrivatePhoto(ownerPath: string, role: "finder" | "owner") {
    if (!privatePhoto) return "none" as AttachmentStatus;
    const formData = new FormData();
    formData.append("file", privatePhoto);
    try {
      await apiForm(ownerPath, formData, role);
      return "saved" as AttachmentStatus;
    } catch (caught) {
      console.error("Private image upload failed", caught);
      return "failed" as AttachmentStatus;
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setPending(true);
    setError("");
    setAttachmentStatus("none");
    try {
      if (isFound) {
        const receipt = await api<FoundReceipt>("/api/found-reports", {
          method: "POST",
          body: JSON.stringify({
            category: form.category,
            description: form.description,
            private_details: form.privateDetail,
            found_location: form.location,
            found_time: new Date(form.dateTime).toISOString(),
            finder_contact: form.contact || null,
          }),
        }, "finder");
        if (!receipt.escalation) {
          setAttachmentStatus(await uploadPrivatePhoto(`/api/found-reports/${receipt.found_item_id}/attachments`, "finder"));
        }
        setResult(receipt);
      } else {
        const receipt = await api<LostReceipt>("/api/lost-reports", {
          method: "POST",
          body: JSON.stringify({
            category: form.category,
            description: form.description,
            lost_location: form.location,
            lost_time_start: new Date(form.dateTime).toISOString(),
            lost_time_end: new Date(form.endDateTime).toISOString(),
            private_proof: form.privateDetail,
          }),
        }, "owner");
        if (!receipt.escalation) {
          setAttachmentStatus(await uploadPrivatePhoto(`/api/lost-reports/${receipt.lost_report_id}/attachments`, "owner"));
        }
        setResult(receipt);
      }
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Submission failed safely.");
    } finally {
      setPending(false);
    }
  }

  async function advance() {
    if (step === 2) {
      setPending(true);
      setError("");
      try {
        const result = await api<{ public_preview: string }>("/api/public-preview", {
          method: "POST",
          body: JSON.stringify({ category: form.category, description: form.description }),
        }, isFound ? "finder" : "owner");
        setPublicPreview(result.public_preview);
      } catch (caught) {
        setError(caught instanceof Error ? caught.message : "The safe preview could not be verified.");
        setPending(false);
        return;
      }
      setPending(false);
    }
    setStep(step + 1);
  }

  if (result) return <Result mode={mode} result={result} attachmentStatus={attachmentStatus} />;

  return (
    <div className="form-shell">
      <Link href="/" className="back-link">Back to home</Link>
      <p className="eyebrow">{isFound ? "Finder report" : "Owner report"}</p>
      <h1>{title}</h1>
      <p className="lede">{description}</p>
      <ol className="stepper" aria-label={`Step ${step + 1} of 4`}>
        {steps.map((label, index) => (
          <li key={label} data-step={index + 1} className={index === step ? "active" : index < step ? "done" : ""}>
            <span>{label}</span>
          </li>
        ))}
      </ol>
      {error && <div className="alert error" role="alert">{error}</div>}
      <form className="form-card" onSubmit={submit}>
        {step === 0 && (
          <>
            <h2>What kind of item?</h2>
            <div className="field">
              <label htmlFor="category">Category</label>
              <select id="category" required value={form.category} onChange={(event) => update("category", event.target.value)}>
                <option value="">Choose a category</option>
                <option value="earbuds">Earbuds</option>
                <option value="wallet">Wallet</option>
                <option value="keys">Keys</option>
                <option value="notebook">Notebook</option>
                <option value="phone">Phone</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="description">Broad description</label>
              <textarea id="description" required value={form.description} placeholder="Example: Black leather wallet" onChange={(event) => update("description", event.target.value)} />
              <small>Searchable detail. Do not include phone numbers, card numbers, IDs, or exact serials.</small>
            </div>
          </>
        )}
        {step === 1 && (
          <>
            <h2>Where and when?</h2>
            <div className="field">
              <label htmlFor="location">Campus location</label>
              <input id="location" required value={form.location} placeholder="Example: Main Library" onChange={(event) => update("location", event.target.value)} />
            </div>
            <div className="field-row">
              <div className="field">
                <label htmlFor="date-time">{isFound ? "Found at" : "Lost after"}</label>
                <input id="date-time" type="datetime-local" required value={form.dateTime} onInput={(event) => update("dateTime", event.currentTarget.value)} />
              </div>
              {!isFound && (
                <div className="field">
                  <label htmlFor="end-time">Lost before</label>
                  <input id="end-time" type="datetime-local" required value={form.endDateTime} onInput={(event) => update("endDateTime", event.currentTarget.value)} />
                </div>
              )}
            </div>
          </>
        )}
        {step === 2 && (
          <>
            <h2>Add private proof for staff review</h2>
            <div className="alert info">Private text and images are stored separately. They never appear in public results or match cards.</div>
            <div className="field">
              <label htmlFor="private-detail">Private verification detail</label>
              <textarea id="private-detail" value={form.privateDetail} placeholder="A unique marking, contents, or last four serial characters" onChange={(event) => update("privateDetail", event.target.value)} />
              <small>Visible to authorized staff only. Claim questions never repeat this answer.</small>
            </div>
            <div className="field">
              <label htmlFor="private-photo">Private evidence photo, optional</label>
              <label className="image-upload-zone" htmlFor="private-photo">
                <span className="upload-icon">+</span>
                <strong>{privatePhoto ? privatePhoto.name : "Add private image"}</strong>
                <small>JPEG, PNG, or WebP. Staff-only evidence, not a public listing image.</small>
              </label>
              <input id="private-photo" className="visually-hidden" type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => setPrivatePhoto(event.target.files?.[0] ?? null)} />
            </div>
            {isFound && (
              <div className="field">
                <label htmlFor="contact">Finder contact, optional</label>
                <input id="contact" value={form.contact} onChange={(event) => update("contact", event.target.value)} />
                <small>Staff only. Never shared with an owner.</small>
              </div>
            )}
          </>
        )}
        {step === 3 && (
          <>
            <h2>Review the privacy boundary</h2>
            <PrivacyBoundary summary={publicPreview} privateDetail={form.privateDetail} hasPrivatePhoto={Boolean(privatePhoto)} />
            <label className="check-row"><input type="checkbox" required /> I understand that a report is not proof of custody or ownership.</label>
          </>
        )}
        <div className="form-actions">
          {step > 0 ? <button className="button secondary" type="button" onClick={() => setStep(step - 1)}>Back</button> : <span />}
          {step < 3 ? (
            <button className="button primary" type="button" disabled={!canContinue || pending} onClick={advance}>{pending ? "Checking privacy..." : "Continue"}</button>
          ) : (
            <button className="button primary" type="submit" disabled={pending}>{pending ? "Submitting safely..." : "Submit private report"}</button>
          )}
        </div>
      </form>
    </div>
  );
}

function AttachmentNotice({ status }: { status: AttachmentStatus }) {
  if (status === "saved") {
    return <div className="alert info" role="status">Private image saved for authorized staff review only.</div>;
  }
  if (status === "failed") {
    return <div className="alert error" role="status">The report was created, but the private image could not be uploaded. Your text evidence is still saved.</div>;
  }
  return null;
}

function Result({ mode, result, attachmentStatus }: { mode: Mode; result: FoundReceipt | LostReceipt; attachmentStatus: AttachmentStatus }) {
  const found = mode === "found" ? result as FoundReceipt : null;
  const lost = mode === "lost" ? result as LostReceipt : null;
  const escalation = found?.escalation ?? lost?.escalation;
  if (escalation) return <div className="receipt"><p className="eyebrow">Safety route</p><h1>Do not confront anyone</h1><div className="content-card"><div className="alert error">{escalation.guidance}</div><h2>Contact {escalation.route}</h2><p>The ordinary matching flow has stopped. No possible match or contact action was created.</p><Link className="button primary" href="/emergency">Open emergency directory</Link></div></div>;
  if (found) return <div className="receipt"><p className="eyebrow">Report receipt</p><h1>Report received. Please hand the item to Campus Security.</h1><AttachmentNotice status={attachmentStatus} /><CustodyBanner state={found.custody_status} /><div className="receipt-grid"><div className="content-card"><h2>What happens next</h2><p>{found.next_step}</p><dl><dt>Report ID</dt><dd>{found.found_item_id}</dd><dt>Handover deadline</dt><dd>{found.handover_expires_at ? new Date(found.handover_expires_at).toLocaleString() : "Not applicable"}</dd></dl></div><div className="qr-placeholder"><strong>Handover code</strong><span>{found.handover_qr_id}</span><small>Show this code to authorized staff.</small></div></div></div>;
  const safeMatches = lost!.matches.filter((match) => isMatchEligible(match.item.custody_status));
  return <div className="receipt"><p className="eyebrow">Lost report status</p><h1>{safeMatches.length ? "Possible matches" : "No possible match yet"}</h1><AttachmentNotice status={attachmentStatus} /><p className="lede">{safeMatches.length ? "Every item below is physically held at Campus Security. This is not proof of ownership." : "Your report remains open. We'll check again when new items enter custody."}</p><div className="match-grid">{safeMatches.map((match) => <article className="content-card match-card" key={match.item.found_item_id}><CustodyBanner state={match.item.custody_status} /><h2>{match.item.category}</h2><p>{match.item.public_description}</p><p className="muted">{match.item.approximate_location} · {match.item.broad_found_time}</p><strong>{match.match_tier === "strong_possible" ? "Strong possible match" : "Possible match"}</strong><p>{match.explanation}</p><Link className="button primary" href={`/matches/${match.item.found_item_id}?report=${lost!.lost_report_id}`}>Review possible match</Link></article>)}</div></div>;
}