# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- Default Gemini model is now `gemini-3.5-flash-lite`. Among the text models in our quota
  table it has the highest limits (15 RPM, 250K TPM, 500 RPD). The previous default was
  unverified. Set `GEMINI_MODEL` to override.

## [1.0.0] - 2026-12-20

### Added

- Payer-agnostic engine: Markdown corpus, structure-aware chunking, BM25 index, versioned JSON
  format, and a grounded answer pipeline with explicit statuses.
- Browser-only demo (TypeScript, Vite) with payer selector, cited answers, a content
  security policy, and a visitor-supplied key option kept in `sessionStorage`.
- Gemini provider in Python and in the browser, with timeouts, retries and extractive fallback.
- CLI: `ingest`, `build`, `ask`, `validate`.
- Polite, bounded crawler: robots.txt, rate limiting, page cap, prefix allow-list, fail-closed.
- Shared tokenizer contract and BM25 golden fixtures, tested in both languages.
- CI (Python 3.11/3.12, Node 20/22), GitHub Pages deploy, monthly ingest workflow,
  dependency review and Dependabot. Code scanning uses the repository's CodeQL default setup.
- Documentation: README, HLD, LLD, ADRs, deployment, adding a payer, operations, contributing.

### Changed

- Repository restructured into the `policy_assistant` package. The skeleton folders `api/`,
  `frontend/`, `src/config/` and `src/core/` were removed. `log_creator.py` moved to
  `policy_assistant/logging_utils.py`.
- `dependabot.yml` now targets pip, npm and GitHub Actions (it previously targeted conda).
- `requirements.txt` lists only runtime dependencies that the code uses.

### Removed

- `environment.yml`, which hard-coded a machine-specific conda prefix. Use `make install`.

### Known limitations

- The tokenizer is ASCII-only (ADR 0003).
- The sample payer uses invented policies for demonstration only. Real payer corpora are
  added through the ingest workflow and review.
