import { StaffNav } from "@/components/StaffNav";
import { Alert, PageHeader, SurfaceCard } from "@/components/ui";

export default function AdminStaffPage() { return <div className="dashboard-shell"><StaffNav /><div className="dashboard-main"><PageHeader eyebrow="Administrator" title="Staff and roles" description="Role visibility is helpful, but server-side authorization remains the permission boundary." /><Alert tone="info">The MVP uses mock roles. Production deployment must replace this screen with server-backed campus access management.</Alert><SurfaceCard><h2>Demo Main Desk</h2><p>staff · custody, evidence review, claim decision, one-time release</p><p>admin · staff management, retention policy, risk flags, audit export</p></SurfaceCard></div></div>; }
