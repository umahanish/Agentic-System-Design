"""Lab 7: agents at scale. Model the growing context of an agent loop and size a fleet for it."""

import math


def inputs_per_turn(prefix: int, tool_result: int, output: int, turns: int) -> list[int]:
    """Input tokens the model reads on each turn of an agent loop.
    Turn 1 reads the prefix (system prompt, tools, task). Each later turn reads everything before it
    plus the previous turn's output plus one tool result.
    prefix 1000, tool_result 200, output 50, turns 3 -> [1000, 1250, 1500]"""
    sizes = []
    context = prefix
    for _ in range(turns):
        sizes.append(context)
        context += output + tool_result
    return sizes


def cacheable_share(sizes: list[int], prefix: int) -> float:
    """Share of all input tokens that a prefix cache could serve: on turn 1 only the stable prefix
    could have been cached by an earlier task; on turn n > 1 everything up to the previous turn's input
    is a repeat. Return cached / total."""
    cached = prefix + sum(sizes[:-1])
    return cached / sum(sizes)


def replicas_needed(peak_output_tps: float, replica_output_tps: float, headroom: float = 0.7) -> int:
    """Replicas to serve the peak while running each one at no more than `headroom` of its measured throughput."""
    return math.ceil(peak_output_tps / (replica_output_tps * headroom))
