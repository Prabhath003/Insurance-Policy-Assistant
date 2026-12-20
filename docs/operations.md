# Operations runbook

Use this when something is wrong with the live demo or its data.

## Dashboard of signals

| Signal | Where | Healthy |
| --- | --- | --- |
| Pages deployment | Actions → *Deploy demo to GitHub Pages* | Green on the latest `main` commit |
| CI | Actions → *CI* | Green on `main` |
| Gemini usage and errors | Google Cloud console → APIs & Services → Generative Language API | Requests within quota; few 4xx/5xx |
| Billing | Google Cloud → Billing → Budgets | Under the alert threshold |
| Security alerts | Security → Code scanning and Dependabot | No open high/critical alerts |

## Incident playbooks

### The site shows "Could not load policy data"

1. Open the site's `data/manifest.json` and `data/<payer>.json` URLs directly.
2. 404: the deploy did not include the data. Re-run *Deploy demo* on `main` and check that
   the *Build index from committed corpora* step ran.
3. "unsupported index schemaVersion" or "tokenizer": the front end and data were built from
   different versions. Rebuild both from the same commit.

### Answers say "language model is unavailable"

Expected during quota exhaustion or an outage. Users still get cited passages. Actions:

1. Check Gemini quotas and billing in Google Cloud.
2. Check whether the key is restricted too tightly. A referrer mismatch returns 403 for every
   request. Confirm the Pages origin is in the referrer list.
3. If the key was rotated, confirm the `GEMINI_API_KEY` secret was updated and the Pages
   workflow re-ran.

### Quota exhausted or suspected abuse

1. In Google Cloud, lower the daily quota to stop further spend.
2. Create a new key with the same restrictions. Update the `GEMINI_API_KEY` secret.
3. Re-run the Pages workflow. Delete the old key.
4. Visitors can still use their own key through the settings dialog.

### A policy answer is wrong or outdated

1. Reproduce with the CLI: `policy-assistant ask "<question>" --payer <id> --no-llm`. The
   passages shown are exactly what the model received.
2. If the passage is wrong, the corpus is stale or mis-parsed. Re-ingest or correct the
   Markdown in a PR. Rebuild and redeploy.
3. If the passage is right but the model answered incorrectly, tighten the system prompt
   (`src/policy_assistant/rag/prompt.py` and `web/src/core/prompt.ts`, changed together) and
   add a regression test.
4. Never rely on the model's answer for a coverage decision. The disclaimer says so.

### Ingestion finds no pages

- Check the seed URLs with `curl -I`.
- Check `robots.txt` for `Disallow` rules covering the paths. If a robots.txt request returned
  5xx or 401/403, the crawler fails closed by design.
- Check `allowed_prefixes`. A prefix that does not match any link stops the crawl.
- Run `policy-assistant -v ingest <id>` to see per-URL decisions.

### Pages deploy fails in CI

- *Build index* fails: the corpus is malformed. Run `policy-assistant validate` locally.
- *npm ci* fails: `web/package-lock.json` is out of sync with `package.json`. Run `npm install`
  in `web/` and commit the lock file.
- *deploy-pages* fails with a permissions error: confirm Settings → Pages → Source is set to
  GitHub Actions.

## Routine maintenance

| Task | Frequency | How |
| --- | --- | --- |
| Refresh each payer corpus | Monthly (automated) | Ingest workflow, then review the artifact diff in a PR |
| Review Dependabot PRs | Weekly | Merge after CI is green |
| Rotate the Gemini key | Yearly, or on suspicion | Section 4 of the deployment guide |
| Review code scanning alerts | Weekly | Security tab |
| Confirm the disclaimer still matches the payer's wording | On each refresh | Edit `payers/<id>.json` |

## Data retention and privacy

- The demo does not store questions. The browser keeps only the visitor's optional key, in
  `sessionStorage`, which ends with the tab.
- Questions are sent to Google's Gemini API when a key is in use. Ask visitors not to enter
  patient-identifying information. The UI shows a disclaimer, and the README repeats it.
- Crawled pages are public payer content. Check the payer's terms before ingesting.
