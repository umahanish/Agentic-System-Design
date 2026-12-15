"""Lab 1: the LLM-to-graph ladder. Small functions behind the tradeoffs you measured."""


def cost_usd(in_tokens: int, out_tokens: int, price_in: float, price_out: float) -> float:
    """Dollars for one call or one task. Prices are USD per million tokens.
    cost_usd(1_000_000, 100_000, 2.0, 10.0) -> 3.0"""
    return (in_tokens * price_in + out_tokens * price_out) / 1e6


def agreement(runs: list[str]) -> float:
    """Share of runs that match the most common result: how repeatable a design is on the same input.
    ["correct", "correct", "wrong", "correct"] -> 0.75. No runs -> 1.0."""
    if not runs:
        return 1.0
    return max(runs.count(r) for r in set(runs)) / len(runs)


def loop_worst_case_calls(agent_steps: int, retries: int, checker_calls: int = 1) -> int:
    """The most model calls one task can make in a loop: every attempt runs up to `agent_steps` agent calls
    plus `checker_calls` checker calls, and there is one first attempt plus `retries` retries.
    This is the number your budget and timeout must allow for."""
    return (agent_steps + checker_calls) * (retries + 1)


def loop_success(p: float, catch: float, retries: int) -> float:
    """Chance a loop ends with a correct answer. Each attempt is correct with probability p. A wrong attempt
    is caught by the checker with probability `catch` and retried; a wrong attempt the checker misses ships.
    Sum over attempts k = 0..retries of p x ((1 - p) x catch) ** k."""
    return sum(p * ((1 - p) * catch) ** k for k in range(retries + 1))


def route(category: str, routes: dict[str, str], fallback: str = "human") -> str:
    """A graph's conditional edge: the next node for this category. A category with no edge goes to `fallback`,
    never to a guess."""
    return routes.get(category, fallback)


def choose_stage(needs_context: bool, needs_tools: bool, checkable: bool, steps_known: bool, policy: bool) -> str:
    """The lowest rung a task needs, by the lesson's rules:
    - no tools needed: "prompt" if it needs your context (instructions, format, documents), else "llm"
    - tools needed and the steps are known, or a policy must hold on every run: "graph"
    - tools needed and the result can be checked automatically: "loop"
    - otherwise: "agent" (and keep a person close)"""
    if not needs_tools:
        return "prompt" if needs_context else "llm"
    if steps_known or policy:
        return "graph"
    if checkable:
        return "loop"
    return "agent"
