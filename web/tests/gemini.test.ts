import { describe, expect, it, vi } from "vitest";
import { LLMUnavailableError } from "../src/core/answer";
import { extractText, GeminiClient } from "../src/llm/gemini";

const OK = { candidates: [{ content: { parts: [{ text: "Hello [S1]" }] } }] };
const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

function client(responses: (() => Response | Promise<Response>)[], maxAttempts = 3) {
  const calls: { url: string; init: RequestInit }[] = [];
  const sleep = vi.fn(async () => {});
  const fetchFn = vi.fn(async (url: string | URL | Request, init?: RequestInit) => {
    calls.push({ url: String(url), init: init ?? {} });
    const next = responses.shift();
    if (!next) throw new Error("no more scripted responses");
    return next();
  }) as unknown as typeof fetch;
  const gemini = new GeminiClient({ apiKey: "KEY", model: "m-test", fetchFn, sleep, maxAttempts });
  return { gemini, calls, sleep };
}

describe("GeminiClient", () => {
  it("sends the key in a header, never in the URL, and omits sampling parameters", async () => {
    const { gemini, calls } = client([() => json(200, OK)]);
    await expect(gemini.generate("sys", "usr")).resolves.toBe("Hello [S1]");
    expect(calls[0]!.url).not.toContain("key=");
    const headers = calls[0]!.init.headers as Record<string, string>;
    expect(headers["x-goog-api-key"]).toBe("KEY");
    expect(String(calls[0]!.init.body)).not.toContain("temperature");
  });

  it("retries transient failures with backoff", async () => {
    const { gemini, sleep } = client([() => json(429, {}), () => json(503, {}), () => json(200, OK)]);
    await expect(gemini.generate("s", "u")).resolves.toBe("Hello [S1]");
    expect(sleep).toHaveBeenCalledTimes(2);
  });

  it("does not retry client errors", async () => {
    const { gemini, calls, sleep } = client([() => json(400, { error: "bad" })]);
    await expect(gemini.generate("s", "u")).rejects.toMatchObject({ retryable: false });
    expect(calls).toHaveLength(1);
    expect(sleep).not.toHaveBeenCalled();
  });

  it("reports exhausted retries as retryable", async () => {
    const { gemini } = client([() => json(500, {}), () => json(500, {})], 2);
    await expect(gemini.generate("s", "u")).rejects.toBeInstanceOf(LLMUnavailableError);
  });

  it("treats a network failure as retryable", async () => {
    const { gemini } = client([() => Promise.reject(new TypeError("fetch failed"))], 1);
    await expect(gemini.generate("s", "u")).rejects.toMatchObject({ retryable: true });
  });

  it("requires an API key", () => {
    expect(() => new GeminiClient({ apiKey: "", model: "m" })).toThrow();
  });
});

describe("extractText", () => {
  it("joins parts and trims", () => {
    expect(extractText(OK)).toBe("Hello [S1]");
  });

  it("rejects safety-blocked or empty candidates", () => {
    expect(() => extractText({ candidates: [] })).toThrow(/no usable text/);
    expect(() => extractText({ candidates: [{ content: { parts: [{ text: "  " }] } }] })).toThrow();
  });
});
