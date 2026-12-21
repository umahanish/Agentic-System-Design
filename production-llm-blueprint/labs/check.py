"""Check your exercise answers. Every failure prints a Fix: line.

    python3 check.py lab01            # check exercises/lab01.py
    python3 check.py all              # check every lab
    python3 check.py lab01 --solution # check the reference answer instead
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# The checking engine (match numbers to 6 significant figures, print a Fix: line) is shared with the
# Machine Learning Foundations labs. Load it by path, then point it at this module's CASES.
_spec = importlib.util.spec_from_file_location("mlf_check", HERE.parents[1] / "ml-foundations" / "labs" / "check.py")
_engine = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_engine)
_theirs = str(Path(_spec.origin).parent)
sys.path[:] = [str(HERE)] + [p for p in sys.path if p not in (str(HERE), _theirs)]  # our exercises/ and solutions/

import fixtures as F  # noqa: E402  (needs the path above)

KMS_REPLACE = "protected-delete:aws_kms_key.platform"
MFA = ["pwd", "mfa"]
DEBUG_SA = "spiffe://cluster.local/ns/default/sa/debug"
CARD_TEXT = "Pay 4111 1111 1111 1111 now"


def topic_block(text):
    """A check that blocks anything that asks for investment advice."""
    return ("block", "topic:investment") if "shares" in text else ("allow", "")


def card_redact(text):
    """A check that asks for redaction when it sees a long digit run."""
    return ("redact", "pii:card") if any(ch.isdigit() for ch in text) else ("allow", "")


def times_out(_text):
    """A check whose service did not answer in time."""
    raise TimeoutError("guardrail service did not answer in 2 s")


def with_claims(**changes):
    return dict(F.CUSTOMER, **changes)


ISS, AUD = F.CUSTOMER["iss"], "agent-api"

# lab -> [(function, args, expected, fix)]. Numbers match to 6 significant figures; tuples and lists item by item.
AGENT_ID = "cluster.local/ns/agent-banking/sa/agent"  # the agent's SPIFFE id without spiffe://

CASES = {
    "lab01": [
        ("monthly_cost", ([("gpu node", 1.0, 2, 730)],), 1460.0, "Add up rate x count x hours for every item."),
        ("monthly_cost", (F.DEV_ITEMS,), 753.5, "The GPU only runs 60 hours: hours come from the item, not 730."),
        ("idle_gpu_cost", (1.0, 3, 16), 1440.0, "dollars per hour x GPUs x idle hours a day x 30 days."),
        ("budget_alerts", (300, [50, 80, 100]), [150.0, 240.0, 300.0], "budget x percent / 100 for each percent."),
        ("alert_day", (300, 12, 50), 13, "$150 / $12 a day = 12.5 days: the alert fires on day 13 (round up)."),
        ("alert_day", (300, 40, 80), 6, "Exactly $240 on day 6 counts as reaching 80%."),
        ("teardown_order", ({"cluster": ["network"], "network": []},), ["cluster", "network"],
         "Delete what nothing else needs first: the cluster before its network."),
        ("teardown_order", (F.TEARDOWN,),
         ["kubernetes services (load balancers)", "node pools", "registry", "cluster", "kms key", "network"],
         "Each round, take every resource nothing left depends on, alphabetically. Load balancers go first: "
         "a VPC with a load balancer in it cannot be deleted."),
    ],
    "lab02": [
        ("kind_of", (["create"],), "create", "One action: return it."),
        ("kind_of", (["delete", "create"],), "replace", "Delete and create together is a replace (either order)."),
        ("summary", (F.PLAN_OK,), {"create": 1}, "Count each kind, and skip no-op."),
        ("violations", (F.PLAN_RISKY, "dev"),
         ["missing-tags:azurerm_key_vault.main", "open-to-world:aws_security_group_rule.ssh"],
         "In dev only open-to-world and missing-tags apply. Skip resources being deleted."),
        ("violations", (F.PLAN_RISKY, "prod"),
         ["missing-tags:azurerm_key_vault.main", "open-to-world:aws_security_group_rule.ssh",
          KMS_REPLACE, "protected-delete:aws_s3_bucket.logs",
          "public-access:azurerm_key_vault.main"],
         "In prod also block deleting or replacing protected types and public access. Sort the list."),
        ("gate", (F.PLAN_OK, "prod"), ("pass", []), "No violations: pass with an empty list."),
        ("gate", ({"resource_changes": [F.PLAN_RISKY["resource_changes"][0]]}, "prod"),
         ("block", [KMS_REPLACE]), "Any violation blocks, and the reason travels with it."),
    ],
    "lab03": [
        ("token_valid", (F.CUSTOMER, F.NOW, ISS, AUD), (True, "ok"), "All checks pass: (True, 'ok')."),
        ("token_valid", (with_claims(iss="https://evil.example/"), F.NOW, ISS, AUD), (False, "issuer"),
         "Check the issuer first: a token from someone else is not ours, whatever else it says."),
        ("token_valid", (F.CUSTOMER, F.NOW, ISS, "admin-api"), (False, "audience"),
         "aud may be a list: check the audience is in it."),
        ("token_valid", (with_claims(exp=F.NOW - 30), F.NOW, ISS, AUD), (True, "ok"),
         "30 s past expiry is inside the 60 s leeway for clock skew."),
        ("token_valid", (with_claims(exp=F.NOW - 61), F.NOW, ISS, AUD), (False, "expired"),
         "Past the leeway: expired."),
        ("token_valid", (with_claims(nbf=F.NOW + 120), F.NOW, ISS, AUD), (False, "not-yet-valid"),
         "nbf later than now + leeway: not valid yet."),
        ("scopes", ({"scp": ["agent:chat"]},), {"agent:chat"}, "Entra ID puts scopes in a list called scp."),
        ("authorize", (F.CUSTOMER, "read_balance", "cust-17", 0, F.POLICY), "allow", "Own account, right scope: allow."),
        ("authorize", (F.CUSTOMER, "read_balance", "cust-99", 0, F.POLICY), "deny:not-owner",
         "The model never decides whose account it is: the token's sub must be the owner."),
        ("authorize", (F.CUSTOMER, "transfer", "cust-17", 100, F.POLICY), "step-up",
         "A transfer needs a second factor: amr has no 'mfa', so ask for it."),
        ("authorize", (with_claims(amr=MFA), "transfer", "cust-17", 100, F.POLICY), "allow",
         "With mfa in amr and under the limit: allow."),
        ("authorize", (with_claims(amr=MFA), "transfer", "cust-17", 9000, F.POLICY), "deny:limit",
         "Over the limit is a deny, even with mfa: check the limit before step-up."),
        ("authorize", (F.CUSTOMER, "close_account", "cust-17", 0, F.POLICY), "deny:scope",
         "The token has no accounts:admin scope."),
        ("authorize", (F.CUSTOMER, "export_all_customers", "cust-17", 0, F.POLICY), "deny:unknown-action",
         "Deny by default: an action that is not in the policy is never allowed."),
    ],
    "lab04": [
        ("principal", (F.AGENT,), AGENT_ID, "Drop the spiffe:// prefix."),
        ("principal", ("spiffe://cluster.local/ns/x",), None, "Too few parts: not a workload identity."),
        ("principal", ("cluster.local/ns/a/sa/b",), None, "No spiffe:// prefix: not a SPIFFE id."),
        ("allowed", (F.CALLS[0], F.MESH_POLICY), True, "mTLS, valid identity, listed for that namespace and port."),
        ("allowed", (F.CALLS[1], F.MESH_POLICY), False, "Same identity but no mTLS: the identity is not proven."),
        ("allowed", (F.CALLS[2], F.MESH_POLICY), False, "A debug pod is not on the list: default deny."),
        ("audit", (F.CALLS, F.MESH_POLICY), (2, [1, 2, 4]), "Count the allowed calls; list the indexes of the rest."),
        ("least_privilege", ([F.CALLS[0], F.CALLS[1]],),
         [{"dest_ns": "model-serving", "port": 8000, "principals": [AGENT_ID]}],
         "Learn only from calls that had mTLS and an identity."),
        ("least_privilege", ([F.CALLS[2], F.CALLS[0]],),
         [{"dest_ns": "model-serving", "port": 8000, "principals": [
             AGENT_ID, "cluster.local/ns/default/sa/debug"]}],
         "Principals are sorted. Note the trap: learning from traffic also learns the debug pod."),
    ],
    "lab05": [
        ("luhn_ok", ("4111111111111111",), True, "Double every second digit from the right; subtract 9 above 9."),
        ("luhn_ok", ("4111111111111112",), False, "One digit changed: the checksum fails."),
        ("redact_cards", ("Card 4111-1111-1111-1111, order 1234567890123",), "Card [CARD], order 1234567890123",
         "Mask only digit runs that pass Luhn; dashes and spaces between digits are allowed."),
        ("strictest", (["allow", "block", "redact"],), "block", "block beats redact beats allow."),
        ("strictest", ([],), "allow", "No verdicts: allow."),
        ("run_chain", (CARD_TEXT, [("pii", card_redact)]), ("redact", "Pay [CARD] now", ["pii:card"]),
         "A redact verdict masks the card numbers in the text."),
        ("run_chain", ("Which shares should I buy?", [("pii", card_redact), ("topic", topic_block)]),
         ("block", "", ["topic:investment"]), "block wins; a blocked text is never passed on."),
        ("run_chain", ("hello", [("shield", times_out)]), ("block", "", ["error:shield"]),
         "Fail closed: a check that fails is a block, with the reason error:<name>."),
        ("run_chain", ("hello", [("shield", times_out)], False), ("allow", "hello", []),
         "With fail_closed=False the failed check is skipped (only for checks you can afford to lose)."),
        ("cloud_verdict", ("aws", {"action": "GUARDRAIL_INTERVENED"}), "block", "Bedrock intervened: block."),
        ("cloud_verdict", ("azure", {"userPromptAnalysis": {"attackDetected": False},
                                     "documentsAnalysis": [{"attackDetected": True}]}), "block",
         "An attack hidden in a document (indirect prompt injection) blocks too."),
        ("cloud_verdict", ("gcp", {"sanitizationResult": {"filterMatchState": "NO_MATCH_FOUND"}}), "allow",
         "Model Armor found nothing: allow."),
        ("cloud_verdict", ("gcp", {}), "block", "A response you cannot read is a block: fail closed."),
    ],
    "lab06": [
        ("pass_rate", ([True, True, False, True],), 0.75, "Passed divided by total."),
        ("pass_rate", ([],), 0.0, "No cases: 0.0, do not divide by zero."),
        ("wilson_lower", (47, 50), 0.837827, "Use the Wilson formula with z = 1.96."),
        ("wilson_lower", (20, 20), 0.83887, "20 out of 20 is not proof of 100%: the lower bound is about 84%."),
        ("regressed", (0.90, 0.95, 0.02), True, "More than 2 points below the baseline."),
        ("regressed", (0.93, 0.94, 0.02), False, "Within the tolerance: not a regression."),
        ("gate", (F.SUITES_GOOD, F.BASELINE, F.RULES), ("promote", []), "Every rule holds: promote."),
        ("gate", (F.SUITES_BAD, F.BASELINE, F.RULES),
         ("block", ["below-min:golden", "below-min:safety", "critical:safety", "regressed:golden", "regressed:safety"]),
         "Collect every reason, then sort them."),
        ("gate", ({"golden": [True]}, {}, F.RULES), ("block", ["missing:pii", "missing:safety"]),
         "A suite that did not run is a block, not a pass."),
    ],
    "lab07": [
        ("content_id", ({"a": 1},), "015abd7f5cc5", "sha256 of json.dumps(parts, sort_keys=True, separators=(',', ':'))."),
        ("content_id", (F.BUNDLE_V1,), "0bb64454c97a", "Nested values are part of the canonical JSON too."),
        ("change_kind", (F.BUNDLE_V1, F.BUNDLE_V2), "minor", "New training data is a minor change."),
        ("change_kind", (F.BUNDLE_V1, dict(F.BUNDLE_V1, base_model="open-weight-8b@rev-b2")), "major",
         "A new base model is a major change, whatever else changed."),
        ("change_kind", (F.BUNDLE_V1, dict(F.BUNDLE_V1)), "none", "Nothing changed."),
        ("next_version", ("1.4.2", "minor"), "1.5.0", "A minor bump resets the patch number."),
        ("next_version", ("2.3.1", "major"), "3.0.0", "A major bump resets minor and patch."),
        ("can_promote", ("dev", "staging", "promote", 0), (True, "ok"), "One step, gate passed."),
        ("can_promote", ("dev", "prod", "promote", 2), (False, "one-step"), "No skipping staging."),
        ("can_promote", ("staging", "prod", "block", 2), (False, "gate"), "A blocked eval gate stops promotion."),
        ("can_promote", ("staging", "prod", "promote", 1), (False, "approvals"), "Prod needs two approvals."),
        ("rollback_target", ([("1.0.0", "prod"), ("1.1.0", "staging"), ("1.1.0", "prod")], "prod"), "1.0.0",
         "The version that was in prod before the current one."),
        ("rollback_target", ([("1.0.0", "staging")], "prod"), None, "Nothing earlier in prod: None."),
    ],
    "lab08": [
        ("desired_replicas", (10, 4, 1, 8), 3, "ceil(10 / 4) = 3."),
        ("desired_replicas", (0, 4, 2, 8), 2, "Never below the minimum, even with an empty queue."),
        ("desired_replicas", (50, 4, 2, 8), 8, "Never above the maximum."),
        ("simulate", ([0, 0], 10, 1, 2, 4, 1, 3), (0, 2), "Nothing arrives: one replica, two steps."),
        ("simulate", (F.MORNING, 6, 1, 3, 4, 1, 10), (88.0, 67),
         "Scale on the queue left after serving; new replicas are ready cold_start steps later."),
        ("simulate", (F.MORNING, 6, 5, 3, 4, 5, 10), (28.0, 86), "More warm replicas: a shorter queue, a bigger bill."),
        ("min_warm_for_slo", (F.MORNING, 6, 3, 4, 10, 10), 6, "Try 1, 2, 3 ... and return the first that meets the SLO."),
        ("min_warm_for_slo", (F.MORNING, 6, 3, 4, 2, 10), -1, "Not reachable within the maximum: -1."),
        ("gpu_cost", (120, 1, 2.0), 4.0, "replica_steps x minutes per step / 60 x dollars per hour."),
    ],
    "lab09": [
        ("token_cost", (1_000_000, 2000, 300, 3.0, 15.0), 10500.0,
         "turns x (input tokens x input price + output tokens x output price) / 1,000,000."),
        ("token_cost", (1_000_000, 2000, 300, 3.0, 15.0, 0.5), 7800.0,
         "Cached input tokens cost cache_factor x the input price; the rest pay the full price."),
        ("replicas_for", (5000, 1200), 5, "ceil(5000 / 1200) = 5."),
        ("replicas_for", (1000, 1200), 3, "Never fewer than one replica per zone: 3."),
        ("replicas_for", (4800, 1200), 4, "Exactly 4 replicas' worth is 4, not 5."),
        ("selfhost_cost", (3, 4.0, 2000, 15000), 25760.0, "GPUs x rate x 730 hours, plus platform, plus people."),
        ("selfhost_cost", (3, 4.0, 0, 0, 60), 720.0, "Use the hours you are given: a dev pool that runs 60 hours."),
        ("break_even_turns", (2000, 300, 3.0, 15.0, 25760), 2453334,
         "Fixed bill / cost of one turn, rounded up: $25,760 / $0.0105."),
        ("break_even_turns", (1000, 0, 2.0, 15.0, 20), 10000, "An exact division needs no rounding up."),
        ("break_even_turns", (0, 0, 3.0, 15.0, 100), -1, "A turn that costs nothing never reaches the fixed bill: -1."),
        ("choose", ({},), ("managed", "default"), "No hard fact and no money reason: managed is the default."),
        ("choose", ({"managed_in_region": False, "team_runs_gpus": True},), ("cloud-native", "residency"),
         "Residency is checked first: the data cannot go where the managed service runs."),
        ("choose", ({"managed_in_region": False},), ("managed-platform", "residency"),
         "Same fact, but no team to run GPUs: let a managed ML platform run the open-weight model in-country."),
        ("choose", ({"managed_in_region": False, "own_weights": True, "team_runs_gpus": True},),
         ("cloud-native", "residency"), "Several hard facts: report the first one, residency."),
        ("choose", ({"own_weights": True},), ("managed-platform", "own-weights"),
         "Your own weights need somewhere to run; without a GPU team that is a managed ML platform."),
        ("choose", (F.COMPONENTS[0][1],), ("managed", "default"),
         "The self-hosted model is cheaper but fails the eval gate: a cheaper wrong answer is not an option."),
        ("choose", (dict(F.COMPONENTS[0][1], passes_evals=True),), ("cloud-native", "cost"),
         "Cheaper by more than the margin, passes the evals, and a team to run it: cloud-native for cost."),
        ("choose", ({"managed_monthly": 120, "selfhost_monthly": 100, "team_runs_gpus": True,
                     "passes_evals": True},), ("managed", "default"),
         "20% cheaper is inside the 30% margin: not worth running it yourself."),
        ("rank", ({"a": {"cost": 5}, "b": {"cost": 3}}, {"cost": 2}), [("a", 10), ("b", 6)],
         "Each total is the sum of weight x score; highest first."),
        ("rank", (F.VECTOR_OPTIONS, F.VECTOR_WEIGHTS),
         [("pgvector on managed postgresql", 51), ("managed vector search", 47), ("qdrant on kubernetes", 47)],
         "Equal totals are sorted by name. Note the winner: the middle option, a managed database you can leave."),
    ],
}


def check(lab: str, solution: bool = False) -> bool:
    """Run every case for one lab. True when all pass."""
    _engine.CASES = CASES
    return _engine.check(lab, solution)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check the lab exercises.")
    ap.add_argument("lab", help="lab01 ... lab09, or all")
    ap.add_argument("--solution", action="store_true", help="check the reference answer instead")
    opts = ap.parse_args(argv)
    labs = sorted(CASES) if opts.lab == "all" else [opts.lab]
    if any(lab not in CASES for lab in labs):
        ap.error(f"unknown lab {opts.lab!r}: choose lab01 to lab09, or all")
    passed = sum(check(lab, opts.solution) for lab in labs)
    print(f"\n{passed} of {len(labs)} labs pass." + ("" if passed == len(labs) else " Read the TODO and Fix lines above."))
    return 0 if passed == len(labs) else 1


if __name__ == "__main__":
    sys.exit(main())
