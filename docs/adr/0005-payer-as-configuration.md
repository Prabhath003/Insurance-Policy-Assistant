# 0005. Payers are configuration plus a corpus

- Status: Accepted
- Date: 2026-12-20

## Context

The assignment asks for easy extension to other insurers. Each payer publishes policies in a
different layout.

## Decision

A payer is a JSON file in `payers/` (identity, disclaimer, seed URLs, allowed path prefixes,
crawl limits) and a Markdown corpus in `data/corpus/<payer>/`. The engine has no
payer-specific code. The UI reads the payer list from `manifest.json`.

## Consequences

- Adding a payer is a data change reviewed in a PR. See [adding-a-payer.md](../adding-a-payer.md).
- Layout differences are absorbed by the generic HTML extractor. Unusual pages may need the
  manual Markdown route. A payer-specific adapter would be a new ADR.
