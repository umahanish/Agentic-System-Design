"""Unit tests for the lab engine and the reference solutions. Standard library only.

    python3 -m unittest discover -s tests      (from inference-engineering/labs)
"""

import contextlib
import io
import math
import sys
import unittest
from pathlib import Path

LABS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LABS))

import check  # noqa: E402
from infer import (agent_load, costs, hardware, kvcache, metrics, models, quantization,  # noqa: E402
                   roofline, simulator as sim, speculative)

M8, M70, H100 = models.get("llama-3.1-8b"), models.get("llama-3.3-70b"), hardware.get("H100-SXM")


class Arithmetic(unittest.TestCase):
    def test_kv_bytes_match_config(self):
        self.assertEqual(M8.kv_bytes_per_token("bf16"), 131072)
        self.assertEqual(M70.kv_bytes_per_token("bf16"), 327680)
        self.assertEqual(models.get("llama-8b-mha").kv_bytes_per_token("bf16"), 4 * 131072)

    def test_ridge_point(self):
        self.assertAlmostEqual(H100.ridge_point("bf16"), 989e12 / 3.35e12, places=3)

    def test_70b_bf16_does_not_fit_on_two_h100s_but_fp8_does(self):
        self.assertFalse(kvcache.memory_budget(M70, H100, 2, "bf16")["fits"])
        self.assertTrue(kvcache.memory_budget(M70, H100, 2, "fp8")["fits"])

    def test_paged_wastes_less(self):
        w = kvcache.allocation_waste([100, 500, 2000], 4096)
        self.assertLess(w["paged_waste"], w["contiguous_waste"])


class Roofline(unittest.TestCase):
    def test_prefill_compute_decode_memory(self):
        r = roofline.single_request(M8, H100, 2000, 300)
        self.assertEqual(r["prefill_bound"], "compute")
        self.assertEqual(r["decode_bound"], "memory")
        self.assertLess(r["ttft_s"], r["e2e_s"])

    def test_batching_raises_total_throughput(self):
        one = roofline.decode(M8, H100, 1, 2000)["tokens_per_s_total"]
        many = roofline.decode(M8, H100, 64, 2000)["tokens_per_s_total"]
        self.assertGreater(many, 10 * one)

    def test_fp8_decodes_faster(self):
        self.assertLess(roofline.decode(M8, H100, 1, 2000, weight_dtype="fp8")["seconds"],
                        roofline.decode(M8, H100, 1, 2000)["seconds"])


class Simulator(unittest.TestCase):
    def test_all_requests_finish(self):
        r = sim.simulate(M8, H100, sim.EngineConfig(), sim.make_workload(80, 4))
        self.assertEqual(r["finished"], r["total"])

    def test_continuous_beats_static_on_ttft(self):
        w = sim.make_workload(150, 6)
        static = sim.simulate(M8, H100, sim.EngineConfig(scheduler="static", chunked_prefill=False), w)
        cont = sim.simulate(M8, H100, sim.EngineConfig(), w)
        self.assertLess(cont["ttft_p50"] * 10, static["ttft_p50"])

    def test_paged_beats_contiguous_when_memory_is_tight(self):
        w = sim.make_workload(300, 18)
        cont = sim.simulate(M8, H100, sim.EngineConfig(paged=False, kv_tokens_override=60_000), w)
        paged = sim.simulate(M8, H100, sim.EngineConfig(paged=True, kv_tokens_override=60_000), w)
        self.assertGreater(paged["output_tokens_per_s"], cont["output_tokens_per_s"])

    def test_prefix_cache_cuts_ttft(self):
        w = sim.make_workload(150, 8, prompt_mean=800, shared_prefix=3000, n_prefixes=2)
        off = sim.simulate(M8, H100, sim.EngineConfig(prefix_cache=False), w)
        on = sim.simulate(M8, H100, sim.EngineConfig(prefix_cache=True), w)
        self.assertGreater(on["prefix_hit_tokens"], 0)
        self.assertLess(on["ttft_p50"], off["ttft_p50"])

    def test_goodput_reported(self):
        r = sim.simulate(M8, H100, sim.EngineConfig(), sim.make_workload(50, 2), slo=(1.0, 0.05))
        self.assertGreaterEqual(r["slo_met_share"], 0.9)


class Small(unittest.TestCase):
    def test_metrics(self):
        m = metrics.from_token_times(0.0, [0.5, 0.6, 0.7])
        self.assertAlmostEqual(m["ttft"], 0.5)
        self.assertAlmostEqual(m["tpot"], 0.1)
        self.assertEqual(metrics.percentile([1, 2, 3], 50), 2)

    def test_speculative(self):
        self.assertAlmostEqual(speculative.expected_tokens(0.8, 4), 3.3616)
        mc = speculative.simulate(0.8, 4, 20_000)
        self.assertTrue(math.isclose(mc["tokens_per_pass"], 3.3616, rel_tol=0.03))

    def test_group_scales_reduce_error(self):
        w = quantization.fake_weights(4096)
        per_tensor = quantization.error(w, quantization.quantize(w, 4))["relative"]
        grouped = quantization.error(w, quantization.quantize(w, 4, 32))["relative"]
        self.assertLess(grouped, per_tensor / 2)

    def test_costs(self):
        self.assertAlmostEqual(costs.api_cost("claude-opus-5-5", 1_000_000, 0), 4.0)
        self.assertAlmostEqual(costs.api_cost("claude-opus-5-5", 0, 0, cache_read=1_000_000), 0.2)
        self.assertAlmostEqual(costs.api_cost("claude-sonnet-5-5", 1_000_000, 0, batch=True), 1.0)
        self.assertLess(costs.cache_break_even("claude-sonnet-5-5"), 1)

    def test_agent_caching_is_cheaper(self):
        t = agent_load.AgentTask()
        self.assertLess(agent_load.api_cost(t, "claude-sonnet-5-5", True)["usd"],
                        agent_load.api_cost(t, "claude-sonnet-5-5", False)["usd"] / 2)


class LabsAndChecks(unittest.TestCase):
    def test_every_solution_passes_its_check(self):
        for lab in check.CASES:
            with self.subTest(lab=lab), contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(check.check(lab, solution=True))

    def test_exercises_start_unfinished(self):
        for lab in check.CASES:
            with self.subTest(lab=lab), contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(check.check(lab, solution=False))

    def test_exercises_match_solution_signatures(self):
        import importlib
        import inspect
        for lab in check.CASES:
            ex, so = importlib.import_module(f"exercises.{lab}"), importlib.import_module(f"solutions.{lab}")
            for name, fn in inspect.getmembers(so, inspect.isfunction):
                if fn.__module__ == so.__name__:
                    self.assertEqual(inspect.signature(fn), inspect.signature(getattr(ex, name)), f"{lab}.{name}")


if __name__ == "__main__":
    unittest.main()
