# Adding a payer

A payer is configuration plus a corpus. No engine code changes are needed.

## 1. Check permission first

Only add pages the payer publishes for public use. Read the site's `robots.txt` and terms.
Do not add member-only, login-protected or personal content. The crawler honours robots.txt
and fails closed, but the decision to crawl is yours.

## 2. Create the configuration

Create `payers/<id>.json`. The id must be lowercase letters, digits and dashes.

```json
{
  "id": "acme-health",
  "name": "Acme Health Commercial Medical Policies",
  "disclaimer": "Summaries of Acme Health commercial policies as of the ingestion date. Not medical or legal advice. Confirm on the official Acme Health site before treatment or claims.",
  "seeds": [
    "https://www.acme-health.example/providers/policies/index.html"
  ],
  "allowed_prefixes": ["/providers/policies/"],
  "max_pages": 50,
  "request_delay_seconds": 2.0
}
```

| Field | Notes |
| --- | --- |
| `seeds` | https only. Start pages for the crawl. |
| `allowed_prefixes` | Paths the crawl may follow. Empty means any path on the seed origin. Prefer a tight prefix. |
| `max_pages` | Hard cap. Start small and raise it after reviewing the output. |
| `request_delay_seconds` | Delay between requests. Be polite; two seconds or more is recommended. |
| `disclaimer` | Shown with every answer for this payer. Keep it accurate. |

Validate it:

```bash
policy-assistant validate
```

## 3. Ingest the pages

```bash
policy-assistant -v ingest acme-health
```

This writes Markdown files to `data/corpus/acme-health/`. Each file keeps its source URL.

Review the files before you commit them:

- Are the headings sensible? Navigation and boilerplate should be gone.
- Do paragraphs contain policy criteria rather than menu items?
- Is anything personal or login-only present? Remove it.

If the crawl finds nothing, the command exits with status 3 and leaves the corpus unchanged.
Check the seed URLs, robots.txt and the `allowed_prefixes`.

## 4. Build and test

```bash
policy-assistant build --payer acme-health
policy-assistant ask "What is the visit limit for physical therapy?" --payer acme-health --no-llm
```

Ask questions a clinician would ask. Check that the top citations are the right policy
sections, and that off-topic questions return `no_match`.

## 5. Open a pull request

Use the *Add a payer* issue template if you are requesting a payer. For a contribution, open
a PR with the config and corpus, and describe the crawl date and seed URLs. CODEOWNERS requires
maintainer review for `payers/` and `data/corpus/`.

## 6. Refresh

Run the **Ingest payer policies** workflow (Actions tab) with the payer id, or let the monthly
schedule run. Download the artifact, diff it against the committed corpus, and commit
the changes in a PR. Every refresh is reviewed.
