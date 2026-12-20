/** Shapes of the JSON artifacts produced by `python -m policy_assistant build`. */

export const SUPPORTED_SCHEMA_VERSION = 1;

export interface ChunkRecord {
  id: string;
  policyId: string;
  title: string;
  sectionPath: string[];
  text: string;
  sourceUrl: string;
}

export interface PayerIndex {
  schemaVersion: number;
  payerId: string;
  payerName: string;
  disclaimer: string;
  tokenizerVersion: string;
  k1: number;
  b: number;
  averageChunkLength: number;
  chunkLengths: number[];
  chunks: ChunkRecord[];
  /** term -> [[chunkPosition, termFrequency], ...] */
  postings: Record<string, [number, number][]>;
}

export interface ManifestEntry {
  id: string;
  name: string;
  disclaimer: string;
  index: string;
}

export interface Manifest {
  schemaVersion: number;
  payers: ManifestEntry[];
}

export interface SearchHit {
  chunk: ChunkRecord;
  score: number;
}
