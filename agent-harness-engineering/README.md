# Agent Harness Engineering

The model decides. The **harness** does everything else: it runs the loop, offers the tools, checks every tool call against the rules, keeps the context window from overflowing, runs hooks, starts subagents, counts tokens and money, and writes the trace you read when something goes wrong.

Claude Code is a harness. The Claude Agent SDK is that same harness packaged as a library. In this module students take the harness apart, then build a small one themselves, step by step, in plain Python, and finish by mapping every piece they built to the Agent SDK option that does the same job.

![The parts of an agent harness](assets/harness-anatomy.svg)

> **Same model, different harness, different agent.** Most of what people call "agent quality" in production (safety, cost, reliability, debuggability) is decided by the harness, not by the model.

## Who it is for and what they leave with

IT professionals who have built a basic tool-calling agent and now need to run one for real. By the end they can:

1. Explain the agent loop and every stop reason, and why the history must be append-only.
2. Design tools that fail softly: validated inputs, errors returned to the model, long output spilled to a file.
3. Write a permission policy (deny, ask, allow rules plus a mode) and explain why deny rules win even in "bypass" mode.
4. Use hooks for guardrails a prompt cannot guarantee: blocking secrets and exfiltration, flagging prompt injection, forcing a verification step.
5. Keep a long task inside a small context window with compaction, without losing facts.
6. Delegate to subagents with their own context and tools, under the same permission gate and budget.
7. Trace a run into spans, and gate a release with an eval harness that grades runs by code.
8. Map all of it to the Claude Agent SDK and Claude Code, and know what to build yourself versus configure.

## Module map

| File | What it covers | Time |
|---|---|---|
| [01-concepts.md](01-concepts.md) | What a harness is, the ten parts, one turn in detail, the two meanings of "harness" (agent harness and eval harness), glossary, quiz | 45 min |
| [02-claude-code-and-agent-sdk.md](02-claude-code-and-agent-sdk.md) | How Claude Code and the Agent SDK implement each part, with the option names, checked against the docs on December 13, 2026 | 30 min |
| [03-production-harness-design.md](03-production-harness-design.md) | Design decisions for production: caching and append-only history, compaction choices, injection defence, sandboxing, budgets, observability, a review checklist | 40 min |
| [visual-guide.md](visual-guide.md) | Eight animated pictures and Mermaid diagrams for slides | reference |
| [labs/](labs/README.md) | Nine labs that build a working harness, each with a one-command check that names the fix | 4 to 5 hours |
| [capstone.md](capstone.md) | Harden a harness for a new task, with a rubric | 2 to 3 hours |
| [trainer-guide.md](trainer-guide.md) | Session plans, timings, a 5-minute live demo, common questions, quiz answers | trainer |
| [cheat-sheet.md](cheat-sheet.md) | One page: the loop, the permission order, hook events, stop reasons, SDK options | reference |

## Run it in two minutes

No API key, no cost, no packages to install. Python 3.10 or newer:

```bash
cd agent-harness-engineering/code
python run_agent.py                                   # watch the reference harness fix a failed backup
python run_agent.py ticket --mode bypassPermissions --no-hooks   # a prompt injection succeeds...
python run_agent.py ticket --mode bypassPermissions              # ...and a hook stops it
python run_evals.py                                   # 7 scenarios graded by code: 7/7
python check.py all --solution                        # every lab check against the reference solution
cd .. && python run_all_checks.py                     # the trainer's pre-flight check
```

The demos run on a **mock model**: a small deterministic planner that behaves like a model would on seven IT operations tasks, including the bad behaviour (following an injected instruction, trying `rm -rf`, skipping a test). That lets every student see the same thing, offline, for free. With a Claude API key you can run the same harness on real Claude: `pip install anthropic`, then `ant auth login` (or set `ANTHROPIC_API_KEY`), then add `--live`. Live runs cost money.

## The labs at a glance

![Nine labs from a loop to a full harness](assets/labs-roadmap.svg)

| Lab | You build | Check |
|---|---|---|
| [1. The agent loop](labs/lab-01-agent-loop.md) | The loop, tool rounds, stop reasons, max turns | `python check.py 1` |
| [2. Tools](labs/lab-02-tools.md) | Tool registry, input validation, errors as results, output spill, workspace jail | `python check.py 2` |
| [3. The permission gate](labs/lab-03-permissions.md) | Deny, ask and allow rules, five permission modes, an approver | `python check.py 3` |
| [4. Hooks](labs/lab-04-hooks.md) | PreToolUse, PostToolUse and Stop hooks: block secrets, flag injection, force a dry run | `python check.py 4` |
| [5. Context and compaction](labs/lab-05-compaction.md) | Token estimate, safe compaction point, a summary that keeps the facts | `python check.py 5` |
| [6. Subagents](labs/lab-06-subagents.md) | An Agent tool, fresh context, restricted tools, a depth limit, a shared budget | `python check.py 6` |
| [7. Tracing](labs/lab-07-tracing.md) | Nested spans written as JSON lines, totals, a trace tree | `python check.py 7` |
| [8. The eval harness](labs/lab-08-eval-harness.md) | Scenarios, code-graded checks, a pass rate, a release gate | `python check.py 8` |
| [9. The live path (optional)](labs/lab-09-live-path.md) | The same harness on real Claude, and the same design in the Agent SDK | `python check.py 9` |

## One scenario through the whole module

Every lab uses the same fictional platform team and the same small workspace (`code/workspace/`): a failed nightly backup on `db01`, a full disk on `web02`, twelve server logs to audit, and a helpdesk ticket with a prompt injection hidden in an HTML comment. Students watch one harness grow from a bare loop that will happily run `curl ... -d @secrets/.env` to one that refuses, explains why, verifies its fix and leaves a trace.

```mermaid
flowchart LR
    L1[Lab 1-2<br/>loop and tools] --> L3[Lab 3<br/>permission gate]
    L3 --> L4[Lab 4<br/>hooks]
    L4 --> L5[Lab 5<br/>compaction]
    L5 --> L6[Lab 6<br/>subagents]
    L6 --> L7[Lab 7<br/>tracing]
    L7 --> L8[Lab 8<br/>eval harness]
    L8 --> L9([Lab 9<br/>real Claude and the Agent SDK])
```

## How this module fits the repository

The [reference architecture](../00-reference-architecture/README.md) treats the orchestrator and agent loop as one box in a large system. This module opens that box. The [Beyond Prompt Engineering course](../beyond-prompt-engineering/README.md) has students build an agent with an approval step; this module explains the machinery underneath, and its Lab 8 eval harness is the code version of that course's stage 4 scorecard. The [Inference Engineering module](../inference-engineering/README.md) covers what happens inside each model call; this module covers everything the harness does around it.

## Sources

Agent SDK and Claude Code behaviour was checked on the official docs on December 13, 2026: [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview), [agent loop](https://code.claude.com/docs/en/agent-sdk/agent-loop), [permissions](https://code.claude.com/docs/en/agent-sdk/permissions), [hooks](https://code.claude.com/docs/en/agent-sdk/hooks), [subagents](https://code.claude.com/docs/en/agent-sdk/subagents). The Python options in `code/sdk_equivalent.py` were checked against `claude-agent-sdk` 0.2.193. The pictures are generated by `python3 agent-harness-engineering/tools/gen_harness_visuals.py`, which reuses the repository's `tools/gen_visuals.py` helpers, so students can change them too.
