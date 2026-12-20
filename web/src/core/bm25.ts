/**
 * BM25 search over a PayerIndex. Mirrors src/policy_assistant/index/bm25.py: same formula,
 * same IDF, same tie-breaking (score desc, then chunk position asc), same score rounding.
 */

import { tokenize, TOKENIZER_VERSION } from "./tokenizer";
import type { PayerIndex, SearchHit } from "./types";

export function search(index: PayerIndex, query: string, topK = 5): SearchHit[] {
  if (!Number.isInteger(topK) || topK < 1) {
    throw new RangeError("topK must be an integer >= 1");
  }
  const terms = [...new Set(tokenize(query))];
  if (terms.length === 0 || index.chunks.length === 0) {
    return [];
  }
  if (index.tokenizerVersion !== TOKENIZER_VERSION) {
    throw new Error(
      `index uses tokenizer ${index.tokenizerVersion}; this app supports ${TOKENIZER_VERSION}`,
    );
  }

  const docCount = index.chunks.length;
  const avgLen = index.averageChunkLength || 1;
  const scores = new Map<number, number>();

  for (const term of terms) {
    const postings = index.postings[term];
    if (!postings || postings.length === 0) continue;
    const df = postings.length;
    const idf = Math.log(1 + (docCount - df + 0.5) / (df + 0.5));
    for (const [position, tf] of postings) {
      const length = index.chunkLengths[position] ?? 0;
      const norm = (tf * (index.k1 + 1)) / (tf + index.k1 * (1 - index.b + (index.b * length) / avgLen));
      scores.set(position, (scores.get(position) ?? 0) + idf * norm);
    }
  }

  return [...scores.entries()]
    .sort(([posA, a], [posB, b]) => b - a || posA - posB)
    .slice(0, topK)
    .filter(([, score]) => score > 0)
    .map(([position, score]) => {
      const chunk = index.chunks[position];
      if (!chunk) throw new Error(`index is inconsistent: no chunk at position ${position}`);
      return { chunk, score: Math.round(score * 1e6) / 1e6 };
    });
}
