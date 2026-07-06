const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type DemoRole = "finder" | "owner" | "staff" | "admin";

function demoHeaders(role: DemoRole): Record<string, string> {
  return {
    "X-User-Id": `demo-${role}`,
    "X-User-Role": role,
  };
}

export async function api<T>(path: string, init: RequestInit = {}, role: DemoRole = "owner"): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      ...demoHeaders(role),
      ...init.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? "We couldn't verify this right now. No status change was created.");
  }
  return response.json() as Promise<T>;
}

export async function apiForm<T>(path: string, formData: FormData, role: DemoRole): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    method: "POST",
    cache: "no-store",
    body: formData,
    headers: demoHeaders(role),
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? "We couldn't upload this private image.");
  }
  return response.json() as Promise<T>;
}
export async function apiBlob(path: string, role: DemoRole): Promise<Blob> {
  const response = await fetch(`${API_URL}${path}`, {
    cache: "no-store",
    headers: demoHeaders(role),
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? "We couldn't load this private attachment.");
  }
  return response.blob();
}