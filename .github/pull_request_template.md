## Summary

<!-- What does this change and why? Link the issue if one exists: Closes #123 -->

## Type of change

- [ ] Bug fix
- [ ] New feature
- [ ] Refactor / no behaviour change
- [ ] Documentation
- [ ] Data (policy corpus or payer config)
- [ ] CI / tooling

## How it was tested

<!-- Commands run and the result. -->

- [ ] `make ci` passes locally (lint, type check, tests, web build)
- [ ] New or changed behaviour has tests
- [ ] Docs updated (README, `docs/`) if behaviour, config or architecture changed

## Risk and rollout

<!-- Anything that changes answers users see, the index schema, the tokenizer, or secrets/config. -->

- [ ] Index schema or tokenizer changed (bump `SCHEMA_VERSION` / `TOKENIZER_VERSION` and update the golden fixtures)
- [ ] Policy corpus changed (note the source URLs and ingestion date)
- [ ] No secrets, keys or personal data added to the repository
