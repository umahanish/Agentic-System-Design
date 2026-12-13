# 2. Claude Code and the Claude Agent SDK as harnesses

Claude Code is the agent harness Anthropic ships for coding and operations work. The **Claude Agent SDK** (`claude-agent-sdk` for Python, `@anthropic-ai/claude-agent-sdk` for TypeScript) is the same harness packaged as a library: you call `query(prompt, options)` and it runs the loop, the built-in tools, permissions, hooks, compaction, subagents and cost tracking for you.

So why build one in the labs? For the same reason network engineers learn TCP before they configure a load balancer: every option in the SDK is a decision you now understand, and when the SDK does something surprising you know where to look.

> Checked against the official docs on **December 13, 2026** and `claude-agent-sdk` 0.2.193. The SDK moves fast: re-check option names on the [Agent SDK docs](https://code.claude.com/docs/en/agent-sdk/overview) before you teach from this page.

## Part by part: what you built, what the SDK gives you

| Part | In this module | Claude Agent SDK | Claude Code (the CLI) |
|---|---|---|---|
| Agent loop | `loop.py`, `agent_loop()` | `query(prompt, options)` streams messages; ends with a `ResultMessage` | The interactive session |
| Turn limit | `max_turns` | `max_turns` | Same setting in headless mode |
| Cost limit | `Budget`, `max_budget_usd` | `max_budget_usd` (covers subagents too) | Shown with `/cost` |
| Result | `LoopResult.subtype` | `ResultMessage.subtype`: `success`, `error_max_turns`, `error_max_budget_usd`, `error_during_execution` | Exit status in headless mode |
| Tools | `tools.py`: `read_file`, `list_files`, `edit_file`, `run_command` (simulated) | Built-in `Read`, `Write`, `Edit`, `Glob`, `Grep`, `Bash`, `WebSearch`, `WebFetch`, `Agent` and more; your own tools through MCP | Same tools |
| Tool list | `ToolRegistry.subset()` | `allowed_tools` (pre-approved), `disallowed_tools` (removed from the model's list) | `/permissions`, settings files |
| Permission rules | `deny`, `ask`, `allow` lists like `run_command(rm *)` | Rules like `Bash(rm *)` in settings; `allowed_tools`, `disallowed_tools` | `settings.json` `permissions.allow / ask / deny` |
| Permission mode | `default`, `acceptEdits`, `plan`, `dontAsk`, `bypassPermissions` | Same five, plus `auto`, where a classifier decides calls that would otherwise ask | Shift+Tab cycles modes |
| Approver | `approver` callback | `can_use_tool` callback | The approval prompt in your terminal |
| Hooks | `hooks.py`: `PreToolUse`, `PostToolUse`, `Stop`, `UserPromptSubmit`, `PreCompact` | `hooks={"PreToolUse": [HookMatcher(matcher, hooks)]}` and more events (`PostToolUseFailure`, `SubagentStart`, `SubagentStop`, `Notification` and others; a few, such as `SessionStart`, are TypeScript only) | Shell-command hooks in settings |
| Context | `context.py`, compaction at 75 percent | Automatic compaction; a `compact_boundary` system message in the stream; `PreCompact` hook with trigger `auto` or `manual` | `/compact`, automatic |
| Memory | `AGENT.md` added to the frozen system prompt | `CLAUDE.md` loaded through `setting_sources`; re-read after compaction | `CLAUDE.md` files, `/memory` |
| Subagents | `subagents.py`, the `Agent` tool | `agents={"name": AgentDefinition(description, prompt, tools, ...)}` and the `Agent` tool | `.claude/agents/*.md` |
| Depth limit | `max_depth` (default 2 here) | `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` (default 3) | Same |
| Tracing | `tracing.py`, JSON lines, `render_tree` | The message stream itself, plus OpenTelemetry traces, metrics and events (`CLAUDE_CODE_ENABLE_TELEMETRY=1`) | OpenTelemetry monitoring |
| Sandbox | A temporary copy of `workspace/`, a simulated shell | `cwd`, sandbox settings, and where you host it | OS-level sandboxing of Bash |

## The permission order is the same

This is the single most useful thing to remember, and the labs implement it exactly:

```mermaid
flowchart TD
    A[Tool call] --> H{PreToolUse hooks}
    H -- deny --> X[Denied, reason to model]
    H -- no opinion or allow --> D{Deny rule matches?}
    D -- yes --> X
    D -- no --> K{Ask rule matches?}
    K -- yes --> AP{Approver}
    K -- no --> M{Permission mode decides?}
    M -- bypassPermissions --> OK[Run]
    M -- plan, not read-only --> X
    M -- acceptEdits and an edit --> OK
    M -- no --> AL{Allow rule matches?}
    AL -- yes --> OK
    AL -- no --> AP
    AP -- yes --> OK
    AP -- no or nobody --> X
```

Two consequences students should be able to explain:

- A hook that returns `allow` does **not** skip deny and ask rules. Hooks can make things stricter, not bypass the rules.
- `bypassPermissions` still respects deny rules. That is why deny rules are where the "never" list belongs.

In this module, read-only tools are pre-approved in every mode (a choice for teaching). In the SDK, read-only tools like `Read`, `Glob` and `Grep` also run without prompts in the default mode, and the SDK runs read-only calls in parallel and state-changing calls one at a time.

## One agent, two harnesses

`code/sdk_equivalent.py` builds the Lab 1 to 7 design with SDK options. The important lines:

```python
ClaudeAgentOptions(
    cwd=str(workspace),
    model="claude-opus-5-5",
    system_prompt=BASE_PROMPT + agent_md,        # memory, like the labs' frozen system prompt
    setting_sources=[],                          # load no one's settings or CLAUDE.md
    allowed_tools=["Read", "Grep", "Glob", "Edit", "Agent"],
    disallowed_tools=["Bash"],                   # the SDK's Bash is real; the labs' is simulated
    permission_mode="dontAsk",                   # never ask: not pre-approved means denied
    hooks={"PreToolUse": [HookMatcher(matcher="Read|Edit|Grep|Glob", hooks=[block_secrets])]},
    agents={"researcher": AgentDefinition(description=..., prompt=..., tools=["Read", "Grep", "Glob"])},
    max_turns=12,
    max_budget_usd=0.50,
)
```

And the hook, in the SDK's format:

```python
async def block_secrets(input_data, tool_use_id, context):
    if "secrets/" in json.dumps(input_data.get("tool_input", {})):
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                       "permissionDecision": "deny",
                                       "permissionDecisionReason": "secrets are off limits"}}
    return {}   # no opinion: the normal rules decide
```

Run `python sdk_equivalent.py --dry` to build and print the options without an API call (needs `pip install claude-agent-sdk`). Without `--dry` it runs for real, capped at $0.50.

## Build, configure, or both?

| Situation | Choice |
|---|---|
| A coding or operations agent that works on files and shell commands | Configure the Agent SDK: the tools, compaction and permissions are already production-grade |
| An agent inside your product with your own tools, UI and approval flow | Your own loop on the Messages API (Labs 1 to 7), or the SDK's tool runner if you do not need per-call approval |
| You do not want to host the loop or the sandbox at all | A hosted agent service (Claude Managed Agents runs the loop and a per-session container) |
| Teaching, debugging, or a security review of an agent | Build the small one first, then read the SDK's behaviour with that map in mind |

Whatever you choose, the decisions in this module stay yours: what is denied, who approves, what the agent may read, what the budget is, and how you will know what happened.

## Sources

- [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview), [how the agent loop works](https://code.claude.com/docs/en/agent-sdk/agent-loop), [permissions](https://code.claude.com/docs/en/agent-sdk/permissions), [hooks](https://code.claude.com/docs/en/agent-sdk/hooks), [subagents](https://code.claude.com/docs/en/agent-sdk/subagents), [cost tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking), [observability with OpenTelemetry](https://code.claude.com/docs/en/agent-sdk/observability), [secure deployment](https://code.claude.com/docs/en/agent-sdk/secure-deployment), [Python reference](https://code.claude.com/docs/en/agent-sdk/python)
- Claude Code: [hooks](https://code.claude.com/docs/en/hooks), [memory](https://code.claude.com/docs/en/memory), [subagents](https://code.claude.com/docs/en/sub-agents), [sandboxing](https://code.claude.com/docs/en/sandboxing), [monitoring](https://code.claude.com/docs/en/monitoring-usage)
