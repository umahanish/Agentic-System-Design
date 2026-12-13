"""Small helpers shared by the lab scripts: argument parsing and plain-text tables."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from infer import hardware, models  # noqa: E402


def parser(description: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--model", default="llama-3.1-8b", choices=sorted(models.MODELS))
    p.add_argument("--gpu", default="H100-SXM", choices=sorted(hardware.GPUS))
    p.add_argument("--gpus", type=int, default=1, help="GPUs per replica (tensor parallel)")
    return p


def fmt(v) -> str:
    if isinstance(v, int) and not isinstance(v, bool):
        return f"{v:,}" if abs(v) >= 1_000 else str(v)
    if isinstance(v, float):
        if v == 0:
            return "0"
        if abs(v) >= 1000:
            return f"{v:,.0f}"
        if abs(v) >= 10:
            return f"{v:.1f}"
        if abs(v) >= 1:
            return f"{v:.2f}"
        if abs(v) >= 0.01:
            return f"{v:.3f}"
        return f"{v:.4f}"
    return str(v)


def table(rows: list[dict], cols: list[str], headers: list[str] | None = None) -> None:
    headers = headers or cols
    cells = [[fmt(r[c]) for c in cols] for r in rows]
    left = [all(isinstance(r[c], str) for r in rows) for c in cols]
    widths = [max(len(h), *(len(c[i]) for c in cells)) for i, h in enumerate(headers)]
    print("  ".join(h.ljust(w) if l else h.rjust(w) for h, w, l in zip(headers, widths, left)).rstrip())
    print("  ".join("-" * w for w in widths))
    for c in cells:
        print("  ".join(v.ljust(w) if l else v.rjust(w) for v, w, l in zip(c, widths, left)).rstrip())
    print()


def title(text: str) -> None:
    print(f"\n== {text} ==\n")
