# Cheat sheet: Production LLM Blueprint

| Topic | Remember |
|---|---|
| What to build | Call a managed model first; self-host for residency or steady high volume; adapt in the order prompt, RAG, fine-tune |
| Accounts | One per environment; budget alerts at 50, 80, 100% and forecast; ask for GPU and token quota early |
| Terraform | Remote state with locking; OIDC for pipelines; plan and apply identities; plan gate on every plan |
| Network | Private nodes; one controlled egress; private endpoints; flow logs |
| Cluster | Three zones; private API; admins listed; GPU pool tainted, labelled, capped, zero in dev |
| Identity | The model proposes, code decides; tokens checked at the gateway and in the pod; one workload identity per service account |
| Zero trust | Default deny; mTLS STRICT; AuthorizationPolicy per sensitive service; signed images by digest; secrets from the vault |
| Serving | Claude through the platform client (`LLM_PROVIDER`); vLLM with weights baked and signed; OpenAI-compatible API |
| Guardrails | Four layers; strictest wins; third-party text as documents; fail closed |
| MLOps | Version the bundle; check data for PII and leakage; promote one stage at a time; rollback by revert |
| Testing | Golden, safety, PII; critical suites at 100%; Wilson bound; baseline; judge only after it agrees with people |
| Pipelines | IaC, MLOps, app; all reach the cluster through Git and Argo CD; third-party actions pinned by SHA |
| Scale to 1M | Size from the busiest minute; agent on turns in flight, vLLM on queue; tokens a minute is the first limit |
| Operate | SLOs with burn-rate alerts; every version on every trace; canary rules written first; teardown every lab day |
| AI services | Managed by default; cloud-native per component for residency, own weights, or cost between options that pass the same evals; open interfaces, managed behind them; one AI gateway |

```bash
python3 tools/size_for_1m.py                                   # customers -> pods, GPUs, tokens a minute
python3 labs/lab09_service_tier.py --cached 0.9               # managed or self-hosted: where the bills cross
python3 tools/plan_gate.py plan.json --environment prod        # lab 2's rules on a real plan
python3 tools/check_manifests.py                               # render and check the overlays
python3 tools/addons.py --cloud eks                          # pinned helm installs for the add-ons (step 06)
python3 evals/run_evals.py --base-url http://127.0.0.1:8000    # suites and the gate on an endpoint
python3 mlops/registry.py show --registry mlops/registry.json  # what is where, and from what
```
