const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type DemoRole = "finder" | "owner" | "staff" | "admin";

export async function api<T>(path: string, init: RequestInit = {}, role: DemoRole = "owner"): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      "X-User-Id": `demo-${role}`,
      "X-User-Role": role,
      ...init.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? "We couldn't verify this right now. No status change was created.");
  }
  return response.json() as Promise<T>;
}
