"""Lab 7 (step 11): the model registry. A "model" in production is a bundle: base weights, adapter,
training data, prompt and serving config. Version the bundle, record its lineage, and promote it one
stage at a time with evidence, so you can always say what is running and roll back to what ran before."""

import hashlib
import json

STAGES = ["dev", "staging", "prod"]


def content_id(parts: dict) -> str:
    """First 12 hex characters of the SHA-256 of the bundle as canonical JSON (sorted keys, no spaces).
    The same parts always give the same id; any change gives a new one.
    Example: content_id({"a": 1}) -> "015abd7f5cc5" """
    canonical = json.dumps(parts, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()[:12]


def change_kind(old: dict, new: dict) -> str:
    """What kind of change from one bundle to the next, by the most important field that differs:
    base_model -> "major"; adapter or dataset -> "minor"; prompt or config -> "patch"; nothing -> "none".
    Example: change_kind({"prompt": "v1"}, {"prompt": "v2"}) -> "patch" """
    def differs(*keys):
        return any(old.get(k) != new.get(k) for k in keys)
    if differs("base_model"):
        return "major"
    if differs("adapter", "dataset"):
        return "minor"
    if differs("prompt", "config"):
        return "patch"
    return "none"


def next_version(current: str, kind: str) -> str:
    """Semantic version after a change: major resets minor and patch, minor resets patch, none keeps it.
    Example: next_version("1.4.2", "minor") -> "1.5.0" """
    major, minor, patch = (int(x) for x in current.split("."))
    if kind == "major":
        return f"{major + 1}.0.0"
    if kind == "minor":
        return f"{major}.{minor + 1}.0"
    if kind == "patch":
        return f"{major}.{minor}.{patch + 1}"
    return current


def can_promote(stage: str, to_stage: str, gate_result: str, approvals: int) -> tuple:
    """May a version move from stage to to_stage? Return (True, "ok") or (False, reason), checking:
      "unknown-stage"  either stage is not in STAGES
      "one-step"       to_stage is not the next stage after stage
      "gate"           gate_result is not "promote"
      "approvals"      to prod with fewer than 2 approvals (two people, not one)
    Example: can_promote("dev", "staging", "promote", 0) -> (True, "ok")"""
    if stage not in STAGES or to_stage not in STAGES:
        return (False, "unknown-stage")
    if STAGES.index(to_stage) != STAGES.index(stage) + 1:
        return (False, "one-step")
    if gate_result != "promote":
        return (False, "gate")
    if to_stage == "prod" and approvals < 2:
        return (False, "approvals")
    return (True, "ok")


def rollback_target(history: list, stage: str):
    """history: [(version, stage)] oldest first, one entry each time a version reached a stage.
    Return the version that was in `stage` just before the current one there, or None.
    Example: rollback_target([("1.0.0", "prod"), ("1.1.0", "prod")], "prod") -> "1.0.0" """
    in_stage = [v for v, s in history if s == stage]
    return in_stage[-2] if len(in_stage) >= 2 else None
