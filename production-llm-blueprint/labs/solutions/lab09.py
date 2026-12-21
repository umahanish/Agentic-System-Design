"""Lab 9 (AI services guide): managed or cloud-native. Price a component both ways, find where the two
bills cross, and let the hard facts (residency, your own weights, the eval gate) decide before money does."""

import math


def token_cost(turns: float, in_tokens: float, out_tokens: float, price_in: float, price_out: float,
               cached_share: float = 0.0, cache_factor: float = 0.1) -> float:
    """Dollars a month for a managed model billed per token. Prices are dollars per million tokens.
    cached_share of the input tokens are read from the prompt cache and cost cache_factor x price_in.
    Example: token_cost(1_000_000, 2000, 300, 3.0, 15.0) -> 10500.0"""
    fresh = in_tokens * (1 - cached_share) * price_in
    cached = in_tokens * cached_share * price_in * cache_factor
    return turns * (fresh + cached + out_tokens * price_out) / 1_000_000


def replicas_for(peak_tokens_per_s: float, tokens_per_s_per_replica: float, zones: int = 3) -> int:
    """GPU replicas for the peak output-token rate, rounded up, and never fewer than one per zone, so
    losing a zone leaves the service up. Take tokens_per_s_per_replica from your own load test.
    Example: replicas_for(5000, 1200) -> 5"""
    return max(zones, math.ceil(peak_tokens_per_s / tokens_per_s_per_replica - 1e-9))


def selfhost_cost(replicas: int, gpu_hourly: float, platform_monthly: float, people_monthly: float,
                  hours: float = 730) -> float:
    """Dollars a month to run the model yourself: GPU hours, plus the platform around it (cluster,
    registry, monitoring, egress), plus the people who patch, scale and answer the pager.
    Example: selfhost_cost(3, 4.0, 2000, 15000) -> 25760.0"""
    return replicas * gpu_hourly * hours + platform_monthly + people_monthly


def break_even_turns(in_tokens: float, out_tokens: float, price_in: float, price_out: float,
                     fixed_monthly: float) -> int:
    """Turns a month at which per-token billing costs the same as a fixed self-hosted bill, rounded up.
    Return -1 when a turn costs nothing (the bills never cross).
    Example: break_even_turns(2000, 300, 3.0, 15.0, 25760) -> 2453334"""
    per_turn = token_cost(1, in_tokens, out_tokens, price_in, price_out)
    if per_turn <= 0:
        return -1
    return math.ceil(fixed_monthly / per_turn - 1e-9)


def choose(facts: dict) -> tuple:
    """Pick the service tier for one component: 'managed', 'managed-platform' or 'cloud-native', and
    the reason. Hard facts first, then money, then the default:
      1. managed_in_region is False (the managed service does not run where the data must stay):
         'cloud-native' if team_runs_gpus, else 'managed-platform'; reason 'residency'
      2. own_weights is True (you must run weights you trained or chose): the same two answers by
         team_runs_gpus; reason 'own-weights'
      3. managed_monthly > selfhost_monthly x (1 + margin), team_runs_gpus, and the self-hosted model
         passes the same eval gate (passes_evals): 'cloud-native', 'cost'
      4. otherwise 'managed', 'default'
    Missing keys mean: managed_in_region True, own_weights False, team_runs_gpus False,
    passes_evals False, margin 0.3, both monthly costs 0.
    Example: choose({}) -> ('managed', 'default')"""
    runs_gpus = facts.get("team_runs_gpus", False)
    run_it = "cloud-native" if runs_gpus else "managed-platform"
    if not facts.get("managed_in_region", True):
        return (run_it, "residency")
    if facts.get("own_weights", False):
        return (run_it, "own-weights")
    managed = facts.get("managed_monthly", 0.0)
    selfhost = facts.get("selfhost_monthly", 0.0)
    cheaper = managed > selfhost * (1 + facts.get("margin", 0.3))
    if cheaper and runs_gpus and facts.get("passes_evals", False):
        return ("cloud-native", "cost")
    return ("managed", "default")


def rank(options: dict, weights: dict) -> list:
    """A weighted scoring matrix. options: name -> {criterion: score from 1 to 5}; weights: criterion ->
    weight. A missing score counts 0. Return [(name, total)], highest total first, ties by name.
    Example: rank({"a": {"cost": 5}, "b": {"cost": 3}}, {"cost": 2}) -> [("a", 10), ("b", 6)]"""
    totals = [(name, sum(w * scores.get(c, 0) for c, w in weights.items())) for name, scores in options.items()]
    return sorted(totals, key=lambda pair: (-pair[1], pair[0]))
