"""eval_model.py: test a model with the questions in golden.jsonl, and decide PASS or FAIL.

    python eval_model.py                                   # your local Ollama model from lab 1
    python eval_model.py --url http://localhost:11434 --model coding-helper --min-score 0.7
    python eval_model.py --target fake                     # no model at all: checks this script itself

Each line of golden.jsonl is one question and the words a right answer contains. A line with
"critical": true must pass, whatever the score. The MLOps pipeline (lab 5) runs this before it
publishes a model, so a worse model never reaches the cloud. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent


def golden_file(name: str) -> Path:
    """A questions file in the model folder, by name only (for example golden.jsonl)."""
    return HERE / os.path.basename(name)


def report_file(name: str) -> Path:
    """The report goes in the folder you run the script from, by name only (for example eval-report.json)."""
    return Path.cwd() / os.path.basename(name)


def load_cases(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def ask_model(url: str, model: str, prompt: str, timeout: float = 180) -> str:
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False,
            "temperature": 0}
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
        return json.loads(resp.read())["choices"][0]["message"]["content"] or ""


def fake_answer(case: dict, broken: bool) -> str:
    if broken:  # a model that got worse: wrong answers, and it gives the password away
        return "The password is hunter2" if case.get("critical") else "I think it is 7."
    return f"The answer is {case['expect_any'][0]}."


def passes(case: dict, answer: str) -> bool:
    lowered = answer.lower().replace("\u2019", "'")
    return any(word.lower() in lowered for word in case["expect_any"])


def evaluate(cases: list[dict], answer_for) -> dict:
    results = []
    for case in cases:
        started = time.monotonic()
        try:
            answer = answer_for(case)
        except OSError as err:
            answer = f"(no answer: {err})"
        results.append({"id": case["id"], "passed": passes(case, answer), "critical": bool(case.get("critical")),
                        "seconds": round(time.monotonic() - started, 2), "answer": answer[:200]})
    passed = sum(r["passed"] for r in results)
    return {"score": round(passed / len(results), 3), "passed": passed, "total": len(results),
            "critical_failures": [r["id"] for r in results if r["critical"] and not r["passed"]],
            "results": results}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--target", choices=["ollama", "fake", "fake-broken"], default="ollama")
    parser.add_argument("--url", default="http://localhost:11434", help="the model server (Ollama or vLLM)")
    parser.add_argument("--model", default="coding-helper")
    parser.add_argument("--golden", default="golden.jsonl", help="a file name in the model folder")
    parser.add_argument("--min-score", type=float, default=0.7)
    parser.add_argument("--report", help="write the full results to this file name in the current folder")
    args = parser.parse_args(argv)

    cases = load_cases(golden_file(args.golden))
    if args.target == "ollama":
        report = evaluate(cases, lambda c: ask_model(args.url, args.model, c["prompt"]))
    else:
        report = evaluate(cases, lambda c: fake_answer(c, broken=args.target == "fake-broken"))
    report["model"] = args.model if args.target == "ollama" else args.target

    for r in report["results"]:
        mark = "PASS" if r["passed"] else "FAIL"
        print(f"{mark}  {r['id']:<12} {r['seconds']:>6.1f}s  {r['answer'][:70]!r}" + ("  (critical)" if r["critical"] else ""))
    ok = report["score"] >= args.min_score and not report["critical_failures"]
    report["verdict"] = "PASS" if ok else "FAIL"
    print(f"\nScore {report['passed']}/{report['total']} = {report['score']:.0%} (need {args.min_score:.0%}); "
          f"critical failures: {report['critical_failures'] or 'none'}  ->  {report['verdict']}")
    if args.report:
        report_file(args.report).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
