"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Icon } from "./ui";
import { loginUrl } from "@/lib/api";

const navigation = [{ href: "/#how-it-works", label: "How it works" }, { href: "/reports", label: "Track a report" }, { href: "/emergency", label: "Safety" }, { href: "/#help", label: "Help" }];
const mobileNavigation = [{ href: "/", label: "Home", icon: "home" }, { href: "/lost/new", label: "I lost", icon: "search" }, { href: "/found/new", label: "I found", icon: "package" }, { href: "/reports", label: "Reports", icon: "assignment" }];

export function Header() { const pathname = usePathname(); const reportFlow = pathname === "/lost/new" || pathname === "/found/new"; return <><header className={`site-header ${reportFlow ? "site-header-report" : ""}`}><div className="site-header-inner">{reportFlow && <Link className="mobile-back" href="/" aria-label="Back to home"><Icon name="arrow_back" size={21} /></Link>}<Link className="brand" href="/" aria-label="LostLink home"><span className="brand-mark"><Icon name="link" size={23} /></span><span>LostLink</span></Link><nav className="desktop-nav" aria-label="Primary navigation">{navigation.map((item) => <Link key={item.href} href={item.href}>{item.label}</Link>)}</nav><div className="header-actions"><span className="language">EN</span><a className="button button-primary" href={loginUrl(pathname)}><Icon name="person" size={17} />Sign in</a></div><div className="mobile-header-actions"><a href={loginUrl(pathname)} aria-label="Sign in"><Icon name="person" size={20} /></a></div></div></header><nav className="mobile-bottom-nav" aria-label="Mobile navigation">{mobileNavigation.map((item) => <Link key={item.href} className={pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href)) ? "active" : ""} href={item.href}><Icon name={item.icon} size={19} /><span>{item.label}</span></Link>)}</nav></>; }
