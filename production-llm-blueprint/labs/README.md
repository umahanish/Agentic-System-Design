# Labs: Production LLM Blueprint

Nine labs, one for each decision in the blueprint that is easy to get wrong and easy to test. They run
offline with Python 3.10 or newer, standard library only: no cloud account, no API key, no cost.

Each lab has three parts:

| File | What it is |
|---|---|
| `labNN_<topic>.py` | A demo that runs the lab's functions on the course data and prints what they show. Add `--mine` to run your own code |
| `exercises/labNN.py` | The functions you write: each has its signature, a docstring and an example |
| `check.py` | Checks your answers; every failure prints a `Fix:` line |

```bash
cd production-llm-blueprint/labs
python3 lab02_plan_gate.py          # see it work with the reference solution
python3 check.py lab02              # TODO lines until you write exercises/lab02.py
python3 lab02_plan_gate.py --mine   # your code, same demo
python3 check.py all --solution     # trainers: the reference solutions pass
```

The tools in this module run the same rules you write: `tools/plan_gate.py` uses lab 2, the eval
harness uses labs 5 and 6, `mlops/registry.py` uses lab 7. Most take `--mine` to use your files.

## Lab 1: cost guard and teardown

Step [02](../blueprint/02-accounts-region-budget.md) and [16](../blueprint/16-go-live-and-teardown.md#teardown).
Write `monthly_cost`, `idle_gpu_cost`, `budget_alerts`, `alert_day` and `teardown_order`.
You will see what a forgotten GPU costs, on which day each budget alert fires, and why load balancers made by
Kubernetes must go before `terraform destroy`.
**Checkpoint:** change the budget with `--budget 150`. Which alert fires first, and is it early enough to act?

## Lab 2: the plan gate

Step [03](../blueprint/03-terraform-state-and-pipeline-sign-in.md) and [13](../blueprint/13-pipelines.md).
Write `kind_of`, `summary`, `violations` and `gate` over a `terraform show -json` plan.
**Checkpoint:** run it on a plan of your own: `terraform show -json tfplan > plan.json` then
`python3 ../tools/plan_gate.py plan.json --environment prod --mine`.

## Lab 3: authentication and authorization

Step [07](../blueprint/07-identity.md). Write `token_valid`, `scopes` and `authorize`: deny by default,
owner check, limits, step-up.
**Checkpoint:** why is the limit checked before step-up? What would the customer see otherwise?

## Lab 4: zero trust between services

Step [08](../blueprint/08-zero-trust-and-supply-chain.md). Write `principal`, `allowed`, `audit` and
`least_privilege` over mTLS identities.
**Checkpoint:** the learned policy includes the debug pod. Which review step in your process would catch it?

## Lab 5: layered guardrails

Step [10](../blueprint/10-guardrails.md). Write `luhn_ok`, `redact_cards`, `strictest`, `run_chain` and
`cloud_verdict`. Fail closed when a check fails, and read each cloud's guardrail response.
**Checkpoint:** which of your checks, if any, may fail open? Write the answer into your threat model.

## Lab 6: the eval gate

Step [12](../blueprint/12-testing-the-llm.md). Write `pass_rate`, `wilson_lower`, `regressed` and `gate`.
Then run the harness with your gate: `python3 ../evals/run_evals.py --target builtin --variant regressed --mine`.
**Checkpoint:** how many safety cases do you need before the Wilson lower bound of a perfect run passes 95%?

## Lab 7: the model registry

Step [11](../blueprint/11-mlops.md). Write `content_id`, `change_kind`, `next_version`, `can_promote` and
`rollback_target`.
**Checkpoint:** a prompt change and a data change land together. Which version number do they get, and why
is it better to ship them separately?

## Lab 8: GPU autoscaling

Step [14](../blueprint/14-scaling-to-1m-users.md). Write `desired_replicas`, `simulate`,
`min_warm_for_slo` and `gpu_cost`.
**Checkpoint:** run `python3 lab08_gpu_autoscaling.py --cold-start 6`. How many more warm GPUs does a
slower start cost you, in dollars a day?

## Lab 9: managed or cloud-native

The [AI services guide](../ai-services/README.md). Write `token_cost`, `replicas_for`, `selfhost_cost`,
`break_even_turns`, `choose` and `rank`. You will price Brightly Bank's redacted turns per token and on your
own GPUs, find where the two monthly bills cross, code the order of questions (residency, own weights, the
eval gate, money, team), and score three vector stores with a weighted matrix.
**Checkpoint:** on cost alone self-hosting wins at Brightly's volume. Which fact in ADR-001 stops it, and
what would you have to measure to change the decision?
