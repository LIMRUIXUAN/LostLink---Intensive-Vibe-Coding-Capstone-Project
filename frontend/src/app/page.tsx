import Link from "next/link";

export default function HomePage() {
  return (
    <>
      <section className="hero page-shell">
        <div className="hero-copy">
          <p className="eyebrow">Campus property recovery, without unsafe shortcuts</p>
          <h1>Lost something?<br />Found something?</h1>
          <p className="lede">Recover campus property safely—with staff-confirmed custody and private proof.</p>
          <div className="hero-actions">
            <Link className="button primary" href="/found/new">I found something</Link>
            <Link className="button secondary" href="/lost/new">I lost something</Link>
          </div>
          <p className="trust-note">◆ AI assists with triage and matching. Campus staff control custody and release.</p>
        </div>
        <aside className="hero-card" aria-label="LostLink safety promise">
          <div className="shield" aria-hidden>✓</div>
          <h2>Report ≠ custody</h2>
          <p>A finder’s report stays private and cannot appear as recoverable until Campus Security physically receives it.</p>
          <div className="mini-state"><span>1</span> Report received</div>
          <div className="mini-line" />
          <div className="mini-state active"><span>2</span> Staff confirm custody</div>
          <div className="mini-line" />
          <div className="mini-state"><span>3</span> Claim and verify</div>
        </aside>
      </section>

      <section id="how" className="section page-shell">
        <p className="eyebrow">How it works</p>
        <h2>Three careful steps. One clear chain of custody.</h2>
        <div className="three-grid">
          <article><span className="step-number">01</span><h3>Report privately</h3><p>Share safe searchable details and keep unique proof behind a staff-only boundary.</p></article>
          <article><span className="step-number">02</span><h3>Staff confirm custody</h3><p>The item becomes a possible match only after a physical handover and staff scan.</p></article>
          <article><span className="step-number">03</span><h3>Claim and verify</h3><p>A possible match starts a review. Staff verify ownership and are the only people who can release it.</p></article>
        </div>
      </section>

      <section className="safety-strip">
        <div className="page-shell safety-grid">
          <div><p className="eyebrow light">Built around your safety</p><h2>No private meetups. No exposed proof. No AI release button.</h2></div>
          <ul>
            <li>✓ Contact flows through Campus Security</li>
            <li>✓ Public results contain redacted fields only</li>
            <li>✓ Every state change is written to an audit trail</li>
          </ul>
        </div>
      </section>
    </>
  );
}
