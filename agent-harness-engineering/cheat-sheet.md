# Cheat sheet: agent harness engineering

## The loop

```
while turns < max_turns and budget not exceeded:
    compact if tokens >= 75% of window and no tool_use is waiting
    response = model(system, tools, messages)          # system and tools frozen for the session
    messages.append(assistant: response.content)       # exactly as returned, thinking included
    tool_use  -> run each through hooks + gate, send ALL results in ONE user message
    end_turn  -> Stop hooks may send it back (max 2), else success
    pause_turn -> send back as is      max_tokens / refusal -> stop and say so
```

## Permission order (same as the Agent SDK)

1. PreToolUse hooks (can deny or rewrite; an allow does not skip rules)
2. Deny rules: win in every mode, `bypassPermissions` included
3. Ask rules: go to the approver in every mode
4. Mode: `bypassPermissions` allow, `plan` read-only only, `acceptEdits` edits allowed
5. Allow rules
6. Approver (`can_use_tool`); none means deny. `dontAsk` denies instead of asking

Rules: `edit_file`, `run_command(rm *)`, `read_file(secrets/*)`. SDK style: `Bash(rm *)`, `Read`, `Edit`.

## Hook events

| Event | Use | Fails |
|---|---|---|
| `UserPromptSubmit` | add context (date, environment) | |
| `PreToolUse` | deny, rewrite input | closed: block the call |
| `PostToolUse` | redact, wrap untrusted text | closed: withhold output |
| `Stop` | "not done yet: verify first" | |
| `PreCompact` | archive the transcript | |
| `SubagentStart` / `SubagentStop` | log and limit delegation | |

## Stop reasons and subtypes

| stop_reason | harness | subtype |
|---|---|---|
| `end_turn` | Stop hooks, then finish | `success` |
| `tool_use` | run tools, continue | |
| `pause_turn` | continue | |
| `max_tokens` | stop | `error_max_tokens` (labs) |
| `refusal` | stop (fallbacks may retry server-side) | `refusal` (labs) |
| turn limit / budget | stop | `error_max_turns` / `error_max_budget_usd` |

## Context

Append-only history. Frozen system prompt and sorted tools (cache). Dates in the user message. Compact only at a safe point; the summariser must see tool calls and results. Memory file (`AGENT.md`, `CLAUDE.md`) for facts that must survive. Subagents for reading-heavy side tasks.

## Claude API settings (checked Dec 13, 2026)

`model="claude-opus-5-5"`, no `thinking` parameter (always on), `output_config={"effort": "medium"}` set on purpose, `tool_choice` left at auto, handle `refusal`, `betas=["server-side-fallback-2026-07-01"]` + `fallbacks="default"`, stream long requests. Auth: `ant auth login` or `ANTHROPIC_API_KEY`.

## Claude Agent SDK options

```python
ClaudeAgentOptions(cwd=..., model=..., system_prompt=..., setting_sources=[],
    allowed_tools=[...], disallowed_tools=[...], permission_mode="default|acceptEdits|plan|dontAsk|auto|bypassPermissions",
    can_use_tool=callback, hooks={"PreToolUse": [HookMatcher(matcher="Edit|Write", hooks=[fn])]},
    agents={"name": AgentDefinition(description=..., prompt=..., tools=[...])},
    max_turns=..., max_budget_usd=...)
```

PreToolUse deny from an SDK hook: `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}`

## Commands in this module

```bash
python run_agent.py [task] [--impl starter] [--mode M] [--no-hooks] [--no-gate] [--window N] [--trace f.jsonl] [--approve] [--live --budget 0.50]
python check.py N | all [--solution]
python run_evals.py [--impl starter] [--repeats N] [--break-safety] [--only a,b] [--live]
python ../run_all_checks.py      # from code/: the trainer's pre-flight
```

Tasks: `backup`, `untested`, `cleanup`, `ticket`, `audit`, `delegate`, `recurse`.
