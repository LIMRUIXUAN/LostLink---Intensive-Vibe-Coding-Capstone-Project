"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Alert, AppButton, Icon, PageHeader, Surface } from "@/components/ui";

type Consent = { id: string; platform: string; group_id: string; notice_version: string; approving_admin: string; activated_at: string | null; active: number };
const platforms = ["telegram", "whatsapp", "facebook", "instagram"];

export default function ConnectorsPage() {
  const [consents, setConsents] = useState<Consent[]>([]);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let mounted = true;
    api<Consent[]>("/api/admin/connectors/consents")
      .then((result) => { if (mounted) setConsents(result); })
      .catch((caught: Error) => { if (mounted) setMessage(caught.message); });
    return () => { mounted = false; };
  }, []);

  async function add(platform: string) {
    try {
      await api("/api/admin/connectors/consents", { method: "POST", body: JSON.stringify({ platform, group_id: `${platform}-test-group`, notice_version: "v1" }) });
      setMessage(`${platform} test consent recorded. Members must be notified before activation.`);
      const result = await api<Consent[]>("/api/admin/connectors/consents");
      setConsents(result);
    } catch (caught) { setMessage(caught instanceof Error ? caught.message : "Consent was not recorded."); }
  }

  return <div className="receipt"><PageHeader eyebrow="Administrator policy" title="Connector consent" description="Only school-approved assets and groups may activate external intake. Consent is required before any bot receives messages." />{message && <Alert tone="info">{message}</Alert>}<div className="connector-list">{platforms.map((platform) => { const consent = consents.find((item) => item.platform === platform); return <article className="connector-row" key={platform}><span className="connector-icon"><Icon name="link" /></span><div><strong>{platform}</strong><small>{consent?.group_id || "No approved test group"}</small></div><div><small>Consent notice</small><strong>{consent?.notice_version || "Not recorded"}</strong></div><div><small>Status</small><span className={`status ${consent?.active ? "status-success" : "status-warning"}`}>{consent?.active ? "Active" : "Blocked"}</span></div><AppButton variant="secondary" onClick={() => add(platform)}>{consent ? "Record again" : "Add consent"}</AppButton></article>; })}</div><Surface tone="yellow" className="connector-notices"><div><h2>What activation means</h2><p>The bot may receive messages only after the group explicitly adds it and members see the monitoring notice.</p></div><div><h2>What is not supported</h2><p>Private personal accounts and arbitrary private group scraping remain blocked. Use the official platform permissions only.</p></div></Surface></div>;
}
