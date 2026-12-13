# Lab 1: The agent loop (30 minutes)

**Goal:** write the loop that calls the model, runs the tools it asks for, sends the results back and stops for the right reason.

**You edit:** `code/starter/loop.py`, two regions: `run_tools()` and the body of `agent_loop()`.

## Background

The model returns a response with `content` (a list of blocks) and a `stop_reason`. When the stop reason is `tool_use`, some blocks are `{"type": "tool_use", "id": ..., "name": ..., "input": ...}`. The harness must answer **every** one of them, in order, inside **one** user message of `tool_result` blocks with the same ids.

```mermaid
flowchart TD
    S[turns >= max_turns?] -- yes --> E1[error_max_turns]
    S -- no --> C[on_turn_start, then model.create]
    C --> A[add usage, append assistant content exactly]
    A --> R{on_response error?}
    R -- yes --> E2[that subtype]
    R -- no --> K{stop_reason}
    K -- tool_use --> T[append run_tools result] --> S
    K -- pause_turn --> S
    K -- end_turn --> H{on_stop feedback?}
    H -- yes --> F[append feedback as user message] --> S
    H -- no --> OK[success]
    K -- max_tokens --> E3[error_max_tokens]
    K -- refusal --> E4[refusal]
```

## Steps

1. Open `starter/loop.py` and read the docstring of `agent_loop()`.
2. Write `run_tools()`: for each `tool_use` block in `response_content` call `execute_tool(block)` and collect the results. Return `{"role": "user", "content": [results...]}`. Use `tool_uses()` from `support/messages.py`.
3. Write the loop body, following the six numbered hints.
4. Run `python check.py 1` until all eight checks pass.

## Check

```bash
python check.py 1
```

Expected when you are done:

```
Lab 1: The agent loop   (checking starter/)
  PASS  A plain answer ends the run with subtype success after one turn
  PASS  A tool_use turn runs the tool and sends the result back
  PASS  Two tool_use blocks get two results in ONE user message, in order
  PASS  The assistant's content (thinking blocks too) is appended exactly as returned
  PASS  A model that never stops is stopped by max_turns
  PASS  max_tokens, refusal and pause_turn are handled on purpose
  PASS  Usage adds up; on_turn_start, on_response and on_stop are called
  PASS  on_response can end the run with an error subtype
Result: 8/8 passed.
```

## Checkpoint

- Why must both tool results go in one user message instead of two?
- The loop appends `response["content"]` as is. What breaks if you rebuild it from only the text blocks?
- What should a harness do with a `tool_use` block when the stop reason is `max_tokens`?

## Stretch

Add a `max_consecutive_errors` limit: stop with `error_during_execution` when three tool calls in a row return `is_error`.
