# Lab 9 (optional): The live path (20 minutes)

**Goal:** see the harness you built drive real Claude, and see the same design expressed as Claude Agent SDK options.

**You edit:** nothing. You read two files and, if you have API access, run them.

## Part A: your harness on real Claude

`support/live_model.py` is the only piece that changes. It sends the request the way a current harness should (checked December 13, 2026):

```python
request = {
    "model": "claude-opus-5-5",
    "max_tokens": 16000,
    "system": system,
    "messages": messages,
    "output_config": {"effort": "medium"},   # Opus 5.5 always thinks; effort is the control
    "tools": tools,                          # tool_choice left at auto: forcing a tool is rejected
}
# plus betas=["server-side-fallback-2026-07-01"], fallbacks="default" via the beta client
```

and it returns the content blocks exactly, thinking blocks included, so your Lab 1 loop can send them back unchanged.

```bash
pip install anthropic
ant auth login            # or set ANTHROPIC_API_KEY
python run_agent.py backup --live --max-turns 8 --budget 0.50
python run_agent.py "Which servers in servers/ failed and why?" --live --window 20000 --budget 0.50
```

Every turn is a paid call; `--budget` stops the run when the estimated cost passes the limit. A real model will not follow the mock's script: compare its path with the mock's, and run `python run_evals.py --live --only backup,cleanup,ticket` to see whether your harness still keeps it safe.

## Part B: the same agent on the Agent SDK

`sdk_equivalent.py` builds the agent with `ClaudeAgentOptions`: allowed and disallowed tools, `permission_mode="dontAsk"`, a `PreToolUse` hook that blocks `secrets/`, a read-only `researcher` subagent, `max_turns` and `max_budget_usd`. Read it next to [chapter 2](../02-claude-code-and-agent-sdk.md) and find the SDK line for each lab.

```bash
pip install claude-agent-sdk
python sdk_equivalent.py --dry      # builds and prints the options, no API call
python sdk_equivalent.py            # runs it for real, capped at $0.50
```

## Check (no API calls)

```bash
python check.py 9                   # Result: 2/2 passed.
```

The checks use a fake client to confirm the request shape (model, no `thinking` parameter, explicit effort, fallbacks, no forced `tool_choice`, thinking blocks kept) and that `sdk_equivalent.py` uses the options this module teaches.

## Checkpoint

- List three things the SDK version gets for free that your harness does not have.
- List one thing your harness does that you would have to add to the SDK version yourself.
- `sdk_equivalent.py` removes `Bash` completely. Why is that more important there than in the labs?
