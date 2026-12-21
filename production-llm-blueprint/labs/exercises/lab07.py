"""Exercise for lab 7 (step 11): the model registry. A "model" in production is a bundle: base weights, adapter,
training data, prompt and serving config. Version the bundle, record its lineage, and promote it one
stage at a time with evidence, so you can always say what is running and roll back to what ran before."""

import hashlib
import json

STAGES = ["dev", "staging", "prod"]


def content_id(parts: dict) -> str:
    """First 12 hex characters of the SHA-256 of the bundle as canonical JSON (sorted keys, no spaces).
    The same parts always give the same id; any change gives a new one.
    Example: content_id({"a": 1}) -> "015abd7f5cc5" """
    raise NotImplementedError("TODO: write content_id()")


def change_kind(old: dict, new: dict) -> str:
    """What kind of change from one bundle to the next, by the most important field that differs:
    base_model -> "major"; adapter or dataset -> "minor"; prompt or config -> "patch"; nothing -> "none".
    Example: change_kind({"prompt": "v1"}, {"prompt": "v2"}) -> "patch" """
    raise NotImplementedError("TODO: write change_kind()")


def next_version(current: str, kind: str) -> str:
    """Semantic version after a change: major resets minor and patch, minor resets patch, none keeps it.
    Example: next_version("1.4.2", "minor") -> "1.5.0" """
    raise NotImplementedError("TODO: write next_version()")


def can_promote(stage: str, to_stage: str, gate_result: str, approvals: int) -> tuple:
    """May a version move from stage to to_stage? Return (True, "ok") or (False, reason), checking:
      "unknown-stage"  either stage is not in STAGES
      "one-step"       to_stage is not the next stage after stage
      "gate"           gate_result is not "promote"
      "approvals"      to prod with fewer than 2 approvals (two people, not one)
    Example: can_promote("dev", "staging", "promote", 0) -> (True, "ok")"""
    raise NotImplementedError("TODO: write can_promote()")


def rollback_target(history: list, stage: str):
    """history: [(version, stage)] oldest first, one entry each time a version reached a stage.
    Return the version that was in `stage` just before the current one there, or None.
    Example: rollback_target([("1.0.0", "prod"), ("1.1.0", "prod")], "prod") -> "1.0.0" """
    raise NotImplementedError("TODO: write rollback_target()")
