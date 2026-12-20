"""Shared printing helpers for the labs: titles, tables, bars and a small text plot."""

from __future__ import annotations

import argparse


def parser(description: str) -> argparse.ArgumentParser:
    return argparse.ArgumentParser(description=description)


def title(text: str) -> None:
    print(f"\n{text}\n{'=' * len(text)}")


def fmt(v) -> str:
    if isinstance(v, float):
        return f"{v:,.3f}" if abs(v) < 1000 else f"{v:,.0f}"
    if isinstance(v, int) and not isinstance(v, bool):
        return f"{v:,}"
    return str(v)


def table(rows: list[dict], cols: list[str]) -> None:
    cells = [[fmt(r[c]) for c in cols] for r in rows]
    widths = [max(len(c), *(len(row[i]) for row in cells)) for i, c in enumerate(cols)]
    print("  ".join(c.ljust(w) for c, w in zip(cols, widths)))
    print("  ".join("-" * w for w in widths))
    for row in cells:
        print("  ".join(v.rjust(w) if _numeric(v) else v.ljust(w) for v, w in zip(row, widths)))


def _numeric(s: str) -> bool:
    return s.replace(",", "").replace(".", "", 1).replace("-", "", 1).replace("%", "").isdigit()


def bar(value: float, top: float, width: int = 30, ch: str = "#") -> str:
    n = 0 if top <= 0 else round(width * max(value, 0) / top)
    return ch * n


def plot(series: dict[str, list[tuple[float, float]]], width: int = 56, height: int = 14,
         marks: str = "o*x+") -> None:
    """A text scatter plot. Each series gets its own mark; later series draw on top."""
    pts = [p for s in series.values() for p in s]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    x1, y1 = (x1 if x1 > x0 else x0 + 1), (y1 if y1 > y0 else y0 + 1)
    grid = [[" "] * width for _ in range(height)]
    for mark, s in zip(marks, series.values()):
        for x, y in s:
            c = round((x - x0) / (x1 - x0) * (width - 1))
            r = height - 1 - round((y - y0) / (y1 - y0) * (height - 1))
            grid[r][c] = mark
    print(f"{y1:>8.2f} +" + "-" * width)
    for row in grid:
        print(" " * 9 + "|" + "".join(row))
    print(f"{y0:>8.2f} +" + "-" * width)
    print(" " * 10 + f"{x0:<.2f}".ljust(width - 8) + f"{x1:.2f}")
    print(" " * 10 + "   ".join(f"{m} {name}" for m, name in zip(marks, series)))
