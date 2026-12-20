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
export const USER_MODEL_STORAGE = "pa.userGeminiModel";

/** Models offered in the settings dialog. Limits are the free-tier RPM / RPD from our quota table. */
export const MODEL_OPTIONS: readonly { id: string; label: string }[] = [
  { id: "gemini-3.5-flash-lite", label: "Gemini 3.5 Flash-Lite (15 RPM, 500 RPD; default)" },
  { id: "gemini-3.1-flash-lite", label: "Gemini 3.1 Flash-Lite (15 RPM, 500 RPD)" },
  { id: "gemini-3.6-flash", label: "Gemini 3.6 Flash (5 RPM, 20 RPD; stronger answers)" },
  { id: "gemini-3.8-flash", label: "Gemini 3.8 Flash (5 RPM, 20 RPD; strongest)" },
];

const MODEL_ID = /^gemini-[a-z0-9][a-z0-9.-]{0,63}$/;

/** Visitor's model choice wins if it looks like a Gemini model id; otherwise the build default. */
export function resolveModel(
  storage: Pick<Storage, "getItem"> | null,
  buildDefault: string,
): string {
  const chosen = storage?.getItem(USER_MODEL_STORAGE)?.trim();
  return chosen && MODEL_ID.test(chosen) ? chosen : buildDefault;
}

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
