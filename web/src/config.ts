/**
 * Browser runtime configuration.
 *
 * Key resolution order:
 *   1. A key the visitor pastes into the settings dialog (kept in sessionStorage only,
 *      cleared when the tab closes, never sent anywhere except Google's API).
 *   2. VITE_GEMINI_API_KEY baked in at build time from the GitHub Actions secret.
 *   3. None: the app runs in extractive mode (no LLM), which still answers with citations.
 *
 * SECURITY: anything baked into a static bundle is public. Restrict the key in Google Cloud
 * to the Generative Language API and to your Pages HTTP referrer (see docs/deployment.md).
 */

export const USER_KEY_STORAGE = "pa.userGeminiKey";

export type KeySource = "visitor" | "demo" | "none";

export interface ResolvedKey {
  key: string | null;
  source: KeySource;
}

export function resolveKey(
  storage: Pick<Storage, "getItem"> | null,
  demoKey: string | undefined,
): ResolvedKey {
  const visitorKey = storage?.getItem(USER_KEY_STORAGE)?.trim();
  if (visitorKey) return { key: visitorKey, source: "visitor" };
  const baked = demoKey?.trim();
  if (baked) return { key: baked, source: "demo" };
  return { key: null, source: "none" };
}

export function appBaseUrl(): string {
  const base = import.meta.env.BASE_URL || "/";
  return base.endsWith("/") ? base : `${base}/`;
}

export const config = {
  demoKey: import.meta.env.VITE_GEMINI_API_KEY as string | undefined,
  model: (import.meta.env.VITE_GEMINI_MODEL as string | undefined) || "gemini-3.5-flash-lite",
  baseUrl: appBaseUrl(),
};
