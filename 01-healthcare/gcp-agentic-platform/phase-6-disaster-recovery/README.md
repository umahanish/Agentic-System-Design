# Phase 6: Complete Disaster Recovery & Failover Runbook

[Build guide](../README.md) · Previous: [Phase 5](../phase-5-observability-audit/README.md)

A runbook is written for the person who opens it at 3 a.m. with an outage in progress. Each section
says what happened, who decides, and the exact steps, in order.

## 1. Recovery targets

| Service | RTO (back in service) | RPO (data you may lose) | How |
|---|---|---|---|
| Patient chat and scheduling | 30 minutes | 0 for bookings (in FHIR) | Regional GKE, regional HA Cloud SQL, HA Redis |
| Clinician copilot | 1 hour | 5 minutes of agent state | Cloud SQL HA in region; PITR; DR replica if approved |
| FHIR record (system of record) | 4 hours | 5 minutes | In-region durability; change notifications replayed into the recovery store |
| Imaging and documents | 8 hours | 0 (versioned, soft delete) | Bucket versioning; cross-region copy only if approved |
| Session token map (Redis) | 15 minutes | All of it, by design | Sessions restart; nothing to restore |

The diagram's target, **RPO under 5 minutes**, holds for the database through replication (alert at
300 seconds of lag, Phase 5) and for FHIR through notification replay. It does not hold for Redis, on
purpose.

## 2. First: where can a copy of the data go?

**Qatar has one Google Cloud region (`me-central1`).** A "secondary DR region" on Google Cloud means
Dammam (`me-central2`, Saudi Arabia) or further, so health data would leave the country. Under PDPPL,
health data needs prior permission to process, and Ministry of Public Health and national cloud rules
can require it to stay in Qatar ([region-and-compliance.md](../region-and-compliance.md)). So there are two
designs, and legal chooses:

| Design | Protects against | Data leaves Qatar | Set in Terraform |
|---|---|---|---|
| **A. In-country (default)** | Zone failures (three zones), operator error, corruption, ransomware | No | `dr_region = ""` |
| **B. Cross-region warm standby** | The whole Doha region being unavailable | Yes, to the DR region | `dr_region`, `dr_kms_key`, and the region added to `gcp.resourceLocations` |

Design A also keeps an **offline copy in Qatar** outside Google Cloud: a scheduled FHIR bulk export and
Cloud SQL export, encrypted, sent over Interconnect to the hospital's own data centre. That copy is what
you restore from if the whole project is lost or locked.

## 3. Zone failure (one of me-central1-a, -b, -c)

Usually nothing to do. Confirm it recovered by itself:

1. `gcloud container clusters describe hc-doha-p-agents --region me-central1`: nodes in two zones are
   ready; KEDA has added pods in the healthy zones (the PodDisruptionBudget keeps two of each).
2. Cloud SQL console: the primary failed over to its standby zone (an event in the operations log).
   Read replicas in the failed zone are down; the orchestrator reads from the primary meanwhile.
3. Memorystore: the replica was promoted. Sessions that were mid-conversation restart.
4. Watch the error budget burn alert. If it stays firing for 15 minutes, escalate to section 4.

## 4. Region failure, design A (in-country only)

Google Cloud regional outages are rare and usually partial. Decide within 15 minutes whether to wait:

1. **Declare.** The incident lead posts the start time and the status page link in the incident
   channel. Switch the patient channels to the "call the clinic" message (Apigee maintenance flow,
   or the static page on Cloud CDN if Apigee is down too).
2. **Wait or restore.** If Google's status page gives a recovery time inside the RTO, wait. Otherwise
   restore from the in-country offline copy into the hospital's own systems for read-only chart access,
   and keep scheduling on the phone line.
3. **After recovery:** check Cloud SQL point-in-time recovery is still continuous, replay FHIR change
   notifications that queued during the outage, and reconcile bookings made by phone.

## 5. Region failure, design B (cross-region warm standby)

Prerequisites, checked monthly: the DR region has its own key ring (CMEK keys are regional), a
scaled-down GKE cluster created from the same Terraform with `region = var.dr_region`, a Cloud Deploy
target for it, the Cloud SQL cross-region replica (`google_sql_database_instance.dr_replica`), a FHIR
store fed continuously by a subscriber on `fhir-changes` (set `send_full_resource = true` on the
notification config for design B, so the subscriber does not need the Doha store to read each change), and the global load balancer with the DR Apigee backend
configured at zero traffic.

1. **Declare** (as section 4, step 1). Only the incident lead and the clinical safety officer together
   may start a failover, because it moves patient data and is hard to undo.
2. **Stop writes in Doha** if any part is still reachable: scale `agent-orchestrator` and `agent-worker` to
   zero, so two sides never write at once.
3. **Promote the database:**
   ```bash
   gcloud sql instances promote-replica hc-doha-p-agent-state-dr --project PROJECT_PHI
   ```
   Note the replica lag at promotion (Phase 5 dashboard): that is your real data loss.
4. **Bring up the agents:** release the last good image to the DR target
   (`gcloud deploy releases promote --to-target=dr ...`), scale the DR node pool, and wait for KEDA's
   minimum replicas.
5. **Switch traffic:** set the Doha backend to zero and the DR backend to full on the load balancer (or
   let health checks do it, if configured). Apigee in the DR region must already hold the same proxies.
6. **Check** with the offline safety suite against the DR endpoint and one fictional end-to-end booking,
   then reopen the patient channels.
7. **Tell people:** clinicians (some recent edits may be missing), the privacy officer (data now
   processed in the DR region), and patients if appointments were affected.

## 6. Data corruption or ransomware (any design)

The most likely disaster is not a region outage but a bad deploy, a bad migration or an attacker with
valid credentials.

- **Cloud SQL:** clone to a point before the damage
  (`gcloud sql instances clone hc-doha-p-agent-state hc-doha-p-agent-state-restore --point-in-time=...`),
  check it, then switch the orchestrator's connection name.
- **FHIR:** every resource keeps its history (`disable_resource_versioning = false`): read the previous
  version and restore it; for a bulk problem, import the last good bulk export into a new store.
- **Buckets:** restore object versions or soft-deleted objects (30 days).
- **Keys:** if an attacker may hold data, disabling a CMEK key version makes that store unreadable at
  once. Re-enabling it restores access. Destroying a version is permanent: never do it in an incident.
- Rotate the credentials involved and read the audit vault (Phase 5) before you reopen.

## 7. Failback

Run it as a planned change, in a quiet window, with the same approvals: rebuild the Doha database as a
replica of the DR primary, wait for lag under 60 seconds, stop writes, promote, switch traffic back,
and recreate the DR replica. Never fail back during the incident.

## 8. Drills

| Drill | How often | Pass when |
|---|---|---|
| Restore Cloud SQL to a point in time into a new instance | Monthly | Restored and queried inside 1 hour |
| Kill all orchestrator pods in one zone | Monthly | No error budget alert |
| Restore one FHIR resource from history, and one bucket object from soft delete | Quarterly | Done from this runbook alone |
| Full failover to DR (design B only) | Twice a year, in staging | RTO and RPO met, measured |
| Restore from the in-country offline copy (design A) | Twice a year | Charts readable inside the RTO |

Write down the real times after each drill and change the targets if they are not met.

## Quiz

1. Why is the default `dr_region` empty, when the diagram shows a DR region?
2. During a failover, why stop writes in Doha before promoting the replica?
3. A bad release corrupted agent state an hour ago. Which section do you use, and what do you not do?
4. Which recovery step loses data on purpose, and why is that acceptable?
