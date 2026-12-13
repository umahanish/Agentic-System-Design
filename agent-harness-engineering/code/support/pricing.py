"""Prices used to estimate cost. Check the current price list before you quote these.

Prices are US dollars per million tokens (Claude API list prices, checked
December 13, 2026). The mock model is priced as Claude Opus 5.5 so the numbers in
the labs look like a real run.
"""

PRICES = {
    "claude-opus-5-5": {"input": 4.00, "output": 20.00},
    "claude-sonnet-5-5": {"input": 2.00, "output": 10.00},
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50},
    "claude-fable-5-2": {"input": 8.00, "output": 40.00},
}
DEFAULT = "claude-opus-5-5"


def cost_usd(usage: dict, model: str = DEFAULT) -> float:
    """Estimated cost of one model call from its usage dict (ignores caching discounts)."""
    p = PRICES.get(model, PRICES[DEFAULT])
    return (usage.get("input_tokens", 0) * p["input"] + usage.get("output_tokens", 0) * p["output"]) / 1_000_000
