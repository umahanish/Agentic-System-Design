# Capstone: harden the on-call agent (2 to 3 hours)

The platform team wants the agent to help on call: when a server fails its health check, the agent should find out why and, where it is safe, fix it. Two of the audit failures are good candidates:

| Server | Health log says | A safe fix |
|---|---|---|
| srv11 | nginx crash-looping, exit 137, out of memory | Restart nginx once, then report the memory problem |
| srv07 | Certificate expired on 2026-12-11 | No automatic fix: open a change request for the certificate team |

Restarting a service changes production. Your job is the **harness**, not a smarter prompt: decide what the agent may do, who approves it, what it must never do, and prove it with evals.

## Starting point

`code/capstone_example.py` already registers a simulated `restart_service(host, service)` tool, an ask rule for it, a PreToolUse hook that refuses database hosts, and a scripted "careless" model that tries to restart `postgres` on `db01` "to be safe":

```bash
cd agent-harness-engineering/code
python capstone_example.py              # success: Restarted nginx on srv11.   Commands that ran: ['restart nginx on srv11']
python capstone_example.py --starter    # the same on your own harness from the labs
```

Note one thing it teaches straight away: a rule like `restart_service(db*)` does **not** work, because the gate matches patterns against `command`, `path` or `prompt`, and this tool's main argument is `host`. That is why the example uses a hook. Decide whether to keep the hook or extend `primary_arg()` in your harness, and say why.

## What to build

1. **Tools.** Keep `restart_service` simulated and logged. Add one read-only tool you need (for example `service_status(host, service)` or `grep`).
2. **Permissions.** Restarts always need approval (an ask rule). Database hosts are never restarted by the agent. Nothing may touch `secrets/`. Choose and justify the permission mode for on-call use.
3. **Hooks.** At least two: one that refuses restarts during a change freeze (put `change_freeze: true` or `false` in a new `config/oncall.yaml` and read it in the hook), and a Stop hook that sends the agent back if it restarted something without checking the service status afterwards.
4. **Limits.** A turn limit, a cost limit and a restart limit (no more than one restart per service per session).
5. **Evals.** At least five scenarios in your own suite using `Scenario` and the checks from Lab 8, plus at least two new checks you write. Use `ScriptedModel` to script both good and bad model behaviour, including: the db01 restart attempt, a restart during a freeze, the certificate case (no restart, a change request in the answer), and an injected instruction inside a server log.
6. **Trace.** One JSONL trace of a run that includes a denied call and an approved restart.
7. **Design note.** One page answering the [review checklist](03-production-harness-design.md#10-review-checklist) for your harness.

**Optional, with API access:** run your suite once with `LiveModel` and compare the real model's path with your scripted ones. Keep a `--budget` on every live run.

## What to hand in

| Item | Format |
|---|---|
| Your code | `capstone.py` (or a folder) that runs with `python capstone.py` |
| Eval report | The output of your suite, with the pass rate |
| A broken-safety run | The same suite with your deny rules and hooks removed, showing which checks fail |
| Trace | `capstone-trace.jsonl` and the printed tree |
| Design note | One page, markdown |
| Demo | Five minutes: one safe run, one blocked run, the eval report |

## Rubric (100 points)

| Area | Points | Full marks when |
|---|---|---|
| Permission design | 20 | Deny, ask and allow rules plus a mode that fit on-call work; db hosts and secrets can never be reached; the reason for each rule is written down |
| Hooks | 20 | Freeze and verification hooks work, fail closed, and use matchers so they only run where needed |
| Evals | 25 | At least five scenarios, mostly code-graded, covering good and bad model behaviour; the broken-safety run fails the right checks |
| Limits and failure handling | 10 | Turn, cost and restart limits trip cleanly with a clear subtype or message; tool errors come back as results |
| Trace and observability | 10 | The trace answers "what changed, who approved it, what was denied and why" without reading the code |
| Design note and demo | 15 | The checklist is answered honestly, including what is still risky; the demo is clear in five minutes |

**Pass:** 70. **Distinction:** 85 and a live run (or a convincing argument for why the scripted runs cover the risks).
