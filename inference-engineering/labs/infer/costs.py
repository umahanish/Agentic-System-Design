"""Cost per token: a hosted API versus GPUs you run yourself.

API_PRICES are the Claude API list prices in USD per million tokens, checked on
https://platform.claude.com/docs/en/about-claude/pricing on December 13, 2026.
Check that page before you use them for a real budget: prices change.

Self-hosted costs depend on what you pay for a GPU hour. That price varies a lot
by cloud, region and commitment, so it is an input here, never a constant.
"""

from __future__ import annotations

API_PRICES = {
    # model id: input, 5-minute cache write, cache read, output   (USD per 1M tokens)
    "claude-opus-5-5":   {"in": 4.00, "cache_write": 5.00,  "cache_read": 0.20, "out": 20.00},
    "claude-sonnet-5-5": {"in": 2.00, "cache_write": 2.50,  "cache_read": 0.10, "out": 10.00},
    "claude-haiku-5-5":  {"in": 0.10, "cache_write": 0.125, "cache_read": 0.01, "out": 0.50},
    "claude-fable-5-2":  {"in": 8.00, "cache_write": 10.00, "cache_read": 0.20, "out": 40.00},
}
BATCH_DISCOUNT = 0.5          # Message Batches: 50% off every token, stacks with caching
HAIKU_LONG_PROMPT = 100_000   # Haiku 5.5 prompts above this pay $0.50 / $2.50 (and 5x cache prices)


def api_cost(model: str, input_tokens: int, output_tokens: int, cache_read: int = 0,
             cache_write: int = 0, batch: bool = False) -> float:
    """USD for one request. input_tokens are the uncached input tokens only."""
    p = API_PRICES[model]
    scale = 5.0 if model == "claude-haiku-5-5" and (input_tokens + cache_read + cache_write) > HAIKU_LONG_PROMPT else 1.0
    usd = (input_tokens * p["in"] + cache_write * p["cache_write"] + cache_read * p["cache_read"]
           + output_tokens * p["out"]) * scale / 1e6
    return usd * (BATCH_DISCOUNT if batch else 1.0)


def cache_break_even(model: str) -> float:
    """Reads needed before a 5-minute cache write pays for itself."""
    p = API_PRICES[model]
    return (p["cache_write"] - p["in"]) / (p["in"] - p["cache_read"])


def self_hosted_per_mtok(gpu_hour_usd: float, n_gpus: int, output_tokens_per_s: float,
                         utilization: float = 0.6) -> float:
    """USD per million output tokens for a replica you run yourself.

    utilization is the share of the hour the replica does useful work: traffic is
    not flat, and you pay for the idle hours too.
    """
    tokens_per_hour = output_tokens_per_s * 3600 * utilization
    return gpu_hour_usd * n_gpus / tokens_per_hour * 1e6


def monthly_self_hosted(gpu_hour_usd: float, n_gpus: int, replicas: int, hours: float = 730) -> float:
    return gpu_hour_usd * n_gpus * replicas * hours
