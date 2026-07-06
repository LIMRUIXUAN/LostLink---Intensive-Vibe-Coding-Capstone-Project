import Link from "next/link";

export function StaffNav() {
  return <aside className="staff-nav"><h2>Operations</h2><nav><Link href="/staff">Overview</Link><Link href="/staff/handovers">Pending handovers</Link><Link href="/staff/custody/confirm">Confirm custody</Link><Link href="/staff/inventory">Items in custody</Link><Link href="/staff/claims">Claims queue</Link><Link href="/staff/escalations">Escalations</Link><Link href="/staff/retention">Retention queue</Link><Link href="/staff/audit">Audit log</Link></nav><h2>Administration</h2><nav><Link href="/admin/risk-flags">Risk flags</Link><Link href="/admin/staff">Staff and roles</Link><Link href="/admin/retention">Retention policy</Link><Link href="/admin/security-desks">Security desks</Link></nav></aside>;
}
