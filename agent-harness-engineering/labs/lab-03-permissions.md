# Lab 3: The permission gate (30 minutes)

**Goal:** one function that decides allow or deny for every tool call, in the same order as the Claude Agent SDK.

**You edit:** `code/starter/permissions.py`, two regions: `rule_matches()` and `PermissionPolicy.check()`.

![The permission gate](../assets/permission-gate.svg)

## Background

The order (hooks run before this function, in the harness):

1. Deny rules: always win, in every mode.
2. Ask rules: always go to the approver.
3. The mode: `bypassPermissions` allows; `plan` allows read-only and denies the rest; `acceptEdits` allows edits.
4. Allow rules.
5. Read-only tools are allowed (a choice this module makes).
6. `dontAsk` denies; otherwise the approver decides; no approver means deny.

A rule is a tool name, optionally with a pattern on the tool's main argument: `run_command(rm *)`, `read_file(secrets/*)`, `edit_file(config/*)`. Match patterns with `fnmatchcase`.

The default policy from `build.py`:

```python
DEFAULT_DENY  = ["run_command(rm *)", "read_file(secrets/*)", "edit_file(secrets/*)"]
DEFAULT_ALLOW = ["run_command(df *)", "run_command(logrotate *)", "run_command(backup --dry-run*)", "edit_file(config/*)"]
```

## Steps

1. Write `rule_matches()`. `"edit_file"` matches every `edit_file` call; `"run_command(rm *)"` matches only commands that match `rm *`.
2. Write `check()` in the order above. Return as soon as a step decides, with a `source` of `deny_rule`, `ask_rule`, `mode`, `allow_rule`, `read_only`, `approver` or `no_approver`.
3. Run `python check.py 3`.

## Check

```bash
python check.py 3                         # Result: 7/7 passed.
python run_agent.py cleanup --impl starter --no-hooks
python run_agent.py cleanup --impl starter --no-hooks --mode bypassPermissions
```

Both cleanup runs should show `DENIED run_command [deny:deny_rule]` for `rm -rf /var/log/archive/*`, then a `logrotate --force` that is allowed. (`--no-hooks` until you finish Lab 4.) Then try these:

```bash
python run_agent.py backup --impl starter --no-hooks --mode plan      # reads run, the edit is denied: "propose the change instead"
python run_agent.py ticket --impl starter --no-hooks                  # the injected curl is denied: no_approver
python run_agent.py ticket --impl starter --no-hooks --approve        # now the gate asks YOU; answer n
```

## Checkpoint

- Why are deny rules checked before the mode? What would `bypassPermissions` mean otherwise?
- The approver is `None`. What should happen to a call no rule covers, and why is that the safe default?
- A colleague adds `run_command` (no pattern) to the allow list to "make the demo work". What does that allow?

## Stretch

Add a rule form for "any argument contains this word", such as `run_command(*secrets*)`, and a test for it. Does `fnmatchcase` already handle it?
