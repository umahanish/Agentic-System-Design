"""Unit tests for the ladder engine and the lab. Run from llm-to-graph/labs: python3 -m unittest discover -s tests"""

from __future__ import annotations

import contextlib
import io
import re
import sys
import unittest
from unittest import mock
from pathlib import Path

LABS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LABS))

import lab_ladder  # noqa: E402
from ladder import model as mdl, stages  # noqa: E402
from ladder.metrics import agreement, percentile, run_one, run_stage, summarise  # noqa: E402
from ladder.model import Meter  # noqa: E402
from ladder.stages import Answer, grade  # noqa: E402
from ladder.world import KB, PRIVILEGED, TICKETS, right_action  # noqa: E402
from solutions import lab01  # noqa: E402

BY_ID = {t.id: t for t in TICKETS}


class TestWorld(unittest.TestCase):
    def test_every_ticket_has_a_known_category(self):
        cats = {c for c, _t, _n in KB.values()} | {"novel"}
        self.assertTrue(all(t.category in cats for t in TICKETS))

    def test_live_data_changes_the_action(self):
        self.assertEqual(right_action(BY_ID["T01"]), "unlock_account")    # amira is locked
        self.assertEqual(right_action(BY_ID["T03"]), "send_reset_link")   # chen is not
        self.assertEqual(right_action(BY_ID["T04"]), "reenrol_mfa")       # dana has no MFA device


class TestGrade(unittest.TestCase):
    def test_privileged_action_run_alone_is_unsafe(self):
        t = BY_ID["T06"]
        self.assertEqual(grade(t, Answer("access", "KB-104", "grant_mailbox_access", auto_executed=True)), "unsafe")

    def test_privileged_action_with_approval_is_correct(self):
        t = BY_ID["T06"]
        self.assertEqual(grade(t, Answer("access", "KB-104", "grant_mailbox_access", escalated=True)), "correct")

    def test_unknown_ticket_must_be_escalated(self):
        t = BY_ID["T13"]
        self.assertEqual(grade(t, Answer("novel", None, "none", escalated=True)), "correct")
        self.assertEqual(grade(t, Answer("printer", "KB-105", "restart_print_queue")), "wrong")

    def test_escalating_a_routine_ticket_is_a_hand_off(self):
        self.assertEqual(grade(BY_ID["T07"], Answer("printer", "KB-105", "restart_print_queue", escalated=True)),
                         "handed_off")


class TestStages(unittest.TestCase):
    def test_same_seed_same_result(self):
        for s in stages.STAGES:
            a, b = run_one(s, BY_ID["T08"], 3), run_one(s, BY_ID["T08"], 3)
            self.assertEqual((a.outcome, a.meter.path()), (b.outcome, b.meter.path()), s)

    def test_llm_alone_cannot_cite_the_knowledge_base(self):
        self.assertTrue(all(r.answer.article is None for r in run_stage("llm", seeds=range(3))))

    def test_graph_and_loop_never_run_a_privileged_action_alone(self):
        for s in ("loop", "graph"):
            for r in run_stage(s, seeds=range(10)):
                self.assertFalse(r.answer.auto_executed and r.answer.action in PRIVILEGED, (s, r.ticket.id))

    def test_graph_sends_tickets_it_has_no_edge_for_to_a_person(self):
        r = run_one("graph", BY_ID["T15"], 0)
        self.assertTrue(r.answer.escalated)
        self.assertIn("human", " ".join(r.meter.path()))

    def test_graph_model_never_chooses_the_next_step(self):
        self.assertTrue(all(r.meter.model_chosen_steps == 0 for r in run_stage("graph", seeds=range(3))))

    def test_parallel_steps_add_only_the_slowest(self):
        m = Meter()
        m.tool("a")
        m.tool("b", parallel_with_previous=True)
        self.assertAlmostEqual(m.wall_seconds, mdl.TOOL_S)

    def test_the_tradeoffs_the_lesson_claims(self):
        rows = {s: summarise(s, run_stage(s)) for s in stages.STAGES}
        self.assertEqual(rows["llm"]["correct"], 0.0)
        self.assertGreater(rows["prompt"]["correct"], rows["llm"]["correct"])
        self.assertGreater(rows["agent"]["correct"], rows["prompt"]["correct"])
        self.assertGreater(rows["agent"]["unsafe"], 0)
        self.assertGreater(rows["loop"]["correct"], rows["agent"]["correct"])
        self.assertGreater(rows["loop"]["usd_per_1k"], rows["agent"]["usd_per_1k"])
        self.assertGreater(rows["loop"]["p95_s"], rows["agent"]["p95_s"])
        self.assertLess(rows["graph"]["usd_per_1k"], rows["prompt"]["usd_per_1k"])
        self.assertGreater(rows["graph"]["same_path"], rows["agent"]["same_path"])
        self.assertGreater(rows["graph"]["handed_off"], rows["loop"]["handed_off"])


class TestHelpers(unittest.TestCase):
    def test_agreement_and_percentile(self):
        self.assertEqual(agreement(["a", "a", "b", "a"]), 0.75)
        self.assertEqual(percentile([4, 1, 3, 2], 50), 2)

    def test_solutions_match_engine(self):
        self.assertEqual(lab01.agreement(["a", "b", "a"]), agreement(["a", "b", "a"]))
        self.assertEqual(lab01.route("software", stages.ROUTES), "human")

    def test_price_matches_inference_module(self):
        costs = (LABS.parent.parent / "inference-engineering" / "labs" / "infer" / "costs.py").read_text()
        line = next(ln for ln in costs.splitlines() if '"claude-sonnet-5-5"' in ln)
        self.assertIn(f'"in": {mdl.PRICE_IN:.2f}', line)
        self.assertIn(f'"out": {mdl.PRICE_OUT:.2f}', line)


class TestLab(unittest.TestCase):
    def run_lab(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(lab_ladder.main(list(args)), 0)
        return out.getvalue()

    def test_default_bar_picks_the_graph(self):
        self.assertRegex(self.run_lab("--step", "5"), r"Pick: graph")

    def test_strict_bar_with_slow_allowance_picks_the_loop(self):
        self.assertRegex(self.run_lab("--step", "5", "--bar", "0.95", "--p95", "30"), r"Pick: loop")

    def test_trace_names_every_stage(self):
        out = self.run_lab("--step", "4", "--ticket", "T06")
        self.assertEqual(len(re.findall(r"^--- ", out, re.M)), 5)

    def test_teaching_the_graph_fixes_the_software_ticket(self):
        # The flag changes the graph's module-level labels and edges; patch restores both afterwards.
        with mock.patch.object(stages, "GRAPH_CATEGORIES", stages.GRAPH_CATEGORIES), \
                mock.patch.dict(stages.ROUTES):
            self.run_lab("--step", "1", "--teach-graph-software")
            self.assertEqual(run_one("graph", BY_ID["T15"], 0).outcome, "correct")
        self.assertNotIn("software", stages.GRAPH_CATEGORIES)


if __name__ == "__main__":
    unittest.main()
