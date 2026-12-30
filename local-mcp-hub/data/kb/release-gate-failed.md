---
title: On call: the release gate failed
tags: [release, gate, on-call, sast, dast, nexus]
owner: Platform team
updated: 2026-12-18
---
The release gate checks three things and blocks if any one fails:

1. Artifact policy (Nexus): no critical or high advisories, allowed licence, not a snapshot.
2. SAST: no critical or high open findings.
3. DAST: no high-risk alerts on the latest scan of the service.

Read the report: each blocker links to the article that fixes it. Fix, rebuild, re-scan, re-run the gate.
Do not re-run the gate hoping for a different answer: the inputs are the scan files, not luck.
