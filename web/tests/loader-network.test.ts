import { describe, expect, it, vi } from "vitest";
import { IndexLoadError, loadManifest, loadPayerIndex } from "../src/core/index-loader";
import { extractiveAnswer, MAX_EXCERPT_CHARS } from "../src/core/extractive";
import { buildTestIndex } from "./fixtures";

const jsonResponse = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

describe("loadManifest", () => {
  it("fetches and validates the manifest under the base URL", async () => {
    const fetchFn = vi.fn(async (_url: string) => jsonResponse(200, { schemaVersion: 1, payers: [] }));
    const manifest = await loadManifest("/base/", fetchFn as unknown as typeof fetch);
    expect(manifest.payers).toEqual([]);
    expect(fetchFn.mock.calls[0]?.[0]).toBe("/base/data/manifest.json");
  });

  it("reports HTTP failures", async () => {
    const fetchFn = async () => new Response("nope", { status: 404 });
    await expect(loadManifest("/", fetchFn as unknown as typeof fetch)).rejects.toThrow(/HTTP 404/);
  });
});

describe("loadPayerIndex", () => {
  it("loads and validates a payer index", async () => {
    const index = buildTestIndex();
    const fetchFn = async () => jsonResponse(200, index);
    const loaded = await loadPayerIndex("/", "test.json", fetchFn as unknown as typeof fetch);
    expect(loaded.payerId).toBe("test");
  });

  it("refuses file names that could escape the data directory", async () => {
    const fetchFn = vi.fn();
    await expect(
      loadPayerIndex("/", "../secrets.json", fetchFn as unknown as typeof fetch),
    ).rejects.toBeInstanceOf(IndexLoadError);
    expect(fetchFn).not.toHaveBeenCalled();
  });

  it("reports HTTP failures and malformed bodies", async () => {
    await expect(
      loadPayerIndex("/", "a.json", (async () => new Response("", { status: 500 })) as unknown as typeof fetch),
    ).rejects.toThrow(/HTTP 500/);
    await expect(
      loadPayerIndex("/", "a.json", (async () => jsonResponse(200, { schemaVersion: 1 })) as unknown as typeof fetch),
    ).rejects.toThrow(IndexLoadError);
  });
});

describe("extractiveAnswer", () => {
  it("truncates long passages on a word boundary", () => {
    const index = buildTestIndex([
      {
        policyId: "P",
        title: "T",
        sectionPath: ["T"],
        text: "word ".repeat(400),
        sourceUrl: "",
      },
    ]);
    const hit = { chunk: { ...index.chunks[0]!, text: "word ".repeat(400) }, score: 1 };
    const out = extractiveAnswer([hit]);
    expect(out.length).toBeLessThan(MAX_EXCERPT_CHARS + 80);
    expect(out.endsWith("...")).toBe(true);
  });
});
