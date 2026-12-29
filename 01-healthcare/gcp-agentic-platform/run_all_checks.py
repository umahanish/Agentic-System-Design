#!/usr/bin/env python3
"""Pre-flight for the healthcare GCP build guide. Run it before you teach or after you change anything.

    python 01-healthcare/gcp-agentic-platform/run_all_checks.py           offline, no account, no cost
    python 01-healthcare/gcp-agentic-platform/run_all_checks.py --tools   also terraform, kubeconform and
                                                                           otelcol-contrib, if on PATH
                                                                           (these download providers and
                                                                           schemas, so they need a network)

Python standard library, plus PyYAML for the manifest and collector rules (SKIP without it; CI installs
it). Each line says PASS, FAIL or SKIP, and every FAIL says what to fix.
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
P1, P3, P4, P5 = (HERE / "phase-1-landing-zone", HERE / "phase-3-gke-agent-runtime",
                  HERE / "phase-4-edge-autoscaling-cicd", HERE / "phase-5-observability-audit")
TF_ROOTS = [P1 / "terraform", P4 / "terraform", P5 / "terraform"]
REQUIRE_ALL = os.environ.get("REQUIRE_ALL") == "1"
results: list[str] = []


def record(status: str, name: str, detail: str = "") -> None:
    results.append(status)
    print(f"{status:4} {name}" + (f"  ({detail})" if detail else ""), flush=True)


def outcome(problems: list[str], name: str, fix: str = "") -> None:
    if problems:
        record("FAIL", name, "; ".join(problems[:6]) + (f". Fix: {fix}" if fix else ""))
    else:
        record("PASS", name)


def run(name: str, cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> None:
    full_env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", **(env or {}))
    full_env.pop("GOOGLE_CLOUD_PROJECT", None)  # never call a real model from the checks
    proc = subprocess.run(cmd, cwd=cwd, env=full_env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=600)
    out = (proc.stdout + proc.stderr).strip().splitlines()
    if proc.returncode == 0:
        record("PASS", name, out[-1][:120] if out else "")
    else:
        record("FAIL", name, " | ".join(out[-6:]))


# ---------------------------------------------------------------------------------------------------
# Structure: the phase and step names are the user's, word for word.
# ---------------------------------------------------------------------------------------------------
STRUCTURE = {
    "phase-1-landing-zone": ["Phase 1: Day 0 Landing Zone, Networking & Encryption",
                             "Step 1: Create dedicated folder and project hierarchy",
                             "Step 2: Provision 3-tier Shared VPC and Private Service Connect",
                             "Step 3: Configure customer-managed encryption keys (CMEK) and VPC Service Controls"],
    "phase-2-phi-data-stores": ["Phase 2: Managed PHI Data Stores & Interoperability Layer",
                                "Step 1: Cloud Healthcare API (FHIR R4 store)",
                                "Step 2: Cloud SQL for PostgreSQL (agent long-term memory and transactional state)",
                                "Step 3: Memorystore for Redis (ephemeral session and DLP token map)",
                                "Step 4: Cloud Storage (DICOM imaging and clinical documents)"],
    "phase-3-gke-agent-runtime": ["Phase 3: Multi-AZ GKE Cluster & Agentic Runtime Deployment",
                                  "Step 1: Provision regional GKE cluster",
                                  "Step 2: Enforce namespace isolation and zero-trust NetworkPolicies",
                                  "Step 3: Deploy runtime PHI redaction and MCP tool loop"],
    "phase-4-edge-autoscaling-cicd": ["Phase 4: Edge Perimeter, Autoscaling & CI/CD Quality Gates",
                                      "Step 1: Edge security (Cloud Armor + Apigee API gateway)",
                                      "Step 2: Event and concurrency autoscaling (KEDA)",
                                      "Step 3: Automated CI/CD and clinical safety gates (Cloud Build + Cloud Deploy)"],
    "phase-5-observability-audit": ["Phase 5: PHI-Safe Observability & Audit Logging",
                                    "Step 1: OpenTelemetry Collector redaction pipeline",
                                    "Step 2: Immutable compliance audit vault",
                                    "Step 3: On-call SLO alert policies (Cloud Monitoring)"],
    "phase-6-disaster-recovery": ["Phase 6: Complete Disaster Recovery & Failover Runbook"],
}
FILES_A_TO_I = [P1 / "terraform/main.tf", P3 / "k8s-agents.yaml", P3 / "mcp_fhir_server.py",
                P3 / "agent_orchestrator.py", P4 / "keda-agent-scaler.yaml", P4 / "terraform/cloud-armor.tf",
                P4 / "cloudbuild.yaml", P4 / "tests/eval_clinical_safety.py", P5 / "otel-collector-config.yaml"]


def structure() -> None:
    problems = []
    for folder, headings in STRUCTURE.items():
        text = (HERE / folder / "README.md").read_text(encoding="utf-8")
        found = {line.lstrip("# ").strip() for line in text.splitlines() if line.startswith("#")}
        problems += [f"{folder}: missing heading '{h}'" for h in headings if h not in found]
    outcome(problems, "Six phase guides with the phase and step names as given")
    missing = [str(p.relative_to(HERE)) for p in FILES_A_TO_I if not p.exists()]
    outcome(missing, "Files A to I are in place")


# ---------------------------------------------------------------------------------------------------
# Terraform text rules (no provider needed). Each rule is one secure-by-default promise in the guide.
# ---------------------------------------------------------------------------------------------------
def tf_blocks(text: str) -> list[tuple[str, str, str]]:
    """(type, name, body) for every top-level resource block, by brace matching."""
    blocks = []
    for m in re.finditer(r'^resource "([\w]+)" "([\w-]+)" \{', text, re.MULTILINE):
        depth, i = 1, m.end()
        while depth and i < len(text):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        blocks.append((m.group(1), m.group(2), text[m.end():i]))
    return blocks


def terraform_rules() -> None:
    problems = []
    for root in TF_ROOTS:
        versions = (root / "versions.tf").read_text(encoding="utf-8")
        if 'version = "~> 8.0"' not in versions:
            problems.append(f"{root.name}: provider version not pinned to ~> 8.0")
        for tf in sorted(root.glob("*.tf")):
            text = tf.read_text(encoding="utf-8")
            where = f"{tf.parent.parent.name}/{tf.name}"
            if re.search(r'"roles/(owner|editor)"', text):
                problems.append(f"{where}: grants a basic role")
            if re.search(r'password\s*=\s*"[^"]+"|secret_data\s*=\s*"', text):
                problems.append(f"{where}: plaintext secret")
            for kind, name, body in tf_blocks(text):
                ref = f"{kind}.{name}"
                if kind == "google_sql_database_instance":
                    if "ipv4_enabled" not in body or re.search(r"ipv4_enabled\s*=\s*true", body):
                        problems.append(f"{ref}: public IP allowed (set ipv4_enabled = false)")
                    if "encryption_key_name" not in body:
                        problems.append(f"{ref}: no CMEK key")
                    if "ssl_mode" not in body:
                        problems.append(f"{ref}: TLS not required")
                if kind == "google_storage_bucket":
                    for pattern, what in [(r"uniform_bucket_level_access\s*=\s*true", "uniform access"),
                                          (r'public_access_prevention\s*=\s*"enforced"', "public access prevention"),
                                          (r"default_kms_key_name", "CMEK key"),
                                          (r"versioning \{\s*enabled\s*=\s*true", "versioning")]:
                        if not re.search(pattern, body):
                            problems.append(f"{ref}: no {what}")
                if kind == "google_redis_instance":
                    if not re.search(r"auth_enabled\s*=\s*true", body):
                        problems.append(f"{ref}: AUTH off")
                    if "SERVER_AUTHENTICATION" not in body:
                        problems.append(f"{ref}: no TLS")
                    if "customer_managed_key" not in body:
                        problems.append(f"{ref}: no CMEK key")
                if kind == "google_kms_crypto_key" and "ENCRYPT_DECRYPT" in body and "rotation_period" not in body:
                    problems.append(f"{ref}: no rotation")
                if kind == "google_compute_firewall" and "allow {" in body and '"0.0.0.0/0"' in body \
                        and '"INGRESS"' in body:
                    problems.append(f"{ref}: allows ingress from anywhere")
                if kind == "google_container_cluster":
                    for needed in ("enable_private_nodes    = true", "enable_private_endpoint = true",
                                   "workload_pool", "ADVANCED_DATAPATH", "database_encryption", "binary_authorization"):
                        if needed not in body:
                            problems.append(f"{ref}: missing {needed.split()[0]}")
                if kind == "google_compute_subnetwork" and "REGIONAL_MANAGED_PROXY" not in body and "log_config" not in body:
                    problems.append(f"{ref}: no flow logs")
    outcome(problems, "Terraform security rules (no public IP, CMEK, TLS, least privilege, pinned provider)",
            "see the phase guide for the setting each rule protects")


# ---------------------------------------------------------------------------------------------------
# Kubernetes manifest rules and the collector pipeline (PyYAML).
# ---------------------------------------------------------------------------------------------------
def load_yaml(path: Path) -> list[dict]:
    import yaml  # noqa: PLC0415

    return [d for d in yaml.safe_load_all(path.read_text(encoding="utf-8")) if d]


def manifest_rules() -> None:
    docs = load_yaml(P3 / "k8s-agents.yaml") + load_yaml(P4 / "keda-agent-scaler.yaml")
    problems = []
    namespaces = {d["metadata"]["name"] for d in docs if d["kind"] == "Namespace"}
    for ns in namespaces:
        labels = next(d for d in docs if d["kind"] == "Namespace" and d["metadata"]["name"] == ns)["metadata"]["labels"]
        if labels.get("pod-security.kubernetes.io/enforce") != "restricted":
            problems.append(f"namespace {ns}: Pod Security not restricted")
        deny = [d for d in docs if d["kind"] == "NetworkPolicy" and d["metadata"]["namespace"] == ns
                and d["spec"].get("podSelector") == {} and set(d["spec"].get("policyTypes", [])) == {"Ingress", "Egress"}]
        if not deny:
            problems.append(f"namespace {ns}: no default deny-all NetworkPolicy")
    for d in docs:
        if d["kind"] == "ServiceAccount" and d.get("automountServiceAccountToken") is not False:
            problems.append(f"ServiceAccount {d['metadata']['name']}: token automounted")
        if d["kind"] != "Deployment":
            continue
        name, pod = d["metadata"]["name"], d["spec"]["template"]["spec"]
        if pod.get("automountServiceAccountToken") is not False:
            problems.append(f"{name}: token automounted")
        if not pod.get("securityContext", {}).get("runAsNonRoot"):
            problems.append(f"{name}: may run as root")
        for c in pod["containers"]:
            sc, res = c.get("securityContext", {}), c.get("resources", {})
            if sc.get("readOnlyRootFilesystem") is not True:
                problems.append(f"{name}/{c['name']}: writable root filesystem")
            if sc.get("allowPrivilegeEscalation") is not False:
                problems.append(f"{name}/{c['name']}: privilege escalation allowed")
            if sc.get("capabilities", {}).get("drop") != ["ALL"]:
                problems.append(f"{name}/{c['name']}: capabilities not dropped")
            for part in ("requests", "limits"):
                for key in ("cpu", "memory", "ephemeral-storage"):
                    if key not in res.get(part, {}):
                        problems.append(f"{name}/{c['name']}: no {key} {part[:-1]}")
            if c["image"].endswith(":latest") or ":" not in c["image"].rsplit("/", 1)[-1]:
                problems.append(f"{name}/{c['name']}: image has no fixed tag")
    for d in docs:
        if d["kind"] == "ScaledObject" and d["spec"]["minReplicaCount"] < 1:
            problems.append(f"ScaledObject {d['metadata']['name']}: can scale to zero")
    outcome(problems, f"Kubernetes rules on {len(docs)} resources (deny-all, non-root, read-only, limits)",
            "restore the setting; Phase 3 step 2 explains each")


def collector_rules() -> None:
    cfg = load_yaml(P5 / "otel-collector-config.yaml")[0]
    problems = []
    defined = {kind: set(cfg.get(kind, {})) for kind in ("receivers", "processors", "exporters", "extensions")}
    for name, pipe in cfg["service"]["pipelines"].items():
        procs = pipe["processors"]
        for kind in ("receivers", "processors", "exporters"):
            problems += [f"{name}: {kind[:-1]} {c} not defined" for c in pipe[kind] if c not in defined[kind]]
        if procs[0] != "memory_limiter":
            problems.append(f"{name}: memory_limiter is not first")
        if procs[-1] != "batch":
            problems.append(f"{name}: batch is not last")
        if "attributes/drop-phi" not in procs:
            problems.append(f"{name}: PHI fields not dropped")
        if name in ("traces", "logs") and "transform/scrub-phi" not in procs:
            problems.append(f"{name}: identifiers not scrubbed")
    if "redaction/backstop" not in cfg["service"]["pipelines"]["traces"]["processors"]:
        problems.append("traces: no redaction backstop")
    dropped = {a["key"] for a in cfg["processors"]["attributes/drop-phi"]["actions"] if a["action"] == "delete"}
    problems += [f"{k} not deleted" for k in ("gen_ai.prompt", "gen_ai.completion", "gen_ai.input.messages",
                                              "gen_ai.output.messages", "http.request.body") if k not in dropped]
    outcome(problems, "OTel collector: every pipeline drops and scrubs PHI before export")


def build_rules() -> None:
    steps = [s["id"] for s in load_yaml(P4 / "cloudbuild.yaml")[0]["steps"]]
    order = ["offline-safety-suite", "build", "live-safety-gate", "agent-platform-eval", "attest", "release"]
    problems = [f"step {s} missing" for s in order if s not in steps]
    if not problems and [s for s in steps if s in order] != order:
        problems.append(f"gates out of order: {steps}")
    outcome(problems, "Cloud Build: every gate runs before the image is signed and released")


def links() -> None:
    broken = []
    files = sorted(HERE.rglob("*.md"))
    for md in files:
        for target in re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", md.read_text(encoding="utf-8")):
            if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                continue
            path = urllib.parse.unquote(target.split("#", 1)[0])
            if path and not (md.parent / path).exists():
                broken.append(f"{md.relative_to(HERE)} -> {target}")
    outcome(broken, f"Relative links in {len(files)} pages")


# ---------------------------------------------------------------------------------------------------
# Optional external tools (--tools).
# ---------------------------------------------------------------------------------------------------
def tools() -> None:
    tf = shutil.which("terraform")
    if tf:
        for root in TF_ROOTS:
            with tempfile.TemporaryDirectory() as data_dir:
                env = {"TF_DATA_DIR": data_dir, "CHECKPOINT_DISABLE": "1"}
                run(f"terraform fmt {root.parent.name}", [tf, "fmt", "-check", "-diff"], root, env)
                subprocess.run([tf, "init", "-backend=false", "-input=false"], cwd=root,
                               env=dict(os.environ, **env), capture_output=True, text=True, timeout=600)
                run(f"terraform validate {root.parent.name}", [tf, "validate", "-no-color"], root, env)
            lock = root / ".terraform.lock.hcl"
            if lock.exists():
                lock.unlink()
    else:
        record("SKIP", "terraform validate", "terraform not on PATH")
    kc = shutil.which("kubeconform")
    if kc:
        run("kubeconform (with CRD schemas)", [kc, "-strict", "-summary", "-kubernetes-version", "1.35.0",
            "-schema-location", "default", "-schema-location",
            "https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json",
            str(P3 / "k8s-agents.yaml"), str(P4 / "keda-agent-scaler.yaml")], HERE)
    else:
        record("SKIP", "kubeconform", "kubeconform not on PATH")
    otel = shutil.which("otelcol-contrib")
    if otel:
        run("otelcol-contrib validate", [otel, "validate", f"--config={P5 / 'otel-collector-config.yaml'}"],
            HERE, {"MY_POD_IP": "127.0.0.1"})
    else:
        record("SKIP", "otelcol-contrib validate", "otelcol-contrib not on PATH")


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline checks for the healthcare GCP build guide")
    parser.add_argument("--tools", action="store_true", help="also run terraform, kubeconform, otelcol-contrib")
    args = parser.parse_args()
    py = sys.executable
    print(f"Python {sys.version.split()[0]}\n")
    structure()
    run("Clinical safety suite (14 tests)", [py, "-m", "unittest", "tests/eval_clinical_safety.py"], P4)
    run("Clinical safety gate report", [py, "tests/eval_clinical_safety.py", "--report",
                                        str(Path(tempfile.gettempdir()) / "hc-safety-report.json")], P4)
    run("MCP FHIR server demo", [py, "-I", "mcp_fhir_server.py", "--demo"], P3)
    run("Orchestrator demo", [py, "-I", "agent_orchestrator.py", "--demo"], P3)
    terraform_rules()
    if importlib.util.find_spec("yaml"):
        manifest_rules()
        collector_rules()
        build_rules()
    else:
        for name in ("Kubernetes rules", "OTel collector rules", "Cloud Build rules"):
            record("FAIL" if REQUIRE_ALL else "SKIP", name, "needs PyYAML: python -m pip install pyyaml")
    links()
    if args.tools:
        tools()
    failed, skipped = results.count("FAIL"), results.count("SKIP")
    print(f"\n{results.count('PASS')} passed, {failed} failed, {skipped} skipped")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
