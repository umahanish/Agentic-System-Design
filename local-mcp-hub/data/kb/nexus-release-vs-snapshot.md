---
title: Nexus: release and snapshot repositories
tags: [nexus, artifacts, maven, npm, snapshot, release]
owner: Build and release team
updated: 2026-09-01
---
- `maven-releases` and `npm-hosted` hold versions that never change. Production deploys come only from here.
- `maven-snapshots` holds `-SNAPSHOT` builds that are overwritten on every build. They can never be released.

To release: tag the commit, let the pipeline build without `-SNAPSHOT`, and check the version with the policy check
(`check_policy` on the artifact repository server) before you deploy.
