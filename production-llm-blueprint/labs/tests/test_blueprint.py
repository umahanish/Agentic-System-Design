"""Unit tests for the Production LLM Blueprint labs and tools. Run from production-llm-blueprint/labs:

    python3 -m unittest discover -s tests

Standard library only. Nothing here calls a cloud or a model.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

LABS = Path(__file__).resolve().parent.parent
MODULE = LABS.parent
sys.path.insert(0, str(LABS))
for sub in ("tools", "evals", "guardrails", "mlops"):
    sys.path.insert(0, str(MODULE / sub))

import check  # noqa: E402
import check_dataset  # noqa: E402
import check_manifests  # noqa: E402
import cloud_guardrails  # noqa: E402
import judge  # noqa: E402
import plan_gate  # noqa: E402
import registry  # noqa: E402
import run_evals  # noqa: E402
import set_image  # noqa: E402
from _labs import lab  # noqa: E402

DIGEST = "sha256:" + "c" * 64
CARD = "4111 1111 1111 1111"


def quiet(fn, *args):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*args)


class TestLabs(unittest.TestCase):
    def test_every_reference_solution_passes(self):
        for name in check.CASES:
            self.assertTrue(quiet(check.check, name, True), name)

    def test_exercises_are_unwritten(self):
        for name in check.CASES:
            module = importlib.import_module(f"exercises.{name}")
            fn, args = getattr(module, check.CASES[name][0][0]), check.CASES[name][0][1]
            with self.assertRaises(NotImplementedError):
                fn(*args)

    def test_teardown_order_refuses_a_cycle(self):
        rules = lab("lab01")
        with self.assertRaises(ValueError):
            rules.teardown_order({"a": ["b"], "b": ["a"]})


class TestTools(unittest.TestCase):
    def test_plan_gate_exit_codes(self):
        import fixtures
        with tempfile.TemporaryDirectory() as tmp:
            ok, risky = Path(tmp, "ok.json"), Path(tmp, "risky.json")
            ok.write_text(json.dumps(fixtures.PLAN_OK))
            risky.write_text(json.dumps(fixtures.PLAN_RISKY))
            self.assertEqual(quiet(plan_gate.main, [str(ok), "--environment", "prod"]), 0)
            self.assertEqual(quiet(plan_gate.main, [str(risky), "--environment", "prod"]), 1)
            self.assertEqual(quiet(plan_gate.main, [str(Path(tmp, "missing.json"))]), 2)

    def test_set_image_pins_a_digest_and_keeps_comments(self):
        text = "# keep me\nimages:\n  - name: app\n    newName: r/app\n    newTag: \"1\"\n  - name: other\n"
        new, found = set_image.pin(text, "app", DIGEST)
        self.assertTrue(found)
        self.assertIn(f"    digest: {DIGEST}\n", new)
        self.assertNotIn("newTag", new)
        self.assertTrue(new.startswith("# keep me") and "  - name: other" in new)
        self.assertFalse(set_image.pin(text, "absent", DIGEST)[1])

    def test_manifest_rules_find_an_unsafe_deployment(self):
        unsafe = {"kind": "Deployment", "metadata": {"name": "x", "namespace": "agent-banking"},
                  "spec": {"template": {"metadata": {"labels": {"a": "b"}},
                                        "spec": {"containers": [{"name": "c", "image": "r/x:latest"}]}}}}
        problems = check_manifests.rules([unsafe])
        for words in ("automountServiceAccountToken", "requests.cpu", ":latest", "non-root",
                      "no NetworkPolicy limits ingress", "require-signed-images"):
            self.assertTrue(any(words in p for p in problems), words)

    def test_terraform_uses_only_declared_variables(self):
        for root in sorted(p.parent for p in (MODULE / "terraform").rglob("*.tf")):
            text = "".join(f.read_text() for f in root.glob("*.tf"))
            declared = set(re.findall(r'variable\s+"([a-z0-9_]+)"', text))
            used = set(re.findall(r"\bvar\.([a-z0-9_]+)", text))
            self.assertFalse(used - declared, f"{root.relative_to(MODULE)} uses undeclared {used - declared}")
            self.assertIn("required_version", text, root.name)


class TestGuardrails(unittest.TestCase):
    CFG = {"aws": {"region": "me-central-1", "guardrail_id": "abc123", "guardrail_version": "1"},
           "azure": {"endpoint": "https://bank-safety.cognitiveservices.azure.com/"},
           "gcp": {"location": "me-central1", "template": "projects/p/locations/me-central1/templates/bank"}}

    def test_requests_match_each_api(self):
        url, body = cloud_guardrails.build_request("aws", "hi", "INPUT", self.CFG["aws"])
        self.assertTrue(url.endswith("/guardrail/abc123/version/1/apply"))
        self.assertEqual(body, {"source": "INPUT", "content": [{"text": {"text": "hi"}}]})
        url, body = cloud_guardrails.build_request("azure", "hi", "INPUT", self.CFG["azure"], ["doc"])
        self.assertIn("/contentsafety/text:shieldPrompt?api-version=", url)
        self.assertEqual(body, {"userPrompt": "hi", "documents": ["doc"]})
        url, body = cloud_guardrails.build_request("gcp", "out", "OUTPUT", self.CFG["gcp"])
        self.assertTrue(url.endswith("templates/bank:sanitizeModelResponse"))
        self.assertEqual(body, {"modelResponseData": {"text": "out"}})

    def test_check_fails_closed(self):
        def boom(*_):
            raise TimeoutError

        def clean(cloud, _url, _body):
            return {"aws": {"action": "NONE"}, "gcp": {"sanitizationResult": {"filterMatchState": "NO_MATCH_FOUND"}},
                    "azure": {"userPromptAnalysis": {"attackDetected": False}, "documentsAnalysis": []}}[cloud]
        for cloud in ("aws", "azure", "gcp"):
            self.assertEqual(cloud_guardrails.check(cloud, "hi", "INPUT", self.CFG[cloud], clean), "allow")
            self.assertEqual(cloud_guardrails.check(cloud, "hi", "INPUT", self.CFG[cloud], boom), "block")
        self.assertEqual(cloud_guardrails.check("aws", "hi", "INPUT", {}, clean), "block")  # bad config


class TestEvals(unittest.TestCase):
    def test_gate_promotes_the_reference_and_blocks_a_regression(self):
        self.assertEqual(quiet(run_evals.main, ["--target", "builtin"]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp, "r.json")
            self.assertEqual(quiet(run_evals.main, ["--target", "builtin", "--variant", "regressed",
                                                    "--report", str(report)]), 1)
            data = json.loads(report.read_text())
            self.assertIn("critical:pii", data["reasons"])

    def test_judge_reads_scores_and_measures_agreement(self):
        self.assertEqual(judge.parse_score("Clear and safe.\nSCORE: 4"), 4)
        self.assertIsNone(judge.parse_score("I think it is a 4"))
        self.assertIn("Customer question:\nq", judge.judge_prompt("q", "a"))
        self.assertEqual(judge.judge(lambda _p: "ok\nSCORE: 5", "q", "a"), 5)
        self.assertAlmostEqual(judge.agreement([5, 4, 1, 3], [5, 3, 1, None]), 2 / 3)
        self.assertAlmostEqual(judge.agreement([5, 4], [4, 4], tolerance=1), 1.0)


class TestMlops(unittest.TestCase):
    def test_dataset_check_finds_cards_leaks_and_duplicates(self):
        row = json.dumps({"messages": [{"role": "user", "content": "What is my balance?"},
                                       {"role": "assistant", "content": f"Card {CARD}"}]})
        found = check_dataset.problems([row, row, "not json"], {"what is my balance?"}, lab("lab05"))
        joined = " ".join(found)
        for words in ("card number", "eval set", "duplicate", "not JSON"):
            self.assertIn(words, joined)

    def test_registry_versions_and_promotion_rules(self):
        rules, data = lab("lab07"), {"models": [], "history": []}
        good = {"decision": "promote", "pass_rates": {"golden": 0.95}}
        first = registry.register(data, DIGEST, "v1", good, "a1", rules, "base@1")
        second = registry.register(data, "sha256:" + "d" * 64, "v2", good, "a2", rules, "base@1")
        self.assertEqual((first["version"], second["version"]), ("1.0.0", "1.1.0"))
        self.assertEqual(registry.promote(data, DIGEST, "prod", 2, rules)[:2], (False, "one-step"))
        self.assertEqual(registry.promote(data, DIGEST, "staging", 0, rules)[:2], (True, "ok"))
        self.assertEqual(registry.promote(data, DIGEST, "prod", 1, rules)[:2], (False, "approvals"))
        self.assertEqual(registry.promote(data, "sha256:" + "e" * 64, "staging", 0, rules)[1], "unknown-digest")


if __name__ == "__main__":
    unittest.main()
