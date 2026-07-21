import type { Metadata } from "next";
import { Header } from "@/components/Header";
import "./globals.css";

export const metadata: Metadata = { title: "LostLink | Safe campus lost and found", description: "Campus lost and found through safe, staff-confirmed custody." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body><a className="skip-link" href="#main">Skip to content</a><Header /><main id="main" className="app-main">{children}</main><footer className="app-footer"><strong>LostLink</strong><span>AI assists. Campus staff control custody and release.</span><span>21 July 2026</span></footer></body></html>; }
