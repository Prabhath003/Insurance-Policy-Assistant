/** Loads and validates the manifest and per-payer indexes. Fails loudly on malformed data. */

import { SUPPORTED_SCHEMA_VERSION, type Manifest, type PayerIndex } from "./types";

export class IndexLoadError extends Error {}

export function validateIndex(raw: unknown): PayerIndex {
  const r = raw as Partial<PayerIndex> | null;
  if (!r || typeof r !== "object") throw new IndexLoadError("index is not an object");
  if (r.schemaVersion !== SUPPORTED_SCHEMA_VERSION) {
    throw new IndexLoadError(`unsupported index schemaVersion ${String(r.schemaVersion)}`);
  }
  if (!Array.isArray(r.chunks) || !Array.isArray(r.chunkLengths)) {
    throw new IndexLoadError("index is missing chunks");
  }
  if (r.chunks.length !== r.chunkLengths.length) {
    throw new IndexLoadError("chunks and chunkLengths differ in length");
  }
  if (typeof r.postings !== "object" || r.postings === null) {
    throw new IndexLoadError("index is missing postings");
  }
  for (const key of ["payerId", "payerName", "disclaimer", "tokenizerVersion"] as const) {
    if (typeof r[key] !== "string") throw new IndexLoadError(`index field ${key} must be a string`);
  }
  return r as PayerIndex;
}

export function validateManifest(raw: unknown): Manifest {
  const r = raw as Partial<Manifest> | null;
  if (!r || r.schemaVersion !== SUPPORTED_SCHEMA_VERSION || !Array.isArray(r.payers)) {
    throw new IndexLoadError("manifest is invalid");
  }
  return r as Manifest;
}

export async function loadManifest(baseUrl: string, fetchFn: typeof fetch = fetch): Promise<Manifest> {
  const response = await fetchFn(`${baseUrl}data/manifest.json`, { cache: "no-cache" });
  if (!response.ok) throw new IndexLoadError(`manifest request failed (HTTP ${response.status})`);
  return validateManifest(await response.json());
}

export async function loadPayerIndex(
  baseUrl: string,
  file: string,
  fetchFn: typeof fetch = fetch,
): Promise<PayerIndex> {
  if (!/^[a-z0-9-]+\.json$/.test(file)) throw new IndexLoadError(`refusing index path ${file}`);
  const response = await fetchFn(`${baseUrl}data/${file}`, { cache: "no-cache" });
  if (!response.ok) throw new IndexLoadError(`index request failed (HTTP ${response.status})`);
  return validateIndex(await response.json());
}
