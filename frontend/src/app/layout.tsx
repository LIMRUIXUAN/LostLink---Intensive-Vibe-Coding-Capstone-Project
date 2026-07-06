import type { Metadata } from "next";
import { Header } from "@/components/Header";
import "./globals.css";

export const metadata: Metadata = {
  title: "LostLink — Safe campus lost property recovery",
  description: "AI-assisted, human-controlled campus lost-and-found recovery.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" data-scroll-behavior="smooth">
      <body>
        <a className="skip-link" href="#main">Skip to content</a>
        <Header />
        <main id="main" className="app-main">{children}</main>
        <footer className="app-footer"><strong>LostLink Campus Systems</strong><span>AI assists. Campus staff control custody and release.</span></footer>
      </body>
    </html>
  );
}
