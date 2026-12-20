# Contributing

Thank you for helping. This project aims to be reliable for clinicians, so the bar for
correctness and clarity is high.

## Ground rules

- Keep answers grounded: every behaviour change that affects answers needs a test.
- Never commit secrets, real API keys, patient data or member-only content.
- Policy text in `data/corpus/` must come from public pages. Record the source URL.
- Changes to the index format, tokenizer, or relevance threshold need an ADR or an update to
  the existing one, plus updated golden fixtures.

## Set up

```bash
make install          # Python virtualenv with dev tools (Python 3.11+)
make web-install      # Node 20+ dependencies for the browser demo
```

## Daily loop

```bash
make lint typecheck test   # Python
make web-test              # Browser unit tests
make web-dev               # Run the demo at http://localhost:5173
make ci                    # Everything CI runs
```

## Branches, commits, pull requests

1. Branch from `main`: `feat/<short-topic>`, `fix/<short-topic>`, `docs/<short-topic>`.
2. Use [Conventional Commits](https://www.conventionalcommits.org/) for messages, for example
   `fix(bm25): handle zero-length chunks`.
3. Open a PR and fill in the template. Keep PRs focused; one concern per PR.
4. CI must pass. Reviews are required, and `CODEOWNERS` routes payer and corpus changes to the
   maintainer.
5. Squash-merge into `main`. The PR title becomes the commit subject.

## Code style

- Python: black (line length 100), flake8, strict mypy. Public functions have type hints and
  docstrings where the behaviour is not obvious.
- TypeScript: `strict` plus `noUncheckedIndexedAccess`. Render all untrusted text with
  `textContent`. Never use `innerHTML` with model output or policy text.
- Keep `web/src/core/*` and `src/policy_assistant/{index,rag,text,ingest/chunking}.py` in sync.
  Each change to one needs the matching change in the other, plus a parity test.

## Adding a feature checklist

- [ ] Unit tests for the new behaviour, including edge cases and failure modes
- [ ] Docs updated: README, `docs/architecture/LLD.md` if the design changed
- [ ] `CHANGELOG.md` entry under *Unreleased*
- [ ] No new dependency without justification in the PR description
