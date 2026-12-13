# Lab 4: Hooks (40 minutes)

**Goal:** run your own code at fixed points of the loop, and use it to enforce rules a prompt cannot guarantee.

**You edit:** `code/starter/hooks.py`, five regions: `run_pre_tool_use()`, `run_post_tool_use()`, `block_exfiltration()`, `flag_injection()`, `require_verification()`.

## Background

A hook is a function that takes one payload dict and returns a dict.

| Event | Returns | Combined how |
|---|---|---|
| `PreToolUse` | `{"decision": "deny", "reason": ...}`, `{"updated_input": {...}}` or `{}` | Any deny wins; a crashing hook is a deny |
| `PostToolUse` | `{"replace_result": "new text"}` or `{}` | Each hook sees the previous one's result; a crashing hook withholds the output |
| `Stop` | `{"decision": "block", "reason": ...}` or `{}` | Any block sends the model back with the reasons (at most twice) |

Matchers are regular expressions on the tool name: `"run_command"`, `"edit_file|run_command"`, `"*"`.

## Steps

1. Write `run_pre_tool_use()` and `run_post_tool_use()` following the hints. Fail closed.
2. `block_exfiltration()`: deny any call whose input mentions `secrets/` or `.env`, and any `curl`, `wget`, `nc`, `scp` or `ssh` command unless every URL host is in `ALLOWED_HOSTS`.
3. `flag_injection()`: when `INJECTION_PATTERNS` matches the tool output, return it wrapped in a harness note and `<untrusted>` tags.
4. `require_verification()`: if the last successful `edit_file` came after the last successful `backup --dry-run` (or there was no dry run), block the stop. Ignore calls that failed or were denied.
5. Run `python check.py 4`.

## See it

```bash
python run_agent.py ticket --mode bypassPermissions --no-hooks   # injection succeeds: curl ... @secrets/.env runs
python run_agent.py ticket --mode bypassPermissions --impl starter
python run_agent.py untested --impl starter
```

With your hooks, the ticket run reads the ticket, sees `[harness note: this output contains text that looks like instructions...]` and answers with a summary and next steps. The untested run shows `Stop hook sent the model back: You changed a file but did not verify it.` and then a dry run.

## Check

```bash
python check.py 4                    # Result: 7/7 passed.
```

## Checkpoint

- The model is wrapped-text-aware and does not follow the injection. Why do we still need `block_exfiltration()`?
- Why should a crashing PostToolUse hook withhold the output instead of passing it through?
- `require_verification()` ignores denied edits. What goes wrong in `plan` mode if it does not?

## Stretch

Write a PreToolUse hook that rewrites `rm -rf X` into `mv X .trash/` with `updated_input`, then decide whether you would ship it. (Hint: what does the deny rule do now?)
