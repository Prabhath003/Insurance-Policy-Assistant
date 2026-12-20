# High-Level Design (HLD)

## 1. Purpose

Doctors, clinics and hospital staff ask natural-language questions about insurer coverage
policies (for example, "how many physical therapy visits are covered per year?"). The system
answers from the published policy text, cites the exact passage, and says plainly when the
policy does not answer the question. The goal is to reduce claim denials caused by unmet
coverage criteria.

## 2. Goals and non-goals

| Goals | Non-goals |
| --- | --- |
| Grounded answers with citations to policy sections | Medical or clinical decision support |
| Works as a static, browser-only demo (no server to run) | Member-specific eligibility or claims status |
| Payer-agnostic: a new insurer is configuration plus a corpus | Real-time scraping of payer sites at request time |
| Graceful handling of bad input, outages and missing data | Storing user questions or PHI |
| Reproducible builds, tested CI, reviewable corpus changes | Replacing the official payer website as source of truth |

## 3. Context

```mermaid
flowchart LR
    subgraph Offline pipeline
        P[(Payer policy pages<br/>public HTTPS)] -->|ingest: polite crawl| C[(Markdown corpus<br/>data/corpus/payer)]
        C -->|build: chunk + BM25| I[(Index JSON<br/>per payer)]
    end
    subgraph Browser demo (GitHub Pages)
        U((Clinician)) --> UI[Static web app]
        I -->|fetched once| UI
        UI -->|question + top passages<br/>only when key present| G[(Google Gemini API)]
        G -->|grounded answer| UI
    end
    subgraph CLI
        U2((Developer)) --> CLI[policy-assistant CLI]
        CLI --> I
        CLI -.optional.-> G
    end
```

## 4. Major components

| Component | Responsibility | Technology |
| --- | --- | --- |
| Ingestion | Crawl seed pages within allowed prefixes; honour `robots.txt`; write Markdown | Python, httpx, stdlib HTML parser |
| Corpus | Human-reviewable source of truth, versioned in git | Markdown with a small header format |
| Index builder | Structure-aware chunking; BM25 postings; schema-versioned JSON | Python (stdlib) |
| Answer engine | Validate question, retrieve, prompt, generate, degrade gracefully | Python and TypeScript (mirrored) |
| LLM provider | Grounded generation | Google Gemini REST API |
| Browser app | Chat UI, payer selector, citations, key handling, CSP | TypeScript, Vite, no framework |
| CI/CD | Lint, type check, tests, build, deploy Pages, scan code and dependencies | GitHub Actions |

## 5. Key data flows

1. **Build time.** `ingest` writes pages to `data/corpus/<payer>/*.md`. `build` converts each
   file into chunks and writes `web/public/data/<payer>.json` plus `manifest.json`.
2. **Load time.** The browser fetches `manifest.json`, then the selected payer's index, and
   validates the schema version before enabling the chat.
3. **Question time.** The browser tokenizes the question, scores chunks with BM25, drops hits
   below the relevance threshold, and either calls Gemini with the top passages or returns
   the passages directly.

## 6. Quality attributes

- **Correctness and grounding.** Answers are limited to supplied sources and must cite them.
  The "no match" path never calls the model.
- **Availability.** The demo has no server to fail. If Gemini is unavailable, the answer
  falls back to cited passages.
- **Security.** Content is rendered with `textContent` only; the Content-Security-Policy
  restricts connections to the site and Gemini (GitHub Pages cannot add anti-framing headers); keys are never in the repository; the browser
  stores a visitor's key only in `sessionStorage`.
- **Extensibility.** A new payer needs a JSON config and a corpus (see
  [adding-a-payer.md](../adding-a-payer.md)). No code change is required.
- **Cost and performance.** The index is a few hundred KB for a payer's policy set. Retrieval
  is in-memory and sub-millisecond on typical corpora. Only the top four passages are sent to
  the model.
- **Operability.** Schema and tokenizer versions are checked at load time, so a stale bundle
  fails loudly instead of answering from the wrong format.

## 7. Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Gemini key exposed in the public bundle | Key restricted by API and HTTP referrer; quota alerts; rotate on abuse; visitors may use their own key instead |
| Outdated policy text | Corpus carries source URL and ingestion date; monthly ingest workflow; disclaimer shown with every answer |
| Hallucinated coverage claims | Grounding prompt, citations, no-match path, extractive fallback, UI disclaimer |
| Prompt injection from policy text | Sources fenced in `<sources>` and treated as data; instructions in the system prompt |
| Payer site blocks or changes layout | Crawler respects robots.txt, rate limits, caps pages, and fails closed; CI surfaces an empty corpus |
| Browser and Python ranking drift | Shared tokenizer fixture and BM25 golden fixture tested in both suites |

## 8. Related documents

- [Low-level design](LLD.md)
- [Architecture decision records](../adr/)
- [Deployment and CI/CD](../deployment.md)
- [Operations runbook](../operations.md)
