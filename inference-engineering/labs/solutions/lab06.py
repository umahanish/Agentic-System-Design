"""Lab 6: cost. Price a request on an API, with and without prompt caching, and price a GPU."""


def api_cost_usd(input_tokens: int, output_tokens: int, in_per_mtok: float, out_per_mtok: float) -> float:
    """Prices are dollars per million tokens. 1M in at $4 plus 100k out at $20 -> 6.0"""
    return (input_tokens * in_per_mtok + output_tokens * out_per_mtok) / 1e6


def cached_cost_usd(cache_read_tokens: int, cache_write_tokens: int, uncached_tokens: int, output_tokens: int,
                    in_per_mtok: float, out_per_mtok: float, read_mult: float = 0.05, write_mult: float = 1.25) -> float:
    """Same as api_cost_usd, but cache reads cost read_mult x the input price and cache writes write_mult x.
    Uncached input is charged at the normal input price."""
    input_usd = (cache_read_tokens * read_mult + cache_write_tokens * write_mult + uncached_tokens) * in_per_mtok
    return (input_usd + output_tokens * out_per_mtok) / 1e6


def self_hosted_per_mtok(gpu_hour_usd: float, n_gpus: int, output_tokens_per_s: float, utilization: float = 0.6) -> float:
    """Dollars per million output tokens on GPUs you rent by the hour.
    You pay for every hour, but only `utilization` of the capacity serves real traffic."""
    tokens_per_hour = output_tokens_per_s * 3600 * utilization
    return gpu_hour_usd * n_gpus / tokens_per_hour * 1e6
