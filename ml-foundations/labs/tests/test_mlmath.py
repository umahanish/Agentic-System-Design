"""Unit tests for the maths engine, the labs and the checker. Run from ml-foundations/labs:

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
import lab10_ticket_router as router  # noqa: E402
from mlmath import bayes, knn, logistic, pca, regression as reg, vectors as vec  # noqa: E402
from mlmath.data import ESCALATION, KB, LATENCY, TICKETS  # noqa: E402
from mlmath.embed import DIMENSIONS, embed  # noqa: E402
from mlmath.entropy import binary_entropy, cross_entropy, entropy, softmax  # noqa: E402

XS = [x / 1000 for x, _ in LATENCY]
YS = [y for _, y in LATENCY]


class TestVectors(unittest.TestCase):
    def test_cosine_examples(self):
        self.assertAlmostEqual(vec.cosine([3, 4], [4, 3]), 0.96)
        self.assertAlmostEqual(vec.cosine([1, 1], [10, 10]), 1.0)
        self.assertAlmostEqual(vec.cosine([2, 1], [-2, -1]), -1.0)
        self.assertEqual(vec.cosine([0, 0], [1, 1]), 0.0)

    def test_angle_and_distance(self):
        self.assertAlmostEqual(vec.angle_degrees([1, 0], [0, 2]), 90.0)
        self.assertAlmostEqual(vec.euclidean([0, 0], [3, 4]), 5.0)
        with self.assertRaises(ValueError):
            vec.dot([1], [1, 2])


class TestEmbedding(unittest.TestCase):
    def test_synonyms_point_the_same_way(self):
        self.assertGreater(vec.cosine(embed("money back"), embed("refund")), 0.8)
        self.assertLess(vec.cosine(embed("refund"), embed("password")), 0.1)

    def test_plural_and_unknown_words(self):
        self.assertEqual(embed("refunds"), embed("refund"))
        self.assertEqual(embed("zebra"), [0.0] * len(DIMENSIONS))

    def test_refund_query_retrieves_the_refund_article(self):
        q = embed("I want my money back for a double charge")
        best = max(KB, key=lambda k: vec.cosine(q, embed(" ".join(KB[k]))))
        self.assertEqual(best, "KB01")


class TestNeighbours(unittest.TestCase):
    def test_vote_tie_goes_to_nearest(self):
        self.assertEqual(knn.vote(["a", "b"]), "a")
        self.assertEqual(knn.vote(["a", "b", "b"]), "b")

    def test_cosine_router_is_accurate_on_the_examples(self):
        vecs = [embed(t) for t, _ in TICKETS]
        labs = [lab for _, lab in TICKETS]
        self.assertGreaterEqual(knn.leave_one_out_accuracy(vecs, labs, 3, knn.cosine_distance), 0.9)

    def test_euclidean_is_fooled_by_a_short_ticket(self):
        vecs = [embed(t) for t, _ in TICKETS]
        labs = [lab for _, lab in TICKETS]
        q = embed("Still late")
        self.assertEqual(knn.predict(q, vecs, labs, 3, knn.cosine_distance)[0], "shipping")
        self.assertEqual(knn.predict(q, vecs, labs, 3, vec.euclidean)[0], "billing")


class TestPCA(unittest.TestCase):
    def test_power_iteration_finds_the_axis(self):
        pts = [[x, 2 * x] for x in range(-5, 6)]
        (v,), (lam,), _mu, total = pca.components(pts, 1)
        self.assertAlmostEqual(abs(v[0]), 1 / math.sqrt(5), places=6)
        self.assertAlmostEqual(lam / total, 1.0, places=6)

    def test_components_are_orthogonal_and_ordered(self):
        comps, values, _mu, total = pca.components([embed(t) for t, _ in TICKETS], 3)
        self.assertAlmostEqual(vec.dot(comps[0], comps[1]), 0.0, places=5)
        self.assertGreaterEqual(values[0], values[1])
        self.assertGreaterEqual(values[1], values[2])
        self.assertLessEqual(sum(values), total + 1e-9)


class TestBayes(unittest.TestCase):
    def test_spam_and_guardrail(self):
        self.assertAlmostEqual(bayes.posterior(0.1, 2 / 3, 1 / 9), 0.4)
        self.assertAlmostEqual(bayes.posterior(0.005, 0.95, 0.02), 0.19270, places=4)
        c = bayes.expected_counts(0.005, 0.95, 0.02, 10_000)
        self.assertAlmostEqual(c["caught"] / (c["caught"] + c["false_alarms"]), bayes.posterior(0.005, 0.95, 0.02))


class TestLogisticAndEntropy(unittest.TestCase):
    def test_sigmoid_is_stable(self):
        self.assertEqual(logistic.sigmoid(0), 0.5)
        self.assertAlmostEqual(logistic.sigmoid(-1000), 0.0)
        self.assertAlmostEqual(logistic.sigmoid(1000), 1.0)

    def test_training_beats_a_coin(self):
        xs, ys = [x for x, _ in ESCALATION], [y for _, y in ESCALATION]
        w, b = logistic.train(xs, ys)
        self.assertGreater(w, 0)
        self.assertLess(logistic.log_loss(ys, [logistic.sigmoid(w * x + b) for x in xs]), math.log(2))

    def test_entropy(self):
        self.assertAlmostEqual(binary_entropy(0.5), 1.0)
        self.assertEqual(binary_entropy(1.0), 0.0)
        self.assertAlmostEqual(entropy([0.25] * 4), 2.0)
        self.assertAlmostEqual(cross_entropy(0, [0.5, 0.5]), 1.0)
        self.assertAlmostEqual(sum(softmax([1, 2, 3], 0.5)), 1.0)


class TestRegression(unittest.TestCase):
    def test_gradients_match_numeric(self):
        gw, gb = reg.gradients(XS, YS, 6.0, 2.0)
        self.assertAlmostEqual(gw, reg.numeric_derivative(lambda w: reg.mse(XS, YS, w, 2.0), 6.0), places=5)
        self.assertAlmostEqual(gb, reg.numeric_derivative(lambda b: reg.mse(XS, YS, 6.0, b), 2.0), places=5)

    def test_descent_reaches_least_squares(self):
        w, b = reg.fit_least_squares(XS, YS)
        gw, gb, _j = reg.gradient_descent(XS, YS, 0.5, 400)[-1]
        self.assertAlmostEqual(gw, w, places=3)
        self.assertAlmostEqual(gb, b, places=3)

    def test_large_learning_rate_diverges(self):
        path = reg.gradient_descent(XS, YS, 0.9, 60)
        self.assertGreater(path[-1][2], path[0][2])


class TestRouterAndChecker(unittest.TestCase):
    def test_router_policy_matches_the_exercise(self):
        from solutions.lab10 import route
        for probs, p_person, score in (([1, 0, 0, 0], 0.1, 0.95), ([0.4, 0.4, 0.2, 0], 0.1, 0.5),
                                       ([0, 1, 0, 0], 0.9, 0.5), ([0, 0, 1, 0], 0.1, 0.5)):
            mine = router.decide(probs, p_person, score, 1.0, 0.8, 0.9)
            theirs = route(probs, router.INTENTS, p_person, score)
            self.assertTrue(mine.startswith("person") if theirs == "person" else theirs in mine)

    def test_checker_passes_every_solution(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(all(check.check(lab, solution=True) for lab in check.CASES))

    def test_checker_reports_todo_for_exercises(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertFalse(check.check("lab01"))
        self.assertIn("TODO", out.getvalue())


if __name__ == "__main__":
    unittest.main()
