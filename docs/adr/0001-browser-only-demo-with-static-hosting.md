# 0001. Browser-only demo on GitHub Pages

- Status: Accepted
- Date: 2026-12-20

## Context

The assignment requires a deployed, ready-to-use chatbot. Running a backend server adds
hosting cost, uptime duties and a secret-holding service that must be kept patched. The
corpus is public policy text and changes rarely.

## Decision

Ship the product as a static single-page app served from GitHub Pages. The Python pipeline
runs at build time and emits JSON indexes. The browser performs retrieval itself and calls
Gemini directly when a key is available. The Python CLI provides the same answer engine for
developers.

## Consequences

- Positive: no server to operate; hosting is free and HTTPS-only; the deployment is a
  reproducible artifact; cost is limited to Gemini usage.
- Negative: the Gemini key is public if configured (ADR 0004). Retrieval scales with the
  index size sent to the browser, so very large corpora will need a server or chunked loading.
  Changes to the corpus need a rebuild and redeploy.
- Follow-up: if the corpus grows beyond about 5 MB, move retrieval to a small API (the Python
  package is designed to be wrapped).
