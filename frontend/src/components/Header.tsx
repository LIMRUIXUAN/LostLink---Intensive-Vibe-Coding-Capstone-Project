"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function Header() {
  const pathname = usePathname();
  if (pathname.startsWith("/staff") || pathname.startsWith("/admin")) {
    return <header className="site-header staff-header"><Link href="/staff" className="brand"><span aria-hidden>⌁</span> LostLink Staff</Link><div><strong>Campus Security · Main Desk</strong> <span className="status status-info">Demo staff</span></div></header>;
  }
  return (
    <header className="site-header">
      <Link href="/" className="brand" aria-label="LostLink home"><span aria-hidden>⌁</span> LostLink</Link>
      <nav aria-label="Primary navigation">
        <Link href="/#how">How it works</Link>
        <Link href="/reports">Track report or claim</Link>
        <Link href="/emergency">Emergency directory</Link>
        <Link href="/role">Sign in</Link>
        <span className="language" aria-label="Language">EN / BM</span>
      </nav>
    </header>
  );
}
