# Rollout plan: <name>, release <version>

> Stage 8.

## What is in the release

| Part | Version or digest |
|---|---|
| Agent image | |
| Model server image | |
| Prompts and tool descriptions | |
| Model ID or revision | |
| Tool scopes and policy | |
| Configuration and flags | |
| Eval suite version passed | |

## Steps and gates

| Step | Traffic | Minimum requests | Minimum time | Gates (roll back if) |
|---|---|---|---|---|
| 0 | Offline eval gate | | | Any suite under threshold |
| 1 | 1% (staff first if possible) | 500 | | Errors +0.5 points; eval score -2 points |
| 2 | 5% | | | As above, plus p95 +20%; cost per task +15% |
| 3 | 25% | | | As above |
| 4 | 50% | | | As above |
| 5 | 100% | | | As above |

## Rollback

| Item | Value |
|---|---|
| How (command or pipeline) | |
| Who may trigger it | Anyone on call, without asking |
| Last rehearsed | |
| Data and sessions in flight | |

## Hypercare

| Item | Value |
|---|---|
| Duration and end date | |
| Extra on-call | |
| Daily review (dashboards and sampled conversations) | |
| Support to engineering fast path | |

## Communication

| Who | What | When |
|---|---|---|
