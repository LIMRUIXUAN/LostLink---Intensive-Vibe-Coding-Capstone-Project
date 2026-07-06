/* eslint-disable @next/next/no-img-element */
"use client";
import Link from "next/link";
import { useEffect, useState } from "react";

interface LandingStats {
  total_returned: int;
  recent_item: {
    id: string;
    category: string;
    public_description: string;
    custody_status: string;
  } | null;
}

export default function HomePage() {
  const [stats, setStats] = useState<LandingStats | null>(null);

  useEffect(() => {
    fetch("http://localhost:8000/api/public/landing-stats")
      .then(res => res.json())
      .then(data => setStats(data))
      .catch(err => console.error("Error fetching landing stats:", err));
  }, []);

  const totalReturned = stats?.total_returned || 2000; // Fallback to 2k if loading/error
  const displayCount = totalReturned >= 1000 ? `+${Math.floor(totalReturned / 1000)}k` : `${totalReturned}`;

  return (
    <>
      <section className="hero-grid page-shell">
        <div className="hero-text">
          <p className="eyebrow">Campus property recovery, without unsafe shortcuts</p>
          <h1>Find &amp; Recover<br />With Ease</h1>
          <p className="lede">
            A reassuring, official campus recovery system. We help you securely log lost items and connect with finders in a streamlined, organized process.
          </p>
          
          <div className="hero-actions">
            <Link className="button btn-lost" href="/lost/new">
              <span className="material-icon">🔍</span> I Lost Something
            </Link>
            <Link className="button primary btn-found" href="/found/new">
              <span className="material-icon">✓</span> I Found Something
            </Link>
          </div>
          
          <div className="avatar-section">
            <div className="avatar-list">
              <img 
                className="avatar" 
                alt="Student avatar 1" 
                src="https://lh3.googleusercontent.com/aida-public/AB6AXuD9K17OrElH-fcXDdnwpB6JettODttaW3wOHcFnoKENBMUlpT1NZJcPeFjJZDTkusyjOSDc4xNeTw0hMnb5qFQ6GX0Amz3_VDxCRSSrmUKDGYDT47gSHI05uyNNnsZd775w91Iud78o0dJW4VnOmxYERphUQApCRu5-kz7jZqIyaa3zw1p8SWCUw7W8bM6wKHBJToWkFAOFBERiuL6IdIUsYoVl3AUo01J-Md4pOxcov7LRp2SqwwoD8w2vJbQ5BG_PXIHLtOybqyeW"
              />
              <img 
                className="avatar" 
                alt="Student avatar 2" 
                src="https://lh3.googleusercontent.com/aida-public/AB6AXuB0jKP421Cf5OrGo03_IsppkR0BO0JCw8d5E3EvfEAPzZZx4cgTIvrQta08heanumIk_x62av__b-II_vvaVnF6ul8Ya5WuoYIHbWBICNthJsJjWc3AqzSNC3rvBwO59fGvfP6_WlFHJesUAcm5NBsUREuq0tjMDpCEA6WoMiaca0V1TJWHLQOqkT4KbaOunpzHflzuaqXRy7Vq0VObztsOiGU_1QKQ9LAhH_DV49QoTKmSBQecLRaBqDj6ZsATBUPlEPYvgor5kzTP"
              />
              <div className="avatar-more">{displayCount}</div>
            </div>
            <span className="avatar-note">Items successfully returned this semester.</span>
          </div>
        </div>
        
        <div className="hero-visual">
          <img 
            className="hero-img" 
            alt="Person's hands gently typing on a sleek laptop on a desk" 
            src="https://lh3.googleusercontent.com/aida-public/AB6AXuA-CJzSqcEqzSkbJsMSgWtGAECF7kC2yYLwB1GtBA4yiFbag8krQxGng0t7tCP__u1y2YfRJUMckGeY1mly_DTqFhuFly5e7u99xTaWnCqQJP6KeEsv9lT4CpO2JOZOZfcYyMCh7lDLi9rccaAcuS3PXMY6O8vikaYlObnEA9RAayi3beZjCAs-DLLOX7loZyxHjKGyBd0FvWkG8W_bKA-LUYgjI2LAVaA540QBt-uTnvRyXeFGZD6QN9_V7QW-fRisK4KSajARWqEV"
          />
          
          {/* Floating Glassmorphism Status Card */}
          <div className="glass-card">
            <div className="glass-header">
              <div className="glass-icon-wrapper">
                <span className="glass-icon">📱</span>
              </div>
              <div className="glass-title-group">
                <h4>{stats?.recent_item?.category || "iPhone 13 Pro"}</h4>
                <p className="truncate-text" title={stats?.recent_item?.public_description || "Library Wing B"}>
                  {stats?.recent_item?.public_description || "Library Wing B"}
                </p>
              </div>
              <span className="glass-badge">{stats?.recent_item?.custody_status ? "In Custody" : "Found"}</span>
            </div>
            <div className="glass-progress-bar">
              <div className="glass-progress-fill" style={{ width: stats?.recent_item ? "50%" : "75%" }}></div>
            </div>
            <p className="glass-note">
              {stats?.recent_item ? "Awaiting owner verification." : "Owner identified. Awaiting pickup."}
            </p>
          </div>
        </div>
      </section>

      <section id="how" className="section page-shell">
        <p className="eyebrow">How it works</p>
        <h2>Three careful steps. One clear chain of custody.</h2>
        <div className="three-grid">
          <article>
            <span className="step-number">01</span>
            <h3>Report privately</h3>
            <p>Share safe searchable details and keep unique proof behind a staff-only boundary.</p>
          </article>
          <article>
            <span className="step-number">02</span>
            <h3>Staff confirm custody</h3>
            <p>The item becomes a possible match only after a physical handover and staff scan.</p>
          </article>
          <article>
            <span className="step-number">03</span>
            <h3>Claim and verify</h3>
            <p>A possible match starts a review. Staff verify ownership and are the only people who can release it.</p>
          </article>
        </div>
      </section>

      <section className="safety-strip">
        <div className="page-shell safety-grid">
          <div>
            <p className="eyebrow light">Built around your safety</p>
            <h2>No private meetups. No exposed proof. No AI release button.</h2>
          </div>
          <ul>
            <li>✓ Contact flows through Campus Security</li>
            <li>✓ Public listings contain redacted fields only</li>
            <li>✓ Every state transition is logged to the audit trail</li>
          </ul>
        </div>
      </section>
    </>
  );
}
