# 0006. CI/CD design: least privilege and secret isolation

- Status: Accepted
- Date: 2026-12-20

## Decision

- **CI (`ci.yml`)** runs on pull requests and `main`. It has `contents: read`, no secrets, and
  no deployment. Forked pull requests are therefore safe. A single `CI passed` job is the
  required status check for branch protection.
- **Pages (`pages.yml`)** runs only on pushes to `main`, and deploys with OIDC
  (`id-token: write`) instead of a stored token. The secret is read only in the build step.
- **Ingest (`ingest.yml`)** runs monthly or on demand and uploads the crawled corpus as an
  artifact. It never pushes; a maintainer reviews and commits. This keeps policy text changes
  reviewable.
- **Security scanning:** code scanning uses the repository's CodeQL default setup. An advanced
  `codeql.yml` workflow conflicts with it and is not used. Dependency review
  blocks high-severity vulnerable dependencies in PRs; Dependabot updates pip, npm and
  Actions weekly.
- **Actions are pinned to major versions** and updated by Dependabot. Pinning to full SHAs
  is a possible hardening step.

## Consequences

- The Pages deploy is a separate path from PR validation, so a PR cannot read the secret.
- Enabling the required check and Pages requires repository settings (see
  [deployment.md](../deployment.md)).
