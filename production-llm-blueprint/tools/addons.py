#!/usr/bin/env python3
"""Print, or check, the pinned Helm installs for the platform add-ons (blueprint step 06).

    python3 production-llm-blueprint/tools/addons.py            # the helm commands, in install order
    python3 production-llm-blueprint/tools/addons.py --cloud aks
    python3 production-llm-blueprint/tools/addons.py --check    # CI: every pinned version exists, and
                                                                # charts with values render as expected

The versions live in k8s/platform/addons.yaml. --check needs helm on the PATH and internet access; when a
version is missing it prints the newest ones the repository has, so you can pick a tested one.
"""

from __future__ import annotations

import argparse
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ADDONS = Path(__file__).resolve().parents[1] / "k8s" / "platform" / "addons.yaml"
REPO = ADDONS.parents[3]
VERSION = re.compile(r"v?\d+\.\d+\.\d+")
OCI = "oci://"  # charts served from an OCI registry need no `helm repo add`


def load() -> list[dict]:
    import yaml  # PyYAML
    return yaml.safe_load(ADDONS.read_text(encoding="utf-8"))["charts"]


def problems(charts: list[dict]) -> list[str]:
    """Every chart needs a release, a repository, a chart, a namespace and an exact version."""
    found = []
    for c in charts:
        if c.get("apply"):
            if not (REPO / c["apply"] / "kustomization.yaml").is_file():
                found.append(f"{c['release']}: {c['apply']} has no kustomization.yaml")
            continue
        for v in values_of(c):
            if not (REPO / v).is_file():
                found.append(f"{c['release']}: values file {v} is missing")
        missing = [k for k in ("release", "repo", "chart", "version", "namespace") if not c.get(k)]
        if missing:
            found.append(f"{c.get('release', '?')}: missing {', '.join(missing)}")
        elif not VERSION.fullmatch(str(c["version"])):
            found.append(f"{c['release']}: version {c['version']!r} is not an exact x.y.z version")
    return found


def values_of(c: dict) -> list[str]:
    """The chart's values files, as paths from the repository root (one string or a list)."""
    v = c.get("values") or []
    return [v] if isinstance(v, str) else list(v)


def repo_name(c: dict) -> str:
    """The local name for the chart repository, as its own docs use it (repo_name in addons.yaml)."""
    return c.get("repo_name") or re.sub(r"[^a-z0-9-]", "-", c["release"])


def ref(c: dict) -> str:
    """oci://host/path/chart, or <repo-name>/<chart> after helm repo add."""
    return f"{c['repo']}/{c['chart']}" if c["repo"].startswith(OCI) else f"{repo_name(c)}/{c['chart']}"


def helm_charts(charts: list[dict]) -> list[dict]:
    return [c for c in charts if not c.get("apply")]


def commands(charts: list[dict], cloud: str) -> list[str]:
    lines = sorted({f"helm repo add {repo_name(c)} {c['repo']}" for c in helm_charts(charts)
                    if not c["repo"].startswith(OCI)})
    lines.append("helm repo update")
    for c in charts:
        if c.get("apply"):
            lines.append(f"kubectl apply -k {c['apply']}   # wait: kubectl get certificate -A shows READY True")
            continue
        if c.get("only") and c["only"] != cloud:
            continue
        values = c.get("set", []) + (c.get("set_gke", []) if cloud == "gke" else [])
        sets = "".join(f" --set {shlex.quote(v)}" for v in values)
        values_file = "".join(f" -f {v}" for v in values_of(c))
        lines.append(f"helm upgrade --install {c['release']} {ref(c)} --version {c['version']} "
                     f"-n {c['namespace']} --create-namespace --wait{values_file}{sets}")
    return lines


def helm(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["helm", *args], capture_output=True, text=True, timeout=180)


def rendered_as_expected(c: dict) -> bool:
    """helm template with the values files; every `expect` line must appear in the output."""
    files = [arg for v in values_of(c) for arg in ("-f", str(REPO / v))]
    out = helm("template", c["release"], ref(c), "--version", str(c["version"]), "-n", c["namespace"], *files)
    if out.returncode:
        print(f"FAIL {c['release']}: does not render with its values: {(out.stderr or '').strip()[-300:]}")
        return False
    missing = [e for e in c.get("expect", []) if e not in (out.stdout or "")]
    for e in missing:
        print(f"FAIL {c['release']}: rendered output has no line {e!r}")
    if not missing:
        print(f"PASS {c['release']}: renders with {', '.join(values_of(c))}")
    return not missing


def add_repos(charts: list[dict]) -> None:
    for c in charts:
        if c["repo"].startswith(OCI):
            continue
        added = helm("repo", "add", "--force-update", repo_name(c), c["repo"])
        if added.returncode:
            print(f"WARN cannot add {repo_name(c)} ({c['repo']}): {(added.stderr or '').strip()[-300:]}")
    helm("repo", "update")


def check_one(c: dict) -> bool:
    """True when the pinned version exists and, with values, renders as expected."""
    shown = helm("show", "chart", ref(c), "--version", str(c["version"]))
    if shown.returncode == 0:
        print(f"PASS {c['release']}: {ref(c)} {c['version']} exists")
        return not c.get("values") or rendered_as_expected(c)
    print(f"FAIL {c['release']}: {ref(c)} {c['version']} not found: {(shown.stderr or '').strip()[-200:]}")
    if not c["repo"].startswith(OCI):
        newest = helm("search", "repo", ref(c), "--versions")
        print("     newest:", " | ".join((newest.stdout or "").splitlines()[1:4]))
    return False


def check(charts: list[dict]) -> int:
    charts = helm_charts(charts)
    add_repos(charts)
    failed = 0
    for c in charts:  # check every chart, so one run lists every problem
        failed += not check_one(c)
    return 1 if failed else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cloud", choices=["eks", "aks", "gke"], default="eks")
    ap.add_argument("--check", action="store_true", help="check that every pinned version exists (needs helm)")
    a = ap.parse_args(argv)
    charts = load()
    found = problems(charts)
    for p in found:
        print("FAIL", p)
    if found:
        return 1
    if a.check:
        if not shutil.which("helm"):
            print("SKIP add-on versions: needs helm on the PATH")
            return 0
        return check(charts)
    print("\n".join(commands(charts, a.cloud)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
