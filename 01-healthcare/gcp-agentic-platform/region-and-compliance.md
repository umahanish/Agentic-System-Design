# Region and Compliance: What Doha, HIPAA and PDPPL Mean for This Build

[Back to the build guide](README.md)

This page is teaching material, not legal advice. Before real patient data goes anywhere near this
platform, the hospital's privacy officer and lawyers decide what applies.

## 1. The region: me-central1 is Doha

Google Cloud's `me-central1` region is in Doha, Qatar, with three zones (`me-central1-a`, `-b`, `-c`).
It opened in 2023. It is the only Google Cloud region in Qatar; the nearest others are Dammam
(`me-central2`, Saudi Arabia) and Tel Aviv (`me-west1`).

What I checked on Google's own pages on December 29, 2026:

| Service the diagram uses | In me-central1? | What the guide does |
|---|---|---|
| Cloud Healthcare API (FHIR) | Yes, listed on the regions page | FHIR R4 store in Doha |
| Memorystore for Redis | Yes, three zones | Standard HA instance |
| Vector search in Gemini, custom training, online and batch prediction | Yes, on the Gemini platform (formerly Vertex AI) locations page | Clinical knowledge base in Doha |
| Gemini models (Gemini 4 Argon, 3.8 Flash, 3.5 Flash-Lite and others) | Listed for the Middle East group that includes Doha | Regional endpoint `me-central1`, never `global` |
| Agent runtime (managed agent hosting) | Not listed for me-central1 | Orchestrator on GKE instead |
| Gemini platform evaluation service | Not shown for me-central1 on the page I read | Cloud Build sends only fictional test prompts; check before you rely on it |
| Apigee runtime and analytics | Yes, both, on the Apigee locations page; also a Qatar data residency jurisdiction (`qa`, control plane in me-central1) | Apigee with data residency in Qatar (Phase 4, `apigee.tf`) |
| GKE, Cloud SQL, Cloud KMS, Cloud Storage, Pub/Sub, Secret Manager, Cloud NAT, Cloud Build, Cloud Deploy | Not checked page by page | Core services; `terraform plan` refuses a resource the region does not offer |

The org policy in Phase 1 (`gcp.resourceLocations`) blocks resources outside `me-central1` for every
project in the folder, so a mistake in a later phase fails loudly instead of quietly storing data abroad.

**Where the model runs matters as much as where the data is stored.** A `global` model endpoint can
process a prompt in any country. The orchestrator uses the `me-central1` regional endpoint, and the
prompts it sends carry tokens, not identifiers.

## 2. HIPAA

HIPAA is a United States law. It applies to US "covered entities" (health plans, health care
clearinghouses and providers that bill electronically) and to their "business associates". A hospital
in Doha treating patients in Qatar is usually not a HIPAA covered entity. It can still matter when:

- the hospital is part of, or works for, a US health system, insurer or research sponsor, or
- it handles records of US patients on behalf of a covered entity.

Even where it does not apply, HIPAA's Security Rule is a widely used checklist, and this build follows
it as a design benchmark: access control, audit controls, integrity, transmission security, encryption,
minimum necessary. Google Cloud offers a Business Associate Agreement (BAA) that covers a listed set of
services; for a HIPAA workload you sign it and use only covered services, configured as this guide does.
**No architecture is "HIPAA compliant" by itself**: compliance is the organization's policies, risk
analysis, training and contracts, plus a platform like this one.

## 3. Qatar's Personal Data Privacy Protection Law (PDPPL, Law No. 13 of 2016)

This is the law that applies to a Doha hospital's patient data. The points that shape this build:

- **Health data is "personal data of a special nature"** (Article 16, which also covers ethnic origin,
  children, religious beliefs, marital relations and criminal offences). Processing it needs **prior
  permission from the competent authority**. Practitioner guides in 2026 name the National Cyber
  Security Agency as the body that administers the law, and also mention the Compliance and Data
  Protection Department at the Ministry of Communications and Information Technology; confirm with your
  legal team which body grants the permission for your organization.
- **Transfers abroad** (Article 15): the law says a controller may not restrict the flow of personal data
  outside Qatar unless the processing breaks the law or may cause serious damage. That is not a licence
  to send health data abroad: special-nature data still needs its permission, and health-sector rules
  from the Ministry of Public Health and the national cloud and data classification policies can require
  in-country storage. This is why `dr_region` is empty by default and Phase 6 starts with in-country
  recovery.
- **Data subjects' rights**: access, correction and deletion requests need a way to find every record for
  a person. The FHIR store is the system of record; the agent's own state in Cloud SQL must be keyed so it
  can be found and removed too.
- **Breaches**: serious breaches are reported to the regulator and, where there is significant risk, to
  the people affected. The audit vault (Phase 5) is how you find out what was touched.

## 4. What "de-identified" means here

The orchestrator replaces direct identifiers with tokens before the model sees a prompt. Clinical
content (a condition, an allergy) still goes to the model, because the task needs it. That is
**pseudonymisation**, not anonymisation: the data is still personal data under PDPPL and still PHI under
HIPAA, so the model call must stay in-region, under contract, and inside the perimeter. Tokenisation
reduces what a leak exposes; it does not take the data out of scope.

## 5. What this build does for each requirement

| Requirement | Where |
|---|---|
| Data stays in Qatar | Org policy `gcp.resourceLocations`, regional model endpoint, `dr_region` off by default (Phase 1, 6) |
| Encryption with the hospital's own keys | One CMEK key per service, 90-day rotation (Phase 1) |
| No path out for PHI | VPC Service Controls perimeter, Private Service Connect, no public IPs, deny-all egress (Phase 1) |
| Minimum necessary | MCP tools return only the fields a task needs; patient tokens read only their own record (Phase 3) |
| Least privilege | One Google identity per workload; only the MCP server can read FHIR (Phase 1, 3) |
| Audit controls | Data Access audit logs for every PHI service, locked log bucket in Doha (Phase 5) |
| No PHI in telemetry | De-identified logs in the orchestrator, OTel collector scrub and backstop (Phase 3, 5) |
| Clinical safety | Red-flag escalation before the model, no diagnosis or dosing, release gate (Phase 3, 4) |
| Recovery | Zonal HA, backups and PITR, DR runbook with drills (Phase 2, 6) |
