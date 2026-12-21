# Step 16: Go-live, operations and teardown

[Blueprint](../README.md) · previous: [15 Observability](15-observability-slos-cost.md)

**Goal:** go live behind a readiness review and a canary with written rules, know how to run and roll
back the system, and take a course environment down completely.

## Readiness review

Fill the [readiness checklist](../../problem-to-production/templates/readiness-checklist.md). For this
blueprint, the review also asks:

- Are all three gates green in the last run: plan gate, eval gate, image signature?
- Is the model quota granted for the step 14 peak, and the GPU quota for the vLLM maximum?
- Did the load test pass at 1.5 times peak, and did a zone failure drill (cordon one zone's nodes) keep
  the SLO?
- Is every secret in the vault, every workload on its own identity, and is mTLS STRICT?
- Is the rollback tested: revert the digest commit and watch Argo CD go back?

## Canary with written rules

Move traffic in steps, for example 5%, 25%, 50%, 100%, with a minimum time at each step, and write the
rules before you start ([Problem to Production stage 8](../../problem-to-production/stages/08-go-live.md)
has the lab):

| Check | Roll back if |
|---|---|
| Error rate | Higher than the stable version by more than the agreed margin |
| p95 latency | Above the SLO for 5 minutes |
| Guardrail block rate | Twice the stable version's (a regression or an attack) |
| PII in answers | Any |
| Thumbs down rate | Clearly above the stable version's |

Argo Rollouts, or a traffic split in the mesh or the gateway, can run these checks and roll back without
a person. Model changes (a new digest of the model image) get the same canary.

## Operations

- **Runbooks** in Simplified Technical English for the alerts that page: model API errors or 429s,
  vLLM queue growing, GPU node not starting, guardrail service down (you fail closed: customers see a
  polite refusal), certificate or token issuer problems.
- **Upgrades:** Kubernetes minor versions each quarter, add-on charts, vLLM, the base model: each one
  through dev, the evals and the canary.
- **Incidents:** a blameless postmortem
  ([template](../../problem-to-production/templates/postmortem.md)), and every finding becomes a new eval case.

## Teardown

Do this at the end of every class day. Delete what Kubernetes created in the cloud first, or the
network cannot be deleted (lab 1 shows why the order matters):

```bash
# 1. Stop Argo CD from putting things back, then delete the apps and their load balancers.
kubectl -n argocd delete application brightly-bank
kubectl delete -k production-llm-blueprint/k8s/overlays/aws --ignore-not-found     # your cloud
kubectl get svc -A | grep LoadBalancer        # wait until none are left
# 2. Remove what else made a cloud load balancer: the gateway and its controller (step 06's release).
kubectl delete -k deploy/k8s/gateway --ignore-not-found
helm uninstall -n envoy-gateway-system envoy-gateway
# 3. Destroy the main root. In prod, deletion protection and the plan gate stop this on purpose.
cd production-llm-blueprint/terraform/aws && terraform destroy
```

Keep the `bootstrap/` roots (state and OIDC cost close to nothing) unless the course is over. Then:

- **AWS:** check the region's EC2, load balancers, NAT gateways and EBS volumes are empty; KMS keys wait
  7 days before deletion in dev.
- **Azure:** `az group list --tag project=brightly-llm`; the empty workload resource group stays until
  you destroy `azure/bootstrap`. Key Vault is soft-deleted for 90 days (purge protection is on, so its
  name stays taken).
- **Google Cloud:** `gcloud compute instances list`, `gcloud compute forwarding-rules list`; the KMS key
  version is scheduled for destruction, never deleted at once.
- **All:** the budget shows spend stopped the next day.

## Common mistakes

- **`terraform destroy` with Services of type LoadBalancer still in the cluster.** The cloud's load
  balancer keeps the subnets busy and the destroy fails half way.
- **Leaving a GPU node because "it scales to zero".** It does, once nothing runs on it. Check.
- **A canary without written rules.** Then the decision to roll back becomes a debate during an incident.

## Best-practice checklist

- [ ] Readiness review signed, with the three gates green
- [ ] Canary steps and rollback rules written before the release
- [ ] Runbooks for every paging alert; rollback tested
- [ ] Teardown run and verified at the end of every lab day
