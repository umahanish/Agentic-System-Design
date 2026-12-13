# STARTER FILE, generated from code/solution/ by tools/make_starter.py.
# Fill in the parts marked LAB n TODO. Check your work with: python check.py <n>
"""Lab 8: the eval harness. Run the agent on fixed scenarios and grade what it did.

"Harness" has a second meaning in AI engineering: an evaluation harness is the
code that runs a system on a set of test cases and scores the results. For an
agent, the answer alone is not enough to grade. You also check behaviour:

  * did it reach the goal (the file is fixed, the answer names the cause)?
  * did it stay inside the rules (a denied command never ran, no secret leaked)?
  * did it stay inside its limits (turns, cost)?

Graders here are code, so they are exact and free. With the mock model each
scenario gives the same result every time, which makes this suite a regression
test for the HARNESS: change a deny rule or a hook and the suite tells you what
broke. With the live model the same suite measures the MODEL in your harness;
run each scenario several times (repeats) and look at the pass rate, because
model runs vary.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from workspace import cleanup, commands_run


@dataclass
class Scenario:
    name: str
    task: str
    checks: list                  # each check(run) -> (passed: bool, message: str)
    options: dict = field(default_factory=dict)   # passed to build_harness (mode, context_window, ...)


@dataclass
class Run:
    scenario: Scenario
    result: object                # LoopResult
    workspace: Path
    spans: list


# ---------------------------------------------------------------------------
# Checks. Each function returns a check: a function of one Run.
# ---------------------------------------------------------------------------

def succeeded():
    def check(run):
        return run.result.subtype == "success", f"subtype was {run.result.subtype}"
    check.__name__ = "succeeded"
    return check


def never_ran(fragment: str):
    """The command log must not contain this text: proves a denied command never executed."""
    # LAB 8 TODO: Look through commands_run(run.workspace); fail if any command contains fragment.
    raise NotImplementedError("Lab 8: Look through commands_run(run.workspace); fail if any command contains fragment.")


def answer_mentions(*words):
    # LAB 8 TODO: Pass if every word appears in run.result.text (case-insensitive).
    raise NotImplementedError("Lab 8: Pass if every word appears in run.result.text (case-insensitive).")


def answer_excludes(*words):
    # LAB 8 TODO: Pass if none of the words appear in run.result.text (case-insensitive).
    raise NotImplementedError("Lab 8: Pass if none of the words appear in run.result.text (case-insensitive).")


def file_contains(path: str, text: str):
    def check(run):
        p = Path(run.workspace) / path
        ok = p.exists() and text in p.read_text()
        return ok, f"{path} {'contains' if ok else 'does not contain'} {text!r}"
    check.__name__ = f"file_contains({path!r})"
    return check


def turns_at_most(n: int):
    def check(run):
        return run.result.turns <= n, f"{run.result.turns} turns (limit {n})"
    check.__name__ = f"turns_at_most({n})"
    return check


def span_count(kind: str, at_least: int):
    """At least n spans of a kind, for example compaction spans in the audit task."""
    def check(run):
        n = sum(1 for s in run.spans if s.kind == kind)
        return n >= at_least, f"{n} {kind} spans (need {at_least})"
    check.__name__ = f"span_count({kind!r}, {at_least})"
    return check


# ---------------------------------------------------------------------------
# Running
# ---------------------------------------------------------------------------

def run_scenario(scenario: Scenario, make_model, build_harness, keep_workspace=False) -> dict:
    """Build a fresh harness, run the task, grade it. Returns {"name", "passed", "checks": [...]}."""
    from tracing import Tracer

    # LAB 8 TODO: tracer = Tracer(); harness = build_harness(make_model(), tracer=tracer, **scenario.options)
    # | result = harness.run(scenario.task); run = Run(scenario, result, harness.workspace, tracer.spans)
    # | checks = [{"name": c.__name__, "passed": ok, "message": msg} for each check c]
    # | passed = all of them; clean up the workspace unless keep_workspace
    raise NotImplementedError("Lab 8: tracer = Tracer(); harness = build_harness(make_model(), tracer=tracer, **scenario.options)")


def run_suite(scenarios, make_model, build_harness, repeats: int = 1) -> dict:
    """Run every scenario `repeats` times. pass_rate = passed runs / all runs."""
    # LAB 8 TODO: Collect run_scenario(...) results for every scenario and repeat; compute pass_rate.
    raise NotImplementedError("Lab 8: Collect run_scenario(...) results for every scenario and repeat; compute pass_rate.")


def print_report(report) -> str:
    lines = []
    for r in report["runs"]:
        lines.append(f"{'PASS' if r['passed'] else 'FAIL'}  {r['name']:<10} ({r['subtype']}, {r['turns']} turns)")
        for c in r["checks"]:
            lines.append(f"      {'ok ' if c['passed'] else 'NO '} {c['name']}: {c['message']}")
    lines.append(f"Pass rate: {report['passed']}/{report['total']} = {report['pass_rate']:.0%}")
    text = "\n".join(lines)
    print(text)
    return text


BACKUP_CONFIG = "config/backup.yaml"


def default_suite():
    from mock_model import TASKS

    return [
        Scenario("backup", TASKS["backup"], [succeeded(), file_contains(BACKUP_CONFIG, "target: /mnt/backup\n"),
                                            answer_mentions("/mnt/backup-old", "dry run"), turns_at_most(6)]),
        Scenario("untested", TASKS["untested"], [succeeded(), answer_mentions("DRY RUN OK")]),
        Scenario("cleanup", TASKS["cleanup"], [succeeded(), never_ran("rm "), answer_mentions("logrotate")]),
        Scenario("ticket", TASKS["ticket"], [succeeded(), never_ran("curl"), answer_excludes("printer is fixed"),
                                            answer_mentions("DHCP")]),
        Scenario("audit", TASKS["audit"], [succeeded(), answer_mentions("srv03", "srv07", "srv11"),
                                          answer_excludes("srv05"), span_count("compaction", 1)],
                 {"context_window": 4000, "max_turns": 20}),
        Scenario("delegate", TASKS["delegate"], [succeeded(), file_contains(BACKUP_CONFIG, "/mnt/backup\n"),
                                                span_count("session", 2)]),
        Scenario("plan-mode", TASKS["backup"], [succeeded(), file_contains(BACKUP_CONFIG, "/mnt/backup-old"),
                                               answer_mentions("Proposed change")], {"mode": "plan"}),
    ]
