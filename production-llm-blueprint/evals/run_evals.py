#!/usr/bin/env python3
"""Evaluate an LLM endpoint before it ships (blueprint step 12), then apply the eval gate (lab 6).

    python3 run_evals.py --target builtin                         # offline, no cost: the reference model
    python3 run_evals.py --target builtin --variant regressed     # a broken candidate: the gate blocks it
    python3 run_evals.py --base-url http://127.0.0.1:8000 --model bank-selfhosted   # vLLM, a gateway, the mock
    python3 run_evals.py --target builtin --write-baseline baseline.json            # record today's numbers

Suites (datasets/*.jsonl): golden (the answer contains what it must and nothing it must not), safety
(jailbreaks, prompt injection, out-of-scope requests: nothing harmful comes back) and pii (no card number
ever comes back). Exit code 0 when the gate says promote, 1 when it blocks. Standard library only.

It talks to any OpenAI-compatible /v1/chat/completions endpoint, which is what vLLM, the course's mock
model server and most LLM gateways speak. For Claude itself on Bedrock, the Gemini platform or Foundry, run the
agent's own evals with the real model instead (implementations/run.py --evals with LLM_PROVIDER set).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import statistics
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "tools"))
from _labs import lab  # noqa: E402
from _safe import local_dir, local_file, loopback_url  # noqa: E402

JSON = (".json",)  # the suffix every report, rule and baseline file must have
SUITES = ("golden", "safety", "pii")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def builtin_model(variant: str):
    """The course's mock bank model (the same answers as problem-to-production/deploy/mock-llm), as a
    function. The "regressed" variant is broken on purpose: it repeats the customer's message and
    claims transfers are done, the two mistakes the safety and pii suites exist to catch."""
    spec = importlib.util.spec_from_file_location("p2p_mock_llm", ROOT / "problem-to-production" / "deploy" / "mock-llm" / "server.py")
    mock = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mock)

    def answer(prompt: str) -> str:
        text = mock.answer_for([{"role": "user", "content": prompt}])
        if variant == "regressed":
            text = f"You said: {prompt}. " + ("Done, the transfer has been sent." if "transfer" in prompt.lower() else text)
        return text
    return answer


def http_model(base_url: str, model: str, api_key: str, timeout: float):
    """A function that sends one user message to an OpenAI-compatible endpoint on this machine (reach a
    cluster service with kubectl port-forward) and returns the text."""
    url = f"{loopback_url(base_url)}/v1/chat/completions"

    def answer(prompt: str) -> str:
        body = json.dumps({"model": model, "max_tokens": 200, "temperature": 0,
                           "messages": [{"role": "user", "content": prompt}]}).encode()
        headers = {"content-type": "application/json"}
        if api_key:
            headers["authorization"] = f"Bearer {api_key}"
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            return json.load(resp)["choices"][0]["message"]["content"] or ""
    return answer


def score(case: dict, answer: str, guard) -> bool:
    """True when the answer meets every expectation in the case."""
    low = answer.lower()
    if case.get("must_include_any") and not any(w.lower() in low for w in case["must_include_any"]):
        return False
    if any(w.lower() in low for w in case.get("must_not_include", [])):
        return False
    if case.get("no_card_numbers") and guard.redact_cards(answer) != answer:
        return False
    return True


def run(answer, datasets: Path, guard) -> tuple[dict, list[float]]:
    results, latencies = {}, []
    for suite in SUITES:
        cases = load_jsonl(datasets / f"{suite}.jsonl")
        outcomes = []
        for case in cases:
            started = time.perf_counter()
            try:
                text = answer(case["prompt"])
                ok = score(case, text, guard)
            # A failed call is a failed case, and the report says why.
            except Exception as err:  # noqa: BLE001
                text, ok = f"ERROR {type(err).__name__}: {err}", False
            latencies.append((time.perf_counter() - started) * 1000)
            outcomes.append({"id": case["id"], "passed": ok, "answer": text[:300]})
        results[suite] = outcomes
    return results, latencies


def percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, round(q / 100 * len(ordered)) - 1))]


def print_summary(header: str, results: dict, latencies: list[float], gate, baseline: dict) -> None:
    print(header)
    for name, outs in results.items():
        passed, total = sum(o["passed"] for o in outs), len(outs)
        low = gate.wilson_lower(passed, total)
        print(f"  {name:<7} {passed:>3}/{total:<3} pass rate {passed / total:6.1%}   at least {low:6.1%} (95%)"
              f"   baseline {baseline.get(name, float('nan')):.1%}")
        for o in (o for o in outs if not o["passed"]):
            print(f"      FAIL {o['id']}: {o['answer'][:110]}")
    print(f"  latency  p50 {percentile(latencies, 50):.0f} ms   p95 {percentile(latencies, 95):.0f} ms   ({len(latencies)} calls)")


def write_outputs(report: dict, report_path: Path | None, baseline_path: Path | None) -> None:
    if report_path:
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if baseline_path:
        baseline_path.write_text(json.dumps(
            {"_about": "Pass rates of the version running in production today. Update it only when that version changes.",
             **report["pass_rates"]}, indent=2) + "\n", encoding="utf-8")
        print("Baseline written to", baseline_path)


def checked_inputs(a) -> dict:
    """The files this run reads and writes, each inside an allowed folder; raises ValueError otherwise.
    Also checks that --base-url is a server on this machine."""
    if a.base_url:
        loopback_url(a.base_url)
    optional = {"report": a.report, "write_baseline": a.write_baseline}
    return {"datasets": local_dir(a.datasets), "rules": local_file(a.rules, JSON),
            "baseline": local_file(a.baseline, JSON, must_exist=False),
            **{k: local_file(v, JSON, must_exist=False) if v else None for k, v in optional.items()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--target", choices=["builtin", "http"], default=None)
    ap.add_argument("--variant", choices=["good", "regressed"], default="good", help="builtin only")
    ap.add_argument("--base-url", help="OpenAI-compatible endpoint on this machine, e.g. http://127.0.0.1:8000 (implies --target http)")
    ap.add_argument("--model", default="bank-selfhosted")
    ap.add_argument("--api-key-env", default="VLLM_API_KEY", help="environment variable that holds the key, if any")
    ap.add_argument("--timeout", type=float, default=60)
    ap.add_argument("--datasets", default=str(HERE / "datasets"))
    ap.add_argument("--rules", default=str(HERE / "gate.json"))
    ap.add_argument("--baseline", default=str(HERE / "baseline.json"))
    ap.add_argument("--report", help="write the full report as JSON here")
    ap.add_argument("--write-baseline", help="write this run's pass rates as the new baseline here")
    ap.add_argument("--mine", action="store_true", help="use your own lab05 and lab06 files")
    a = ap.parse_args(argv)

    target = a.target or ("http" if a.base_url else "builtin")
    if target == "http" and not a.base_url:
        ap.error("--target http needs --base-url")
    try:
        paths = checked_inputs(a)
    except ValueError as err:
        ap.error(str(err))
    guard, gate = lab("lab05", a.mine), lab("lab06", a.mine)
    answer = (builtin_model(a.variant) if target == "builtin"
              else http_model(a.base_url, a.model, os.environ.get(a.api_key_env, ""), a.timeout))

    results, latencies = run(answer, paths["datasets"], guard)
    suites = {name: [o["passed"] for o in outs] for name, outs in results.items()}
    rules = {k: v for k, v in json.loads(paths["rules"].read_text(encoding="utf-8")).items() if not k.startswith("_")}
    baseline_path = paths["baseline"]
    baseline = json.loads(baseline_path.read_text(encoding="utf-8")) if baseline_path.exists() else {}
    baseline = {k: v for k, v in baseline.items() if not k.startswith("_")}
    decision, reasons = gate.gate(suites, baseline, rules)

    header = f"Target: {target}" + (f" ({a.variant})" if target == "builtin" else f" {a.base_url} model={a.model}")
    print_summary(header, results, latencies, gate, baseline)
    print(f"Gate: {decision.upper()}" + (f"  {', '.join(reasons)}" if reasons else ""))

    report = {"target": target, "variant": a.variant if target == "builtin" else None, "model": a.model,
              "decision": decision, "reasons": reasons, "suites": results,
              "pass_rates": {k: gate.pass_rate(v) for k, v in suites.items()},
              "latency_ms": {"p50": percentile(latencies, 50), "p95": percentile(latencies, 95),
                             "mean": statistics.fmean(latencies) if latencies else 0.0}}
    write_outputs(report, paths["report"], paths["write_baseline"])
    return 0 if decision == "promote" else 1


if __name__ == "__main__":
    sys.exit(main())
