"""Tests for the token economics model (infer/economics.py) and lab 9. Standard library only.

    python3 -m unittest discover -s tests      (from inference-engineering/labs)
"""

import contextlib
import io
import sys
import unittest
from pathlib import Path

LABS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LABS))

import lab09_token_economics as lab09  # noqa: E402
from infer import agent_load, costs, economics as econ  # noqa: E402
from solutions import lab09 as sol  # noqa: E402

CASES = econ.service_desk_use_cases()
BY_NAME = {uc.name: uc for uc in CASES}


class Utility(unittest.TestCase):
    def test_value_per_task_uses_success_rate(self):
        agent = BY_NAME["Troubleshooting agent"]
        self.assertAlmostEqual(econ.value_per_task(agent), 0.6 * 12.0)
        self.assertAlmostEqual(econ.value_per_task(agent), sol.value_per_task(agent.success_rate, agent.value_per_success))

    def test_value_per_mtok_matches_solution(self):
        for uc in CASES:
            tok = econ.tokens_per_task(uc)
            self.assertAlmostEqual(econ.value_per_mtok(uc),
                                   sol.value_per_mtok(econ.value_per_task(uc), tok["input"] + tok["output"]))

    def test_chosen_models_give_the_most_net_value(self):
        for uc in CASES:
            with self.subTest(uc.name):
                self.assertGreaterEqual(econ.net_value(uc, uc.model, uc.success_rate),
                                        econ.net_value(uc, uc.alt_model, uc.alt_success))

    def test_use_case_shares_add_up(self):
        self.assertAlmostEqual(sum(uc.share for uc in CASES if not uc.per_day), 1.0)


class CostPerTask(unittest.TestCase):
    def test_single_call_reads_the_shared_prefix(self):
        faq = BY_NAME["FAQ answer"]
        p = costs.API_PRICES["claude-haiku-5-5"]
        want = (2_000 * p["cache_read"] + 400 * p["in"] + 250 * p["out"]) / 1e6
        self.assertAlmostEqual(econ.cost_per_task(faq), want)

    def test_uncached_matches_plain_price(self):
        agent = BY_NAME["Troubleshooting agent"]
        plain = agent_load.api_cost(agent.task, "claude-sonnet-5-5", caching=False)["usd"]
        self.assertAlmostEqual(econ.cost_per_task(agent, caching=False), plain)

    def test_warm_prefix_is_cheaper_than_a_cold_task(self):
        agent = BY_NAME["Troubleshooting agent"]
        cold = agent_load.api_cost(agent.task, "claude-sonnet-5-5", caching=True)["usd"]
        self.assertLess(econ.cost_per_task(agent), cold)

    def test_batch_halves_the_price(self):
        report = BY_NAME["Nightly report"]
        self.assertAlmostEqual(econ.cost_per_task(report, batch=True), econ.cost_per_task(report) / 2)


class DemandAndSupply(unittest.TestCase):
    def test_tasks_per_day(self):
        d = econ.Demand(users=1_000, sessions_per_user=2, tasks_per_session=3, retry_rate=0.0)
        per_day = econ.tasks_per_day(CASES, d)
        self.assertAlmostEqual(per_day["FAQ answer"], 6_000 * 0.45)
        self.assertEqual(per_day["Nightly report"], 100)

    def test_batch_work_is_left_out_of_the_peak(self):
        d = econ.Demand(retry_rate=0.0)
        live = [uc for uc in CASES if not uc.batchable]
        self.assertAlmostEqual(econ.demand(CASES, d)["peak_output_per_s"],
                               econ.demand(live, d)["peak_output_per_s"])

    def test_peak_matches_solution(self):
        d = econ.Demand(retry_rate=0.0)
        live = [uc for uc in CASES if not uc.batchable]
        dm = econ.demand(live, d)
        self.assertAlmostEqual(dm["peak_output_per_s"], sol.peak_tokens_per_s(dm["output_per_day"], d.peak_to_average))

    def test_forecast_grows(self):
        rows = econ.forecast(CASES, econ.Demand(growth_per_month=0.1), 3)
        self.assertEqual([r["users"] for r in rows], [5_000, 5_500, 6_050])
        self.assertLess(rows[0]["tasks_per_day"], rows[-1]["tasks_per_day"])

    def test_plans_get_cheaper(self):
        d = econ.Demand()
        totals = [sum(econ.plan_cost(CASES, d, plan).values()) for plan in ("single", "cached", "routed", "batched")]
        self.assertEqual(totals, sorted(totals, reverse=True))
        with self.assertRaises(ValueError):
            econ.plan_cost(CASES, d, "free")

    def test_fleet_adds_a_spare_replica(self):
        f = econ.self_hosted_fleet(peak_output_tps=100, avg_output_tps=33, replica_output_tps=1_000, gpu_hour_usd=2.0)
        self.assertEqual(f["replicas"], 2)
        self.assertAlmostEqual(f["usd_per_day"], 2 * 2.0 * 24)
        self.assertAlmostEqual(f["utilization"], 33 / 2_000)


class Monetization(unittest.TestCase):
    def test_margin_and_price(self):
        self.assertAlmostEqual(econ.gross_margin(100, 30), 0.7)
        self.assertAlmostEqual(econ.cost_plus_price(0.03, 0.7), 0.1)
        self.assertAlmostEqual(sol.max_cost_per_task(econ.cost_plus_price(0.03, 0.7), 0.7), 0.03)
        self.assertEqual(econ.break_even_tasks(10, 0.03), sol.break_even_tasks(10, 0.03))

    def test_segments_add_up_to_the_plan(self):
        d, p = econ.Demand(), econ.Pricing()
        daily = econ.plan_cost(CASES, d, "batched")
        rows = econ.segments(CASES, d, p, daily)
        total = sum(r["share_of_users"] * d.users * r["token_cost_per_month"] for r in rows)
        self.assertAlmostEqual(total, sum(daily.values()) * econ.DAYS_PER_MONTH, places=4)
        self.assertLess(rows[-1]["margin"], rows[0]["margin"])


class Lab(unittest.TestCase):
    def test_lab_runs(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            lab09.main([])
        text = out.getvalue()
        for step in ("Step 1 (utility)", "Step 2 (demand)", "Step 3 (supply)", "Step 4 (monetization)"):
            self.assertIn(step, text)
        self.assertIn("replicas_with_spare", text)


if __name__ == "__main__":
    unittest.main()
