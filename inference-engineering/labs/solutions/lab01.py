"""Lab 1: prefill vs decode. Three small functions that explain where the time goes."""

import math


def intensity(flops: float, bytes_moved: float) -> float:
    """Arithmetic intensity: FLOPs done per byte read from GPU memory.
    Example: 2e12 FLOPs over 1e10 bytes -> 200.0"""
    return flops / bytes_moved


def bound(intensity_value: float, ridge_point: float) -> str:
    """Return "compute" if the work does at least ridge_point FLOPs per byte, else "memory".
    The ridge point is peak FLOPs / memory bandwidth (about 295 on an H100 at bf16)."""
    return "compute" if intensity_value >= ridge_point else "memory"


def decode_floor_ms(weight_bytes: float, bandwidth_bytes_per_s: float) -> float:
    """The fastest one decode step can be: every weight read once from memory, in milliseconds.
    Example: 16e9 bytes at 3.35e12 bytes/s -> about 4.78 ms."""
    return weight_bytes / bandwidth_bytes_per_s * 1000
