# Lab 8 (optional): Plan, Apply and Tear Down in Your Own Sandbox Project

[Back to the labs](../LAB.md) · [Build guide](../README.md)

Labs 1 to 7 run offline. This one runs against real Google Cloud, so students see `terraform plan`
read a live project, a CMEK-encrypted FHIR store appear in Doha, and the MCP server read fictional
patients from it. It is **optional**: skip it and nothing else in the course breaks.

## Read this first

- **It costs money.** The lab creates one Cloud KMS key, one Cloud Healthcare API dataset and one FHIR
  store. There is no VM, cluster, database or load balancer, so with the fictional data and the same-day
  teardown the bill is small. But it is not zero, and Gemini calls (step 7) are billed per token. Set a
  **budget alert of 5 US dollars** on the project before you start (Billing, Budgets and alerts).
- **Use a sandbox project you own.** A free-trial project or a training project is fine. Never a
  project at work, and never one that holds real patient data.
- **Synthetic data only.** Load only `phase-3-gke-agent-runtime/data/synthetic_fhir.json`. Everything in
  it is made up.
- **Tear down the same day** (step 9). A forgotten lab is how training budgets disappear.
- The full Phase 1 Terraform needs a Google Cloud **organization** (folders, org policies, VPC Service
  Controls). Most students do not have one, so Path A below uses a small slice that runs in one project.
  Path B is for students whose company gives them an organization sandbox: **plan only**.

## Path A: one sandbox project (everyone)

### 1. Tools

Install the Google Cloud CLI, Terraform 1.17.3 and Python 3.10 or later. Then, in this folder's parent:

```bash
cd 01-healthcare/gcp-agentic-platform
python -m pip install google-auth==2.63.7 requests==2.34.2
```

### 2. Sign in (no key files)

```bash
gcloud auth login
gcloud auth application-default login          # Terraform and the Python scripts use these credentials
gcloud config set project YOUR_SANDBOX_PROJECT
```

### 3. Turn on the APIs and create the Healthcare API service agent

```bash
gcloud services enable healthcare.googleapis.com cloudkms.googleapis.com
gcloud beta services identity create --service=healthcare.googleapis.com
```

The second command creates the Google-managed identity that encrypts the dataset with your key. Without
it, `terraform apply` fails at the key grant with "service account does not exist". The same applies to
Phase 1 for each service agent.

### 4. Init, validate and plan

```bash
cd live-lab/terraform
terraform init
terraform validate
terraform plan -var project_id=YOUR_SANDBOX_PROJECT -out lab.tfplan
```

Read the plan before you apply it. You should see **7 to add**: two API services, a key ring, a key, the
key grant, the dataset and the FHIR store, and nothing to change or destroy. Questions for the group:

1. Which resource would cost the most if you left it running for a month?
2. Where does the plan show that the dataset is encrypted with your key, and in which region?
3. Why does `enable_update_create = true` here, when Phase 1 sets it to false?

### 5. Apply

```bash
terraform apply lab.tfplan
```

About two minutes. Then look at it in the console: Healthcare, Browser, your dataset in `me-central1`,
and Security, Key Management, the `fhir` key with its 90-day rotation.

### 6. Load the fictional patients

```bash
cd ../../phase-3-gke-agent-runtime
python load_synthetic_fhir.py --dry-run                                   # read what will be sent
python load_synthetic_fhir.py --fhir-store "$(cd ../live-lab/terraform && terraform output -raw fhir_store)"
```

In PowerShell, set the store name first:
`$env:FHIR_STORE = (terraform -chdir=../live-lab/terraform output -raw fhir_store)` and pass
`--fhir-store $env:FHIR_STORE`.

### 7. Run the MCP tools and the orchestrator against the real store

```bash
export FHIR_STORE="$(cd ../live-lab/terraform && terraform output -raw fhir_store)"
python mcp_fhir_server.py --demo           # the same four tools, now reading Patient, Condition,
                                           # AllergyIntolerance and Slot resources from the FHIR store
python agent_orchestrator.py --demo        # mock model, real FHIR store
```

Optional, with Gemini on the `me-central1` regional endpoint (enable `aiplatform.googleapis.com`,
`pip install google-genai==3.12.0`):

```bash
MODEL_BACKEND=gemini GOOGLE_CLOUD_PROJECT=YOUR_SANDBOX_PROJECT python agent_orchestrator.py \
  "What allergies does pt-1001 have?"
```

Look at `model_saw` in the output: Gemini got `[PATIENT_ID_1]`, not `pt-1001`.

### 8. Look at what Google recorded

Console, Logging, Logs Explorer, with the query `protoPayload.serviceName="healthcare.googleapis.com"`.
Admin Activity entries show who created the dataset. Reads of patient records appear only after you
turn on **Data Access audit logs** for the Healthcare API (IAM, Audit Logs), which is exactly what Phase 5
does for the whole folder. Turn them on, run step 7 again, and find your own reads.

### 9. Tear down (do not skip)

```bash
cd ../live-lab/terraform
terraform destroy -var project_id=YOUR_SANDBOX_PROJECT
gcloud healthcare datasets list --location=me-central1          # should list nothing from the lab
```

What remains, and why:

- **The key ring** stays forever: Cloud KMS never deletes key rings or keys. That is why `run_id` exists;
  use `-var run_id=2` for a second run.
- **The key version** is scheduled for destruction after one day, then destroyed.
- The two APIs stay enabled (`disable_on_destroy = false`), which costs nothing.

Delete `terraform.tfstate` and `lab.tfplan`, and check Billing the next day. If the sandbox project was
only for this lab, shutting the whole project down is the most complete teardown.

## Path B: plan the full landing zone (organization sandbox only)

If your company gives you an organization sandbox with Organization Admin, Folder Creator, Project
Creator, Billing User and Access Context Manager Admin:

```bash
cd ../phase-1-landing-zone/terraform
cp terraform.tfvars.example terraform.tfvars     # your org id, billing account, access policy
terraform init -backend=false
terraform plan
```

**Plan only. Do not apply in a class.** The plan creates four projects, a regional GKE cluster, Cloud SQL
Enterprise Plus with two replicas, Memorystore HA and more: real monthly costs. Read the plan instead:
count the resources per phase, find the org policies, and find every `ipv4_enabled`, `encryption_key_name`
and `deletion_protection`. If `terraform init -backend=false` was used, there is no remote state, so
nothing you do here can change a shared environment.
