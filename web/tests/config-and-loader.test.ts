import { describe, expect, it } from "vitest";
import { MODEL_OPTIONS, resolveKey, resolveModel, USER_KEY_STORAGE, USER_MODEL_STORAGE } from "../src/config";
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

describe("resolveModel", () => {
  const store = (model?: string) => ({ getItem: (k: string) => (k === USER_MODEL_STORAGE ? model ?? null : null) });
  it("uses the visitor's valid choice over the build default", () => {
    expect(resolveModel(store("gemini-3.8-flash"), "gemini-3.5-flash-lite")).toBe("gemini-3.8-flash");
  });
  it("falls back to the build default when nothing is stored", () => {
    expect(resolveModel(store(), "gemini-3.5-flash-lite")).toBe("gemini-3.5-flash-lite");
    expect(resolveModel(null, "x-default")).toBe("x-default");
  });
  it("rejects values that are not Gemini model ids", () => {
    expect(resolveModel(store("../../etc"), "d")).toBe("d");
    expect(resolveModel(store("https://evil.example"), "d")).toBe("d");
  });
  it("offers the default model in the options list", () => {
    expect(MODEL_OPTIONS.some((m) => m.id === "gemini-3.5-flash-lite")).toBe(true);
  });
});
