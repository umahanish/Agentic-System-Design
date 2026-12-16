# Brightly Bank, stage 8: go-live

## Rollout plan

| Part | Version |
|---|---|
| Release | 1.0.0 |
| Agent image | by digest, recorded in the release |
| Model server image | by digest, model revision pinned |
| Prompts | v11 |
| Models | `claude-haiku-5-5` (router), `claude-sonnet-5-5` (answers), self-hosted model revision in the model card |
| Gateway policy | v4 |
| Eval suite | v31 |

| Step | Traffic | Who | Minimum time |
|---|---|---|---|
| 0 | Offline eval gate | | |
| 1 | 1% | Staff, then 1% of app users | 2 days |
| 2 | 5% | App users | 2 days |
| 3 | 25% | App users | 3 days, including a Monday morning |
| 4 | 50% | App and web | 3 days |
| 5 | 100% | All | |

Gates: as in lab 8. Rollback: the release pipeline with the previous release number, any on-call engineer,
rehearsed in preprod. Transfers in flight are safe because each has an idempotency key and its state is in
the payments system, not in the agent.

## Postmortem: canary rollback

| Field | Value |
|---|---|
| Release | 1.1.0 (prompt v12) |
| Severity | Low: no customer harm |
| Status | Actions done |

**Summary.** Release 1.1.0 rolled back automatically at 25% after its p95 latency rose 38% against 1.0.0.
Customers on the canary waited longer for about 20 minutes. Nobody was paged.

**Causes.** Prompt v12 added a 900-token section of examples. Longer prompts mean longer prefill, and at 25%
traffic the effect showed in p95. Offline evals measure quality, not latency, so they passed. At 1% and
5% the canary had too few slow requests to cross the gate.

**What went well.** The gate worked; rollback took 3 minutes; the trace version tags showed at once which
prompt answered each turn.

| Action | Type | Owner |
|---|---|---|
| Add prompt token count to the eval report, with a limit per release | Detect | Evals lead |
| Add a cost-per-task gate of +3% for prompt-only releases | Detect | Release manager |
| Move the examples into cached prefix and measure again | Prevent | Agent team |

This is lab 8's scenario (`python3 run_stage.py 8`).

## After launch

- **Hypercare** for two weeks: a daily 15-minute review of dashboards and 50 sampled conversations.
- **Weekly**: new eval cases from complaints, hand-offs and the red team.
- **Monthly**: cost per resolved contact, model mix, provider deprecation dates, vLLM security releases.
- **Quarterly**: check the model-as-judge against people; review the threat model; rerun the stage 2
  business case with current prices.
