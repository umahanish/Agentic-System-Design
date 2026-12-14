"""Tests for the STE style linter (infer/style.py) and lab 8. Standard library only.

    python3 -m unittest discover -s tests      (from inference-engineering/labs)
"""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

LABS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LABS))

import lab08_concise_output as lab08  # noqa: E402
from infer import agent_load, costs, style  # noqa: E402
from solutions import lab08 as sol  # noqa: E402


def sample(name: str) -> str:
    return (LABS / "samples" / name).read_text(encoding="utf-8")


def total_input(task) -> int:
    return sum(c["input"] for c in agent_load.calls(task))


class Rules(unittest.TestCase):
    def rules(self, text: str) -> set[int]:
        return {v.rule for v in style.lint(text).violations}

    def test_clean_sentences_pass(self):
        rep = style.lint("Measure TTFT and TPOT separately. They point to different causes.")
        self.assertEqual(rep.violations, [])
        self.assertEqual(rep.adherence, 1.0)

    def test_long_procedural_sentence(self):
        long = "Check " + " ".join(["the cache"] * 10) + " now."
        self.assertIn(1, self.rules(long))

    def test_descriptive_limit_is_higher(self):
        words = " ".join(["word"] * 22)
        self.assertNotIn(1, self.rules(f"The {words}."))          # 23 words, descriptive
        self.assertIn(1, self.rules(f"Check {words}."))            # 23 words, procedural

    def test_passive_voice(self):
        self.assertIn(3, self.rules("The cache was cleared by the operator."))
        self.assertNotIn(3, self.rules("The operator cleared the cache."))

    def test_ing_forms_and_domain_terms(self):
        self.assertIn(4, self.rules("We are investigating the problem."))
        self.assertNotIn(4, self.rules("Prompt caching cuts input cost."))

    def test_complex_words_have_simple_swaps(self):
        found = [v for v in style.lint("Utilize the dashboard.").violations if v.rule == 5]
        self.assertEqual(len(found), 1)
        self.assertIn("use", found[0].detail)

    def test_filler(self):
        self.assertIn(6, self.rules("Basically, check the cache."))

    def test_steps_belong_in_a_list(self):
        prose = "Open the log. Find the error. Fix the config. Restart the server."
        self.assertIn(7, self.rules(prose))
        listed = "1. Open the log.\n2. Find the error.\n3. Fix the config.\n4. Restart the server."
        self.assertNotIn(7, self.rules(listed))

    def test_code_and_tables_are_skipped(self):
        text = "Run this.\n\n```\nwe are basically utilizing the cache that was configured\n```\n"
        self.assertEqual(style.lint(text).violations, [])

    def test_token_estimate(self):
        self.assertEqual(style.estimate_tokens(""), 0)
        self.assertEqual(style.estimate_tokens("a" * 400), 100)


class Samples(unittest.TestCase):
    def test_verbose_breaks_the_rules_and_keeps_the_facts(self):
        text = sample("verbose.md")
        self.assertLess(style.lint(text).adherence, 0.2)
        self.assertTrue(all(style.coverage(text, lab08.FACTS).values()))

    def test_ste_keeps_the_facts_in_fewer_tokens(self):
        ste, verbose = sample("ste.md"), sample("verbose.md")
        self.assertEqual(style.lint(ste).adherence, 1.0)
        self.assertTrue(all(style.coverage(ste, lab08.FACTS).values()))
        self.assertLess(style.estimate_tokens(ste), 0.5 * style.estimate_tokens(verbose))

    def test_too_short_passes_the_linter_but_loses_facts(self):
        text = sample("too-short.md")
        self.assertEqual(style.lint(text).adherence, 1.0)
        self.assertLessEqual(sum(style.coverage(text, lab08.FACTS).values()), 1)

    def test_prompt_file_has_the_seven_rules(self):
        prompt = (LABS.parent / "prompts" / "ste-system-prompt.txt").read_text(encoding="utf-8")
        for n in range(1, 8):
            self.assertIn(f"{n}.", prompt)


class Solutions(unittest.TestCase):
    def test_reread_matches_agent_model(self):
        task = agent_load.AgentTask(turns=8, output_per_turn=400)
        short = agent_load.AgentTask(turns=8, output_per_turn=244)
        saved_input = total_input(task) - total_input(short)
        self.assertEqual(sol.reread_tokens(156, 8), saved_input)

    def test_break_even_with_cache(self):
        p = costs.API_PRICES["claude-sonnet-5-5"]
        self.assertAlmostEqual(sol.net_saving_usd(3, 300, p["out"], p["cache_read"]), 0.0, places=7)


class Lab(unittest.TestCase):
    def test_lab_runs(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            lab08.main([])
        self.assertIn("max_req_per_s_in_SLO", out.getvalue())

    def test_file_must_be_local_text(self):
        with self.assertRaises(ValueError):
            lab08.text_file("/etc/hostname")
        with tempfile.NamedTemporaryFile(suffix=".md", dir=LABS / "samples") as f:
            self.assertEqual(lab08.text_file(f.name), Path(f.name).resolve())


if __name__ == "__main__":
    unittest.main()
