import Link from "next/link";
import { EmptyState, PageHeader } from "@/components/ui";

export default function NotificationsPage() { return <div className="receipt"><PageHeader eyebrow="Status-only updates" title="Notifications" description="LostLink notifications contain status changes only. They never disclose finder or owner contact details." /><EmptyState icon="notifications" title="No new notifications"><Link className="button secondary" href="/reports">View my reports</Link></EmptyState></div>; }
