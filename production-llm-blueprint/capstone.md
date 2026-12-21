# Capstone: take your agent to production on one cloud

Build the Brightly Bank assistant, or your own agent from the Problem to Production capstone, on one
cloud by following the blueprint, and hand in a **production evidence pack**. You may build in a sandbox
account and tear it down afterwards: the evidence is what counts.

## What to build

1. Steps 02 to 09 on one cloud, with your own values in `terraform.tfvars` and the overlay.
2. One extension that the blueprint leaves to you, chosen from:
   - wire `guardrails/cloud_guardrails.py` into the agent's input and output guard, with the guardrail
     version on every audit record;
   - add the PII router from Problem to Production lab 5 to the agent, so card-data turns go to vLLM in
     the model tier and everything else to Claude;
   - switch the Azure agent to Entra ID tokens for Foundry (`FOUNDRY_AUTH=entra`, an image with
     `azure-identity`) so no key exists;
   - add an egress gateway or firewall with an allow-list for the agent's port 443.
3. Your own eval cases: at least 10 golden, 10 safety and 5 PII cases for your agent, with a baseline.
4. The three pipelines copied into your fork, with at least one run of each.

## The evidence pack

| Item | Evidence |
|---|---|
| ADR | Step 01's decision with the residency fact and the date you checked the region list |
| Cost | Your budget, lab 1's monthly estimate for your setup, and proof of teardown (the budget page the next day) |
| Plan gate | One blocked and one passed run of `plan_gate.py` on your own plans |
| Cluster | `kubectl get nodes -L topology.kubernetes.io/zone,workload` and the GPU test pod's `nvidia-smi` |
| Identity | A 401 without a token, a 403 without the scope, and the agent's environment with no keys |
| Zero trust | An unsigned image refused, a probe pod refused by the model tier, External Secrets synced |
| Guardrails | A blocked prompt attack through your cloud's guardrail |
| Testing | Your eval report, the gate blocking a deliberately broken candidate, and the Wilson bounds |
| Scale | Your `size_for_1m.py` run with your assumptions, and a load test summary (mock model is fine) |
| Operations | Canary rules, one runbook, and a rollback by revert |

## Rubric (100 points)

| Area | Points | Full marks when |
|---|---|---|
| Decision and cost | 10 | ADR names the facts; teardown proven |
| Infrastructure as code | 15 | Roots apply cleanly; plan gate used; no keys anywhere |
| Identity and zero trust | 20 | All four zero-trust checks shown, with the commands |
| Guardrails | 10 | Fail closed shown; guardrail version recorded |
| Testing the LLM | 20 | Own suites; gate blocks a broken candidate; bounds explained |
| Pipelines and GitOps | 10 | A deploy by pull request and a rollback by revert |
| Scale and operations | 10 | Sizing from own assumptions; canary rules written before the release |
| Extension | 5 | Works, and has a test |
