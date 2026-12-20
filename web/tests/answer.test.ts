import { describe, expect, it } from "vitest";
import { answerQuestion, LLMUnavailableError, MAX_QUESTION_CHARS, type TextGenerator } from "../src/core/answer";
import { SYSTEM_PROMPT } from "../src/core/prompt";
import { buildTestIndex } from "./fixtures";

class FakeLLM implements TextGenerator {
  readonly name = "fake";
  calls: [string, string][] = [];
  constructor(private readonly reply = "Answer [S1]", private readonly error?: Error) {}
  async generate(system: string, user: string): Promise<string> {
    this.calls.push([system, user]);
    if (this.error) throw this.error;
    return this.reply;
  }
}

const index = buildTestIndex();

describe("answerQuestion edge cases", () => {
  it("rejects empty questions", async () => {
    const r = await answerQuestion(index, "   ");
    expect(r.status).toBe("empty_question");
    expect(r.citations).toEqual([]);
  });

  it("rejects overly long questions", async () => {
    const r = await answerQuestion(index, "visits ".repeat(MAX_QUESTION_CHARS / 3));
    expect(r.status).toBe("question_too_long");
  });

  it("returns no_match without calling the model", async () => {
    const llm = new FakeLLM();
    const r = await answerQuestion(index, "weather in paris tomorrow", llm);
    expect(r.status).toBe("no_match");
    expect(llm.calls).toHaveLength(0);
    expect(r.disclaimer).toBe("TEST DISCLAIMER");
  });

  it("answers with the model using numbered sources and the fixed system prompt", async () => {
    const llm = new FakeLLM();
    const r = await answerQuestion(index, "how many visits per year", llm);
    expect(r.status).toBe("answered");
    expect(r.answer).toBe("Answer [S1]");
    const [system, user] = llm.calls[0]!;
    expect(system).toBe(SYSTEM_PROMPT);
    expect(user).toContain("[S1]");
    expect(user).toContain("<question>");
  });

  it("degrades to extractive passages when the model fails", async () => {
    const llm = new FakeLLM("", new LLMUnavailableError("HTTP 500", true));
    const r = await answerQuestion(index, "how many visits per year", llm);
    expect(r.status).toBe("extractive");
    expect(r.citations.length).toBeGreaterThan(0);
    expect(r.warnings.some((w) => w.includes("unavailable"))).toBe(true);
  });

  it("uses extractive mode when no model is configured", async () => {
    const r = await answerQuestion(index, "maintenance therapy");
    expect(r.status).toBe("extractive");
    expect(r.answer).toContain("[S1]");
  });

  it("maps citation indices to search order", async () => {
    const r = await answerQuestion(index, "visits maintenance therapy");
    expect(r.citations.map((c) => c.index)).toEqual(r.citations.map((_, i) => i + 1));
  });
});
