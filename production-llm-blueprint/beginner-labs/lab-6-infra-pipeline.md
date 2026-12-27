# Lab 6: The infrastructure pipeline for a Kubernetes cluster

[Beginner labs](README.md) · previous: [Lab 5 Pipelines](lab-5-pipelines.md) · next: [Lab 7 Deploy](lab-7-deploy-to-cloud.md)

**Goal:** a GitHub pipeline builds a Kubernetes cluster in **one** cloud of your choice (Google Cloud,
AWS or Azure) from Terraform code, and removes it again, with no cloud keys stored in GitHub.
**Time:** 60 to 90 minutes, plus 15 to 25 minutes while the cluster is built. **Cost:** a few US
dollars per class session **while the cluster exists**. Do part C of [lab 7](lab-7-deploy-to-cloud.md) the same day.

> [!WARNING]
> Before you start: set a **budget alert** in your cloud ([blueprint step 02](../blueprint/02-accounts-region-budget.md)),
> use a personal or training account (never a company production account), and pick **one** cloud.

## What gets built, and by what

The pipeline runs the blueprint's own Terraform in [`terraform/<cloud>`](../terraform/README.md): a
private network, a Kubernetes cluster (GKE, EKS or AKS) whose API only **your** IP address can reach,
a CPU node pool, a GPU pool that stays at **zero nodes** (the labs never use a GPU, so it costs nothing),
a container registry, keys and a budget. You do not write Terraform in this lab; you learn to **run** it
safely, which is the everyday job.

```mermaid
flowchart LR
    You[You, once, from your laptop] -->|terraform apply| B[bootstrap:<br/>state storage + two GitHub identities]
    PR[Pull request] -->|plan identity, read-only| Plan[terraform plan<br/>shown in the job summary]
    Run[Run workflow: apply or destroy] -->|you approve 'production'| Apply[apply identity<br/>terraform apply]
    Apply --> K8s[Kubernetes cluster]
```

Two ideas carry the whole lab:

- **Remote state.** Terraform's record of what it built lives in a cloud bucket, not on a laptop, so the
  pipeline and you always see the same truth.
- **OIDC sign-in.** GitHub proves to your cloud "this job is from your repository, in the `production`
  environment", and gets a key that expires within the hour. Nothing to leak. Details:
  [blueprint step 03](../blueprint/03-terraform-state-and-pipeline-sign-in.md).

## Steps

### Step 1. Install the tools for your cloud

| Tool | Windows | Mac | Linux |
|---|---|---|---|
| Terraform 1.10 or newer | `winget install Hashicorp.Terraform` | `brew install hashicorp/tap/terraform` | [developer.hashicorp.com/terraform/install](https://developer.hashicorp.com/terraform/install) |
| kubectl | `winget install Kubernetes.kubectl` | `brew install kubectl` | [kubernetes.io/docs/tasks/tools](https://kubernetes.io/docs/tasks/tools/) |
| Google Cloud: `gcloud` and its GKE plug-in | [cloud.google.com/sdk/docs/install](https://cloud.google.com/sdk/docs/install), then `gcloud components install gke-gcloud-auth-plugin` | same | same |
| AWS: `aws` CLI v2 | [docs.aws.amazon.com/cli](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) | same | same |
| Azure: `az` and `kubelogin` | `winget install Microsoft.AzureCLI`, then `az aks install-cli` | `brew install azure-cli`, then `az aks install-cli` | [learn.microsoft.com/cli/azure/install-azure-cli](https://learn.microsoft.com/cli/azure/install-azure-cli), then `az aks install-cli` |

Check: `terraform version` and `kubectl version --client` print versions.

### Step 2. Sign in from your laptop and find your IP address

```bash
gcloud auth login && gcloud auth application-default login     # Google Cloud
aws sso login          # AWS (or: aws configure)
az login               # Azure
```

Your public IP address (only this address may reach the cluster's API):

Windows (PowerShell): `(Invoke-RestMethod https://checkip.amazonaws.com).Trim()`

Mac/Linux: `curl -s https://checkip.amazonaws.com`

Write it down with `/32` at the end, for example `203.0.113.10/32`.

### Step 3. Run the bootstrap once, from your laptop

The bootstrap makes the state bucket and the two GitHub identities: **plan** (read-only, trusted for pull
requests) and **apply** (may change the cloud, trusted only for jobs in your `production` environment).
From the repository's top folder, replace the values in capitals:

Google Cloud:

```bash
cd production-llm-blueprint/terraform/gcp/bootstrap
terraform init
terraform apply -var project_id=YOUR-PROJECT-ID -var region=me-central1 -var github_repository=YOUR-USER/Agentic-System-Design
terraform output
```

AWS:

```bash
cd production-llm-blueprint/terraform/aws/bootstrap
terraform init
terraform apply -var region=me-central-1 -var github_repository=YOUR-USER/Agentic-System-Design
terraform output
```

Azure:

```bash
cd production-llm-blueprint/terraform/azure/bootstrap
terraform init
terraform apply -var subscription_id=YOUR-SUBSCRIPTION-ID -var location=qatarcentral -var github_repository=YOUR-USER/Agentic-System-Design
terraform output
```

Terraform shows its plan and asks `Enter a value:`. Read the list (buckets, identities, roles), type
`yes`. Expected: `Apply complete! Resources: ... added`, then the outputs. Keep this terminal open.
(On Windows, write each command on one line, as shown.)

### Step 4. Tell GitHub about your cloud

**4a. The protected environment.** Your fork > **Settings** > **Environments** > **New environment** >
name it exactly `production` > tick **Required reviewers** > add yourself > **Save protection rules**.
Now every apply waits until you press **Approve**.

**4b. Repository variables.** Your fork > **Settings** > **Secrets and variables** > **Actions** >
**Variables** tab > **New repository variable**, once for each line below. These are names and IDs,
not secrets, so they go in **Variables**.

| Variable | Value |
|---|---|
| `CLOUD` | `gcp`, `aws` or `azure` |
| Google Cloud: `GCP_WIF_PROVIDER`, `GCP_PLAN_SA`, `GCP_APPLY_SA` | From `terraform output github_settings` |
| AWS: `AWS_PLAN_ROLE_ARN`, `AWS_APPLY_ROLE_ARN`, `AWS_REGION` | From `terraform output plan_role_arn` and `apply_role_arn`; region `me-central-1` |
| Azure: `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_PLAN_CLIENT_ID`, `AZURE_APPLY_CLIENT_ID` | From `terraform output github_settings` |
| `TF_BACKEND_<CLOUD>` (for example `TF_BACKEND_GCP`) | The contents of your cloud's `backend.hcl` (below) |
| `TF_VARS_<CLOUD>` (for example `TF_VARS_GCP`) | The contents of your cloud's `terraform.tfvars` (below) |

**`TF_BACKEND_<CLOUD>`:** start from your cloud's [`backend.hcl.example`](../terraform/gcp/backend.hcl.example)
(also in `terraform/aws/` and `terraform/azure/`) and put in the state bucket name (Azure: storage
account) from the bootstrap output. For example, Google Cloud:

```hcl
bucket = "brightly-llm-tfstate-your-project-id"
prefix = "llm-blueprint/dev"
```

**`TF_VARS_<CLOUD>`:** start from your cloud's `terraform.tfvars.example` and change only these lines:

| Cloud | Lines to change |
|---|---|
| Google Cloud | `project_id`, `owner` (your name), `api_authorized_cidrs = ["YOUR-IP/32"]`, and `gpu_zones` to a zone of your region (the GPU pool stays at zero nodes) |
| AWS | `owner`, `api_public_cidrs = ["YOUR-IP/32"]`, `cluster_admin_arns` (your own IAM role or user ARN: `aws sts get-caller-identity`), `budget_email` |
| Azure | `subscription_id`, `owner`, `api_authorized_cidrs = ["YOUR-IP/32"]`, `admin_group_object_ids` (an Entra ID group you are in), `budget_email` |

Keep `environment = "dev"`: it keeps the GPU pool at zero, uses one NAT gateway and allows a clean destroy.

### Step 5. Add the pipeline to your fork

From the repository's top folder:

Windows (PowerShell):

```powershell
Copy-Item production-llm-blueprint\beginner-labs\pipelines\infra-k8s.yml .github\workflows\
git add .github/workflows/infra-k8s.yml
git commit -m "Add the infrastructure pipeline"
git push
```

Mac/Linux:

```bash
cp production-llm-blueprint/beginner-labs/pipelines/infra-k8s.yml .github/workflows/
git add .github/workflows/infra-k8s.yml
git commit -m "Add the infrastructure pipeline"
git push
```

### Step 6. See the plan in a pull request (read-only, free)

1. Make a branch: `git switch -c infra-plan`
2. Make a harmless change to your cloud's Terraform, for example add a comment line at the top of
   `production-llm-blueprint/terraform/gcp/outputs.tf`: `# lab 6 plan test`
3. Commit, push, and open a pull request.
4. Expected: the **infra-k8s / plan** job turns green in about 3 minutes. Its **Summary** shows the
   Terraform plan: `Plan: N to add, 0 to change, 0 to destroy`, and every resource it will create.

Read the plan: find the cluster, the node pools and the network. This is how teams review
infrastructure before anything changes. The plan also passes the blueprint's **plan gate**
(no public data, no unencrypted storage, no surprise deletes).

### Step 7. Build the cluster (this starts the bill)

1. Merge or close the pull request; then on GitHub: **Actions** > **infra-k8s** > **Run workflow** >
   branch `main`, action **apply** > **Run workflow**.
2. The job waits: **Review deployments** > tick `production` > **Approve and deploy**.
3. Expected after 15 to 25 minutes: green. The **Summary** shows `Cluster ready`, the cluster name and the
   command that connects `kubectl` to it. You use that command in lab 7.

### Step 8. Remove the cluster (do this at the end of every session)

After lab 7, part C: **Actions** > **infra-k8s** > **Run workflow** > action **destroy** > approve.
Expected after 10 to 20 minutes: `Destroy complete! Resources: N destroyed.` The bootstrap's state bucket
and identities stay (they cost close to nothing), so next session you start again at step 7.

## Check it worked

- [ ] The pull request's **plan** job showed a plan in its Summary.
- [ ] The **apply** run waited for your approval, then showed `Cluster ready`.
- [ ] Your cloud console shows the cluster: GKE **Clusters**, EKS **Clusters** or AKS **Kubernetes services**.

## If it fails

| What you see | What to do |
|---|---|
| `Set the repository variable TF_BACKEND_GCP` (or another) | Step 4b: the variable is missing or has another name |
| Google Cloud: `Permission 'iam.serviceAccounts.getAccessToken' denied` | `GCP_WIF_PROVIDER` or the service account is wrong, or `github_repository` in step 3 does not match your fork exactly (`YOUR-USER/Agentic-System-Design`) |
| AWS: `Not authorized to perform sts:AssumeRoleWithWebIdentity` | Same: the role trusts one repository and one environment. Check `github_repository` and that the environment is named exactly `production` |
| Azure: `AADSTS70021: No matching federated identity record found` | Same as above, for Azure's federated credentials |
| The **plan** job does not start on your pull request | It starts only for changes under `production-llm-blueprint/terraform/`. Check step 6.2 |
| `Error acquiring the state lock` | Another run is still going, or one was cancelled. Wait; if it is stuck, `terraform force-unlock <LOCK_ID>` from your laptop in that folder |
| `Quota exceeded` (CPUs, IP addresses, GPUs) | New accounts have low limits. Ask for more in the console's **Quotas** page, or pick a smaller `cpu_machine_type` / `cpu_vm_size` |
| The plan gate fails | Read its message: it names the rule and the resource. Usually a tfvars value turned off encryption or opened something to the internet |
| `destroy` fails on the network | Something made by Kubernetes still exists (a load balancer or a disk). Do lab 7, part C first, then run destroy again |

## What you learned

- Infrastructure is code: reviewed in a pull request as a plan, applied by a pipeline, removed the same way.
- The pipeline signs in with OIDC: read-only for pull requests, write only after a person approves.
- A `dev` cluster can scale its expensive parts to zero; a destroy at the end of the day stops the bill.

Next: [Lab 7 Deploy to Google Cloud, AWS or Azure](lab-7-deploy-to-cloud.md)
