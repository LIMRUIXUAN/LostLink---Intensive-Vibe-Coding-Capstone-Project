import { Icon } from "./ui";

export function PrivacyBoundary({
  summary,
  privateDetail,
  hasPrivatePhoto = false,
}: {
  summary: string;
  privateDetail: string;
  hasPrivatePhoto?: boolean;
}) {
  return (
    <div className="privacy-boundary">
      <section className="safe-panel">
        <p className="eyebrow"><Icon name="verified_user" filled /> Safe summary</p>
        <p>{summary || "Your redacted summary will appear here."}</p>
        <small>Used for safe matching only after custody is confirmed.</small>
      </section>
      <section className="private-panel">
        <p className="eyebrow"><Icon name="lock" /> Private verification details · Staff only</p>
        <p>{privateDetail ? "Text proof saved behind the staff boundary." : "No private text detail added yet."}</p>
        <p>{hasPrivatePhoto ? "One private image will be attached for staff review." : "No private image selected."}</p>
        <small>Never shown in public results or returned to an AI agent.</small>
      </section>
    </div>
  );
}
