export function PrivacyBoundary({ summary, privateDetail }: { summary: string; privateDetail: string }) {
  return (
    <div className="privacy-boundary">
      <section className="safe-panel">
        <p className="eyebrow">Safe summary</p>
        <p>{summary || "Your redacted summary will appear here."}</p>
        <small>Used for safe matching only after custody is confirmed.</small>
      </section>
      <section className="private-panel">
        <p className="eyebrow">🔒 Private verification details · Staff only</p>
        <p>{privateDetail ? "••••••••••••" : "No private detail added yet."}</p>
        <small>Never shown in public results or returned to an AI agent.</small>
      </section>
    </div>
  );
}
