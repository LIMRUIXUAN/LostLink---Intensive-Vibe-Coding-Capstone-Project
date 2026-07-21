import { api } from "./api";

test("formats structured validation errors instead of rendering object text", async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = jest.fn().mockResolvedValue({
    ok: false,
    json: async () => ({ detail: [{ loc: ["body", "lost_time_end"], msg: "Field required" }] }),
  }) as unknown as typeof fetch;

  try {
    await expect(api("/api/lost-reports", { method: "GET" })).rejects.toThrow("lost_time_end: Field required");
  } finally {
    globalThis.fetch = originalFetch;
  }
});
