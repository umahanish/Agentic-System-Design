"""Lab 3: batching. Why serving many users at once is almost free, until it isn't."""


def step_ms(batch: int, weight_ms: float, kv_ms_per_seq: float) -> float:
    """Time of one decode step: read the weights once for the whole batch, plus each sequence's KV.
    Example: batch 8, weight_ms 4.8, kv_ms_per_seq 0.1 -> 5.6"""
    return weight_ms + batch * kv_ms_per_seq


def decode_throughput(batch: int, step_time_ms: float) -> float:
    """Output tokens per second for the whole server: every sequence in the batch gets one token per step."""
    return batch * 1000 / step_time_ms


def best_batch_under_tpot(weight_ms: float, kv_ms_per_seq: float, tpot_slo_ms: float, max_batch: int = 1024) -> int:
    """Largest batch (1..max_batch) whose step time stays at or under the per-token latency target.
    Return 0 if even batch 1 misses the target."""
    best = 0
    for b in range(1, max_batch + 1):
        if step_ms(b, weight_ms, kv_ms_per_seq) <= tpot_slo_ms:
            best = b
        else:
            break
    return best
