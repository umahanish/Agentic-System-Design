"""KV cache memory: how many tokens and how many conversations fit on a GPU."""

from __future__ import annotations

import math

from .hardware import GPU
from .models import Model

GIB = 1024 ** 3


def kv_bytes(model: Model, tokens: int, dtype: str = "bf16") -> float:
    return model.kv_bytes_per_token(dtype) * tokens


def memory_budget(model: Model, gpu: GPU, n_gpus: int = 1, weight_dtype: str = "bf16",
                  mem_util: float = 0.90, reserve_gb: float = 4.0) -> dict:
    """Split GPU memory into weights, a reserve (activations, CUDA graphs, framework) and KV cache.

    mem_util mirrors vLLM's --gpu-memory-utilization: the share of each GPU the engine may use.
    """
    usable = n_gpus * gpu.mem_bytes * mem_util
    weights = model.weight_bytes(weight_dtype)
    reserve = n_gpus * reserve_gb * 1e9
    kv = usable - weights - reserve
    return {"usable": usable, "weights": weights, "reserve": reserve, "kv": kv, "fits": kv > 0}


def kv_capacity_tokens(model: Model, gpu: GPU, n_gpus: int = 1, weight_dtype: str = "bf16",
                       kv_dtype: str = "bf16", **kw) -> int:
    budget = memory_budget(model, gpu, n_gpus, weight_dtype, **kw)
    if not budget["fits"]:
        return 0
    return int(budget["kv"] // model.kv_bytes_per_token(kv_dtype))


def max_concurrent(model: Model, gpu: GPU, context_tokens: int, n_gpus: int = 1,
                   weight_dtype: str = "bf16", kv_dtype: str = "bf16", **kw) -> int:
    """How many sequences of `context_tokens` can hold their KV cache at the same time."""
    return kv_capacity_tokens(model, gpu, n_gpus, weight_dtype, kv_dtype, **kw) // max(1, context_tokens)


def blocks_needed(tokens: int, block_size: int = 16) -> int:
    return math.ceil(tokens / block_size)


def allocation_waste(actual_tokens: list[int], reserved_max: int, block_size: int = 16) -> dict:
    """Compare a contiguous allocator (reserve the maximum length up front) with paged blocks.

    Returns the share of KV memory that holds no real token under each scheme.
    """
    used = sum(actual_tokens)
    contiguous = reserved_max * len(actual_tokens)
    paged = sum(blocks_needed(t, block_size) * block_size for t in actual_tokens)
    return {
        "used_tokens": used,
        "contiguous_tokens": contiguous,
        "paged_tokens": paged,
        "contiguous_waste": 1 - used / contiguous if contiguous else 0.0,
        "paged_waste": 1 - used / paged if paged else 0.0,
    }
