---
title: Missing security headers (DAST alerts 10038, 10035, 10021)
tags: [dast, zap, headers, 10038, 10035, 10021, CWE-693, CWE-319]
owner: Platform team
updated: 2026-10-15
---
ZAP reports missing headers on every response. Set them once, in the shared ingress or web framework middleware:

- `Content-Security-Policy: default-src 'self'` (10038). Start in report-only mode to find what breaks.
- `Strict-Transport-Security: max-age=31536000; includeSubDomains` (10035). HTTPS sites only.
- `X-Content-Type-Options: nosniff` (10021).

Medium and low header alerts do not block a release, but they must be fixed within 30 days.
