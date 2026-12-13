# Code: a small agent harness, built in nine labs

Standard library only, Python 3.10 or newer. Everything runs offline on a mock model unless you pass `--live`.

```
code/
  run_agent.py          watch the harness run a demo task, step by step
  run_evals.py          the eval harness: 7 scenarios, code-graded, pass rate, exit code for CI
  check.py              check one lab: python check.py 3  (add --solution for the reference)
  capstone_example.py   a new tool, a hook and a scripted model: the capstone's starting point
  sdk_equivalent.py     the same agent as Claude Agent SDK options (Lab 9)
  requirements.txt      nothing required; optional packages for live runs
  solution/             the reference harness
  starter/              the same files with the lab parts cut out (generated, do not edit by hand)
  support/              mock model, live model, messages, pricing, workspace helpers (not part of the labs)
  tests/                the lab checks used by check.py
  workspace/            the files the agent works on; each run gets a fresh temporary copy
```

## How the harness fits together

| File | Lab | Main pieces |
|---|---|---|
| `solution/loop.py` | 1 | `agent_loop()`, `run_tools()`, `LoopResult` |
| `solution/tools.py` | 2 | `Tool`, `ToolRegistry` (definitions, validate, execute, limit_output), `safe_path()`, built-in tools |
| `solution/permissions.py` | 3 | `rule_matches()`, `PermissionPolicy.check()` |
| `solution/hooks.py` | 4 | `HookManager`, `block_exfiltration`, `redact_secrets`, `flag_injection`, `require_verification`, `safe_defaults()` |
| `solution/context.py` | 5 | `ContextManager` (should_compact, safe_to_compact, compact) |
| `solution/subagents.py` | 6 | `AgentDefinition`, `SubagentRunner` and its `Agent` tool |
| `solution/tracing.py` | 7 | `Tracer`, `Span`, `summarize()`, `render_tree()` |
| `solution/evals.py` | 8 | `Scenario`, checks, `run_scenario()`, `run_suite()`, `default_suite()` |
| `solution/harness.py` | all | `Harness`: wires the parts together, frozen system prompt, budget, Stop hooks |
| `solution/build.py` | all | `build_harness()`: default rules, hooks, subagents, one place to change the setup |

```mermaid
flowchart LR
    B[build.py<br/>build_harness] --> H[harness.py<br/>Harness.run]
    H --> L[loop.py]
    H --> K[hooks.py]
    H --> P[permissions.py]
    H --> T[tools.py]
    H --> C[context.py]
    H --> S[subagents.py]
    H --> R[tracing.py]
    E[evals.py] --> B
    L --> M[(support/mock_model.py<br/>or live_model.py)]
```

## Maintaining the module

- Edit `solution/`, never `starter/`. Lab parts are marked `# >>> LAB n: one-line task`, optional `# |` hint lines, then the reference code, then `# <<< LAB n`.
- Regenerate the starter: `python ../tools/make_starter.py`. Check it is in sync: `python ../tools/make_starter.py --check`.
- Regenerate the pictures: from the repository root, `python3 agent-harness-engineering/tools/gen_harness_visuals.py`.
- Before a class or a pull request: `python ../run_all_checks.py`.
