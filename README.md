# Insurance Policy Assistant

An AI-assisted chatbot that answers coverage questions from insurance policy documents, so
doctors, clinics and hospital staff can check a procedure or drug against the payer's rules
before they treat or bill it, and avoid avoidable denials. It starts with **UnitedHealthcare
(UHC) commercial medical drug policies** and is designed so any payer can be added with
configuration.

> **Not medical or legal advice.** Answers summarise published policy text and always cite
> it. Confirm coverage on the official payer website before treatment or a claim.

## Hosted chatbot

- **Walkthrough:** <https://prabhath003.github.io/Insurance-Policy-Assistant/>
- **Live demo:** <https://prabhath003.github.io/Insurance-Policy-Assistant/demo/>

The demo runs entirely in the browser. There is no server to sign into and no account.

> The hosted URL is live once the *Deploy demo to GitHub Pages* workflow has run on `main`
> and GitHub Pages is set to *GitHub Actions* (see [deployment](docs/deployment.md)).

## How to use it (step by step)

1. **Open the live demo** at the link above. The header shows the payer selector and which key mode is active. The walkthrough page at the root explains each step.
2. **Choose a payer** from the dropdown (for example *UnitedHealthcare Commercial Medical Drug
   Policies*). Read the disclaimer under the selector.
3. **Ask a question** in plain language. Include the procedure, drug or policy name when you
   can. Examples:
   - "How many physical therapy visits are covered per year?"
   - "What must be documented before a lumbar MRI is approved?"
   - "What are the renewal criteria for a biologic for psoriasis?"
   You can also click an example chip to fill the box and ask it.
4. **Read the answer.** Each statement carries a source marker such as `[S1]`. The **Sources**
   list under the answer gives the policy ID, the section path (for example
   *Policy > Visit limits*), and a link to the official page.
5. **Check the status line** under the answer:
   - *Answer from the language model*: generated from the cited passages only.
   - *Matching policy passages*: no model is available, so the most relevant policy text is
     shown as is. Read the passages yourself.
   - *No relevant policy text found*: rephrase with the procedure or policy name, or check the
     payer's site.
6. **Optional: use your own Gemini key.** Click **Gemini key**, paste a key, choose a model, and
   choose *Use this key*. The key and model apply to this browser tab only and are cleared when you
   close the tab. The model list shows each model's request limits, so pick one your key can use.
   Without a key, the demo still works in passage mode.
7. **Verify** the policy on the official payer website before you act on it.

What the assistant will not do: give a diagnosis or treatment recommendation, check a
specific member's eligibility, or use information outside the loaded policies.

### Sample data notice

The `sample` payer in this repository contains **invented policies** for demonstration and
testing. It is not UHC content. The UHC payer is added through the ingest workflow described
in [adding a payer](docs/adding-a-payer.md), and its corpus is reviewed before it is committed.

## Architecture

- **[High-level design (HLD)](docs/architecture/HLD.md):** goals, context diagram, components,
  data flows, quality attributes and risks.
- **[Low-level design (LLD)](docs/architecture/LLD.md):** module map, corpus and index formats,
  BM25 and chunking algorithms, prompt construction, error handling, and test strategy.
- **[Architecture decision records](docs/adr/README.md):** why BM25 instead of embeddings,
  why the app is browser-only, how the Gemini key is handled, and more.

Summary:

```
 policy pages ──ingest──▶ Markdown corpus ──build──▶ index JSON (per payer)
                                                        │
              question ──▶ browser (or CLI): tokenize ─▶ BM25 top passages ─▶ Gemini (optional)
                                                        │                       │
                                                        └──── cited answer ◀────┘ (or passages)
```

Key properties: grounded answers with citations; graceful degradation (no key, quota,
outage, or no match); no server; strict content security policy; payer added by configuration.

## Repository layout

| Path | Contents |
| --- | --- |
| `payers/` | One JSON config per payer (seeds, prefixes, disclaimer) |
| `data/corpus/` | Reviewed Markdown policy corpus, committed |
| `src/policy_assistant/` | Python package: ingestion, index, answer engine, CLI |
| `web/` | Browser demo (TypeScript + Vite) |
| `tests/` | Python tests and cross-language fixtures |
| `docs/` | Architecture, ADRs, deployment, operations, payer guide |
| `.github/` | CI, Pages deploy, ingest, dependency review, templates |

## Run it locally

Requirements: Python 3.11+, Node 20+, `make`.

```bash
git clone https://github.com/Prabhath003/Insurance-Policy-Assistant.git
cd Insurance-Policy-Assistant
make install           # Python virtualenv with dev tools
make web-install       # Browser app dependencies
make web-dev           # Builds the index, then serves http://localhost:5173
```

Ask a question from the command line:

```bash
.venv/bin/policy-assistant ask "How many physical therapy visits are covered?" --payer sample
# Add GEMINI_API_KEY=... to .env (or export it) to get a generated answer.
```

Run every check CI runs:

```bash
make ci
```

## Configuration

| Variable | Used by | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | CLI | Enables generated answers |
| `GEMINI_MODEL` | CLI, browser build | Model id (default `gemini-3.5-flash-lite`) |
| `VITE_GEMINI_API_KEY` | Browser build | Demo key baked into the static site (public; see below) |
| `VITE_BASE_PATH` | Browser build | Pages sub-path; CI sets it to `/<repo>/` |
| `PAYERS_DIR`, `CORPUS_DIR`, `INDEX_DIR` | CLI | Paths (defaults in `.env.example`) |

See [`.env.example`](.env.example) for a template. Never commit real keys.

### Security note on the demo key

A key used by the static demo is visible to anyone who opens the site, because it is compiled
into the JavaScript. The mitigations are a restricted key (Generative Language API only), an
HTTP referrer restriction, quotas, and a billing alert. Details are in
[deployment](docs/deployment.md#3-securing-the-gemini-key) and
[ADR 0004](docs/adr/0004-gemini-api-key-handling.md).

## Adding another insurer

1. Create `payers/<id>.json` with seed URLs, path prefixes and a disclaimer.
2. Run `policy-assistant ingest <id>`, review the Markdown, and commit it.
3. Run `policy-assistant build`. The new payer appears in the selector automatically.

Full guide: [docs/adding-a-payer.md](docs/adding-a-payer.md).

## Development and CI/CD

- **Pull requests** run CI (`.github/workflows/ci.yml`): black, flake8, strict mypy, pytest on
  Python 3.11 and 3.12; typecheck, tests with coverage thresholds and a production build on
  Node 20 and 22. CI does not receive secrets. Dependency review also runs on PRs. Code scanning uses the repository's CodeQL default setup.
- **Merges to `main`** deploy the demo to GitHub Pages (`.github/workflows/pages.yml`).
- **Monthly** the ingest workflow crawls payer pages and uploads a corpus artifact for review.
- Dependabot keeps pip, npm and Actions dependencies current.
- The branch protection, Pages and secret settings are described in
  [docs/deployment.md](docs/deployment.md).

Contributing guidelines: [CONTRIBUTING.md](CONTRIBUTING.md). Operations runbook:
[docs/operations.md](docs/operations.md). Security reports: [SECURITY.md](SECURITY.md).

## Project status and limitations

- Version 1.0.0. The tokenizer is ASCII-only, so accented words are split (ADR 0003).
- Retrieval is keyword-based. Paraphrases that share no terms with the policy may not be found
  (ADR 0002).
- The browser loads the whole index for a payer. Very large corpora need a server-side
  retriever (ADR 0001 follow-up).
- The real UHC corpus is produced by the ingest workflow, so it is only as current as the most
  recent reviewed refresh.

## License

MIT. See [LICENSE](LICENSE).
