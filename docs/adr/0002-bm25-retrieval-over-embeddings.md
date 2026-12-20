# 0002. BM25 retrieval instead of embeddings

- Status: Accepted
- Date: 2026-12-20

## Context

Policies are precise: codes, drug names, step-therapy rules and numeric limits. Users ask
with the same vocabulary. Dense embeddings need an embedding model, a vector store, and
either a server or a large download in the browser. Each adds cost and failure modes.

## Options

1. Dense embeddings with a vector index (accurate on paraphrase; heavier; needs a model).
2. BM25 over tokenized chunks (exact-term precision; zero model dependency; runs in the
   browser; deterministic).
3. Hybrid (BM25 plus embeddings).

## Decision

Use BM25 (option 2). Index the chunk text together with its section path, so headings match.
Keep the scoring formula small enough to reimplement identically in TypeScript.

## Consequences

- Synonyms and paraphrases will miss unless the question shares a term with the policy
  ("MRI" vs "magnetic resonance imaging"). Mitigation: corpus authors add the common
  alternative terms to section headings, and the extractive answer still shows the closest
  passages.
- Hybrid retrieval stays an open option; it would be a new ADR.
