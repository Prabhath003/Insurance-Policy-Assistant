import { describe, expect, it } from "vitest";
import { resolveKey, USER_KEY_STORAGE } from "../src/config";
import { IndexLoadError, validateIndex, validateManifest } from "../src/core/index-loader";
import { safeHttpUrl } from "../src/ui/dom";
import { buildTestIndex } from "./fixtures";

const storage = (value?: string) => ({ getItem: (k: string) => (k === USER_KEY_STORAGE ? value ?? null : null) });

describe("resolveKey precedence", () => {
  it("prefers the visitor's own key over the demo key", () => {
    expect(resolveKey(storage(" mine "), "demo")).toEqual({ key: "mine", source: "visitor" });
  });
  it("falls back to the baked demo key", () => {
    expect(resolveKey(storage(""), " demo ")).toEqual({ key: "demo", source: "demo" });
  });
  it("returns none when no key is available", () => {
    expect(resolveKey(null, "")).toEqual({ key: null, source: "none" });
    expect(resolveKey(storage(), undefined).source).toBe("none");
  });
});

describe("index validation", () => {
  it("accepts a well-formed index", () => {
    expect(validateIndex(buildTestIndex()).payerId).toBe("test");
  });
  it("rejects a wrong schema version", () => {
    expect(() => validateIndex({ ...buildTestIndex(), schemaVersion: 2 })).toThrow(IndexLoadError);
  });
  it("rejects mismatched chunk metadata", () => {
    const bad = { ...buildTestIndex(), chunkLengths: [1] };
    expect(() => validateIndex(bad)).toThrow(/differ in length/);
  });
  it("rejects a non-object", () => {
    expect(() => validateIndex(null)).toThrow(IndexLoadError);
  });
  it("validates the manifest", () => {
    expect(validateManifest({ schemaVersion: 1, payers: [] }).payers).toEqual([]);
    expect(() => validateManifest({ schemaVersion: 1 })).toThrow(IndexLoadError);
  });
});

describe("safeHttpUrl", () => {
  it("allows http and https only", () => {
    expect(safeHttpUrl("https://example.com/a")).toBe("https://example.com/a");
    expect(safeHttpUrl("http://example.com/")).toBe("http://example.com/");
    expect(safeHttpUrl("javascript:alert(1)")).toBeNull();
    expect(safeHttpUrl("data:text/html,x")).toBeNull();
    expect(safeHttpUrl("not a url")).toBeNull();
  });
});
