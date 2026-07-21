export const API_ORIGIN = process.env.NEXT_PUBLIC_API_ORIGIN || "http://127.0.0.1:8000";

type Session = { id: string; role: "member" | "staff" | "admin"; csrf_token: string; expires_at: string };
let cachedSession: Session | null = null;

function formatApiError(detail: unknown): string {
  const fallback = "LostLink could not complete that step safely.";
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const messages = detail.map((entry) => {
      if (typeof entry === "string") return entry;
      if (!entry || typeof entry !== "object") return "The submitted value is invalid.";
      const record = entry as { loc?: unknown; msg?: unknown };
      const message = typeof record.msg === "string" ? record.msg : "The submitted value is invalid.";
      const location = Array.isArray(record.loc) ? record.loc.filter((part) => part !== "body").join(" → ") : "";
      return location ? `${location}: ${message}` : message;
    }).filter(Boolean);
    if (messages.length) return messages.join(" ");
  }
  if (detail && typeof detail === "object") {
    const record = detail as { message?: unknown; msg?: unknown };
    if (typeof record.message === "string" && record.message.trim()) return record.message;
    if (typeof record.msg === "string" && record.msg.trim()) return record.msg;
  }
  return fallback;
}

export async function currentSession(refresh = false): Promise<Session | null> {
  if (cachedSession && !refresh) return cachedSession;
  const response = await fetch(`${API_ORIGIN}/api/auth/me`, { credentials: "include", cache: "no-store" });
  if (!response.ok) return null;
  cachedSession = await response.json() as Session;
  return cachedSession;
}

export function loginUrl(returnTo = "/"): string {
  return `${API_ORIGIN}/api/auth/login?return_to=${encodeURIComponent(returnTo)}`;
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const method = (init.method || "GET").toUpperCase();
  const mutating = ["POST", "PUT", "PATCH", "DELETE"].includes(method) && !path.startsWith("/api/webhooks/");
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  // The OIDC callback is provider-initiated and login creates its own transaction,
  // but logout is a session mutation and must carry the session-bound CSRF token.
  if (mutating && path !== "/api/auth/login" && path !== "/api/auth/callback") {
    const session = await currentSession();
    if (!session) throw new Error("Sign in with your school account to continue.");
    headers.set("X-CSRF-Token", session.csrf_token);
  }
  const response = await fetch(`${API_ORIGIN}${path}`, { ...init, headers, credentials: "include" });
  if (response.status === 204) return undefined as T;
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(formatApiError(body.detail));
  return body as T;
}
