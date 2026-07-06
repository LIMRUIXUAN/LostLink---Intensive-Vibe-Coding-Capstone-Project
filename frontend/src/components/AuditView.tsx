"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { StaffNav } from "./StaffNav";

type Entry = { id: string; found_item_id: string; actor_id: string; actor_role: string; action: string; previous_state: string | null; new_state: string; timestamp: string; metadata: Record<string, unknown> };

export function AuditView() {
  const [entries, setEntries] = useState<Entry[]>([]); const [error, setError] = useState("");
  useEffect(() => { api<{ entries: Entry[] }>("/api/staff/audit-log", {}, "staff").then((data) => setEntries(data.entries)).catch((caught: Error) => setError(caught.message)); }, []);
  return <div className="dashboard-shell"><StaffNav /><div className="dashboard-main"><p className="eyebrow">Immutable operational record</p><h1>Audit log</h1><p className="muted">Newest first · timestamps include timezone · entries cannot be edited or deleted.</p>{error && <div className="alert error">{error}</div>}<div className="timeline">{entries.map((entry) => <article key={entry.id}><span className="timeline-dot" /><div><strong>{entry.action.replaceAll("_", " ")}</strong><p>{entry.previous_state ?? "Created"} → {entry.new_state}</p><small>{entry.actor_id} · {entry.actor_role} · {new Date(entry.timestamp).toLocaleString(undefined, { timeZoneName: "short" })}</small></div></article>)}</div></div></div>;
}
