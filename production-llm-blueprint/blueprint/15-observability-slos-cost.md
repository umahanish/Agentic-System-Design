# Step 15: Observability, SLOs and cost

[Blueprint](../README.md) · previous: [14 Scaling](14-scaling-to-1m-users.md) · next: [16 Go-live and teardown](16-go-live-and-teardown.md)

**Goal:** know, from data, whether customers are getting good answers fast enough, what each
conversation costs, and which version of what produced any answer.

## What to measure

| Signal | Example SLI | Where it comes from |
|---|---|---|
| Availability | Share of turns that return a non-error answer | Agent `/metrics`, gateway |
| Latency | p95 time to a complete answer under 8 s (banking SLO); time to first token for streaming | Agent, vLLM `/metrics` |
| Quality | Golden suite pass rate weekly; thumbs down rate; escalations to a person | Evals, the app |
| Safety | Guardrail block rate per guardrail version; PII found in answers (must be zero) | Guardrail logs, output guard |
| Saturation | Turns in flight per pod; vLLM requests waiting; GPU memory used | Prometheus (step 06) |
| Cost | Tokens and dollars per conversation, per tier and per model; GPU hours | Usage fields in model responses, cloud billing |

Every turn's trace and audit record carries: the model id, the prompt version, the guardrail id and
version, the model bundle version from the registry (step 11) and the tools called. When a customer
complains, you can find the exact versions that answered.

## SLOs and alerts

Write each SLO with a number and a window (the [SLO template](../../problem-to-production/templates/slo.md)),
then alert on **burn rate**: how fast the error budget is being used, over a short and a long window
together. That pages a person for real incidents and stays quiet for a single slow request
([Problem to Production stage 7](../../problem-to-production/stages/07-production-readiness.md) has the
lab). The repo's example rules are in `deploy/k8s/addons/alerts.yaml`.

| | AWS | Azure | Google Cloud |
|---|---|---|---|
| Logs | CloudWatch Logs | Log Analytics (the AKS root sends Container Insights there) | Cloud Logging (GKE sends system, workload and API server logs) |
| Metrics | Prometheus in the cluster, or Amazon Managed Service for Prometheus | Prometheus in the cluster, or Azure Monitor managed Prometheus | Managed Service for Prometheus (on in the GKE root) |
| Traces | OpenTelemetry to X-Ray or your backend | OpenTelemetry to Application Insights | OpenTelemetry to Cloud Trace |
| Cost | Cost Explorer by tag | Cost Management by tag | Billing reports by label; GKE cost allocation (on in the root) |

Tag or label everything with project, environment and owner (the Terraform does), so cost reports can
split the bill by team and by tier.

**Audit trail for the model files.** The models bucket writes access logs somewhere its own users cannot
change: on AWS a separate bucket (`terraform/aws/logging.tf`), on Google Cloud the project's log bucket
that the bootstrap made (step 03), and on Azure the storage account's diagnostic setting sends them to
Log Analytics (`terraform/azure/data.tf`). They show which identity read or replaced which weights, and
when. If a model ever behaves strangely, that is how you prove which file was served. The bucket logs
are kept for a year, then deleted; Log Analytics keeps them as long as the workspace's retention.

## Do it

1. Build one dashboard per tier: gateway, agent, vLLM, managed model, guardrails, cost.
2. Set the SLOs and burn-rate alerts; route pages to the on-call person, and tickets for slow burns.
3. Record tokens and dollars per conversation from the model responses' usage fields; compare with the
   business case (Problem to Production stage 2).
4. Never log full prompts or answers with personal data. Log ids, versions, token counts and redacted text.

## Check it worked

- During the load test, the dashboards show the HPA and KEDA reacting, and no alert fires below the SLO.
- You can open one turn's trace and read which model, prompt, guardrail and bundle versions answered it.
- The cost dashboard shows dollars per conversation within the business case's range.

## Common mistakes

- **Averages.** A p50 that looks fine hides the 5% of customers who wait 30 seconds.
- **Alerts on every error.** Burn rate alerts on what threatens the SLO.
- **Logging prompts in full.** Logs become the biggest store of customer data you own.

## Best-practice checklist

- [ ] SLIs for availability, latency, quality, safety, saturation and cost
- [ ] SLOs with numbers and windows; burn-rate alerts
- [ ] Every turn traced with all the versions that shaped it
- [ ] Cost per conversation tracked and compared with the business case
- [ ] No personal data in logs
