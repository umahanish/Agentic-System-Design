"""Exercise for lab 2: the KV cache. Size it, count how many users fit, and count paged blocks."""

import math


def kv_bytes_per_token(layers: int, kv_heads: int, head_dim: int, bytes_per_value: float) -> float:
    """Bytes the KV cache needs for one token: a K and a V vector per KV head, in every layer.
    Llama 3.1 8B in bf16: 2 * 32 * 8 * 128 * 2 = 131072 bytes (128 KiB)."""
    raise NotImplementedError("TODO: write kv_bytes_per_token()")


def max_concurrent(kv_budget_bytes: float, tokens_per_seq: int, bytes_per_token: float) -> int:
    """How many sequences of tokens_per_seq tokens fit in the KV budget. Whole sequences only."""
    raise NotImplementedError("TODO: write max_concurrent()")


def blocks_needed(tokens: int, block_size: int = 16) -> int:
    """Paged attention stores KV in fixed blocks. How many blocks does a sequence of `tokens` need?
    A partly filled last block still counts. 0 tokens -> 0 blocks; 17 tokens -> 2 blocks."""
    raise NotImplementedError("TODO: write blocks_needed()")
