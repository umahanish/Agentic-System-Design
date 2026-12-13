# 1. Concepts: what an agent harness is

An agent is a model in a loop with tools. The model only ever does one thing: it reads a request and returns content, which may include a request to call a tool. Everything else is code around it. That code is the **harness**.

```mermaid
flowchart LR
    U([Task]) --> H
    subgraph H[Harness: code you own or configure]
        L[Agent loop] --> G[Permission gate]
        G --> T[Tools]
        T --> L
        L --> C[Context manager]
        K[Hooks] -.-> G
        K -.-> T
        S[Subagents] -.-> L
        O[Tracing, budgets] -.-> L
    end
    L <--> M[(Model)]
    H --> A([Answer, changes, trace])
```

**Harness engineering** is the discipline of designing that code: deciding what the agent may do, what it sees, when it stops, how it recovers, and how you will know what it did. A good model in a careless harness deletes files, leaks secrets and burns money. A modest model in a careful harness is useful and safe.

## The ten parts of a harness

| # | Part | Its job | Lab |
|---|---|---|---|
| 1 | Agent loop | Call the model, run the tools it asks for, send results back, stop for the right reason | 1 |
| 2 | Tool registry | Describe tools to the model, validate inputs, run them, turn failures into results the model can read | 2 |
| 3 | Permission gate | Decide allow or deny for every tool call: rules, a mode, a human approver | 3 |
| 4 | Hooks | Code that runs at fixed points (before a tool, after a tool, before stopping) and can block, rewrite or add context | 4 |
| 5 | Context manager | Keep the conversation under the context window: estimate tokens, compact at a safe point | 5 |
| 6 | Memory | Instructions and facts that survive across turns and sessions (here `AGENT.md`, in Claude Code `CLAUDE.md`) | 5 |
| 7 | Subagents | Hand a side task to a child agent with its own context and tools; get back only its answer | 6 |
| 8 | Budgets and limits | Max turns, max cost, max subagent depth, max output size, timeouts | 1, 6 |
| 9 | Observability | A trace of every model call and tool call with tokens, cost and the permission decision | 7 |
| 10 | Sandbox | Where tools actually run: a throwaway workspace, a container, no network by default | 2, [03](03-production-harness-design.md) |

## One turn, step by step

![One turn through the harness](assets/harness-turn.svg)

```mermaid
sequenceDiagram
    participant U as User
    participant H as Harness
    participant M as Model
    participant P as Permission gate
    participant T as Tool
    U->>H: task
    H->>H: UserPromptSubmit hooks, frozen system prompt + AGENT.md
    loop until end_turn, max turns or budget
        H->>H: compact if the context is nearly full
        H->>M: system, tools, messages
        M-->>H: content + stop_reason
        H->>H: append the content exactly as returned
        alt stop_reason = tool_use
            H->>H: PreToolUse hooks
            H->>P: check(tool, input)
            P-->>H: allow or deny + reason
            H->>T: run (only if allowed)
            T-->>H: result or error
            H->>H: PostToolUse hooks (redact, flag injection)
            H->>M: one user message with every tool_result
        else stop_reason = end_turn
            H->>H: Stop hooks (may send the model back to work)
        end
    end
    H-->>U: answer, subtype, usage, trace
```

### Stop reasons the loop must handle

| `stop_reason` | Meaning | What the harness does |
|---|---|---|
| `end_turn` | The model is done | Run Stop hooks, then return the answer |
| `tool_use` | The model wants one or more tools | Run each through hooks and the gate, send all results back in **one** user message |
| `max_tokens` | Output was cut off | Say so; do not run a half-written tool call |
| `refusal` | A safety classifier declined | Stop and report; with server-side fallbacks the API may already have retried on another model |
| `pause_turn` | A long server-side step paused | Send the conversation back to let it continue |

Every ending becomes the result **subtype**. The Agent SDK uses `success`, `error_max_turns`, `error_max_budget_usd` and `error_during_execution`; the lab harness uses the same names and adds `error_max_tokens` and `refusal` so students can see each stop reason on its own.

### Two rules that save you later

1. **The history is append-only.** Append the model's content exactly as it came back, thinking blocks included, and never edit earlier messages. Current Claude models check that replayed thinking belongs to the conversation, and prompt caching only works on an unchanged prefix. The one place you replace history is compaction, and you do it on purpose (Lab 5).
2. **Errors are results, not exceptions.** An unknown tool, a bad argument, a denied call, a crashing tool: each goes back to the model as a `tool_result` with `is_error: true` and a reason. The model can recover from a message. It cannot recover from a crashed harness.

## Permissions: who decides

![The permission gate](assets/permission-gate.svg)

Every tool call passes one function before it runs. The order matters, and it is the order the Claude Agent SDK uses:

1. **Hooks** (PreToolUse) can deny or rewrite first.
2. **Deny rules** win, in every mode, including `bypassPermissions`.
3. **Ask rules** go to the approver, in every mode.
4. **The permission mode**: `default`, `acceptEdits`, `plan`, `dontAsk`, `bypassPermissions`.
5. **Allow rules**.
6. **The approver callback** (`canUseTool` in the SDK): a human, a policy service, or nobody. Nobody means deny.

Rules name a tool and optionally a pattern: `run_command(rm *)`, `read_file(secrets/*)`, `edit_file(config/*)`.

> A prompt that says "never delete files" is a request. A deny rule `run_command(rm *)` is a guarantee. Put the things that must never happen in the gate and the hooks, not only in the prompt.

## Hooks: guarantees the prompt cannot give

| Event | When | Typical use in this module |
|---|---|---|
| `UserPromptSubmit` | Before the task reaches the model | Add today's date and the environment |
| `PreToolUse` | Before the gate | Block secrets and network exfiltration, rewrite unsafe input |
| `PostToolUse` | After the tool, before the model sees the result | Redact secrets, wrap instruction-like text as untrusted data |
| `Stop` | When the model wants to finish | Send it back if it changed a file without a dry run |
| `PreCompact` | Before compaction | Archive the full transcript |
| `SubagentStart`, `SubagentStop` | Around a child agent | Log and limit delegation |

Hooks **fail closed**: a crashing PreToolUse hook blocks the call, a crashing PostToolUse hook withholds the output. A safety check that fails open is not a safety check.

## Context and compaction

![Compaction](assets/context-compaction.svg)

Every turn re-sends the whole conversation. Long tasks (read twelve logs, then report) outgrow the window. The context manager estimates tokens each turn and, at a threshold (here 75 percent of the window), **compacts**: it asks the model to summarise the work so far, then replaces the history with one message holding the task, the summary and how to continue. Three rules:

- Never compact between a `tool_use` and its `tool_result`.
- The summariser must see tool calls and results, not only the chat, or facts get lost.
- Keep the system prompt and memory file out of the summary: they are re-sent every turn anyway, so they survive.

Claude Code does this automatically and re-reads `CLAUDE.md` after compaction. The Claude API also offers server-side compaction and context editing ([chapter 3](03-production-harness-design.md#3-compaction-choices)).

## Subagents: a fresh context for a side task

![Subagents](assets/subagents.svg)

The parent calls an `Agent` tool with a subagent type and a full prompt. The harness spawns a child with **its own empty context**, its own tool list and its own turn limit. The child's tool calls stay in the child; only its final text comes back as the tool result. That keeps the parent's context small and lets you give the child fewer powers (a read-only researcher). The child still goes through the same permission gate, its tokens count against the same budget, and a depth limit stops agents from spawning agents forever.

## Tracing and budgets

![A trace as a waterfall](assets/trace-waterfall.svg)

A trace is a tree of spans: one per session, model call, tool call, compaction and subagent, each with timing, tokens, cost and the permission decision. When a user says "the agent did something odd at 2 a.m.", the trace is the only honest answer. Budgets (max turns, max dollars, max depth) turn runaway loops into clean stops with a clear subtype.

## The two meanings of "harness"

People use "harness" for two different things, and both matter:

| | Agent harness | Eval harness |
|---|---|---|
| What it is | The runtime around the model that makes it an agent | The test rig that runs an agent on fixed scenarios and grades the results |
| Examples | Claude Code, the Claude Agent SDK, the code you build in Labs 1 to 7 | Lab 8's `run_evals.py`, the stage 4 scorecard in Beyond Prompt Engineering, public benchmark harnesses |
| Answers | "What is the agent allowed to do, and how does it run?" | "Does this agent, with this harness, still do the right thing?" |

![The eval harness](assets/eval-harness.svg)

They meet in practice: every change to the agent harness (a new rule, a new hook, a smaller window, a new model) should go through the eval harness before release. In Lab 8, removing one deny rule drops the pass rate from 7/7 to 3/7, and the suite says exactly which check failed.

## Glossary

| Term | Meaning |
|---|---|
| Agent harness | The code around a model that runs the agent loop, tools, permissions, context, hooks and tracing |
| Agent loop | Call model, run requested tools, send results, repeat until a stop reason |
| Tool result | The message that carries a tool's output (or error) back to the model, matched by `tool_use_id` |
| Permission mode | A global setting for how much runs without asking: `default`, `acceptEdits`, `plan`, `dontAsk`, `bypassPermissions` |
| Deny, ask, allow rules | Patterns like `run_command(rm *)` checked in that order before the mode and the approver |
| Approver | The callback that decides calls no rule covers (`canUseTool` in the Agent SDK) |
| Hook | Code that runs at a fixed event and can block, rewrite or add context |
| Fail closed | When a safety check itself fails, the action is blocked, not allowed |
| Compaction | Replacing a long history with a summary so the task can continue |
| Memory file | Instructions loaded into every session: `AGENT.md` here, `CLAUDE.md` in Claude Code |
| Subagent | A child agent with its own context and tools; only its final answer returns |
| Span | One timed step in a trace, with a parent, attributes and a status |
| Subtype | Why a run ended: `success`, `error_max_turns`, `error_max_budget_usd`, `error_during_execution` (the labs add `error_max_tokens` and `refusal`) |
| Prompt injection | Instructions hidden in data the agent reads (a ticket, a web page) that try to redirect it |
| Spill file | Where the harness saves tool output too long to send to the model |
| Eval harness | A rig that runs fixed scenarios through an agent and grades each run with code |

## Quiz

1. The model returns two `tool_use` blocks. How many user messages does the harness send back, and what is in them?
2. A run is in `bypassPermissions` mode and the policy has the deny rule `run_command(rm *)`. The model asks to run `rm -rf /tmp/x`. What happens, and why is that order the right one?
3. Your PostToolUse redaction hook raises an exception. Should the model see the raw tool output? Why or why not?
4. Why must compaction never happen while a `tool_use` is waiting for its `tool_result`?
5. A subagent ran six tool calls. What does the parent's context gain from that work?
6. Name two things an eval harness can catch that a unit test of the agent harness cannot.

Answers are in the [trainer guide](trainer-guide.md#quiz-answers).
