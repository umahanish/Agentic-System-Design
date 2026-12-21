"""Unit tests for the engine, the labs and the checker. Run from self-improving-agents/labs:

    python3 -m unittest discover -s tests
"""

from __future__ import annotations

import contextlib
import io
import math
import sys
import unittest
from pathlib import Path

LABS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LABS))

import check  # noqa: E402
from sia import budget, evolve, horizon, memory, repair, sampling, search, select, verify  # noqa: E402
from sia.data import CHAT, GENOME_START, LONG_TASKS, PAIRWISE, REWARD, RIGHT, TASKS, TREE, VERIFIERS  # noqa: E402

T7 = next(t for t in TASKS if t["id"] == "T7")
TESTS = VERIFIERS["unit tests"]


class TestSampling(unittest.TestCase):
    def test_coverage_formula(self):
        self.assertAlmostEqual(sampling.coverage(0.25, 4), 0.68359375)
        self.assertEqual(sampling.coverage(0.0, 100), 0.0)
        self.assertAlmostEqual(sampling.coverage(1.0, 1), 1.0)

    def test_samples_needed_is_the_smallest_k(self):
        for p in (0.04, 0.1, 0.25, 0.7):
            k = sampling.samples_needed(p, 0.9)
            self.assertGreaterEqual(sampling.coverage(p, k), 0.9)
            if k > 1:
                self.assertLess(sampling.coverage(p, k - 1), 0.9)
        with self.assertRaises(ValueError):
            sampling.samples_needed(0.0, 0.5)

    def test_attempts_are_repeatable_and_near_the_formula(self):
        first, again = sampling.attempts(T7, 8, 3), sampling.attempts(T7, 8, 3)
        self.assertEqual(first, again)
        self.assertAlmostEqual(sampling.empirical_coverage(T7, 8), sampling.coverage(T7["p"], 8), delta=0.06)


class TestSelection(unittest.TestCase):
    def test_vote_ties_go_to_the_first(self):
        self.assertEqual(select.majority_vote(["b", "a", "a", "b"]), "b")

    def test_popular_wrong_answer_beats_the_vote(self):
        r = select.selection_rates(T7, 64, TESTS, trials=100)
        self.assertLess(r["vote"], 0.05)
        self.assertGreater(r["check"], 0.8)
        self.assertGreaterEqual(r["coverage"], r["check"])

    def test_a_loose_check_is_worse_than_a_strict_one(self):
        strict = select.selection_rates(T7, 64, TESTS, trials=100)["check"]
        loose = select.selection_rates(T7, 64, VERIFIERS["type check"], trials=100)["check"]
        self.assertGreater(strict, loose)


class TestVerify(unittest.TestCase):
    def test_weights(self):
        self.assertGreater(verify.weight(0.9, 0.05, True), verify.weight(0.98, 0.6, True))
        self.assertLess(verify.weight(0.9, 0.05, False), 0)

    def test_combine_matches_bayes(self):
        prior, tpr, fpr = 0.3, 0.9, 0.05
        bayes = tpr * prior / (tpr * prior + fpr * (1 - prior))
        self.assertAlmostEqual(verify.combine(prior, [(tpr, fpr, True)]), bayes)

    def test_first_bad_step(self):
        self.assertEqual(verify.first_bad_step([0.9, 0.2, 0.9], 0.5), 1)
        self.assertEqual(verify.first_bad_step([0.9], 0.5), -1)


class TestRepair(unittest.TestCase):
    def test_feedback_beats_blind_retry(self):
        fb = repair.loop_stats(0.25, 0.35, 3, TESTS, trials=400)
        blind = repair.loop_stats(0.25, 0.25, 3, TESTS, trials=400)
        self.assertGreater(fb["shipped_right"], blind["shipped_right"])
        self.assertAlmostEqual(fb["shipped_right"] + fb["shipped_wrong"] + fb["gave_up"], 1.0)

    def test_loop_stops_on_pass(self):
        rows = repair.run_loop(0.25, 0.35, 5, TESTS, seed=2)
        self.assertTrue(rows[-1]["tests_pass"] or len(rows) == 6)
        self.assertTrue(all(not r["tests_pass"] for r in rows[:-1]))


class TestSearch(unittest.TestCase):
    def test_greedy_falls_into_the_trap(self):
        path, _ = search.greedy(TREE, "start")
        self.assertEqual(path[-1], "restart again")

    def test_beam_and_best_first_find_the_fix(self):
        self.assertEqual(search.beam(TREE, "start", 2, REWARD)[0][-1], "renew cert")
        self.assertEqual(search.best_first(TREE, "start", 9, REWARD)[0][-1], "renew cert")
        self.assertLessEqual(search.best_first(TREE, "start", 4, REWARD)[1], 4)


class TestEvolve(unittest.TestCase):
    def test_lazy_judge_is_gamed(self):
        lazy = evolve.evolve(GENOME_START, evolve.lazy_judge)
        careful = evolve.evolve(GENOME_START, evolve.true_quality)
        self.assertEqual([evolve.lazy_judge(g) for g in lazy], sorted(evolve.lazy_judge(g) for g in lazy))
        self.assertGreater(evolve.true_quality(careful[-1]), evolve.true_quality(lazy[-1]))

    def test_star_purity_follows_the_check(self):
        strict = evolve.star_round(0.3, TESTS)["purity"]
        loose = evolve.star_round(0.3, VERIFIERS["type check"])["purity"]
        self.assertGreater(strict, 0.85)
        self.assertLess(loose, 0.5)


class TestMemory(unittest.TestCase):
    def test_fit_keeps_the_system_prompt_and_the_budget(self):
        kept, archived = memory.fit(CHAT[:-1], 60)
        self.assertEqual(kept[0][0], "system")
        self.assertLessEqual(sum(memory.tokens(t) for _, t in kept), 60)
        self.assertEqual(len(kept) + len(archived), len(CHAT) - 1)

    def test_recall_finds_the_booking_reference(self):
        _, archived = memory.fit(CHAT[:-1], 60)
        self.assertTrue(any("QX7H2P" in t for _, t in memory.recall(archived, CHAT[-1][1])))


class TestHorizon(unittest.TestCase):
    def test_chain_and_steps(self):
        self.assertAlmostEqual(horizon.chain_success(0.95, 20), 0.95 ** 20)
        self.assertEqual(horizon.max_steps(0.99, 0.5), 68)

    def test_newer_agent_has_a_longer_horizon(self):
        h = {n: horizon.horizon_minutes(*horizon.fit_logistic(r)) for n, r in LONG_TASKS.items()}
        self.assertGreater(h["agent 2026"], h["agent 2025"])
        a, b = horizon.fit_logistic(LONG_TASKS["agent 2025"])
        self.assertAlmostEqual(horizon.sigmoid(a * math.log2(h["agent 2025"]) + b), 0.5)

    def test_win_rate(self):
        self.assertAlmostEqual(horizon.win_rate(PAIRWISE), 5 / 12)


class TestBudget(unittest.TestCase):
    def test_allocate_spends_the_budget_and_beats_even(self):
        ps = [t["p"] for t in TASKS]
        ks = budget.allocate(ps, 48)
        self.assertEqual(sum(ks), 48)
        self.assertGreater(budget.expected_solved(ps, ks), budget.expected_solved(ps, [6] * 8))

    def test_stopping_on_pass_saves_attempts(self):
        both = [budget.run_policy(TASKS, [6] * 8, TESTS, stop, trials=60) for stop in (False, True)]
        self.assertLess(both[1]["attempts"], both[0]["attempts"] / 1.5)


class TestLabsAndChecker(unittest.TestCase):
    def test_every_reference_solution_passes(self):
        for lab in check.CASES:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(check.check(lab, solution=True), lab)

    def test_solutions_match_the_engine(self):
        from solutions import lab01, lab03, lab08, lab09
        self.assertAlmostEqual(lab01.coverage(0.3, 5), sampling.coverage(0.3, 5))
        self.assertAlmostEqual(lab03.combine(0.3, [(0.9, 0.05, True)]), verify.combine(0.3, [(0.9, 0.05, True)]))
        self.assertEqual(lab08.max_steps(0.95, 0.5), horizon.max_steps(0.95, 0.5))
        ps = [t["p"] for t in TASKS]
        self.assertEqual(lab09.allocate(ps, 48), budget.allocate(ps, 48))

    def test_right_label(self):
        self.assertEqual(RIGHT, "OK")


if __name__ == "__main__":
    unittest.main()
