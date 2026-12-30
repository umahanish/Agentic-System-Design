---
title: Command injection (CWE-78)
tags: [sast, CWE-78, py/command-line-injection, subprocess]
owner: AppSec team
updated: 2026-11-12
---
A command line built from user input lets an attacker run their own commands.

- Call `subprocess.run(["tool", "--sku", sku])` with a list, never `shell=True` with user input.
- Allow only the values you expect (an SKU matches `^[A-Z0-9-]{4,20}$`).
- Run the worker with the least privilege it needs.
