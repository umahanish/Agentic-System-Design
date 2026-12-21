"""Printing helpers for the labs (titles, tables, bars), shared with the Machine Learning Foundations labs,
plus `load`, which picks the reference solution or your own exercise file (--mine).
"""

import importlib
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "mlf_cli", Path(__file__).resolve().parents[2] / "ml-foundations" / "labs" / "_cli.py")
_shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_shared)

title, fmt, table, bar = _shared.title, _shared.fmt, _shared.table, _shared.bar


def parser(description: str):
    p = _shared.parser(description)
    p.add_argument("--mine", action="store_true", help="run your exercises/ file instead of the reference solution")
    return p


def load(lab: str, mine: bool):
    """The lab's module: exercises/<lab>.py with --mine, otherwise solutions/<lab>.py."""
    return importlib.import_module(f"{'exercises' if mine else 'solutions'}.{lab}")
