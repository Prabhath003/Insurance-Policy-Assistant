# Security Policy

## Supported versions

Only the latest release on `main` receives security fixes.

| Version | Supported |
| ------- | --------- |
| 1.x     | Yes       |
| < 1.0   | No        |

## Reporting a vulnerability

Please **do not** open a public issue. Use GitHub's private vulnerability reporting:
<https://github.com/Prabhath003/Insurance-Policy-Assistant/security/advisories/new>

Include the affected component, steps to reproduce, and the impact you expect. You can expect:

- an acknowledgement within 3 business days,
- a triage decision (accepted, declined, or needs information) within 10 business days,
- coordinated disclosure once a fix is released.

## Scope and notes for reporters

- The browser demo ships a Gemini key only when the maintainer sets the `GEMINI_API_KEY` secret.
  Any key in a static bundle is public. Reports that a *restricted* demo key is visible in the
  bundle are already known and out of scope; reports that a key is *unrestricted* or that the
  restriction can be bypassed are in scope.
- Prompt injection through policy text or user questions is in scope when it changes the answer
  to disregard the provided sources or leaks the system prompt.
- Denial-of-service against the public GitHub Pages site or the Gemini quota is out of scope.

## Handling of secrets

- Secrets live only in GitHub Actions secrets and are never written to the repository or logs.
- `.env` files are git-ignored. Use `.env.example` as the template.
