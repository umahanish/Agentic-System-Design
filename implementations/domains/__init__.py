"""Domain registry. Each domain plugs its tools, rules and prompt into agentcore."""

from __future__ import annotations

import importlib

from agentcore import Domain

NAMES = ["healthcare", "banking", "airline", "ecommerce", "insurance"]


def load(name: str) -> Domain:
    if name not in NAMES:
        raise ValueError(f"unknown domain {name!r}; choose one of {', '.join(NAMES)}")
    return importlib.import_module(f"domains.{name}.domain").DOMAIN
