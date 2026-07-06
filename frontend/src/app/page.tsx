"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { AppLink, Icon, SurfaceCard } from "@/components/ui";

interface LandingStats {
  total_returned: number;
  recent_item: {
    id: string;
    category: string;
    public_description: string;
    custody_status: string;
  } | null;
}

const FALLBACK_STATS: LandingStats = {
  total_returned: 0,
  recent_item: null,
};

export default function HomePage() {
  const [stats, setStats] = useState<LandingStats>(FALLBACK_STATS);

  useEffect(() => {
    api<LandingStats>("/api/public/landing-stats", {}, "owner")
      .then(setStats)
      .catch(() => setStats(FALLBACK_STATS));
  }, []);

  const totalReturned = stats.total_returned;
  const displayCount = totalReturned >= 1000 ? `${Math.floor(totalReturned / 100) / 10}k` : `${totalReturned}`;
  const recent = stats.recent_item;

  return (
    <>
      <section className="hero-grid page-shell">
        <div className="hero-text">
          <p className="eyebrow">Campus recovery with chain of custody</p>
          <h1>Find and recover campus property safely.</h1>
          <p className="lede">
            LostLink helps students report lost or found property without exposing private proof, arranging unsafe meetups, or treating a report as custody.
          </p>

          <div className="hero-actions">
            <AppLink href="/lost/new" icon="report_gmailerrorred" variant="danger">I lost something</AppLink>
            <AppLink href="/found/new" icon="add_circle" variant="primary">I found something</AppLink>
          </div>

          <div className="hero-stat-row" aria-label="Recovery summary">
            <Icon name="verified_user" filled />
            <strong>{displayCount}</strong>
            <span>items released by staff after verification</span>
          </div>
        </div>

        <div className="hero-visual" aria-label="LostLink custody workflow summary">
          <div className="custody-stack">
            <div className="custody-card active">
              <span>01</span>
              <div>
                <h3>Report received</h3>
                <p>Private details stay behind the staff boundary.</p>
              </div>
            </div>
            <div className="custody-card active">
              <span>02</span>
              <div>
                <h3>Staff confirm custody</h3>
                <p>Only held items can become possible matches.</p>
              </div>
            </div>
            <div className="custody-card">
              <span>03</span>
              <div>
                <h3>Claim reviewed</h3>
                <p>AI assists questions. Staff control release.</p>
              </div>
            </div>
          </div>
          <div className="floating-status-card">
            <p className="eyebrow">Current safe listing</p>
            <h3>{recent ? recent.category : "No held item yet"}</h3>
            <p>{recent ? recent.public_description : "A found report appears here only after staff custody is confirmed."}</p>
            <span className="status status-success">{recent ? "Held at Campus Security" : "Awaiting custody"}</span>
          </div>
        </div>
      </section>

      <section id="how" className="section page-shell">
        <div className="section-heading">
          <p className="eyebrow">How it works</p>
          <h2>Three careful steps. One clear custody boundary.</h2>
        </div>
        <div className="three-grid">
          <SurfaceCard>
            <span className="step-number">01</span>
            <h3>Report privately</h3>
            <p>Share searchable detail while unique proof and images stay staff-only.</p>
          </SurfaceCard>
          <SurfaceCard>
            <span className="step-number">02</span>
            <h3>Confirm custody</h3>
            <p>Found items are not recoverable until Campus Security physically receives them.</p>
          </SurfaceCard>
          <SurfaceCard>
            <span className="step-number">03</span>
            <h3>Verify before release</h3>
            <p>Possible matches start a claim. Staff verify identity and release exactly once.</p>
          </SurfaceCard>
        </div>
      </section>

      <section className="safety-strip">
        <div className="page-shell safety-grid">
          <div>
            <p className="eyebrow light">Built around your safety</p>
            <h2>No private meetups. No exposed proof. No AI release button.</h2>
          </div>
          <ul>
            <li><Icon name="support_agent" />Contact flows through Campus Security</li>
            <li><Icon name="visibility_off" />Public results contain redacted fields only</li>
            <li><Icon name="history_edu" />Every custody transition is written to the audit trail</li>
          </ul>
        </div>
      </section>
    </>
  );
}
