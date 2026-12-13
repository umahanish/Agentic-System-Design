# Lab 6: Subagents (25 minutes)

**Goal:** let the agent hand a side task to a child agent that has its own context and fewer tools, and get back only the answer.

**You edit:** `code/starter/subagents.py`, one region in `run_subagent()`.

![Subagents](../assets/subagents.svg)

## Background

`SubagentRunner.tool()` gives the parent an `Agent` tool with three inputs: `subagent_type`, `description` and `prompt`. The two subagents from `build.py`:

| Name | Tools | Turns | Use |
|---|---|---|---|
| `researcher` | `read_file`, `list_files` | 6 | Read logs and configs, answer in one line starting with `ROOT CAUSE:` |
| `helper` | `read_file`, `Agent` | 4 | Exists to show the depth limit |

The parent harness's `spawn()` creates the child: same model, same permission policy, same hooks, same budget and tracer, a **new** message list, a subset of the tools, `depth + 1`.

## Steps

1. Look up the definition; unknown type means a `ValueError` listing the known ones.
2. If `ctx.harness.depth >= self.max_depth`, raise a `RuntimeError` that tells the model to do the work itself.
3. Spawn the child with `ctx.harness.spawn(registry=..., system=..., max_turns=..., name=subagent_type)` and run it with the prompt.
4. Return only the child's final text, cut to `max_result_chars`.
5. Run `python check.py 6`.

## See it

```bash
python run_agent.py delegate --impl starter
python run_agent.py recurse --impl starter
```

The delegate run shows an indented `>> [researcher]` block whose tool calls never appear in the parent's messages. The recurse run ends with `max subagent depth (2) reached; do the work yourself`.

## Check

```bash
python check.py 6                    # Result: 6/6 passed.
```

## Checkpoint

- What does the parent's context gain from the researcher's two file reads? What does it save?
- Why must the child use the parent's permission policy and budget instead of its own?
- When is a subagent the wrong choice?

## Stretch

Run two researchers on two different questions and have the parent combine the answers. What changes if they run in parallel?
