# Deployment and CI/CD

## 1. What gets deployed

The site, built by Vite, is published to GitHub Pages from `main`. It has two pages:

- `https://<owner>.github.io/<repository>/`: the walkthrough (how it works, how to use it, limits).
- `https://<owner>.github.io/<repository>/demo/`: the interactive demo.

The URL pattern is `https://<owner>.github.io/<repository>/`. The build sets the Vite base path to
`/<repository>/` automatically, so the URL stays correct if the repository is renamed.

For this repository that is `https://prabhath003.github.io/Insurance-Policy-Assistant/`.
If you rename the repository to `FileVault` (or any other name), the URL becomes
`https://prabhath003.github.io/FileVault/` with no code change, and the Pages settings
continue to apply.

## 2. One-time repository setup

1. **Settings → Pages → Build and deployment → Source: GitHub Actions.**
2. **Settings → Environments → github-pages.** Optionally restrict deployments to `main`.
3. **Settings → Secrets and variables → Actions:**
   - Secret `GEMINI_API_KEY`: the restricted Gemini key (see section 3).
   - Variable `GEMINI_MODEL` (optional). If it is set, it overrides the default in
     `web/src/config.ts`, so check that it is not still an older model id. The default is
     `gemini-3.5-flash-lite`, which has the highest limits (15 RPM, 250K TPM, 500 RPD) among our
     text models. Smaller models answer with less depth, so review answer quality after changing it.
4. **Settings → Branches → Branch protection for `main`:**
   - Require pull requests before merging, with at least one approval.
   - Require status checks: `CI passed`, `Dependency review`.
   - Require branches to be up to date, and require conversation resolution.
   - Block force pushes and deletions.

## 3. Securing the Gemini key

The key is compiled into the public bundle, so restrict it before deploying:

1. Create the key in Google AI Studio or Google Cloud, on a dedicated project.
2. **API restrictions:** allow only *Generative Language API*.
3. **Application restrictions:** HTTP referrers, with
   `https://prabhath003.github.io/Insurance-Policy-Assistant/*` (and `/FileVault/*` if you
   rename the repository).
4. **Quotas:** set a per-minute and per-day limit appropriate for the demo.
5. **Budget alert:** create a billing alert so spikes are noticed.
6. Store the key as the `GEMINI_API_KEY` secret. Never paste it into code, issues or logs.

Rotate by creating a new key, updating the secret, and re-running the Pages workflow.

## 4. CI pipeline (`ci.yml`)

Runs on every pull request and push to `main`, with no secrets.

| Job | Steps |
| --- | --- |
| Python 3.11 and 3.12 | black check, flake8, strict mypy, pytest, `validate`, sample index build |
| Web on Node 20 and 22 | build sample index, `npm ci`, typecheck, tests with coverage thresholds, production build |
| CI passed | aggregates the results for branch protection |

## 5. Deploy pipeline (`pages.yml`)

Runs on pushes to `main` and on demand. Steps: build the index from committed corpora,
`npm ci`, `npm test`, `npm run build` with the base path and key, upload the artifact, deploy.
Concurrency is set to `pages` with `cancel-in-progress: false`, so a running deploy is not
interrupted.

## 6. Other workflows

| Workflow | Trigger | Purpose |
| --- | --- | --- |
| `dependency-review.yml` | PR | Fails on high-severity vulnerable dependencies |
| `ingest.yml` | Monthly, or on demand | Crawls a payer and uploads the corpus artifact for review |

Dependabot (`.github/dependabot.yml`) opens weekly update PRs for pip, npm and Actions.

## 7. Release process

1. Update `CHANGELOG.md` under *Unreleased*, then move the entries to a new version heading.
2. Bump `version` in `pyproject.toml`, `src/policy_assistant/__init__.py` and `web/package.json`.
3. Merge to `main`. Pages deploys automatically.
4. Tag: `git tag -a vX.Y.Z -m "vX.Y.Z" && git push origin vX.Y.Z`.
5. Create a GitHub release from the tag with the changelog section.

## 8. Verifying a deployment

- Open `/demo/` on the Pages URL. The payer selector should list the loaded payers and the header should
  show the key source.
- Ask a question from the examples. Confirm the answer cites `[S1]` and that the source links
  point to HTTPS URLs.
- Ask an unrelated question ("weather in Paris"). Confirm the "could not find" message.
- In browser developer tools, confirm the only external request is to
  `generativelanguage.googleapis.com`.
