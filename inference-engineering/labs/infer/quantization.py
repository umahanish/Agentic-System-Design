"""Quantization: store weights (and KV) in fewer bits, then measure the error you paid for it.

Two parts:
1. memory arithmetic: what a model needs at bf16, fp8, int8 and int4
2. a toy quantizer on random weights, so you can see why per-group scales
   (used by AWQ, GPTQ and most int4 schemes) beat one scale for a whole tensor
"""

from __future__ import annotations

import math
import random

from .models import BYTES, Model


def weights_gb(model: Model, dtype: str) -> float:
    return model.weight_bytes(dtype) / 1e9


def gpus_needed(model: Model, dtype: str, gpu_mem_gb: float, kv_headroom: float = 0.3) -> int:
    """GPUs needed so weights take at most (1 - kv_headroom) of total memory."""
    return max(1, math.ceil(weights_gb(model, dtype) / (gpu_mem_gb * (1 - kv_headroom))))


def fake_weights(n: int = 4096, seed: int = 3, outlier_every: int = 512) -> list[float]:
    """Roughly normal weights with a few large outliers, like real transformer layers."""
    rng = random.Random(seed)
    w = [rng.gauss(0, 0.02) for _ in range(n)]
    for i in range(0, n, outlier_every):
        w[i] = rng.choice((-1, 1)) * 0.5
    return w


def quantize(values: list[float], bits: int, group_size: int | None = None) -> list[float]:
    """Symmetric round-to-nearest quantization, then dequantize so you can compare.
    group_size None = one scale per tensor; otherwise one scale per group of values."""
    qmax = 2 ** (bits - 1) - 1
    groups = [values] if not group_size else [values[i:i + group_size] for i in range(0, len(values), group_size)]
    out: list[float] = []
    for g in groups:
        scale = max(abs(v) for v in g) / qmax or 1.0
        out.extend(max(-qmax, min(qmax, round(v / scale))) * scale for v in g)
    return out


def error(original: list[float], approx: list[float]) -> dict:
    n = len(original)
    mae = sum(abs(a - b) for a, b in zip(original, approx)) / n
    rms = math.sqrt(sum(a * a for a in original) / n)
    return {"mean_abs_error": mae, "relative": mae / rms}


def table(model: Model, dtypes=("bf16", "fp8", "int4")) -> list[dict]:
    return [{"dtype": d, "bytes_per_param": BYTES[d], "weights_gb": weights_gb(model, d)} for d in dtypes]
