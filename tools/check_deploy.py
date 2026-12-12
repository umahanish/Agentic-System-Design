"""Offline checks for the deploy/ folder, for machines without kubectl.

Checks that every YAML file parses, every file a kustomization.yaml names exists, every patch
target exists, each HPA has minReplicas <= maxReplicas, and every setting in the ConfigMaps is one
the starter code reads. With kubectl installed, also run:  kubectl kustomize deploy/k8s/overlays/<name>

Run:  python3 tools/check_deploy.py
"""
from __future__ import annotations

import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEPLOY = ROOT / "deploy"
CODE = ROOT / "implementations"


def docs(path: pathlib.Path):
    return [d for d in yaml.safe_load_all(path.read_text()) if d]


def env_names_in_code() -> set[str]:
    names = set()
    for py in CODE.rglob("*.py"):
        names |= set(re.findall(r'getenv\("([A-Z0-9_]+)"', py.read_text()))
        names |= set(re.findall(r'_env_bool\("([A-Z0-9_]+)"', py.read_text()))
    return names


def render(kdir: pathlib.Path, problems: list[str]) -> tuple[list[dict], list[str]]:
    """Collect the objects and ConfigMap literals a kustomization pulls in (no patching)."""
    k = yaml.safe_load((kdir / "kustomization.yaml").read_text())
    objs, literals = [], []
    for res in k.get("resources", []):
        p = (kdir / res).resolve()
        if p.is_dir():
            if not (p / "kustomization.yaml").exists():
                problems.append(f"{kdir}: {res} has no kustomization.yaml")
                continue
            o, lits = render(p, problems)
            objs += o
            literals += lits
        elif p.exists():
            objs += docs(p)
        else:
            problems.append(f"{kdir}: resource {res} is missing")
    for img in k.get("images", []):
        literals.append(f"__IMAGE__={img['name']}->{img.get('newName', img['name'])}")
    for gen in k.get("configMapGenerator", []):
        literals += gen.get("literals", [])
    for patch in k.get("patches", []):
        if "path" in patch and not (kdir / patch["path"]).exists():
            problems.append(f"{kdir}: patch file {patch['path']} is missing")
        target = patch.get("target")
        if target and not any(o.get("kind") == target["kind"] and o["metadata"]["name"] == target["name"] for o in objs):
            problems.append(f"{kdir}: patch target {target} not found")
        if target and target["kind"] == "HorizontalPodAutoscaler" and "patch" in patch:
            ops = yaml.safe_load(patch["patch"])
            values = {op["path"]: op.get("value") for op in ops}
            lo, hi = values.get("/spec/minReplicas"), values.get("/spec/maxReplicas")
            if lo is not None and hi is not None and lo > hi:
                problems.append(f"{kdir}: minReplicas {lo} > maxReplicas {hi}")
    return objs, literals


def main() -> int:
    problems: list[str] = []
    files = sorted(DEPLOY.rglob("*.yaml")) + sorted(DEPLOY.rglob("*.yml"))
    for f in files:
        try:
            docs(f)
        except yaml.YAMLError as e:
            problems.append(f"{f.relative_to(ROOT)}: does not parse: {e}")
    known = env_names_in_code() | {"HOST", "PORT", "AGENT_DOMAIN", "AGENT_MOCK"}
    overlays = sorted(p.parent for p in (DEPLOY / "k8s" / "overlays").glob("*/kustomization.yaml"))
    for kdir in overlays + [DEPLOY / "k8s" / "gateway"]:
        objs, literals = render(kdir, problems)
        images = [lit.split("=", 1)[1] for lit in literals if lit.startswith("__IMAGE__=")]
        literals = [lit for lit in literals if not lit.startswith("__IMAGE__=")]
        if kdir.parent.name == "overlays":
            used = {c["image"] for o in objs if o.get("kind") == "Deployment"
                    for c in o["spec"]["template"]["spec"]["containers"]}
            for image in used:
                hits = [m for m in images if m.split("->")[0] == image]
                if len(hits) != 1:
                    problems.append(f"{kdir.relative_to(ROOT)}: image {image} should be set exactly once, found {hits}")
                else:
                    print(f"    image {hits[0]}")
        for lit in literals:
            name = lit.split("=", 1)[0]
            if name not in known:
                problems.append(f"{kdir.relative_to(ROOT)}: {name} is not read by the starter code")
        kinds = sorted({o["kind"] for o in objs})
        print(f"ok  {kdir.relative_to(ROOT)}: {len(objs)} objects ({', '.join(kinds)})")
    print(f"{len(files)} YAML files parsed")
    for p in problems:
        print("PROBLEM", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
