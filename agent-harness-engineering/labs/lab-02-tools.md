# Lab 2: Tools (35 minutes)

**Goal:** a tool registry that describes tools to the model, refuses bad input politely, never crashes the loop, keeps huge output out of the context and never lets a path escape the workspace.

**You edit:** `code/starter/tools.py`, five regions: `safe_path()`, `ToolRegistry.definitions()`, `validate()`, `execute()`, `limit_output()`.

## Background

A tool is a name, a description, a JSON input schema and a handler. The model sees only the first three. Everything that can go wrong becomes a `ToolResult(content, is_error=True)` that the model can read and react to.

| Problem | What the model should get back |
|---|---|
| Unknown tool | `is_error`, "unknown tool X, available: ..." |
| Missing or wrong-typed field | `is_error`, which field and what was expected |
| Handler raises | `is_error`, the exception type and message |
| Output longer than `max_output_chars` | The first part, plus a note with the spill file path |
| Path like `../../etc/passwd` | `is_error`, "path is outside the workspace" |

## Steps

1. `safe_path(workspace, p)`: resolve `workspace / p` and refuse it unless it is inside the workspace. Use `is_inside()` from `support/workspace.py`, which compares real paths so symbolic links cannot escape.
2. `definitions()`: return each tool's `definition()` sorted by name. Sorted and stable means the prompt prefix stays cacheable.
3. `validate()`: input must be a dict, every `required` key present, known keys of the right JSON type.
4. `execute()`: unknown tool, then validate, then call the handler, catch exceptions, then `limit_output()`.
5. `limit_output()`: if the text is too long, write the full text to `.harness/spill/<tool>-<n>.txt` and return the head plus a note naming that path.
6. Run `python check.py 2`. The last check runs the backup task end to end and needs your Lab 1 loop.

## Check

```bash
python check.py 2                    # Result: 8/8 passed.
python run_agent.py backup --impl starter --no-gate --no-hooks
```

The second command runs the backup task on your loop and tools, with the permission gate and hooks switched off because you build them in Labs 3 and 4. It should end with `Result: success in 4 turns.`

## Checkpoint

- Why return an error result instead of raising when the model calls a tool that does not exist?
- The spill note gives the model a file path. Which tool can it use to read the rest, and why is that better than sending everything?
- `run_command` here is simulated. Name three things that must change before a real shell tool is safe (see [chapter 3](../03-production-harness-design.md#6-sandboxing)).

## Stretch

Add a `grep` tool (`pattern`, `path`) that is marked read-only, and use it in `run_agent.py audit` instead of reading every file.
