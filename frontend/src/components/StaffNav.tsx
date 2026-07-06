"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Icon } from "./ui";

export function StaffNav() {
  const pathname = usePathname();
  
  const linkClass = (href: string) => {
    return pathname === href ? "active" : "";
  };

  const operations = [
    ["/staff", "dashboard", "Overview"],
    ["/staff/handovers", "pending_actions", "Pending handovers"],
    ["/staff/custody/confirm", "qr_code_scanner", "Confirm custody"],
    ["/staff/inventory", "inventory_2", "Items in custody"],
    ["/staff/claims", "assignment_turned_in", "Claims queue"],
    ["/staff/escalations", "emergency_home", "Escalations"],
    ["/staff/retention", "event_repeat", "Retention queue"],
    ["/staff/audit", "history_edu", "Audit log"],
  ] as const;

  const admin = [
    ["/admin/risk-flags", "flag", "Risk flags"],
    ["/admin/staff", "admin_panel_settings", "Staff and roles"],
    ["/admin/retention", "policy", "Retention policy"],
    ["/admin/security-desks", "location_on", "Security desks"],
  ] as const;

  return (
    <aside className="staff-nav">
      <div className="staff-nav-brand">
        <strong>Staff Portal</strong>
        <span>Campus Security · Main Desk</span>
      </div>
      <div>
      <h2>Operations</h2>
      <nav>
        {operations.map(([href, icon, label]) => <Link key={href} href={href} className={linkClass(href)}><Icon name={icon} />{label}</Link>)}
      </nav>
      </div>
      <div>
      <h2>Administration</h2>
      <nav>
        {admin.map(([href, icon, label]) => <Link key={href} href={href} className={linkClass(href)}><Icon name={icon} />{label}</Link>)}
      </nav>
      </div>
    </aside>
  );
}
