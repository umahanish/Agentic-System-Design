"""Accelerator specs used by the labs.

Peak numbers are *dense* tensor-core throughput (no structured sparsity).
NVIDIA's product pages quote the sparse figures, which are exactly 2x these.

Sources, checked December 13, 2026:
- NVIDIA H100 and H200 product pages (memory, bandwidth, sparse TFLOPS)
- SemiAnalysis InferenceX chip table (dense TFLOPS, B200, MI300X)
Always re-check the vendor page for the exact SKU you rent: PCIe and NVL
variants have different memory and bandwidth.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GPU:
    name: str
    mem_gb: float          # HBM capacity per GPU, GB (1e9 bytes)
    bw_tbs: float          # HBM bandwidth, TB/s (1e12 bytes/s)
    bf16_tflops: float     # dense BF16/FP16 tensor TFLOPS
    fp8_tflops: float      # dense FP8 tensor TFLOPS

    @property
    def bw_bytes(self) -> float:
        return self.bw_tbs * 1e12

    @property
    def mem_bytes(self) -> float:
        return self.mem_gb * 1e9

    def peak_flops(self, dtype: str = "bf16") -> float:
        tf = self.fp8_tflops if dtype in ("fp8", "int8", "int4", "fp4") else self.bf16_tflops
        return tf * 1e12

    def ridge_point(self, dtype: str = "bf16") -> float:
        """FLOPs per byte where the roofline turns from memory-bound to compute-bound."""
        return self.peak_flops(dtype) / self.bw_bytes


GPUS = {
    "H100-SXM": GPU("NVIDIA H100 SXM", 80, 3.35, 989, 1979),
    "H200-SXM": GPU("NVIDIA H200 SXM", 141, 4.8, 989, 1979),
    "B200": GPU("NVIDIA B200 SXM", 180, 8.0, 2250, 4500),
    "MI300X": GPU("AMD Instinct MI300X", 192, 5.3, 1307, 2615),
}


def get(name: str) -> GPU:
    try:
        return GPUS[name]
    except KeyError:
        raise SystemExit(f"Unknown GPU {name!r}. Choose one of: {', '.join(GPUS)}") from None
