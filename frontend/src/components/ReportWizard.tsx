"use client";

import { FormEvent, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { FoundReportReceipt } from "@/lib/types";
import { Alert, AppButton, AppLink, Icon, Surface } from "./ui";
import { CampusMapPicker } from "./CampusMapPicker";
import { StatusBadge } from "./StatusBadge";

type Mode = "lost" | "found";
type FormState = { category: string; description: string; location: string; locationPlaceId: string; locationDetail: string; start: string; end: string; privateDetail: string };
type Category = { id: string; label: string; acceptance: "ACCEPT" | "ESCALATE" | "EXCLUDE"; finder_instruction: string };

const initial: FormState = { category: "", description: "", location: "", locationPlaceId: "", locationDetail: "", start: "", end: "", privateDetail: "" };
const progressSteps = [
  { title: "Item", detail: "What it is" },
  { title: "Place & time", detail: "Where and when" },
  { title: "Private detail", detail: "Staff-only proof" },
  { title: "Review", detail: "Check and send" },
];

export function ReportWizard({ mode }: { mode: Mode }) {
  const [step, setStep] = useState(0);
  const [form, setForm] = useState(initial);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<FoundReportReceipt | LostReportReceipt | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const found = mode === "found";
  const update = (key: keyof FormState, value: string) => setForm((current) => ({ ...current, [key]: value }));
  const canContinue = step === 0 ? Boolean(form.category && form.description.trim()) : step === 1 ? Boolean(form.locationPlaceId && form.start && (found || form.end)) : true;

  useEffect(() => { void api<{ categories: Category[] }>("/api/reference/intake-categories").then((value) => setCategories(value.categories)).catch(() => setError("Item categories are unavailable right now. Please try again.")); }, []);
  const selectedCategory = categories.find((category) => category.id === form.category);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      const body = found
        ? { category: form.category, description: form.description, private_details: form.privateDetail, private_location_detail: form.locationDetail, found_location: form.location, found_time: new Date(form.start).toISOString() }
        : { category: form.category, description: form.description, private_proof: form.privateDetail, private_location_detail: form.locationDetail, lost_location: form.location, lost_time_start: new Date(form.start).toISOString(), lost_time_end: new Date(form.end).toISOString() };
      setResult(await api(found ? "/api/found-reports" : "/api/lost-reports", { method: "POST", body: JSON.stringify(body) }));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "We could not verify this report safely.");
    } finally {
      setPending(false);
    }
  }

  if (result) return <ReportReceipt found={found} result={result} />;

  return (
    <div className="form-shell">
      <p className="eyebrow">{found ? "Finder report" : "Owner report"}</p>
      <h1>{found ? "What did you find?" : "What did you lose?"}</h1>
      <p className="lede">{found ? "Start with the basics. Campus staff will handle the safe handoff." : "Start with the basics. You can add private details later."}</p>

      <div className="report-progress" aria-label={`Report progress, step ${step + 1} of ${progressSteps.length}`}>
        <p className="sr-only">Step {step + 1} of {progressSteps.length}</p>
        <ol className="progress-timeline">
          {progressSteps.map((progressStep, index) => {
            const completed = index < step;
            const active = index === step;
            return (
              <li className={`progress-step ${completed ? "done" : ""} ${active ? "active" : ""}`} key={progressStep.title} aria-current={active ? "step" : undefined}>
                <span className="progress-connector" aria-hidden="true" />
                <span className="progress-dot">{completed ? <Icon name="check" size={16} /> : index + 1}</span>
                <span className="progress-copy"><strong>{progressStep.title}</strong><small>{progressStep.detail}</small></span>
              </li>
            );
          })}
        </ol>
      </div>

      {error && <Alert tone="danger">{error}</Alert>}

      <form className="form-card" onSubmit={submit}>
        {step === 0 && <>
          <h2>Item basics</h2>
          <label className="field"><span>What type of item is it?</span><select required value={form.category} onChange={(event) => update("category", event.target.value)}><option value="">Choose a category</option>{categories.map((category) => <option key={category.id} value={category.id}>{category.label}{category.acceptance === "ESCALATE" ? " — safety route" : category.acceptance === "EXCLUDE" ? " — not accepted" : ""}</option>)}</select>{selectedCategory && selectedCategory.acceptance !== "ACCEPT" && <small>{selectedCategory.finder_instruction}</small>}</label>
          <label className="field"><span>Broad description</span><textarea required value={form.description} placeholder="Example: black wireless earbuds" onChange={(event) => update("description", event.target.value)} /><small>Do not include phone numbers, card numbers, IDs, or exact serials.</small></label>
        </>}

        {step === 1 && <>
          <h2>{found ? "Where and when did you find it?" : "Where and when was it last with you?"}</h2>
          <div className="field location-field">
            <span>Choose a campus area</span>
            <CampusMapPicker value={form.location} selectedPlaceId={form.locationPlaceId} specificDetail={form.locationDetail} onChange={(value) => update("location", value)} onSelectionChange={(placeId) => update("locationPlaceId", placeId)} onSpecificDetailChange={(value) => update("locationDetail", value)} />
          </div>

          {found ? <label className="field"><span>When did you find it?</span><input type="datetime-local" required value={form.start} onChange={(event) => update("start", event.target.value)} /><small>An approximate time is okay.</small></label> : <div className="time-window-card">
            <div className="time-window-intro"><span className="time-window-icon"><Icon name="schedule" size={19} /></span><div><strong>Use a time window</strong><p>You do not need the exact moment. These two times help staff compare your report with found items safely.</p></div></div>
            <div className="time-window-fields">
              <label className="field"><span>Last time you remember having it</span><input type="datetime-local" required value={form.start} onChange={(event) => update("start", event.target.value)} /><small>Earliest point: “I still had it here.”</small></label>
              <label className="field"><span>First time you noticed it missing</span><input type="datetime-local" required value={form.end} onChange={(event) => update("end", event.target.value)} /><small>Latest point: “It was gone by here.”</small></label>
            </div>
          </div>}
        </>}

        {step === 2 && <>
          <h2>Private details for staff</h2>
          <Alert tone="info">This detail is stored separately and never appears in public results.</Alert>
          <label className="field"><span>Private verification detail</span><textarea value={form.privateDetail} placeholder="Describe one unique feature only you would know" onChange={(event) => update("privateDetail", event.target.value)} /><small>Claim questions will not reveal this answer.</small></label>
          <Surface tone="private" className="privacy-box"><Icon name="lock" /><div><strong>Private by default</strong><p>Only authorized campus staff can review this detail.</p></div></Surface>
        </>}

        {step === 3 && <>
          <h2>Review the safety boundary</h2>
          <Surface tone="green" className="review-box"><p className="eyebrow">Safe summary</p><strong>{selectedCategory?.label || "Item"}</strong><p>{form.description || "No description yet"}</p><small>{form.location || "Campus zone not provided"}</small></Surface>
          <Surface tone="private" className="review-box"><p className="eyebrow">Private details</p><p>Hidden from search results, map searches, and other users.</p><strong>{[form.privateDetail && "Item detail added", form.locationDetail && "Specific location added"].filter(Boolean).join(" · ") || "No private detail added"}</strong></Surface>
          <label className="check-row"><input type="checkbox" required /> I understand that a report is not proof of custody or ownership.</label>
        </>}

        <div className="form-actions">
          {step > 0 && <AppButton variant="secondary" icon="arrow_back" type="button" onClick={() => setStep(step - 1)}>Back</AppButton>}
          {step < 3 ? <AppButton type="button" disabled={!canContinue} icon="arrow_forward" onClick={() => setStep(step + 1)}>Continue</AppButton> : <AppButton disabled={pending} icon="send">{pending ? "Submitting safely..." : "Submit private report"}</AppButton>}
        </div>
      </form>
    </div>
  );
}

type LostMatch = { item: { found_item_id: string; category: string; public_description: string }; match_score: number; match_tier: string };
type LostReportReceipt = { lost_report_id: string; matches: LostMatch[]; status: string };

function ReportReceipt({ found, result }: { found: boolean; result: FoundReportReceipt | LostReportReceipt }) {
  if (found) {
    const receipt = result as FoundReportReceipt;
    return <div className="receipt"><p className="eyebrow">Report received</p><h1>{receipt.not_accepted ? "Use the campus policy route" : receipt.escalation ? "Use the official safety route" : "Please hand the item to Campus Security."}</h1>{receipt.custody_status && <StatusBadge state={receipt.custody_status} />}<Alert tone={receipt.escalation || receipt.not_accepted ? "danger" : "info"}>{receipt.next_step}</Alert><Surface><h2>Safe summary</h2><p>{receipt.public_preview}</p>{receipt.handover_qr_id && <div className="qr-card"><Icon name="qr" size={52} /><strong>Handover code</strong><code>{receipt.handover_qr_id}</code><small>Show this at the security desk. The item is not recoverable until staff confirm custody.</small></div>}</Surface>{!receipt.not_accepted && <AppLink href="/reports" icon="assignment">Track this report</AppLink>}</div>;
  }
  const lost = result as LostReportReceipt;
  return <div className="receipt"><p className="eyebrow">Lost report status</p><h1>{lost.matches.length ? "Possible matches" : "No possible match yet"}</h1><p className="lede">{lost.matches.length ? "These items are already held at Campus Security. This is not proof of ownership." : "Your report remains open. We&apos;ll check again when new items enter custody."}</p><Surface tone="blue"><strong>Report {lost.lost_report_id.slice(0, 8)}</strong><p>We will keep the status clear and notify you about safe next steps.</p></Surface>{lost.matches.length > 0 && <section className="activity-list" aria-label="Possible matches">{lost.matches.map((match) => <Surface key={match.item.found_item_id}><p className="eyebrow">{match.match_tier.replaceAll("_", " ")}</p><h2>{match.item.category}</h2><p>{match.item.public_description}</p><AppLink href={`/matches/${match.item.found_item_id}?report=${lost.lost_report_id}`} variant="secondary" icon="visibility">Review safe summary</AppLink></Surface>)}</section>}<AppLink href="/reports" icon="assignment">View my reports</AppLink></div>;
}
