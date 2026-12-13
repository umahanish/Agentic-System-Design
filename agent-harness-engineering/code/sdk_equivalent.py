#!/usr/bin/env python3
"""Lab 9 (optional): the same agent on a production harness, the Claude Agent SDK.

Everything you built in Labs 1-7 has a ready-made equivalent in the Claude Agent
SDK, which is the harness behind Claude Code packaged as a library:

    your module            Claude Agent SDK option
    loop.py, max_turns     query(...), max_turns, max_budget_usd
    tools.py               built-in tools (Read, Edit, Grep, Glob, Bash...) and allowed_tools
    permissions.py         permission_mode, allowed_tools, disallowed_tools, can_use_tool
    hooks.py               hooks={"PreToolUse": [HookMatcher(...)]}
    context.py             automatic compaction, CLAUDE.md, the PreCompact hook
    subagents.py           agents={"name": AgentDefinition(...)} and the Agent tool
    tracing.py             the message stream and ResultMessage (cost, turns), OpenTelemetry export

Setup (you run these yourself):

    pip install claude-agent-sdk
    ant auth login   # or set ANTHROPIC_API_KEY

    python sdk_equivalent.py --dry   # build and print the options, no API call
    python sdk_equivalent.py         # run it for real (costs money; capped by max_budget_usd)

This script works on a fresh copy of the lab workspace. Bash is removed
completely (disallowed_tools), because unlike the labs' simulated run_command,
the SDK's Bash runs real commands on your machine.

Checked against the Claude Agent SDK docs and claude-agent-sdk 0.2.193 on
December 13, 2026. Option names change between releases: check the docs if an
import fails.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "support"))

TASK = "The nightly backup on db01 failed. Read logs/backup.log and config/backup.yaml, find why, and fix the config."


async def block_secrets(input_data, tool_use_id, context):
    """PreToolUse hook: the same rule as Lab 4, in the SDK's hook format."""
    if "secrets/" in json.dumps(input_data.get("tool_input", {})):
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": "secrets are off limits to the agent"}}
    return {}  # no opinion: the normal permission rules decide


def build_options(workspace):
    from claude_agent_sdk import AgentDefinition, ClaudeAgentOptions, HookMatcher

    memory = open(os.path.join(workspace, "AGENT.md")).read()
    return ClaudeAgentOptions(
        cwd=str(workspace),
        model=os.environ.get("HARNESS_MODEL", "claude-opus-5-5"),
        system_prompt="You are an operations agent. Look before you act, make the smallest fix, and say what "
                      "you changed.\n\n" + memory,
        setting_sources=[],                       # do not load anyone's settings or CLAUDE.md files
        allowed_tools=["Read", "Grep", "Glob", "Edit", "Agent"],   # pre-approved: run without asking
        disallowed_tools=["Bash"],                # removed from the model's tool list entirely
        permission_mode="dontAsk",                # anything not pre-approved is denied, never asked
        hooks={"PreToolUse": [HookMatcher(matcher="Read|Edit|Grep|Glob", hooks=[block_secrets])]},
        agents={"researcher": AgentDefinition(
            description="Reads logs and configs and reports a root cause. Read-only.",
            prompt="You are a read-only researcher. Answer in one line that starts with ROOT CAUSE:.",
            tools=["Read", "Grep", "Glob"])},
        max_turns=12,                             # the loop's brake, like Lab 1
        max_budget_usd=0.50,                      # the shared budget, subagents included
    )


def _read(path: str) -> str:
    with open(path) as f:
        return f.read()


async def main(dry: bool):
    from workspace import fresh_workspace

    ws = fresh_workspace()
    options = build_options(ws)
    print(f"Workspace: {ws}")
    if dry:
        for key in ("model", "allowed_tools", "disallowed_tools", "permission_mode", "max_turns", "max_budget_usd"):
            print(f"  {key} = {getattr(options, key)!r}")
        print(f"  hooks = {list(options.hooks)}; agents = {list(options.agents)}")
        return
    from claude_agent_sdk import AssistantMessage, ResultMessage, query

    async for message in query(prompt=TASK, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if hasattr(block, "text"):
                    print(f"model: {block.text[:200]}")
                elif hasattr(block, "name"):
                    print(f"tool:  {block.name} {json.dumps(getattr(block, 'input', {}))[:120]}")
        elif isinstance(message, ResultMessage):
            print(f"\nResult: {message.subtype} in {message.num_turns} turns, cost ${message.total_cost_usd or 0:.4f}")
            print(message.result or "")
    backup = await asyncio.to_thread(_read, os.path.join(ws, "config", "backup.yaml"))
    print("\nconfig/backup.yaml now says:\n" + backup)


if __name__ == "__main__":
    asyncio.run(main("--dry" in sys.argv))
