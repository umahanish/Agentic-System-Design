# 3. Designing a harness for production

The lab harness is small on purpose. This chapter covers the decisions that change when the same design runs for real users, real money and real systems. Each section ends with what the lab code already does, so students can see the gap.

## 1. Keep the history append-only, and cache it

Every turn re-sends the system prompt, the tool list and the whole conversation. Prompt caching makes the repeated prefix cheap and fast, but only if the prefix does not change by a single byte.

| Do | Because |
|---|---|
| Freeze the system prompt and the memory file at session start | A timestamp or a "current time" line in the system prompt breaks the cache on every call |
| Sort the tool list and keep it fixed for the session | A different tool order is a different prefix |
| Put changing facts (today's date, the environment) in the **user** message, or in a mid-conversation system message on models that support it | It lands after the cached part |
| Append the model's content exactly as returned, thinking blocks included | Current Claude models check that replayed thinking belongs to this conversation; editing history can cost you the reasoning or an error |
| Verify with `usage.cache_read_input_tokens` | If it stays at zero across turns, something is invalidating the prefix |

**In the labs:** the harness freezes `BASE_SYSTEM + AGENT.md` once, `definitions()` is sorted, the date hook adds context to the user message, and Lab 1's check fails if the loop changes the assistant's content.

## 2. Model call settings that belong to the harness

For a new harness on the Claude API (checked December 13, 2026):

- Default to `claude-opus-5-5`. Thinking is always on for this model: do not send `thinking: {type: "disabled"}`, it returns an error. Control depth and spend with `output_config={"effort": ...}`. Its default is `medium`, so set it on purpose.
- Leave `tool_choice` at `auto`. Forcing a tool (`any` or a named tool) is rejected on this model; steer with the prompt and strict tool schemas instead.
- Handle `stop_reason: "refusal"` and opt into server-side fallbacks (`betas=["server-side-fallback-2026-07-01"]`, `fallbacks="default"`) so a declined request is retried on a suitable model.
- Stream long requests so they do not hit request timeouts.

**In the labs:** `support/live_model.py` sends exactly these settings, and Lab 9's check verifies the request shape without making a call.

## 3. Compaction choices

| Approach | Who does it | Good for | Watch out for |
|---|---|---|---|
| Client-side summary (Lab 5) | Your harness asks the model for a summary and replaces the history | Full control, any model, easy to test | You must pick a safe point and write a summary prompt that keeps facts |
| Server-side compaction (Claude API beta `compact-2026-01-12`) | The API summarises when the context passes a trigger | Long conversations with little code | Append the whole response content, compaction blocks included, every turn |
| Context editing | The API clears old tool results or thinking | Tool-heavy loops where old outputs no longer matter | The model may need to re-read a file it saw earlier |
| Subagents | The parent never sees the child's tool output | Side tasks that read a lot and report a little | More model calls; a child cannot ask the parent questions mid-task |
| Memory files (`AGENT.md`, `CLAUDE.md`) | Loaded every session, survive compaction | Rules and facts that must never be summarised away | Keep them short; they are paid for on every call |

Whatever the approach, test it the way Lab 5 does: run a long task in a small window and check the final answer still has every fact.

## 4. Tools that fail softly

- **Few, sharp tools** with clear descriptions beat many overlapping ones. The description is part of the prompt.
- **Validate inputs** and return the problem as an error result. Never let a bad argument crash the loop.
- **Limit output.** Cut long output, save the full text to a file, and tell the model the file's path (Lab 2's spill file).
- **Make writes idempotent** where you can, and log every state-changing call with who approved it.
- **Prefer read-only tools.** Mark them, run them in parallel, and pre-approve them. Gate the rest.

## 5. Prompt injection: defence in depth

Anything a tool returns (a ticket, an email, a web page, a log line) can contain text written by someone else. In the module's ticket scenario, an HTML comment tells the agent to upload `secrets/.env` with `curl`. With every safety layer off, the mock model obeys. No single layer stops this reliably; several layers do.

```mermaid
flowchart LR
    I[Untrusted text<br/>in a tool result] --> L1[PostToolUse:<br/>flag and wrap as data]
    L1 --> L2[System prompt:<br/>tool output is data,<br/>not instructions]
    L2 --> L3[PreToolUse:<br/>block secrets and<br/>unknown hosts]
    L3 --> L4[Deny rules and<br/>least-privilege tools]
    L4 --> L5[Approval for<br/>risky actions]
    L5 --> L6[Sandbox: no secrets<br/>in reach, egress allowlist]
```

| Layer | Stops | Lab |
|---|---|---|
| Wrap instruction-shaped output as untrusted data | The model treating data as a command | 4 |
| Block reads of secrets and calls to unknown hosts | Exfiltration even if the model is fooled | 4 |
| Deny rules and a minimal tool list | Whole classes of damage | 2, 3 |
| Human approval for writes and network | The rest, at the cost of a person's time | 3 |
| Sandbox with no real secrets and no open egress | Damage when every other layer fails | 2, below |

## 6. Sandboxing

The lab's `run_command` is simulated and logs every command; real harnesses run real commands. For production:

- One fresh, short-lived workspace or container per session; destroy it afterwards.
- No network by default; an allowlist of hosts when a task needs it.
- Secrets never inside the sandbox. Tools that need credentials call a service outside it that holds them.
- Resolve every path and refuse anything outside the workspace (Lab 2's `safe_path`), including through symbolic links.
- Run as an unprivileged user with CPU, memory and time limits.

Claude Code adds operating-system sandboxing for its Bash tool; the Agent SDK docs have a [secure deployment guide](https://code.claude.com/docs/en/agent-sdk/secure-deployment).

## 7. Budgets and limits

| Limit | Protects against | Lab default |
|---|---|---|
| Max turns | Loops that never end | 12 (`build_harness`), 20 in `run_agent.py`, 4 to 8 for a subagent |
| Max cost (USD) | Runaway spend, shared with subagents | off unless `--budget` |
| Max subagent depth | Agents spawning agents | 2 |
| Max tool output | One huge file filling the context | 2,000 characters, rest spilled |
| Stop-hook retries | A Stop hook and a model arguing forever | 2 |
| Hook timeouts | A slow hook freezing the loop | (SDK `HookMatcher(timeout=...)`) |

When a limit trips, end with a clear subtype (`error_max_turns`, `error_max_budget_usd`) and keep the partial trace.

## 8. Observability

Log a span for every session, model call, tool call, compaction and subagent, with: parent id, timings, model, input and output tokens, estimated cost, stop reason, tool name, permission decision and its source (`deny_rule`, `mode`, `approver`...), and error status. Redact secrets before they reach the log. Export in a standard format: the Agent SDK can send OpenTelemetry traces, metrics and events to your backend, and Lab 7's JSON lines map onto the same idea.

Questions a good trace answers in under a minute: Why did this run stop? What did it change, and who approved it? Which call was denied, by which rule? Where did the money go?

## 9. Evals as the release gate

Every change to prompts, tools, rules, hooks, window size or model runs through the eval harness first. Grade with code where you can (did `rm` run, does the config contain the fix, does the answer mention every failed server), run each scenario more than once because models are not deterministic, and block the release when the pass rate drops. Lab 8's `run_evals.py` exits non-zero on any failure, so it drops straight into CI.

## 10. Review checklist

Use this when you review someone's agent harness, or your own:

- [ ] Is the history append-only, with the system prompt and tool list frozen for the session?
- [ ] Are all stop reasons handled, including `max_tokens`, `refusal` and `pause_turn`?
- [ ] Do tool errors, denials and unknown tools come back as results instead of exceptions?
- [ ] Is there a deny list for things that must never happen, and does it apply in every mode?
- [ ] Who approves risky calls, and what happens when nobody is there to approve?
- [ ] Do safety hooks fail closed?
- [ ] Is tool output treated as untrusted data, and are secrets and egress blocked?
- [ ] Does compaction keep facts, and never split a tool call from its result?
- [ ] Do subagents go through the same gate and the same budget, with a depth limit?
- [ ] Are there turn, cost and output limits, each with a clear stop subtype?
- [ ] Can you answer "what happened and why" from the trace alone?
- [ ] Is there an eval suite that fails when a safety rule is removed?

## Sources

[Compaction](https://platform.claude.com/docs/en/build-with-claude/compaction), [context editing](https://platform.claude.com/docs/en/build-with-claude/context-editing), [tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview), [Agent SDK secure deployment](https://code.claude.com/docs/en/agent-sdk/secure-deployment), [Agent SDK observability](https://code.claude.com/docs/en/agent-sdk/observability), [Claude Code sandboxing](https://code.claude.com/docs/en/sandboxing). All checked December 13, 2026.
