# Phase 5: PHI-Safe Observability & Audit Logging

[Build guide](../README.md) · Previous: [Phase 4](../phase-4-edge-autoscaling-cicd/README.md) · Next: [Phase 6](../phase-6-disaster-recovery/README.md)

Code: **I** [`otel-collector-config.yaml`](otel-collector-config.yaml) · [`terraform/audit-vault.tf`](terraform/audit-vault.tf) · [`terraform/slo-alerts.tf`](terraform/slo-alerts.tf)

Telemetry is where PHI leaks most often, because nobody reviews it like a database: a prompt copied
into a span attribute by a tracing library, a FHIR URL with a patient id in it, an exception message
with a phone number. This phase makes telemetry safe to keep, and the audit trail impossible to lose.

## Step 1: OpenTelemetry Collector redaction pipeline

Every trace, log and metric passes through the collector in the `observability` namespace before it
leaves the cluster. [`otel-collector-config.yaml`](otel-collector-config.yaml) applies four layers:

| Order | Processor | What it does |
|---|---|---|
| 1 | `attributes/drop-phi` | Deletes fields that carry content: `gen_ai.prompt`, `gen_ai.completion`, `gen_ai.input.messages`, `gen_ai.output.messages`, request and response bodies, SQL text, client address. Hashes user and patient ids |
| 2 | `transform/scrub-phi` | Rewrites what stays: `Patient/123` becomes `Patient/{id}` in span names and URLs; Qatar IDs, MRNs, phones, emails, patient ids and dates become placeholders in log bodies and exception messages |
| 3 | `redaction/backstop` | Masks any span attribute value that still matches an identifier pattern, and reports how many it masked |
| 4 | `batch` | Then export to Cloud Trace, Cloud Logging and Managed Service for Prometheus in `me-central1` |

`memory_limiter` comes first so a traffic spike cannot crash the collector, and `filter/noise` drops
health-check and scrape spans. The orchestrator already logs only tokens and outcomes, never message
text; the collector is the second wall, for libraries and mistakes you did not plan for.

The config passes `otelcol-contrib validate` with OpenTelemetry Collector Contrib 0.148.0. Pin the
collector image to the version you validated, run it with its own Workload Identity
(`roles/cloudtrace.agent`, `roles/logging.logWriter`, `roles/monitoring.metricWriter`), and set
`MY_POD_IP` from the pod's `status.podIP`.

## Step 2: Immutable compliance audit vault

"Who read this patient's record, and when?" is the first question in every privacy investigation.
[`audit-vault.tf`](terraform/audit-vault.tf) makes sure the answer exists:

- **Data Access audit logs on** (they are off by default) for the Healthcare API, Cloud SQL, Storage,
  Redis, the Gemini platform, DLP, Secret Manager and KMS, on the whole folder.
- **A folder-level sink** sends every audit log from every project in the folder, including projects
  created later, to one log bucket in the `-sec` project.
- **The bucket** is in `me-central1`, encrypted with the `logging` CMEK key, keeps entries for
  `retention_days` (default 2,190 days, six years; agree the number with legal), and is **locked**
  when `lock_vault = true`. A locked bucket cannot have its retention shortened or be deleted by
  anyone, including you. Leave it `false` in a training project.
- **Auditors read through a log view**, with an IAM condition that limits them to that view. Nobody
  has write or delete rights on the bucket.

Turn on Security Command Center at the organization too: it reads the same audit logs and flags
public buckets, open firewall rules and unusual IAM grants.

### PHI incident steps (linked from the PHI leak alert)

1. Do not delete anything. Note the alert time and the session ids in the orchestrator log line.
2. In the audit vault, query the sessions' service account calls to the FHIR store and the Gemini platform
   for the 30 minutes around the alert.
3. If PHI reached a log or trace, restrict that log bucket's access and ask Google support about
   purging; the audit vault itself is locked and stays as evidence.
4. Tell the privacy officer the same day. They decide on regulator and patient notification under PDPPL.
5. Add the leaked pattern to the orchestrator's rules, the DLP template and the collector, plus a test
   case in the clinical safety suite, so the same leak fails the build next time.

## Step 3: On-call SLO alert policies (Cloud Monitoring)

[`slo-alerts.tf`](terraform/slo-alerts.tf) pages a person only for what a person must fix now:

| Alert | Fires when | Severity |
|---|---|---|
| PHI redaction failure | Any `agent_phi_redaction_failures_total` increase in 5 minutes | Critical: privacy incident |
| Error budget fast burn | Tool error ratio above 14.4 times the budget over both 1 hour and 5 minutes (99.5% SLO) | Error |
| Orchestrator saturated | More than 10 in-flight chats per pod for 10 minutes | Warning |
| Guardrail spike | Blocks three times last week's rate for 5 minutes (likely an attack) | Warning |
| Task backlog | Oldest Pub/Sub task older than 15 minutes | Warning |
| Cloud SQL replica lag | Lag above 300 seconds (the Phase 6 recovery point) | Error |

The burn-rate pair is the standard multi-window pattern: the 1-hour window means the problem is real,
the 5-minute window means it is still happening, so the alert clears soon after the fix. Each alert's
documentation names its first step.

## Check it

```bash
python ../run_all_checks.py                                   # includes the collector pipeline rules
MY_POD_IP=127.0.0.1 otelcol-contrib validate --config=otel-collector-config.yaml
cd terraform && terraform init -backend=false && terraform validate
```

## Quiz

1. A tracing library starts recording `gen_ai.input.messages`. Which processor removes it, and what
   would catch it if that processor were misconfigured?
2. Why is the audit vault in the `-sec` project and not in `-phi`?
3. What is the risk of setting `lock_vault = true` in a training project?
4. Why two windows (1 hour and 5 minutes) in the burn-rate alert?
