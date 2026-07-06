"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { AppLink, Icon } from "./ui";

export function Header() {
  const pathname = usePathname();
  if (pathname.startsWith("/staff") || pathname.startsWith("/admin")) {
    return null;
  }

  const isActive = (href: string) => pathname === href || (href !== "/" && pathname.startsWith(href));

  return (
    <header className="site-header">
      <div className="site-header-inner">
        <Link href="/" className="brand" aria-label="LostLink home">
          <span className="brand-mark"><Icon name="inventory_2" filled /></span>
          LostLink
        </Link>
        <nav aria-label="Primary navigation">
          <Link className={isActive("/") ? "active" : ""} href="/">Home</Link>
          <Link className={isActive("/found") ? "active" : ""} href="/found/new">Report found item</Link>
          <Link className={isActive("/lost") ? "active" : ""} href="/lost/new">Report lost item</Link>
          <Link className={isActive("/reports") ? "active" : ""} href="/reports">Track</Link>
          <Link className={isActive("/emergency") ? "active" : ""} href="/emergency">Emergency</Link>
        </nav>
        <div className="header-actions">
          <span className="language-toggle" aria-label="Language">EN / BM</span>
          <AppLink href="/role" variant="secondary" icon="login">Sign in</AppLink>
        </div>
      </div>
      <nav className="mobile-bottom-nav" aria-label="Mobile primary navigation">
        <Link className={isActive("/") ? "active" : ""} href="/"><Icon name="home" /><span>Home</span></Link>
        <Link className={isActive("/lost") ? "active" : ""} href="/lost/new"><Icon name="search" /><span>Lost</span></Link>
        <Link className={isActive("/found") ? "active" : ""} href="/found/new"><Icon name="add_circle" /><span>Found</span></Link>
        <Link className={isActive("/reports") ? "active" : ""} href="/reports"><Icon name="assignment" /><span>Track</span></Link>
        <Link className={isActive("/role") ? "active" : ""} href="/role"><Icon name="person" /><span>Profile</span></Link>
      </nav>
    </header>
  );
}
