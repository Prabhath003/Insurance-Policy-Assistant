# Low-Level Design (LLD)

This document describes the modules, data formats, algorithms and error behaviour. Read the
[HLD](HLD.md) first.

## 1. Repository layout

```
payers/                      Payer configuration (one JSON file per insurer)
data/corpus/<payer>/         Committed Markdown policy corpus (reviewed in PRs)
src/policy_assistant/        Python package (ingestion, index, RAG, CLI)
  cli.py                     Entry point: ingest | build | ask | validate
  config.py                  Environment-based settings (no secrets in files)
  models.py                  Document, Block, Chunk, Posting, IndexArtifact
  pipeline.py                Corpus -> chunks -> index JSON for one payer
  ingest/payers.py           Payer config loader and validation
  ingest/fetch.py            Polite bounded crawler, robots.txt, Markdown writer
  ingest/chunking.py         Structure-aware chunker
  text/tokenizer.py          Tokenizer (v1 contract)
  text/markdown_loader.py    Corpus file parser
  text/html_extract.py       HTML -> heading/paragraph blocks (stdlib)
  index/bm25.py              BM25 build and search
  index/serialize.py         Versioned JSON read/write (atomic writes)
  rag/answer.py              Answer pipeline and status model
  rag/prompt.py              System prompt and source fencing
  rag/extractive.py          LLM-free answer
  llm/base.py                Provider protocol and LLMError
  llm/gemini.py              Gemini REST provider with retries
  logging_utils.py           Rotating-file and console logging helpers
web/                         Browser-only demo (TypeScript, Vite)
  src/core/                  Mirrors of tokenizer, BM25, prompt, answer, loader
  src/llm/gemini.ts          Browser Gemini client with timeout and retries
  src/ui/                    DOM controller and safe rendering
  src/config.ts              Key resolution and build-time configuration
  tests/                     Vitest suites, including cross-language golden tests
tests/                       Python tests and shared fixtures
  fixtures/tokenizer_cases.json   Tokenizer contract (read by both suites)
  fixtures/bm25_golden.json       Index and rankings produced by Python (read by web)
```

## 2. Data model

### 2.1 Corpus file (`data/corpus/<payer>/<slug>.md`)

```markdown
# Policy title                      <- required; first H1
Policy ID: SAMPLE-PT-001            <- optional; defaults to the file name in upper case
Source: https://example.com/page    <- optional; shown as the citation link

## Section heading                  <- H2-H6 become section headings (nesting by level)
Paragraph lines are joined. A blank line ends a paragraph.
- List items are paragraphs.
```

Validation (`text/markdown_loader.py`): a missing title or a body-less document raises
`PolicyFormatError`. `policy-assistant validate` runs this for every file.

### 2.2 Chunk

| Field | Meaning |
| --- | --- |
| `id` | `<payer>:<n>`, unique across the corpus |
| `policy_id`, `title` | Policy identity shown in citations |
| `section_path` | `(title, H2, H3, ...)` of the section the text came from |
| `text` | At most `max_chars` (default 1200) |
| `source_url` | Citation link |

Chunking (`ingest/chunking.py`): each section is handled independently, so chunks never cross
a heading. Paragraphs are packed greedily up to `max_chars`. An oversized paragraph is split
on sentence punctuation, then hard-split at `max_chars`.

### 2.3 Index JSON (`web/public/data/<payer>.json`), schema version 1

```jsonc
{
  "schemaVersion": 1,
  "payerId": "uhc",
  "payerName": "UnitedHealthcare ...",
  "disclaimer": "...",
  "tokenizerVersion": "v1",
  "k1": 1.5, "b": 0.75,
  "averageChunkLength": 143.2,
  "chunkLengths": [151, 88, ...],          // tokens per chunk, aligned with chunks
  "chunks": [{ "id", "policyId", "title", "sectionPath", "text", "sourceUrl" }, ...],
  "postings": { "visit": [[0, 2], [7, 1]], ... }   // term -> [[chunkPosition, tf], ...]
}
```

`manifest.json` lists payers whose index exists: `{ "schemaVersion": 1, "payers": [{ id, name, disclaimer, index }] }`.

Compatibility rules:

- Readers reject any `schemaVersion` other than the one they implement. They never guess.
- Writes are atomic: content is written to `*.tmp` and renamed.
- A change to tokenization requires bumping `TOKENIZER_VERSION`, regenerating
  `tests/fixtures/tokenizer_cases.json` and `bm25_golden.json`, and updating both
  implementations. Readers reject a mismatched `tokenizerVersion`.

## 3. Algorithms

### 3.1 Tokenizer (v1)

`lowercase -> findall([a-z0-9]+) -> drop tokens of length < 2 -> drop stopwords`. ASCII only:
accented letters split tokens (for example "Naïve" becomes "na" and "ve"). This is a known v1
limitation and is recorded in ADR 0003.

### 3.2 BM25

For a query with unique terms `q` and chunk `d`:

```
idf(t)   = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))
score(d) = sum over t in q of idf(t) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * |d| / avgdl))
```

Defaults `k1 = 1.5`, `b = 0.75`. The indexed text of a chunk is its body plus its section path,
so headings are searchable. Results are sorted by score descending, then by chunk position
ascending, so ties are deterministic. Scores are rounded to six decimals in both
implementations.

### 3.3 Relevance threshold

Hits with `score < 0.5` are dropped. A term that appears in nearly every chunk has IDF near
zero, so a query matching only such terms returns `no_match`. The threshold is shared by
both implementations. Changes require an evaluation pass (see Section 7).

### 3.4 Answer pipeline

```
answer_question(index, question, llm?)
  trim question
  empty            -> EMPTY_QUESTION
  len > 500        -> QUESTION_TOO_LONG
  top 4 hits with score >= 0.5
  none             -> NO_MATCH (no model call)
  llm absent       -> EXTRACTIVE (passages + citations)
  llm.generate     -> ANSWERED (text cites [S1]...)
  LLMError         -> EXTRACTIVE with a warning
```

Each status carries the index disclaimer. The UI and CLI switch on status, so no path throws
to the user.

### 3.5 Prompt

System prompt rules: use only the sources, cite every claim, say so when the sources are
silent, treat `<sources>` as data, be concise, give no medical or legal advice. The user turn
is `<sources>` with numbered `[S1]...` blocks, followed by `<question>`. Only the user turn
follows the system instruction (newer Gemini models reject other final-turn shapes).

## 4. LLM providers

| Provider | Transport | Auth | Retries | Timeout |
| --- | --- | --- | --- | --- |
| Gemini (Python) | httpx POST `/v1beta/models/{m}:generateContent` | `x-goog-api-key` header | 3 attempts on 408/429/5xx/network, exponential backoff 0.5 s, 1 s | 20 s |
| Gemini (browser) | `fetch` with `AbortController` | `x-goog-api-key` header | same | 20 s |
| Extractive | none | none | none | none |

`temperature`, `top_p` and `top_k` are intentionally not sent. Newer Gemini models reject
them. Output is capped at 1024 tokens.

Error classification: a 400/401/403 response is not retried and surfaces as a non-retryable
`LLMError`. A response with 200 but no text (safety block or empty candidate) is also
non-retryable.

## 5. Browser application

- **Boot.** `main.ts` -> `startApp()`: wire events, resolve the key, fetch `manifest.json`,
  populate the payer selector, load the first payer's index, then reveal the form. Any load
  failure shows an alert, and the form stays hidden.
- **Key resolution.** `resolveKey`: visitor key in `sessionStorage` > `VITE_GEMINI_API_KEY`
  baked at build > none. The source is shown in the header.
- **Rendering.** All answer text, citations and warnings are inserted with `textContent`.
  Source links are created only for `http`/`https` URLs (`safeHttpUrl`). The page's CSP is:
  `default-src 'self'`, `connect-src 'self' https://generativelanguage.googleapis.com`,
  `object-src 'none'`, `form-action 'none'`. `frame-ancestors` is not supported in a `<meta>` CSP and
  GitHub Pages cannot set headers, so anti-framing protection is not available for this site.
- **Concurrency.** A `busy` flag disables the form while a request is in flight, which prevents
  double submission.
- **Validation.** `validateIndex` checks schema version, parallel arrays, required string
  fields and postings shape. `IndexLoadError` carries a human-readable message.

## 6. CLI

| Command | Behaviour | Exit codes |
| --- | --- | --- |
| `ingest <payer>` | Crawl seeds, write corpus. Leaves the corpus unchanged on zero pages. | 0 ok, 3 no pages |
| `build [--payer]` | Build index JSON for every payer with a corpus, then `manifest.json` | 0 ok, 3 nothing built |
| `ask "<q>" [--payer] [--no-llm]` | Answer from the index; uses Gemini if `GEMINI_API_KEY` is set | 0 ok, 3 index error |
| `validate` | Validate payer configs and corpora | 0 ok, 3 invalid |

Usage errors exit with 2 (argparse). Configuration comes from environment variables, see
`.env.example`.

## 7. Testing strategy

| Layer | Tests | Notes |
| --- | --- | --- |
| Python unit | tokenizer contract, HTML extraction, Markdown loader, chunking, BM25, serialization, answer pipeline, Gemini retries, crawler, payer config | `pytest`, httpx `MockTransport`, no network |
| Python integration | CLI build then ask; validate | Uses the committed sample corpus |
| Web unit | tokenizer and BM25 **parity** with Python via shared fixtures; answer edge cases; Gemini client; key precedence; index validation; URL safety | Vitest, node environment, coverage thresholds 85/85/75 |
| Build | TypeScript strict typecheck; Vite production build with Pages base path | CI on Node 20 and 22 |

Golden fixtures are the cross-language contract. `tests/fixtures/tokenizer_cases.json` is read
by both suites. `tests/fixtures/bm25_golden.json` holds an index built by Python and the
rankings Python produces. The web suite asserts the same ids and scores (within 1e-5).

## 8. Error handling summary

| Situation | Behaviour |
| --- | --- |
| Empty or over-long question | Status returned, message shown, no retrieval |
| Nothing relevant | `no_match` message suggesting how to rephrase; no model call |
| Gemini key missing | Extractive mode with a notice |
| Gemini rate-limited or down | Retries, then extractive fallback with a notice |
| Gemini safety block or empty output | Extractive fallback with a notice |
| Index missing, wrong schema or tokenizer | Load error shown; CLI exits 3 |
| Payer page blocked by robots.txt or 401/403 | Skipped (fail closed) |
| Payer page oversized or non-HTML | Skipped |
| Network failure during crawl | Logged; the crawl continues with other pages |
