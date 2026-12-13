"""Model shapes used by the labs.

The two real models are open-weight Llama models whose shapes are public in
their config.json on Hugging Face (checked December 13, 2026). The third is a
hypothetical variant of the 8B model with full multi-head attention, used only
to show how much grouped-query attention (GQA) saves.
"""

from __future__ import annotations

from dataclasses import dataclass

BYTES = {"fp32": 4.0, "bf16": 2.0, "fp16": 2.0, "fp8": 1.0, "int8": 1.0, "int4": 0.5, "fp4": 0.5}


@dataclass(frozen=True)
class Model:
    name: str
    params: float      # total parameters
    layers: int
    heads: int         # query heads
    kv_heads: int      # key/value heads (GQA when smaller than heads)
    head_dim: int

    def weight_bytes(self, dtype: str = "bf16") -> float:
        return self.params * BYTES[dtype]

    def kv_bytes_per_token(self, dtype: str = "bf16") -> float:
        # one K and one V vector per layer per KV head
        return 2 * self.layers * self.kv_heads * self.head_dim * BYTES[dtype]

    def flops_per_token(self) -> float:
        """Dense matmul FLOPs for one token through the network (2 per parameter)."""
        return 2.0 * self.params

    def attn_flops_per_token(self, context: int) -> float:
        """Extra attention FLOPs for one new token that attends to `context` earlier tokens.
        QK^T and softmax(QK^T)V: two matmuls, 2 FLOPs per multiply-add."""
        return 4.0 * self.layers * self.heads * self.head_dim * context


MODELS = {
    "llama-3.1-8b": Model("Llama 3.1 8B", 8.03e9, 32, 32, 8, 128),
    "llama-3.3-70b": Model("Llama 3.3 70B", 70.6e9, 80, 64, 8, 128),
    "llama-8b-mha": Model("8B with full multi-head attention (hypothetical)", 8.03e9, 32, 32, 32, 128),
}


def get(name: str) -> Model:
    try:
        return MODELS[name]
    except KeyError:
        raise SystemExit(f"Unknown model {name!r}. Choose one of: {', '.join(MODELS)}") from None
