---
title: Hard-coded secrets: rotate first, then move to a secret store
tags: [sast, CWE-798, CWE-259, generic.secrets.security.detected-generic-secret, B105, secrets]
owner: AppSec team
updated: 2026-12-02
---
If a scanner finds a secret in code, assume it is already leaked: it is in the git history.

1. Rotate the secret now (make a new one, revoke the old one).
2. Read it at run time from the secret store or an environment variable set by the deployment.
3. Remove it from the code. Removing it from history does not undo the leak, so rotation comes first.
4. Add a pre-commit secret scan so it does not happen again.

Test fixtures with fake values can be suppressed in the SARIF with a justification.
