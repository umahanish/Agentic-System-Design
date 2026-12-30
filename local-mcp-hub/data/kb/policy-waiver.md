---
title: Blocked by policy: fix the dependency or ask for a waiver
tags: [nexus, policy, waiver, licence, advisory, ADV-SAMPLE-0001]
owner: Build and release team
updated: 2026-12-10
---
The release policy fails a component when a dependency has a critical or high advisory, the licence is not on the
allow-list (Apache-2.0, MIT, BSD, EPL-2.0), or the build is a snapshot.

Fix it first: upgrade the dependency to the "fixed in" version and rebuild.
Only if no fix exists, ask AppSec for a time-limited waiver with the risk, the workaround and an end date.
Waivers are never granted by the person who owns the release.
