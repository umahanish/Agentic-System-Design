"""Unit tests for the interview question banks and the mock picker. Standard library only.

    python3 -m unittest discover -s interview-prep/tests -v
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import questions  # noqa: E402


class BankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qs = questions.load()

    def test_every_question_is_complete(self):
        self.assertEqual(questions.problems(self.qs), [])

    def test_every_topic_has_questions(self):
        for code in questions.TOPICS:
            with self.subTest(topic=code):
                self.assertTrue(any(q.topic == code for q in self.qs), f"no {code} questions")

    def test_both_roles_and_levels_are_covered(self):
        for role in questions.ROLES:
            for level in questions.LEVELS.values():
                with self.subTest(role=role, level=level):
                    n = sum(role in q.roles and q.level == level for q in self.qs)
                    self.assertGreaterEqual(n, 10)

    def test_ids_are_numbered_in_order(self):
        for code in questions.TOPICS:
            nums = [int(q.qid[3:]) for q in self.qs if q.topic == code]
            self.assertEqual(nums, list(range(1, len(nums) + 1)), code)

    def test_every_question_has_two_follow_ups(self):
        for q in self.qs:
            self.assertGreaterEqual(len(q.follow_ups), 2, q.qid)

    def test_anchor_matches_github(self):
        q = next(q for q in self.qs if q.qid == "RG-02")
        self.assertEqual(q.anchor, "rg-02-yesterdays-policy-todays-answer")

    def test_index_is_up_to_date(self):
        self.assertEqual(questions.INDEX.read_text(encoding="utf-8"), questions.index_markdown(self.qs),
                         "run: python3 interview-prep/tools/questions.py index")


class PickerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qs = questions.load()

    def test_same_seed_same_questions(self):
        a = questions.pick(self.qs, "FDE", "Core", 60, seed=4)
        b = questions.pick(self.qs, "FDE", "Core", 60, seed=4)
        self.assertEqual([q.qid for q in a], [q.qid for q in b])

    def test_fits_the_time_and_the_role(self):
        for role in questions.ROLES:
            for level in questions.LEVELS:
                for minutes in (30, 45, 60, 90):
                    chosen = questions.pick(self.qs, role, level, minutes, seed=minutes)
                    with self.subTest(role=role, level=level, minutes=minutes):
                        self.assertTrue(chosen)
                        self.assertLessEqual(sum(q.minutes for q in chosen), minutes)
                        self.assertTrue(all(role in q.roles for q in chosen))
                        self.assertEqual(len({q.qid for q in chosen}), len(chosen))

    def test_core_mock_uses_core_questions_only(self):
        chosen = questions.pick(self.qs, "Architect", "Core", 90, seed=2)
        self.assertTrue(all(q.level == questions.LEVELS["Core"] for q in chosen))

    def test_fde_mock_starts_with_a_customer_scenario(self):
        chosen = questions.pick(self.qs, "FDE", "Senior", 60, seed=9)
        self.assertEqual(chosen[0].topic, "FD")

    def test_mock_text_lists_follow_ups(self):
        chosen = questions.pick(self.qs, "Architect", "Senior", 60, seed=1)
        text = questions.mock_text(chosen, "Architect", "Senior", 60, 1)
        self.assertIn("follow-up:", text)
        self.assertIn(chosen[0].qid, text)


if __name__ == "__main__":
    unittest.main()
