"""Exercise for lab 4: speed-ups. Quantization shrinks bytes; speculative decoding makes each step count for more."""


def weights_gb(params: float, bits: int) -> float:
    """Memory for the weights alone, in GB (1e9 bytes). 70.6e9 params at 4 bits -> 35.3"""
    raise NotImplementedError("TODO: write weights_gb()")


def expected_tokens(alpha: float, k: int) -> float:
    """Speculative decoding: a draft proposes k tokens, the target model checks them in one pass.
    Each draft token is accepted with probability alpha, and the first rejection stops the run;
    the target always adds one token of its own. Expected tokens per pass = (1 - alpha**(k+1)) / (1 - alpha).
    If alpha is 1, every draft token is accepted, so return k + 1."""
    raise NotImplementedError("TODO: write expected_tokens()")


def speedup(alpha: float, k: int, draft_cost: float) -> float:
    """Speed-up over plain decoding. One pass costs 1 target step plus k draft steps,
    each draft step costing draft_cost of a target step. Speed-up = expected_tokens / (1 + k * draft_cost)."""
    raise NotImplementedError("TODO: write speedup()")
