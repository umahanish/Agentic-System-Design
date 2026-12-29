# Phase 1: Day 0 Landing Zone, Networking & Encryption

[Build guide](../README.md) · Next: [Phase 2](../phase-2-phi-data-stores/README.md) · Code: **A** [`terraform/main.tf`](terraform/main.tf) (Phase 1 section)

Day 0 is everything that must exist before the first byte of patient data: where projects live, how
traffic moves, and whose keys encrypt it. Getting it wrong later means migrating PHI, so it comes first.

## Step 1: Create dedicated folder and project hierarchy

```mermaid
flowchart TB
    ORG["Organization"] --> F["Folder: hc-doha-healthcare-prod<br/>org policies apply here"]
    F --> NET["hc-doha-p-net<br/>Shared VPC host, NAT, DNS, PSC, VPN"]
    F --> SEC["hc-doha-p-sec<br/>KMS keys, Secret Manager, DLP, audit vault"]
    F --> PHI["hc-doha-p-phi<br/>FHIR, Cloud SQL, Redis, buckets"]
    F --> APP["hc-doha-p-apps<br/>GKE, Artifact Registry, Pub/Sub, Gemini calls"]
```

Four projects, one folder. Why split:

- **PHI lives in one project.** IAM on that project is the shortest list in the organization, and its
  audit log is the one investigators read first.
- **Keys live apart from data.** Whoever can read the database cannot also disable or rotate its key.
- **Networking is shared.** One team owns the VPC; app and data projects attach to it as service projects.

Organization policies on the folder (`google_org_policy_policy`) make the rules hold even when someone
uses the console: no service account keys, no public IPs on Cloud SQL or VMs, no public buckets,
uniform bucket access, no default networks, and resources only in `me-central1`
(`gcp.resourceLocations`). Global resources such as IAM and Cloud Armor policies are not regional, so the
location policy does not block them.

## Step 2: Provision 3-tier Shared VPC and Private Service Connect

| Tier | Subnet | CIDR | What is in it | Internet |
|---|---|---|---|---|
| 1. Edge | `edge`, `proxy-only` | 10.10.0.0/24, 10.10.1.0/24 | Apigee PSC endpoint, internal load balancer proxies | Inbound only through the global load balancer |
| 2. App | `app` (+ pods, services) | 10.20.0.0/20 | GKE nodes and pods | Outbound through Cloud NAT, closed by default |
| 3. PHI data | `phi-data` | 10.30.0.0/24 | Reserved for any data-tier VM; managed stores use PSA below | None: no NAT, deny-all egress |
| Private Service Access | (peering range) | 10.40.0.0/16 | Cloud SQL and Memorystore private IPs | None |
| Private Service Connect | endpoint | 10.50.0.1 | `*.googleapis.com` through the `vpc-sc` bundle | None: Google's network only |

Things to point out in class:

- **Deny first.** Two firewall rules at priority 65534 deny all ingress and all egress. Every path that
  works is a rule you can read: health checks, internal tiers, Google APIs through PSC.
- **NAT exists but is closed.** The deny-all egress rule also blocks the internet for the app tier. To
  call an approved outside API (a payer, a pharmacy), add one egress rule for its address range.
- **Google APIs through Private Service Connect.** A DNS response policy answers `*.googleapis.com`
  and `restricted.googleapis.com` with 10.50.0.1 inside the VPC. Pods reach Gemini, FHIR and KMS without
  leaving Google's network, and only APIs that VPC Service Controls protects are served.
- **The hospital EHR** connects over HA VPN (created only when you set `ehr_vpn_peer_ips`) or, for
  production volumes, Dedicated or Partner Interconnect. The router advertises the app tier only, so
  the EHR network never learns a route to the PHI tier.

## Step 3: Configure customer-managed encryption keys (CMEK) and VPC Service Controls

**Keys.** One key ring in `me-central1`, one key per service (`healthcare`, `sql`, `redis`, `storage`,
`pubsub`, `gke`, `disks`, `artifacts`, `secrets`, `logging`), rotated every 90 days, with
`prevent_destroy`. Each Google service's own service agent gets `cryptoKeyEncrypterDecrypter` on its key
only. To cut off a store in an incident, disable its key version: the data becomes unreadable without
touching the database. Set `key_protection_level = "HSM"` where Cloud HSM is offered in the region.

**Perimeter.** VPC Service Controls draws a line around the four projects for the services in
`restricted_services`. Inside, normal IAM applies. Across the line, every call is refused, even with valid
credentials: a stolen token cannot copy the FHIR store to an attacker's project. Non-production starts
with the **dry-run** spec (`use_explicit_dry_run_spec = true`), which only logs violations; read them for
a week, fix the legitimate ones with ingress or egress rules, then enforce.

**De-identification template.** A Sensitive Data Protection (Cloud DLP) inspect template lists what the
orchestrator replaces with tokens: names, phone numbers, emails, dates of birth, addresses, passports,
plus two custom types for the Qatar ID (11 digits) and the hospital MRN.

## Apply it (only if you want a live environment)

```bash
cd 01-healthcare/gcp-agentic-platform/phase-1-landing-zone/terraform
cp terraform.tfvars.example terraform.tfvars     # your org, billing account and access policy
cp backend.hcl.example backend.hcl                # a CMEK, versioned state bucket in me-central1
terraform init -backend-config=backend.hcl
terraform plan -out plan.tfplan
terraform apply plan.tfplan
```

You need Organization Admin, Folder Creator, Project Creator, Billing User and Access Context Manager
Admin. If an apply fails at a key grant with "service account does not exist", that service's Google-managed
agent has not been created yet: run `gcloud beta services identity create --service=SERVICE --project=PROJECT`
(for example `healthcare.googleapis.com` in the `-phi` project) and apply again. Apply from a pipeline with Workload Identity Federation, not from a laptop with a key.
The same root creates the Phase 2 data stores and the Phase 3 cluster, so a first apply takes about
30 to 40 minutes and starts billing. Teardown: set `environment = "nonprod"` (deletion protection off),
then `terraform destroy`; KMS keys are never destroyed, only scheduled for destruction after you remove
`prevent_destroy` on purpose.

## Check it offline

```bash
terraform init -backend=false && terraform validate     # no account needed, downloads the provider
python ../../run_all_checks.py                           # the security rules on main.tf, and more
```

## Quiz

1. Why is the key ring in a different project from the FHIR store?
2. A developer with `roles/healthcare.fhirResourceReader` on the FHIR store runs an export to a bucket in
   their own project. What stops it?
3. The app tier has Cloud NAT. Why can a pod still not reach the internet?
4. What does `delete_default_routes_on_create = true` change, and what would break without the PSC endpoint?
