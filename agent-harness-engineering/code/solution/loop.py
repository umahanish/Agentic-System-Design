"""Lab 1: the agent loop.

The loop is the smallest possible harness: call the model, run the tools it
asks for, send the results back, repeat until it stops. Everything else in this
module (permissions, hooks, compaction, subagents, tracing) plugs into the
callbacks below, so the loop itself stays small and easy to trust.

Rules the loop must follow (they come from how the Claude API works):
  1. Append the assistant's content exactly as it came back. Never edit or
     reorder earlier turns: the API checks that thinking blocks are replayed
     unchanged, and prompt caching only works on an unchanged prefix.
  2. Answer every tool_use block, in order, in ONE user message of tool_result
     blocks. A missing result is an API error.
  3. Decide what to do from stop_reason, not from whether text was returned.
  4. Always stop: max_turns is the brake when the model never says it is done.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from messages import text_of, tool_uses


@dataclass
class LoopResult:
    subtype: str            # success | error_max_turns | error_max_tokens | refusal | error_max_budget_usd | ...
    text: str               # the last assistant text
    turns: int              # number of model calls
    messages: list = field(default_factory=list)
    usage: dict = field(default_factory=lambda: {"input_tokens": 0, "output_tokens": 0})

    @property
    def ok(self) -> bool:
        return self.subtype == "success"


def run_tools(response_content, execute_tool) -> dict:
    """Run every tool_use block and return ONE user message holding all results.

    execute_tool(block) -> {"type": "tool_result", "tool_use_id": ..., "content": ..., "is_error": ...}
    """
    # >>> LAB 1: Call execute_tool for every tool_use block, in order, and return one user message.
    # | Hint: results = [execute_tool(b) for b in tool_uses(response_content)]
    # |       return {"role": "user", "content": results}
    results = [execute_tool(block) for block in tool_uses(response_content)]
    return {"role": "user", "content": results}
    # <<< LAB 1


def agent_loop(model, system, tools, messages, execute_tool, max_turns=10,
               on_turn_start=None, on_response=None, on_stop=None) -> LoopResult:
    """Run the agent loop until the model stops or a limit is hit.

    model          has create(system=, tools=, messages=) -> response dict
    tools          tool definitions sent to the model (name, description, input_schema)
    messages       the conversation so far; the loop appends to it in place
    execute_tool   runs one tool_use block, returns a tool_result block
    on_turn_start  optional f(messages), called before each model call (compaction hooks in here)
    on_response    optional f(response) -> None or an error subtype that ends the run (budgets)
    on_stop        optional f(text, messages) -> None, or a string the harness sends back to keep
                   the model working (the Stop hook)
    """
    usage = {"input_tokens": 0, "output_tokens": 0}
    turns = 0
    last_text = ""
    while True:
        # >>> LAB 1: The loop body. Stop at max_turns, call the model, append, then act on stop_reason.
        # | 1. if turns >= max_turns: return LoopResult("error_max_turns", ...)
        # | 2. call on_turn_start(messages) if given, then model.create(system=..., tools=..., messages=...)
        # | 3. add response["usage"] to usage; append {"role": "assistant", "content": response["content"]}
        # | 4. if on_response returns a subtype, stop with it
        # | 5. stop_reason "tool_use": append run_tools(...) and continue; "pause_turn": just continue;
        # |    "end_turn"/"stop_sequence": ask on_stop, continue with its text if it returns one, else success;
        # |    "max_tokens" -> "error_max_tokens"; "refusal" -> "refusal"; anything else -> "error_during_execution"
        if turns >= max_turns:
            return LoopResult("error_max_turns", last_text, turns, messages, usage)
        if on_turn_start:
            on_turn_start(messages)
        response = model.create(system=system, tools=tools, messages=messages)
        turns += 1
        for k in usage:
            usage[k] += response.get("usage", {}).get(k, 0)
        # Append exactly what came back. Do not rebuild or filter the blocks.
        messages.append({"role": "assistant", "content": response["content"]})
        last_text = text_of(response["content"]) or last_text
        if on_response:
            error = on_response(response)
            if error:
                return LoopResult(error, last_text, turns, messages, usage)

        stop = response.get("stop_reason")
        if stop == "tool_use":
            messages.append(run_tools(response["content"], execute_tool))
            continue
        if stop == "pause_turn":
            # A server tool paused a long turn. Send the conversation back as is to resume.
            continue
        if stop in ("end_turn", "stop_sequence"):
            feedback = on_stop(last_text, messages) if on_stop else None
            if feedback:
                messages.append({"role": "user", "content": feedback})
                continue
            return LoopResult("success", last_text, turns, messages, usage)
        if stop == "max_tokens":
            return LoopResult("error_max_tokens", last_text, turns, messages, usage)
        if stop == "refusal":
            return LoopResult("refusal", last_text, turns, messages, usage)
        return LoopResult("error_during_execution", f"unexpected stop_reason: {stop}", turns, messages, usage)
        # <<< LAB 1
