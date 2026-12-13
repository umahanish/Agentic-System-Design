# Lab 5: Context and compaction (30 minutes)

**Goal:** keep a long task inside a small context window without losing facts.

**You edit:** `code/starter/context.py`, three regions: `should_compact()`, `safe_to_compact()`, `compact()`.

![Compaction](../assets/context-compaction.svg)

## Background

The audit task reads twelve server logs of about 3.3 KB each. With `--window 4000` that does not fit. Before each model call, the harness asks the context manager whether to compact:

- **When:** estimated tokens (system + tools + messages) reach `threshold * context_window` (75 percent).
- **Only if safe:** every `tool_use` in the history has its `tool_result`. Never cut a tool round in half.
- **How:** run the `PreCompact` hook, ask the model for a summary with `SUMMARY_SYSTEM` and the rendered transcript, then return a single user message with the original task, the summary in `<summary>` tags and an instruction to continue.

The system prompt and `AGENT.md` are not in `messages`, so compaction cannot lose them.

## Steps

1. `should_compact()`: compare `self.tokens(...)` with the threshold.
2. `safe_to_compact()`: collect `tool_use` ids and `tool_result` ids; safe only if every use has a result.
3. `compact()`: follow the four hints. Use `render_transcript()`, which includes tool calls and tool results so the summariser sees what was actually read.
4. Run `python check.py 5`.

## See it

```bash
python run_agent.py audit --impl starter --window 4000
```

Look for `~~ compacted 9 messages into 1 summary message` (twice or more) and a final answer naming **srv03, srv07 and srv11**, and not srv05. Then try `--window 200000`: no compaction, same answer, more tokens per call.

## Check

```bash
python check.py 5                    # Result: 5/5 passed.
```

## Checkpoint

- What would the summariser miss if `render_transcript()` showed only text blocks?
- Compaction costs one extra model call. When is it cheaper than not compacting?
- Which facts belong in `AGENT.md` instead of trusting the summary to keep them?

## Stretch

Instead of a summary, implement "clear old tool results": replace the content of all but the last three `tool_result` blocks with `[cleared, re-read the file if needed]`. Compare tokens and correctness on the audit task.
