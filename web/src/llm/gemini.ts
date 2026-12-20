/**
 * Gemini REST client for the browser. Mirrors src/policy_assistant/llm/gemini.py.
 * The key is sent in the x-goog-api-key header; temperature/top_p/top_k are intentionally absent.
 */

import { LLMUnavailableError, type TextGenerator } from "../core/answer";

export const GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta";
const RETRYABLE = new Set([408, 429, 500, 502, 503, 504]);

export interface GeminiOptions {
  apiKey: string;
  model: string;
  timeoutMs?: number;
  maxAttempts?: number;
  maxOutputTokens?: number;
  fetchFn?: typeof fetch;
  sleep?: (ms: number) => Promise<void>;
}

const defaultSleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

export class GeminiClient implements TextGenerator {
  readonly name = "gemini";
  private readonly opts: Required<Omit<GeminiOptions, "apiKey" | "model">> & Pick<GeminiOptions, "apiKey" | "model">;

  constructor(options: GeminiOptions) {
    if (!options.apiKey) throw new Error("apiKey is required");
    this.opts = {
      timeoutMs: 20_000,
      maxAttempts: 3,
      maxOutputTokens: 1024,
      fetchFn: fetch,
      sleep: defaultSleep,
      ...options,
    };
  }

  async generate(system: string, user: string): Promise<string> {
    const url = `${GEMINI_API_BASE}/models/${encodeURIComponent(this.opts.model)}:generateContent`;
    const body = JSON.stringify({
      systemInstruction: { parts: [{ text: system }] },
      contents: [{ role: "user", parts: [{ text: user }] }],
      generationConfig: { maxOutputTokens: this.opts.maxOutputTokens },
    });

    let lastError: LLMUnavailableError | null = null;
    for (let attempt = 1; attempt <= this.opts.maxAttempts; attempt++) {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), this.opts.timeoutMs);
      try {
        const response = await this.opts.fetchFn(url, {
          method: "POST",
          headers: {
            "content-type": "application/json",
            "x-goog-api-key": this.opts.apiKey,
          },
          body,
          signal: controller.signal,
        });
        if (response.ok) {
          return extractText(await response.json());
        }
        const retryable = RETRYABLE.has(response.status);
        lastError = new LLMUnavailableError(`HTTP ${response.status}`, retryable);
        if (!retryable) throw lastError;
      } catch (err) {
        if (err instanceof LLMUnavailableError) {
          if (!err.retryable) throw err;
          lastError = err;
        } else {
          lastError = new LLMUnavailableError(
            err instanceof DOMException && err.name === "AbortError"
              ? "request timed out"
              : "network error",
            true,
          );
        }
      } finally {
        clearTimeout(timer);
      }
      if (attempt < this.opts.maxAttempts) {
        await this.opts.sleep(500 * 2 ** (attempt - 1));
      }
    }
    throw lastError ?? new LLMUnavailableError("unknown failure", true);
  }
}

export function extractText(body: unknown): string {
  const parts = (body as { candidates?: { content?: { parts?: { text?: string }[] } }[] })
    ?.candidates?.[0]?.content?.parts;
  const text = (parts ?? []).map((p) => p.text ?? "").join("").trim();
  if (!text) {
    // Safety blocks and empty candidates arrive as HTTP 200 without text.
    throw new LLMUnavailableError("the model returned no usable text", false);
  }
  return text;
}
