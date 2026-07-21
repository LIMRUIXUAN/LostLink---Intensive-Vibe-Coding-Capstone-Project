import fs from "node:fs";
import path from "node:path";
import type { NextConfig } from "next";

function rootMapApiKey(): string | undefined {
  const existing = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY ?? process.env.GOOGLE_MAP_API_KEY;
  if (existing) return existing;

  try {
    const envPath = path.resolve(process.cwd(), "..", ".env");
    const match = fs.readFileSync(envPath, "utf8").match(/^GOOGLE_MAP_API_KEY\s*=\s*(.+)$/m);
    return match?.[1]?.trim().replace(/^['"]|['"]$/g, "") || undefined;
  } catch {
    return undefined;
  }
}

const nextConfig: NextConfig = {
  reactStrictMode: true,
  env: {
    // Google Maps browser keys are intentionally client-visible. Restrict this
    // key by HTTP referrer and API in Google Cloud, never use a server secret.
    NEXT_PUBLIC_GOOGLE_MAPS_API_KEY: rootMapApiKey(),
  },
};

export default nextConfig;
