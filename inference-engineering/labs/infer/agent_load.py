"""What an agent does to an inference system.

One agent task is a loop of model calls. Every call resends the whole
conversation: system prompt, tool definitions, the user's task, then every
earlier tool call and tool result. So the prompt grows each turn, prefill
dominates, and almost all of it is a prefix the engine has already seen.

This module turns an agent task into per-call token counts, then prices it on
the API (with and without prompt caching) and estimates prefill time on your
own GPU (with and without prefix caching).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import costs, roofline
from .hardware import GPU
from .models import Model


@dataclass
class AgentTask:
    system_and_tools: int = 6_000     # stable prefix: instructions + tool schemas
    user_task: int = 300
    turns: int = 8                    # model calls in the loop
    output_per_turn: int = 250        # tool call or answer, including thinking
    tool_result: int = 1_200          # tokens each tool result adds to the context


def calls(task: AgentTask) -> list[dict]:
    """Per-call input split into the part seen before (cacheable prefix) and the new part."""
    out = []
    context = task.system_and_tools + task.user_task
    seen = 0
    for i in range(task.turns):
        new = context - seen
        out.append({"turn": i + 1, "input": context, "cached_prefix": seen, "new": new,
                    "output": task.output_per_turn})
        seen = context + task.output_per_turn        # the next call can reuse everything up to here
        context = seen + task.tool_result
    return out


def api_cost(task: AgentTask, model: str, caching: bool) -> dict:
    total = 0.0
    tokens_in = 0
    for c in calls(task):
        tokens_in += c["input"]
        if caching:
            # turn 1 writes the cache; later turns read the prefix and write the new tail
            total += costs.api_cost(model, 0, c["output"], cache_read=c["cached_prefix"],
                                    cache_write=c["new"])
        else:
            total += costs.api_cost(model, c["input"], c["output"])
    return {"usd": total, "input_tokens": tokens_in}


def prefill_seconds(task: AgentTask, model: Model, gpu: GPU, prefix_cache: bool, **kw) -> list[float]:
    """Prefill time of each call alone on the GPU: what the user waits before the first token."""
    out = []
    for c in calls(task):
        n = c["new"] if prefix_cache else c["input"]
        ctx = c["cached_prefix"] if prefix_cache else 0
        out.append(roofline.step_time(model, gpu, prefill_tokens=n, prefill_context=ctx, **kw)["seconds"])
    return out


def fleet(requests_per_day: int, calls_per_request: float, avg_output: int,
          peak_to_average: float, replica_output_tps: float) -> dict:
    """Replicas needed for the peak hour, from one replica's measured output tokens per second."""
    avg_calls_per_s = requests_per_day * calls_per_request / 86_400
    peak_output_tps = avg_calls_per_s * peak_to_average * avg_output
    replicas = math.ceil(peak_output_tps / replica_output_tps) if replica_output_tps else 0
    return {"avg_calls_per_s": avg_calls_per_s, "peak_output_tps": peak_output_tps, "replicas": replicas}
