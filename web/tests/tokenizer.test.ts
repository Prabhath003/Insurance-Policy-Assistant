import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { TOKENIZER_VERSION, tokenize } from "../src/core/tokenizer";

const fixture = JSON.parse(
  readFileSync(resolve(__dirname, "../../tests/fixtures/tokenizer_cases.json"), "utf8"),
) as { tokenizerVersion: string; cases: { input: string; tokens: string[] }[] };

describe("tokenizer parity with Python", () => {
  it("uses the same tokenizer version as the fixture", () => {
    expect(fixture.tokenizerVersion).toBe(TOKENIZER_VERSION);
  });

  it.each(fixture.cases.map((c) => [c.input, c.tokens] as const))(
    "tokenizes %j like the Python implementation",
    (input, tokens) => {
      expect(tokenize(input)).toEqual(tokens);
    },
  );
});
