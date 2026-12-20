import { tokenize } from "../src/core/tokenizer";
import type { ChunkRecord, PayerIndex } from "../src/core/types";

export const SAMPLE_CHUNKS: Omit<ChunkRecord, "id">[] = [
  {
    policyId: "PT-1",
    title: "Physical Therapy",
    sectionPath: ["Physical Therapy", "Visit limits"],
    text: "Routine coverage allows 24 visits per calendar year.",
    sourceUrl: "https://example.com/pt",
  },
  {
    policyId: "PT-1",
    title: "Physical Therapy",
    sectionPath: ["Physical Therapy", "Exclusions"],
    text: "Maintenance therapy with no expected functional gain is not covered.",
    sourceUrl: "https://example.com/pt",
  },
];

/** A hand-built index with the same layout the Python builder writes. */
export function buildTestIndex(chunks: Omit<ChunkRecord, "id">[] = SAMPLE_CHUNKS): PayerIndex {
  const postings: Record<string, [number, number][]> = {};
  const chunkLengths: number[] = [];
  chunks.forEach((c, pos) => {
    const terms = tokenize(`${c.text} ${c.sectionPath.join(" ")}`);
    chunkLengths.push(terms.length);
    const counts = new Map<string, number>();
    for (const t of terms) counts.set(t, (counts.get(t) ?? 0) + 1);
    for (const [term, tf] of counts) (postings[term] ??= []).push([pos, tf]);
  });
  const total = chunkLengths.reduce((a, b) => a + b, 0);
  return {
    schemaVersion: 1,
    payerId: "test",
    payerName: "Test payer",
    disclaimer: "TEST DISCLAIMER",
    tokenizerVersion: "v1",
    k1: 1.5,
    b: 0.75,
    averageChunkLength: chunkLengths.length ? total / chunkLengths.length : 0,
    chunkLengths,
    chunks: chunks.map((c, i) => ({ id: `test:${i}`, ...c })),
    postings,
  };
}
