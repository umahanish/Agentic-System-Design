# Terraform: the cloud underneath the blueprint

One root per cloud, plus a `bootstrap/` root each. They build the same blueprint with each cloud's own
services ([cloud map](../cloud-map.md)).

| Root | Builds | Step |
|---|---|---|
| `aws/bootstrap`, `azure/bootstrap`, `gcp/bootstrap` | State storage with access logs, and GitHub OIDC identities (plan, apply) with only the rights the main root needs; on Azure also the workload resource group. Apply once, from your terminal | [03](../blueprint/03-terraform-state-and-pipeline-sign-in.md) |
| `aws/` | VPC, EKS Auto Mode, Pod Identity roles, ECR, S3, KMS, Secrets Manager, Bedrock guardrail, budget | 02, 04, 05, 07 to 11 |
| `azure/` | VNet, private endpoints and DNS, AKS with system, CPU and GPU pools, managed identities, ACR, Key Vault, Blob, Content Safety, budget | same |
| `gcp/` | VPC, Cloud NAT, KMS, regional GKE with CPU and GPU pools, workload identity bindings, Artifact Registry, GCS, Secret Manager, Model Armor, budget | same |

```bash
cd aws                                     # or azure, gcp
cp backend.hcl.example backend.hcl         # state bucket from the bootstrap output
cp terraform.tfvars.example terraform.tfvars
terraform init -backend-config=backend.hcl
terraform plan -out=tfplan
terraform show -json tfplan > plan.json && python3 ../../tools/plan_gate.py plan.json --environment dev
terraform apply tfplan
```

**Versions** (checked 21 December 2026): Terraform 1.10 or newer; providers `hashicorp/aws ~> 6.0`,
`hashicorp/azurerm ~> 5.0`, `hashicorp/google ~> 8.0`; modules `terraform-aws-modules/vpc ~> 6.0` and
`terraform-aws-modules/eks ~> 21.0`; Kubernetes 1.37 on EKS and AKS, the Regular channel on GKE.
Commit the `.terraform.lock.hcl` that `terraform init` writes, so everyone gets the same provider builds.

**What is tested:** every pull request runs `terraform fmt -check`, `terraform init -backend=false` and
`terraform validate` on all six roots (`.github/workflows/blueprint-iac-checks.yml`), and the unit tests
check that every variable used is declared. Nothing here has been applied to a real account by the course
checks: run `terraform plan` in your own account and read it before you apply.

**Cost:** see the warning in the [README](../README.md). `environment = "dev"` scales GPUs to zero, uses
one NAT gateway, and lets you destroy buckets and registries; `prod` turns on the protections and the
plan gate's prod rules.
