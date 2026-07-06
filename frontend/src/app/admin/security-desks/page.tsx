import { StaffNav } from "@/components/StaffNav";
import { Icon, PageHeader, SurfaceCard } from "@/components/ui";

export default function SecurityDesksPage() { return <div className="dashboard-shell"><StaffNav /><div className="dashboard-main"><PageHeader eyebrow="Administrator" title="Security desks" description="The MVP routes all handovers through one authorized desk." /><SurfaceCard><span className="status status-success"><Icon name="verified_user" filled />Active</span><h2>Campus Security · Main Desk</h2><p>Single-desk MVP. Multi-campus and multi-desk routing remain Phase 2 scope.</p></SurfaceCard></div></div>; }
