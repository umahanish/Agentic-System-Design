"""Tests for the model scripts and the files the labs use: Compose, Kubernetes, pipelines, Dockerfiles.
Offline. The YAML checks need PyYAML (pip install pyyaml) and are skipped without it.
"""

import re
import unittest
from pathlib import Path

import _paths  # noqa: F401

import check_model_files  # noqa: E402
import eval_model  # noqa: E402

APP = _paths.APP
LABS = APP.parent
try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


class ModelTest(unittest.TestCase):
    def test_model_files_are_valid(self):
        self.assertEqual(check_model_files.problems(), [])

    def test_eval_gate_passes_good_and_blocks_broken(self):
        self.assertEqual(eval_model.main(["--target", "fake"]), 0)
        self.assertEqual(eval_model.main(["--target", "fake-broken"]), 1)

    def test_modelfile_base_matches_the_docs(self):
        if not (LABS / "lab-1-local-model.md").exists():
            self.skipTest("the lab pages are not next to app/")
        base = re.search(r"(?m)^FROM\s+(\S+)", (APP / "model" / "Modelfile").read_text(encoding="utf-8")).group(1)
        self.assertIn(base, (LABS / "lab-1-local-model.md").read_text(encoding="utf-8"))


@unittest.skipIf(yaml is None, "needs PyYAML")
class FilesTest(unittest.TestCase):
    def load_all(self, path):
        return [d for d in yaml.safe_load_all(path.read_text(encoding="utf-8")) if d]

    def test_compose_services_and_networks(self):
        compose = yaml.safe_load((APP / "compose.yaml").read_text(encoding="utf-8").replace("!reset", ""))
        self.assertEqual(set(compose["services"]) - {"scheduler"}, {"db", "model", "mcp-tools", "agent", "ui"})
        self.assertTrue(compose["networks"]["backend"]["internal"])
        for name, svc in compose["services"].items():
            for port in svc.get("ports", []):
                self.assertTrue(port.startswith("127.0.0.1:"), f"{name} publishes {port} on every interface")
            self.assertTrue((APP / svc["build"]).is_dir() if "build" in svc else True)

    def test_every_dockerfile_runs_as_non_root(self):
        for dockerfile in APP.glob("*/Dockerfile"):
            text = dockerfile.read_text(encoding="utf-8")
            if "nginx-unprivileged" in text or "postgres" in text:
                continue  # these base images already drop root (Kubernetes sets the user too)
            self.assertRegex(text, r"(?m)^USER\s+\d+", f"{dockerfile} must end with a numeric USER")
            self.assertNotRegex(text, r"(?m)^FROM\s+\S+:latest", f"{dockerfile}: pin the base image")

    def test_kubernetes_manifests_follow_the_rules(self):
        docs = []
        for path in sorted((APP / "k8s" / "base").glob("*.yaml")):
            if path.name != "kustomization.yaml":
                docs += self.load_all(path)
        listed = set(yaml.safe_load((APP / "k8s" / "base" / "kustomization.yaml").read_text(encoding="utf-8"))["resources"])
        self.assertEqual(listed, {p.name for p in (APP / "k8s" / "base").glob("*.yaml")} - {"kustomization.yaml"})
        workloads = [d for d in docs if d["kind"] in ("Deployment", "StatefulSet", "CronJob")]
        self.assertEqual(len(workloads), 6)
        for w in workloads:
            spec = w["spec"]["jobTemplate"]["spec"]["template"]["spec"] if w["kind"] == "CronJob" else w["spec"]["template"]["spec"]
            name = w["metadata"]["name"]
            self.assertTrue(spec["securityContext"]["runAsNonRoot"], name)
            self.assertFalse(spec.get("automountServiceAccountToken", True), name)
            for c in spec["containers"]:
                sc = c["securityContext"]
                self.assertFalse(sc["allowPrivilegeEscalation"], name)
                self.assertTrue(sc["readOnlyRootFilesystem"], name)
                self.assertEqual(sc["capabilities"]["drop"], ["ALL"], name)
                self.assertIn("memory", c["resources"]["limits"], name)
                if w["kind"] != "CronJob":
                    self.assertIn("readinessProbe", c, name)
        policies = [d for d in docs if d["kind"] == "NetworkPolicy"]
        self.assertTrue(any(p["spec"]["podSelector"] == {} for p in policies), "keep the default-deny policy")

    def test_services_match_compose_names(self):
        services = {d["metadata"]["name"] for p in (APP / "k8s" / "base").glob("*.yaml") if p.name != "kustomization.yaml"
                    for d in self.load_all(p) if d["kind"] == "Service"}
        self.assertEqual(services, {"db", "model", "mcp-tools", "agent", "ui"})

    def test_pipelines_parse_and_point_at_real_folders(self):
        repo = LABS.parent.parent
        for path in (LABS / "pipelines").glob("*.yml"):
            workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
            self.assertIn("jobs", workflow, path.name)
            for folder in re.findall(r"production-llm-blueprint/[\w./-]+", path.read_text(encoding="utf-8")):
                folder = folder.rstrip("/.")
                if "*" in folder or "${{" in folder:
                    continue
                self.assertTrue((repo / folder).exists() or (repo / folder).parent.exists(), f"{path.name}: {folder}")


if __name__ == "__main__":
    unittest.main()
