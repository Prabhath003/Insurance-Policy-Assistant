import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { search } from "../src/core/bm25";
import { validateIndex } from "../src/core/index-loader";
import { buildTestIndex } from "./fixtures";

const golden = JSON.parse(
  readFileSync(resolve(__dirname, "../../tests/fixtures/bm25_golden.json"), "utf8"),
) as {
  index: unknown;
  queries: { query: string; results: { id: string; score: number }[] }[];
};

describe("BM25 parity with Python (golden fixture)", () => {
  const index = validateIndex(golden.index);
  it.each(golden.queries.map((q) => [q.query, q.results] as const))(
    "ranks %j exactly as Python does",
    (query, expected) => {
      const hits = search(index, query, 5);
      expect(hits.map((h) => h.chunk.id)).toEqual(expected.map((e) => e.id));
      hits.forEach((h, i) => expect(h.score).toBeCloseTo(expected[i]!.score, 5));
    },
  );
});

describe("search edge cases", () => {
  const index = buildTestIndex();

  it("ranks the matching section first", () => {
    const [top] = search(index, "visits per year");
    expect(top?.chunk.sectionPath.at(-1)).toBe("Visit limits");
  });

  it("returns nothing for empty or stopword-only queries", () => {
    expect(search(index, "")).toEqual([]);
    expect(search(index, "the and of")).toEqual([]);
  });

  it("returns nothing for unknown terms", () => {
    expect(search(index, "xylophone quasar")).toEqual([]);
  });

  it("rejects an invalid topK", () => {
    expect(() => search(index, "visits", 0)).toThrow(RangeError);
  });

  it("refuses an index with a different tokenizer version", () => {
    expect(() => search({ ...index, tokenizerVersion: "v9" }, "visits")).toThrow(/tokenizer/);
  });
});
