---
title: Fixing SQL injection findings (SAST and DAST)
tags: [sast, dast, CWE-89, python.lang.security.audit.formatted-sql-query, 40018, sql-injection]
owner: AppSec team
updated: 2026-11-30
---
A SQL injection finding means user input becomes part of a SQL statement.
The SAST rule `python.lang.security.audit.formatted-sql-query` finds it in code; ZAP rule 40018 finds it on the running site.

Fix:
1. Use a parameterised query: `cursor.execute("SELECT * FROM orders WHERE id = %s", (order_id,))`.
2. Never build SQL with f-strings, `+` or `%` on user input.
3. Validate the input type on the server (an order id is an integer).
4. Re-run the scan. The release gate blocks until the finding is gone.

Do not mark the finding as a false positive to pass the gate. A waiver needs AppSec sign-off (see policy-waiver).
