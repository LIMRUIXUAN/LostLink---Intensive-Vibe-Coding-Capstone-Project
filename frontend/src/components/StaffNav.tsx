"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function StaffNav() {
  const pathname = usePathname();
  
  const linkClass = (href: string) => {
    return pathname === href ? "active" : "";
  };

  return (
    <aside className="staff-nav">
      <h2>Operations</h2>
      <nav>
        <Link href="/staff" className={linkClass("/staff")}>Overview</Link>
        <Link href="/staff/handovers" className={linkClass("/staff/handovers")}>Pending handovers</Link>
        <Link href="/staff/custody/confirm" className={linkClass("/staff/custody/confirm")}>Confirm custody</Link>
        <Link href="/staff/inventory" className={linkClass("/staff/inventory")}>Items in custody</Link>
        <Link href="/staff/claims" className={linkClass("/staff/claims")}>Claims queue</Link>
        <Link href="/staff/escalations" className={linkClass("/staff/escalations")}>Escalations</Link>
        <Link href="/staff/retention" className={linkClass("/staff/retention")}>Retention queue</Link>
        <Link href="/staff/audit" className={linkClass("/staff/audit")}>Audit log</Link>
      </nav>
      <h2>Administration</h2>
      <nav>
        <Link href="/admin/risk-flags" className={linkClass("/admin/risk-flags")}>Risk flags</Link>
        <Link href="/admin/staff" className={linkClass("/admin/staff")}>Staff and roles</Link>
        <Link href="/admin/retention" className={linkClass("/admin/retention")}>Retention policy</Link>
        <Link href="/admin/security-desks" className={linkClass("/admin/security-desks")}>Security desks</Link>
      </nav>
    </aside>
  );
}
