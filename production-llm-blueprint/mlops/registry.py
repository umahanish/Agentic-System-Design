#!/usr/bin/env python3
"""A small, file-based model registry for the course (blueprint step 11). Uses the rules from lab 7.

    python3 registry.py register --registry registry.json --image-digest sha256:... \
        --dataset v1 --eval-report eval-report.json --git-sha abc123
    python3 registry.py promote --registry registry.json --digest sha256:... --to staging \
        --overlays ../k8s/overlays [--approvals 2]
    python3 registry.py show --registry registry.json

Each entry records the lineage you need in an audit or an incident: the image digest (weights baked in),
the dataset version, the git commit, the eval decision and pass rates, and every stage it reached.
`promote` refuses a step that lab 7's can_promote refuses, and pins the digest in the overlays.
In a company, use your cloud's registry (SageMaker Model Registry, Azure Machine Learning registries,
the Gemini platform's Model registry) or MLflow; the fields and the rules stay the same.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from _labs import lab  # noqa: E402
from set_image import pin  # noqa: E402
from _safe import local_dir, local_file  # noqa: E402

MODEL_IMAGE = "registry.example.com/brightly/bank-model"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"models": [], "history": []}


def save(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def register(data: dict, digest: str, dataset: str, report: dict, git_sha: str, rules, base_model: str = "") -> dict:
    """Add a version. Its number follows lab 7: a new base model is major, new data is minor, anything
    else (code, prompt, serving config: a new image either way) is a patch."""
    last = data["models"][-1] if data["models"] else None
    bundle = {"image": digest, "base_model": base_model, "dataset": dataset, "git": git_sha}
    if last:
        kind = rules.change_kind({k: last.get(k) for k in ("base_model", "dataset")},
                                 {"base_model": base_model, "dataset": dataset})
        version = rules.next_version(last["version"], "patch" if kind == "none" else kind)
    else:
        version = "1.0.0"
    entry = {"version": version, "id": rules.content_id(bundle), **bundle,
             "eval": {"decision": report.get("decision", "block"), "pass_rates": report.get("pass_rates", {})},
             "registered": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    data["models"].append(entry)
    data["history"].append([version, "dev"])
    return entry


def promote(data: dict, digest: str, to_stage: str, approvals: int, rules) -> tuple:
    entry = next((m for m in data["models"] if m["image"] == digest), None)
    if entry is None:
        return (False, "unknown-digest", None)
    stages = [s for v, s in data["history"] if v == entry["version"]]
    current = stages[-1] if stages else "dev"
    ok, reason = rules.can_promote(current, to_stage, entry["eval"]["decision"], approvals)
    if ok:
        data["history"].append([entry["version"], to_stage])
    return (ok, reason, entry)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    r = sub.add_parser("register")
    r.add_argument("--registry", required=True)
    r.add_argument("--image-digest", required=True)
    r.add_argument("--dataset", required=True)
    r.add_argument("--eval-report", required=True)
    r.add_argument("--git-sha", default="")
    r.add_argument("--base-model", default="", help="base weights and revision, for example open-weight-8b@rev-a1")
    p = sub.add_parser("promote")
    p.add_argument("--registry", required=True)
    p.add_argument("--digest", required=True)
    p.add_argument("--to", required=True, choices=["staging", "prod"])
    p.add_argument("--approvals", type=int, default=0)
    p.add_argument("--overlays", help="pin the digest in these Kustomize overlays")
    s = sub.add_parser("show")
    s.add_argument("--registry", required=True)
    a = ap.parse_args(argv)

    try:
        path = local_file(a.registry, (".json",), must_exist=False)
        report_path = local_file(a.eval_report, (".json",)) if a.command == "register" else None
        overlays = local_dir(a.overlays) if getattr(a, "overlays", None) else None
    except ValueError as err:
        ap.error(str(err))
    rules = lab("lab07")
    data = load(path)
    if a.command == "show":
        for m in data["models"]:
            reached = [s for v, s in data["history"] if v == m["version"]]
            print(f"{m['version']:<8} {m['id']}  {m['image'][:19]}...  dataset={m['dataset']}  "
                  f"eval={m['eval']['decision']}  stages={'>'.join(reached)}")
        return 0
    if a.command == "register":
        report = json.loads(report_path.read_text(encoding="utf-8"))
        entry = register(data, a.image_digest, a.dataset, report, a.git_sha, rules, a.base_model)
        save(path, data)
        print(f"registered {entry['version']} ({entry['id']}), eval {entry['eval']['decision']}")
        return 0
    ok, reason, entry = promote(data, a.digest, a.to, a.approvals, rules)
    if not ok:
        print(f"refused: {reason}")
        return 1
    save(path, data)
    print(f"promoted {entry['version']} to {a.to}")
    if overlays:
        for k in sorted(overlays.glob("*/kustomization.yaml")):
            text, found = pin(k.read_text(encoding="utf-8"), MODEL_IMAGE, a.digest)
            if found:
                k.write_text(text, encoding="utf-8")
                print("pinned", k)
    return 0


if __name__ == "__main__":
    sys.exit(main())
