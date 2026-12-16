"""Load a lab module from solutions/ (the default) or exercises/ (--mine)."""

from __future__ import annotations

import importlib

PACKAGE = "solutions"


def use(package: str) -> None:
    global PACKAGE
    PACKAGE = package


def get(lab: str):
    return importlib.import_module(f"{PACKAGE}.{lab}")
