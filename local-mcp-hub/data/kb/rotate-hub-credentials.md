---
title: Rotating a hub client secret or API key
tags: [hub, credentials, api-key, rotation, security]
owner: Platform team
updated: 2026-12-30
---
Run `python hub.py rotate <client>`. The new secret is written to `.hub/credentials/<client>.txt`
and the old one stops working at once. Apps that read the credentials file pick it up on their next token request.
For an API key, update the AI client (for Claude Code: set LOCAL_HUB_API_KEY again and restart it).
