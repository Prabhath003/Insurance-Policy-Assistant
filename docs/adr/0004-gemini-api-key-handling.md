# 0004. Gemini key handling and its public exposure

- Status: Accepted
- Date: 2026-12-20

## Context

The maintainer wants a working hosted demo with generated answers, with the Gemini key stored
as a GitHub secret. A static site cannot hide a key. Whatever is compiled into the bundle is
readable by every visitor.

## Options

1. Bake the key into the build from a GitHub secret (simple; the key is public).
2. Call Gemini through a serverless proxy that holds the key (keeps the key private;
   adds a server and a new trust boundary).
3. Require each visitor to paste their own key (no exposure; poor first-run experience).
4. Combine 1 and 3: a baked demo key with visitor override, plus restrictions on the key.

## Decision

Option 4. The Pages workflow passes `GEMINI_API_KEY` to the build as `VITE_GEMINI_API_KEY`.
Visitors may paste their own key for their tab, held in `sessionStorage` only. Resolution
order is visitor, then demo, then none.

Mandatory mitigations for the demo key:

- Restrict the key to the Generative Language API only.
- Add an HTTP referrer restriction for `https://prabhath003.github.io/<repo>/*`.
- Set a daily quota and enable billing alerts.
- Rotate the key if abuse is seen. Rotation requires only updating the secret and
  re-running the deploy.

## Consequences

- The demo key is public by design. Referrer restrictions reduce misuse but do not stop
  a determined client, because referrers are easy to forge. Quotas are the real limit.
- Option 2 would give stronger secrecy. It is the upgrade path if usage or cost grows, and
  it would be a new ADR.
- The key is never logged or written into the repository. Pull requests from forks cannot
  read it, because the Pages workflow runs only on `main`.
