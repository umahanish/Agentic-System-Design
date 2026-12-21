"""Printing helpers for the labs (titles, tables, bars), shared with the Machine Learning Foundations labs.

Loaded by path so both modules print alike and the code lives in one place.
"""

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "mlf_cli", Path(__file__).resolve().parents[2] / "ml-foundations" / "labs" / "_cli.py")
_shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_shared)

parser, title, fmt, table, bar, plot = (_shared.parser, _shared.title, _shared.fmt, _shared.table,
                                       _shared.bar, _shared.plot)
