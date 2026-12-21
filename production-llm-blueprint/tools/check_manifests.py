#!/usr/bin/env python3
"""Render each cloud overlay and check it against the blueprint's rules (steps 05 to 14).

    python3 production-llm-blueprint/tools/check_manifests.py                 # render + rules
    python3 production-llm-blueprint/tools/check_manifests.py --kubeconform   # also schema-check (CI)

Needs `kustomize` (or `kubectl`) on the PATH to render, and PyYAML. Without them it prints SKIP and
exits 0, so a laptop without them can still run the rest of the course checks. Placeholders that you
must replace before applying (account ids, digests) are listed as NOTE, not as failures.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from _safe import kube_version

MODULE = Path(__file__).resolve().parents[1]
OVERLAYS = MODULE / "k8s" / "overlays"
# Applied on their own in step 06, before the overlays: schema-checked, without the workload rules.
SUPPORT = [MODULE / "k8s" / "platform" / "tls"]
APP_NAMESPACES = {"agent-banking", "model-serving"}
PLACEHOLDERS = ("REPLACE_WITH_DIGEST", "123456789012", "my-project-id", "00000000-0000-0000-0000-000000000000",
                "your-org")
CRD_SCHEMAS = "https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json"


def render(overlay: Path) -> str:
    if shutil.which("kustomize"):
        cmd = ["kustomize", "build", str(overlay)]
    else:
        cmd = ["kubectl", "kustomize", str(overlay)]
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def selects(selector: dict, labels: dict) -> bool:
    wanted = (selector or {}).get("matchLabels", {})
    return all(labels.get(k) == v for k, v in wanted.items())


def resource_problems(where: str, res: dict) -> list[str]:
    wanted = (("requests.cpu", res.get("requests", {}).get("cpu")),
              ("requests.memory", res.get("requests", {}).get("memory")),
              ("limits.memory", res.get("limits", {}).get("memory")))
    return [f"{where}: set resources.{path}" for path, value in wanted if not value]


def security_problems(where: str, sc: dict, pod_sc: dict) -> list[str]:
    checks = ((sc.get("allowPrivilegeEscalation") is False, "set allowPrivilegeEscalation: false"),
              (bool(sc.get("runAsNonRoot") or pod_sc.get("runAsNonRoot")), "run as non-root"),
              (bool(sc.get("readOnlyRootFilesystem")), "set readOnlyRootFilesystem: true"),
              ("ALL" in sc.get("capabilities", {}).get("drop", []), "drop ALL capabilities"))
    return [f"{where}: {fix}" for ok, fix in checks if not ok]


def container_problems(name: str, pod: dict) -> list[str]:
    problems = []
    pod_sc = pod.get("securityContext", {})
    for c in pod.get("containers", []):
        where = f"{name}/{c['name']}"
        problems += resource_problems(where, c.get("resources", {}))
        problems += security_problems(where, c.get("securityContext", {}), pod_sc)
        if c.get("image", "").endswith(":latest"):
            problems.append(f"{where}: pin the image, not :latest")
    return problems


def namespace_problems(objs: list[dict]) -> list[str]:
    problems = []
    seen = {o["metadata"]["name"]: o for o in objs if o["kind"] == "Namespace"}
    for ns in APP_NAMESPACES:
        labels = seen.get(ns, {}).get("metadata", {}).get("labels", {})
        if ns not in seen:
            problems.append(f"namespace {ns} is missing")
        elif "pod-security.kubernetes.io/enforce" not in labels:
            problems.append(f"namespace {ns}: add a pod-security enforce label")
        elif labels.get("istio.io/dataplane-mode") != "ambient":
            problems.append(f"namespace {ns}: join the mesh (istio.io/dataplane-mode=ambient)")
    return problems


def platform_problems(objs: list[dict], deploys: list[dict]) -> list[str]:
    problems = []
    kinds = {(o["kind"], o["metadata"]["name"]) for o in objs}
    for need in [("ClusterPolicy", "require-signed-images"), ("PeerAuthentication", "default"),
                 ("AuthorizationPolicy", "vllm-allow-agent-only"), ("ClusterSecretStore", "cloud-secrets")]:
        if need not in kinds:
            problems.append(f"missing {need[0]} {need[1]}")
    names = {d["metadata"]["name"] for d in deploys}
    for so in (o for o in objs if o["kind"] == "ScaledObject"):
        if so["spec"]["scaleTargetRef"]["name"] not in names:
            problems.append(f"ScaledObject {so['metadata']['name']} targets a Deployment that does not exist")
    return problems


def network_problems(objs: list[dict], deploys: list[dict]) -> list[str]:
    problems = []
    policies = [o for o in objs if o["kind"] == "NetworkPolicy"]
    for d in deploys:
        ns, labels = d["metadata"].get("namespace"), d["spec"]["template"]["metadata"].get("labels", {})
        mine = [p for p in policies if p["metadata"].get("namespace") == ns and selects(p["spec"].get("podSelector"), labels)]
        for direction in ("Ingress", "Egress"):
            if not any(direction in p["spec"].get("policyTypes", []) for p in mine):
                problems.append(f"{ns}/{d['metadata']['name']}: no NetworkPolicy limits {direction.lower()}")
    return problems


def rules(objs: list[dict]) -> list[str]:
    """Every problem found in one rendered overlay."""
    deploys = [o for o in objs if o["kind"] == "Deployment"]
    problems = []
    for d in deploys:
        pod, name = d["spec"]["template"]["spec"], f"{d['metadata'].get('namespace')}/{d['metadata']['name']}"
        if pod.get("automountServiceAccountToken") is not False:
            problems.append(f"{name}: set automountServiceAccountToken: false")
        if not pod.get("topologySpreadConstraints"):
            problems.append(f"{name}: spread replicas over zones (topologySpreadConstraints)")
        problems += container_problems(name, pod)
    return (problems + namespace_problems(objs) + platform_problems(objs, deploys)
            + network_problems(objs, deploys))


def kubeconform(text: str, version: str) -> tuple[bool, str]:
    cmd = ["kubeconform", "-strict", "-summary", "-kubernetes-version", version, "-schema-location", "default",
           "-schema-location", CRD_SCHEMAS, "-ignore-missing-schemas", "-"]
    p = subprocess.run(cmd, input=text, capture_output=True, text=True)
    return p.returncode == 0, (p.stdout + p.stderr).strip()


def check_overlay(overlay: Path, yaml, version: str | None, workload_rules: bool = True) -> bool:
    """Render one overlay, print what it found, and return True when it passes."""
    try:
        text = render(overlay)
    except subprocess.CalledProcessError as err:
        print(f"FAIL {overlay.name}: does not render: {err.stderr.strip()[-400:]}")
        return False
    objs = [o for o in yaml.safe_load_all(text) if o]
    problems = rules(objs) if workload_rules else []
    notes = sorted({p for p in PLACEHOLDERS if p in text})
    print(f"{'FAIL' if problems else 'PASS'} {overlay.name}: {len(objs)} objects, {len(problems)} problems")
    for p in problems:
        print("     -", p)
    if notes:
        print("     NOTE replace before you apply:", ", ".join(notes))
    if version is None:
        return not problems
    ok, out = kubeconform(text, version)
    print(f"{'PASS' if ok else 'FAIL'} {overlay.name}: kubeconform  {out.splitlines()[-1] if out else ''}")
    if not ok:
        print(out[-3000:])
    return ok and not problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kubeconform", action="store_true", help="also validate against Kubernetes and CRD schemas")
    ap.add_argument("--kubernetes-version", default="1.35.0")
    a = ap.parse_args(argv)
    try:
        version = kube_version(a.kubernetes_version) if a.kubeconform else None
    except ValueError as err:
        ap.error(str(err))
    try:
        import yaml
    except ImportError:
        print("SKIP manifests: needs PyYAML (python -m pip install pyyaml)")
        return 0
    if not (shutil.which("kustomize") or shutil.which("kubectl")):
        print("SKIP manifests: needs kustomize or kubectl on the PATH to render the overlays")
        return 0
    overlays = sorted(p for p in OVERLAYS.iterdir() if (p / "kustomization.yaml").exists())
    failed = [o.name for o in overlays if not check_overlay(o, yaml, version)]
    failed += [s.name for s in SUPPORT if not check_overlay(s, yaml, version, workload_rules=False)]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
