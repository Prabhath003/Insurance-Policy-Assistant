# 0003. Shared tokenizer contract with golden fixtures

- Status: Accepted
- Date: 2026-12-20

## Context

The index is built in Python and queried in TypeScript. If the two tokenizers disagree, the
browser silently ranks differently from the CLI, and bugs are hard to see.

## Decision

- Both implementations follow one written specification (LLD section 3.1).
- `tests/fixtures/tokenizer_cases.json` is the executable contract. Both test suites read it.
- `tests/fixtures/bm25_golden.json` pins rankings and scores for an index built by Python. The
  web suite must reproduce them.
- The tokenizer is ASCII-only in v1. Accented characters split tokens. Changing this is a
  format change and needs `TOKENIZER_VERSION = "v2"`, regenerated fixtures and a new index
  schema.

## Consequences

- Drift fails CI in one of the two suites.
- Improving tokenization requires coordinated changes in both languages and a rebuild of
  every index. Readers reject old indexes instead of misranking.
