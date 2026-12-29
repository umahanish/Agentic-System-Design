# Phase 2: Managed PHI Data Stores & Interoperability Layer

[Build guide](../README.md) · Previous: [Phase 1](../phase-1-landing-zone/README.md) · Next: [Phase 3](../phase-3-gke-agent-runtime/README.md) · Code: **A** [`main.tf`](../phase-1-landing-zone/terraform/main.tf) (Phase 2 section)

Four stores, four jobs. Each one is the right tool for one kind of data, and keeping them apart is
what lets each have its own key, its own retention and its own short list of readers.

| Store | Holds | Lifetime | Who reads it |
|---|---|---|---|
| Cloud Healthcare API FHIR R4 | The clinical record: patients, appointments, slots | Years (system of record) | Only the MCP FHIR server |
| Cloud SQL for PostgreSQL | Agent state: conversations, tasks, prior-auth case status, long-term memory | Months, by policy | The orchestrator, signing in as itself |
| Memorystore for Redis | Session state and the de-identification token map | 15 minutes | The orchestrator |
| Cloud Storage | DICOM images and clinical documents | Years, cheaper classes over time | The MCP server (documents), imaging systems |

All four sit in the `-phi` project, inside the VPC Service Controls perimeter, encrypted with their
own CMEK key, with no public IP.

## Step 1: Cloud Healthcare API (FHIR R4 store)

`google_healthcare_dataset.clinical` (in `me-central1`, CMEK) holds `google_healthcare_fhir_store.r4`:

- **R4**, the FHIR version Epic, Cerner and most national exchanges speak.
- `enable_update_create = false`: clients cannot choose resource ids, so nobody can create
  `Patient/someone-elses-id` by guessing.
- Referential integrity and resource versioning on: every change keeps the previous version, which is
  your record of who changed what.
- **Change notifications to Pub/Sub** (`fhir-changes`, CMEK, stored only in `me-central1`). Phase 6 uses
  them to replay changes into a recovery store; analytics can use them too.

Only `mcp-fhir@...` has `roles/healthcare.fhirResourceEditor`, and only on this store. The orchestrator
has no FHIR role at all: if its pod is compromised, the attacker still has to go through the MCP
server's scope checks.

Loading test data: generate synthetic patients with Synthea (FHIR R4 bundles), then
`gcloud healthcare fhir-stores import gcs ...` from a bucket in the same project. Never load real records
into a non-production store.

## Step 2: Cloud SQL for PostgreSQL (agent long-term memory and transactional state)

`google_sql_database_instance.primary`:

- **Regional HA** (`availability_type = "REGIONAL"`): a synchronous standby in a second zone, automatic
  failover in about a minute, no data loss.
- **Two read replicas** in `me-central1-b` and `-c`, as in the diagram, for memory recall and reporting.
- **No public IP** (`ipv4_enabled = false`), Private Service Access only, and
  `ssl_mode = TRUSTED_CLIENT_CERTIFICATE_REQUIRED`. Pods connect with the Cloud SQL Python Connector or
  Auth Proxy, which handle the certificates.
- **IAM database authentication**: the orchestrator signs in as its Google service account
  (`google_sql_user.orchestrator`), so there is no database password to store or leak.
- **pgaudit** logs DDL, role changes and writes; connections and disconnections are logged.
- **Backups and point-in-time recovery**: daily backups kept 30 times, 7 days of transaction logs, all in
  `me-central1`. This is your recovery inside Qatar (Phase 6).

What goes in it, and what does not: conversation summaries keyed by session and patient reference,
task state (a prior authorization waiting on the payer), and the agent's long-term memory of a patient's
preferences. **Not** a copy of the chart: clinical facts are read from FHIR when needed, so there is one
source of truth and one place to answer a deletion request.

## Step 3: Memorystore for Redis (ephemeral session and DLP token map)

`google_redis_instance.session`: Standard HA (primary and replicas in different zones), Redis 7.2,
AUTH on, TLS (`SERVER_AUTHENTICATION`, port 6378), CMEK, Private Service Access.

Its main job is the **token map**: when the orchestrator replaces "Layla Haddad" with `[NAME_1]`, the pair
is stored under the session id with a 15-minute TTL. Design choices worth discussing:

- **Persistence off.** If Redis restarts, in-flight sessions lose their tokens and the person is asked to
  start again. That is the right trade: a token map that survives on disk is a re-identification key
  sitting next to the data.
- `maxmemory-policy = volatile-ttl`: under memory pressure, the entries closest to expiry go first.
- The AUTH string is written to a **regional Secret Manager secret** with CMEK, which the GKE Secret
  Manager add-on mounts as a file. It also sits in Terraform state, which is why the state bucket must be
  CMEK-encrypted and readable only by the pipeline.

## Step 4: Cloud Storage (DICOM imaging and clinical documents)

Two buckets, `-dicom` and `-docs`, each with:

- uniform bucket-level access and public access prevention (the org policy enforces both too),
- CMEK, object versioning and a 30-day soft delete, so a deleted or overwritten scan can be recovered,
- access logs to a separate `-access-logs` bucket,
- lifecycle: Nearline after 90 days, Archive after a year (imaging is read often in the first weeks).

If your radiology systems speak DICOMweb, add a **Healthcare API DICOM store** in the same dataset and
keep the bucket for bulk archive; the guide uses buckets because that is what the diagram shows.

## Check it offline

`python ../run_all_checks.py` includes rules that read `main.tf` and fail if a Cloud SQL instance has a
public IP or no CMEK key, if Redis is missing AUTH or TLS, or if a bucket is missing CMEK, versioning or
public access prevention.

## Quiz

1. Why does the orchestrator have no FHIR role, when it is the one that needs patient data?
2. Redis restarts during the Sunday rush. What does a patient notice, and why is that acceptable?
3. A patient asks the hospital to delete their chatbot history under PDPPL. Which stores do you touch?
4. Where would a copy of the chart in Cloud SQL cause trouble later?
