/** Deterministic answer without an LLM. Mirrors src/policy_assistant/rag/extractive.py. */

import type { SearchHit } from "./types";

export const MAX_EXCERPT_CHARS = 600;

export function extractiveAnswer(hits: SearchHit[]): string {
  return hits
    .map((hit, i) => {
      const c = hit.chunk;
      let text = c.text;
      if (text.length > MAX_EXCERPT_CHARS) {
        text = `${text.slice(0, MAX_EXCERPT_CHARS).replace(/\s\S*$/, "")}...`;
      }
      return `[S${i + 1}] ${c.policyId}: ${c.sectionPath.join(" > ")}\n${text}`;
    })
    .join("\n\n");
}
