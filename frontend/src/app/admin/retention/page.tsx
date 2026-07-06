import { StaffNav } from "@/components/StaffNav";
import { PageHeader, SurfaceCard } from "@/components/ui";

export default function AdminRetentionPage() { return <div className="dashboard-shell"><StaffNav /><div className="dashboard-main"><PageHeader eyebrow="Administrator" title="Retention policy" description="Expiry queues items for human review. It does not dispose of property automatically." /><SurfaceCard><h2>MVP defaults</h2><dl><dt>Low-risk</dt><dd>30 days from custody</dd><dt>Restricted</dt><dd>60 days from custody</dd><dt>Cash</dt><dd>90 days; campus finance decision required</dd></dl><p className="muted">Changes to retention policy must be auditable and effective-date aware before production use.</p></SurfaceCard></div></div>; }
