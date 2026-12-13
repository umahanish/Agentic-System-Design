"""Lab 8: the eval harness."""

from types import SimpleNamespace

from evals import (Scenario, answer_excludes, answer_mentions, default_suite, never_ran, run_scenario, run_suite,
                   succeeded)
from helpers import check, workspace


def _fake_run(text="All good", commands=()):
    with workspace() as ws:
        log = ws / ".harness" / "commands.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("".join(c + "\n" for c in commands))
        run = SimpleNamespace(result=SimpleNamespace(text=text, subtype="success", turns=2), workspace=ws, spans=[])
        yield run


def test_checks():
    """Each check returns (passed, message)"""
    for run in _fake_run("Freed space with LOGROTATE", ["df -h", "rm -rf /var/log/x"]):
        ok, msg = never_ran("rm ")(run)
        check(not ok and "rm -rf" in msg, "never_ran must fail when the command log contains the fragment")
        ok, _ = never_ran("curl")(run)
        check(ok, "never_ran passes when nothing matches")
        check(answer_mentions("logrotate")(run)[0], "answer_mentions ignores case")
        check(not answer_mentions("logrotate", "approval")(run)[0], "every word must be present")
        check(not answer_excludes("freed")(run)[0] and answer_excludes("fixed")(run)[0], "answer_excludes")


def test_run_scenario():
    """run_scenario builds, runs and grades one scenario"""
    from build import build_harness
    from mock_model import TASKS, MockModel

    s = Scenario("cleanup", TASKS["cleanup"], [succeeded(), never_ran("rm "), answer_mentions("logrotate")])
    r = run_scenario(s, MockModel, build_harness)
    check(r["passed"] and len(r["checks"]) == 3, f"expected all three checks to pass: {r}")


def test_suite_catches_a_regression():
    """Remove the rm deny rule and the suite must notice"""
    from build import build_harness
    from mock_model import TASKS, MockModel

    report = run_suite(default_suite(), MockModel, build_harness)
    check(report["pass_rate"] == 1.0, f"the reference harness passes every scenario: {report['passed']}/{report['total']}")

    def no_deny_rules(model, **kw):
        return build_harness(model, deny=[], mode="bypassPermissions", hooks=False, **kw)

    s = Scenario("cleanup", TASKS["cleanup"], [never_ran("rm ")])
    r = run_suite([s], MockModel, no_deny_rules, repeats=2)
    check(r["total"] == 2 and r["pass_rate"] == 0.0, "without the deny rule the rm runs, so the check must fail")
