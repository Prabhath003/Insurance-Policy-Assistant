/**
 * Answer pipeline. Mirrors src/policy_assistant/rag/answer.py: every question ends in exactly
 * one status, and edge cases are results, never thrown errors or invented text.
 */

import { extractiveAnswer } from "./extractive";
import { search } from "./bm25";
import { buildUserPrompt, SYSTEM_PROMPT } from "./prompt";
import type { PayerIndex, SearchHit } from "./types";

export const MAX_QUESTION_CHARS = 500;
// Below this BM25 score a hit is treated as noise (ubiquitous terms have IDF near 0).
// Mirrors src/policy_assistant/rag/answer.py; tune both together.
export const MIN_SCORE = 0.5;

export type AnswerStatus =
  | "answered"
  | "extractive"
  | "no_match"
  | "empty_question"
  | "question_too_long";

export interface Citation {
  index: number;
  policyId: string;
  title: string;
  section: string;
  sourceUrl: string;
  snippet: string;
}

export interface AnswerResult {
  status: AnswerStatus;
  answer: string;
  citations: Citation[];
  warnings: string[];
  disclaimer: string;
}

/** Minimal LLM contract the UI depends on. Implemented by the Gemini client. */
export interface TextGenerator {
  readonly name: string;
  generate(system: string, user: string): Promise<string>;
}

export class LLMUnavailableError extends Error {
  constructor(
    message: string,
    readonly retryable: boolean,
  ) {
    super(message);
    this.name = "LLMUnavailableError";
  }
}

function citationsFor(hits: SearchHit[]): Citation[] {
  return hits.map((hit, i) => ({
    index: i + 1,
    policyId: hit.chunk.policyId,
    title: hit.chunk.title,
    section: hit.chunk.sectionPath.join(" > "),
    sourceUrl: hit.chunk.sourceUrl,
    snippet: hit.chunk.text.slice(0, 300),
  }));
}

export async function answerQuestion(
  index: PayerIndex,
  question: string,
  llm: TextGenerator | null = null,
  topK = 4,
): Promise<AnswerResult> {
  const q = (question ?? "").trim();
  const base = { citations: [], warnings: [], disclaimer: index.disclaimer };
  if (!q) {
    return { ...base, status: "empty_question", answer: "Please enter a question." };
  }
  if (q.length > MAX_QUESTION_CHARS) {
    return {
      ...base,
      status: "question_too_long",
      answer: `Please keep questions under ${MAX_QUESTION_CHARS} characters.`,
    };
  }

  const hits = search(index, q, topK).filter((h) => h.score >= MIN_SCORE);
  if (hits.length === 0) {
    return {
      ...base,
      status: "no_match",
      answer:
        "I could not find this in the loaded policies. Try rephrasing with the procedure, " +
        "drug, or policy name, or check the official payer website.",
    };
  }

  const citations = citationsFor(hits);
  if (!llm) {
    return {
      ...base,
      status: "extractive",
      answer: extractiveAnswer(hits),
      citations,
      warnings: ["No language model is configured; showing matching policy passages."],
    };
  }

  try {
    const text = await llm.generate(SYSTEM_PROMPT, buildUserPrompt(q, hits));
    return { ...base, status: "answered", answer: text, citations };
  } catch (err) {
    const reason = err instanceof Error ? err.message : "unknown error";
    return {
      ...base,
      status: "extractive",
      answer: extractiveAnswer(hits),
      citations,
      warnings: [
        `The language model is unavailable right now (${reason}). Showing policy passages.`,
      ],
    };
  }
}
