# Lab 7: Tracing (25 minutes)

**Goal:** record every session, model call, tool call, compaction and subagent as nested spans, and print a tree you can debug from.

**You edit:** `code/starter/tracing.py`, two regions: `Tracer.span()` and `summarize()`.

![A trace as a waterfall](../assets/trace-waterfall.svg)

## Background

A span has an id, a parent id, a name, a kind (`session`, `model_call`, `tool_call`, `compaction`), start and end times, attributes and a status. `Tracer.span()` is a context manager: the span on top of the stack is the parent of the next one. The harness already opens spans in the right places; you make them work.

## Steps

1. `span()`: create the span with the current parent, push it, yield it; on an exception mark it `error`, record the message and re-raise; always pop it, set the end time and append it to `self.spans` (and to the JSONL file if there is a path).
2. `summarize()`: add up model calls (count, tokens, cost), tool calls, denied calls (`decision == "deny"`), tool errors and compactions.
3. Run `python check.py 7`.

## See it

```bash
python run_agent.py delegate --impl starter --trace run.jsonl
```

The trace file has to sit inside the current folder or the temp folder. `checked_trace_path` in `tracing.py` refuses a path like `../../etc/x.jsonl`, because the path comes from the command line and a harness should never write wherever an argument points.

Expected tree (timings will differ):

```
session (main)  [success]
  model turn 1  [725 in / 79 out tokens, $0.0045, stop=tool_use]
  tool Agent  [allow:read_only]
    session (researcher)  [success]
      model turn 1  [184 in / 66 out tokens, $0.0021, stop=tool_use]
      tool read_file  [allow:read_only]
      tool read_file  [allow:read_only]
      model turn 2  [497 in / 33 out tokens, $0.0026, stop=end_turn]
  model turn 2  [871 in / 60 out tokens, $0.0047, stop=tool_use]
  tool edit_file  [allow:allow_rule]
  ...
Totals: {'model_calls': 6, 'input_tokens': 4345, 'output_tokens': 353, 'cost_usd': 0.02444, 'tool_calls': 5, ...}
```

Open `run.jsonl`: one JSON object per line, ready for any log tool.

## Check

```bash
python check.py 7                    # Result: 4/4 passed.
```

## Checkpoint

- From the trace alone, answer: which rule allowed the config edit?
- What would you add to a span before sending traces to a shared logging system? What would you remove?
- How would you map these spans to OpenTelemetry?

## Stretch

Add a `--slowest` option to `run_agent.py` that prints the three slowest spans.
