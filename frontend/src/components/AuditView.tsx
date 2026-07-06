"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { StaffNav } from "./StaffNav";
import { Alert, PageHeader } from "./ui";

type Entry = { id: string; found_item_id: string; actor_id: string; actor_role: string; action: string; previous_state: string | null; new_state: string; timestamp: string; metadata: Record<string, unknown> };

export function AuditView() {
  const [entries, setEntries] = useState<Entry[]>([]); const [error, setError] = useState("");
  useEffect(() => { api<{ entries: Entry[] }>("/api/staff/audit-log", {}, "staff").then((data) => setEntries(data.entries)).catch((caught: Error) => setError(caught.message)); }, []);
  return <div className="dashboard-shell"><StaffNav /><div className="dashboard-main"><PageHeader eyebrow="Immutable operational record" title="Audit log" description="Newest first. Timestamps include timezone. Entries cannot be edited or deleted." />{error && <Alert tone="error">{error}</Alert>}<div className="timeline">{entries.map((entry) => <article key={entry.id}><span className="timeline-dot" /><div><strong>{entry.action.replaceAll("_", " ")}</strong><p>{entry.previous_state ?? "Created"} → {entry.new_state}</p><small>{entry.actor_id} · {entry.actor_role} · {new Date(entry.timestamp).toLocaleString(undefined, { timeZoneName: "short" })}</small></div></article>)}</div></div></div>;
}
