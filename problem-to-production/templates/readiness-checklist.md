# Production readiness checklist: <name>, release <version>

> Stage 7. Every line needs evidence: a link to a dashboard, a test result or a signed document. Any open
> blocker means NO-GO. Lab 7's `readiness()` applies the same rule.

| # | Area | Item | Blocker? | Evidence | Owner | Done |
|---|---|---|---|---|---|---|
| 1 | Product | Requirements and "never" list met by the eval suite | Yes | | | |
| 2 | Quality | Release candidate passes all suites; no worse than production | Yes | | | |
| 3 | Safety | Red-team findings fixed or formally accepted | Yes | | | |
| 4 | Security | Threat model controls tested; penetration test closed | Yes | | | |
| 5 | Security | Tool gateway default deny; step-up and approval tested | Yes | | | |
| 6 | Security | Images signed, scanned, deployed by digest; model revision pinned | Yes | | | |
| 7 | Data | PII never reaches the enterprise API, logs or traces (tested) | Yes | | | |
| 8 | Data | DPIA signed; retention set for sessions, logs, traces, audit | Yes | | | |
| 9 | Capacity | Load test at 2x forecast peak; knee and capacity per replica known | Yes | | | |
| 10 | Capacity | Provider rate limits raised for peak with margin | Yes | | | |
| 11 | Reliability | SLOs and burn-rate alerts live, routed to an accepted on-call rota | Yes | | | |
| 12 | Reliability | Failover drill run; circuit breaker in place | Yes | | | |
| 13 | Reliability | Restore from backup tested and timed | Yes | | | |
| 14 | Operations | Runbooks for the top failures, reviewed by on-call | Yes | | | |
| 15 | Operations | Kill switches per tool, per agent and release rollback, each used once | Yes | | | |
| 16 | Cost | Limits per turn and session; cost alerts; spend alerts at providers | Yes | | | |
| 17 | Governance | Model cards; AI risk record; regulator notifications if needed | Yes | | | |
| 18 | Support | Support team trained; hand-off to people tested | Yes | | | |
| 19 | Customers | Customers told they talk to an AI; a person is always reachable | Yes | | | |
| 20 | Release | Rollout plan with gates approved | Yes | | | |

## Decision

| GO / NO-GO | Date | Open blockers | Decided by |
|---|---|---|---|
