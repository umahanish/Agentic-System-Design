# Step 02: Accounts, region and budget

[Blueprint](../README.md) · previous: [01 Decide](01-decide-what-you-build.md) · next: [03 Terraform state and pipeline sign-in](03-terraform-state-and-pipeline-sign-in.md)

**Goal:** a separate place for each environment, a region chosen for residency, budget alerts before
anything expensive exists, and GPU quota asked for in time.

## Why

Separate accounts (AWS), subscriptions (Azure) or projects (Google Cloud) per environment are the
strongest wall a cloud offers: a mistake in dev cannot touch prod, and each bill is separate. A budget
alert is the cheapest safety control in this blueprint: one forgotten GPU pool costs more in a weekend
than the whole lab.

## Do it

| | AWS | Azure | Google Cloud |
|---|---|---|---|
| One per environment | An account in AWS Organizations | A subscription in a management group | A project in a folder |
| Region near Qatar | No Qatar region; nearest are `me-central-1` (UAE) and `me-south-1` (Bahrain) | `qatarcentral` (Doha) | `me-central1` (Doha) |
| Budget alerts | AWS Budgets (in `terraform/aws/budget.tf`) | Cost Management budget (in `terraform/azure/budget.tf`) | Cloud Billing budget (in `terraform/gcp/budget.tf`, needs the billing account id) |
| GPU quota | Service Quotas: running on-demand G and VT instances | `az vm list-usage --location <region>`, then a quota request for the NC family | IAM and admin, Quotas: the GPU type in your region |
| First-time setup | Enable model access for Claude in the Bedrock console | Register resource providers (AzureRM 5 no longer does it for you, see `providers.tf`) | Enable billing; the Terraform enables the APIs it needs |

1. Create the dev account, subscription or project. Use your own, never a company production one.
2. Choose the region from the residency fact in your ADR, then check that the services you need are in
   it: the managed Claude region list, the GPU type, and the managed guardrail.
3. Ask for GPU quota now, for the number of GPUs that step 14 gives. Quota requests can take days.
4. Set the budget variables (`monthly_budget_usd`, `budget_email`) in your `terraform.tfvars`. The budget is
   created in the same apply as everything else in step 05, before the first GPU node can start.
5. Run lab 1 to see what the dev setup costs and when the alerts fire.

```bash
cd production-llm-blueprint/labs
python3 lab01_cost_guard.py --budget 300
```

## Check it worked

- The budget exists and its alert email reached you (each cloud can send a test, or wait for the 50% alert).
- You can name the GPU quota you have in your region, in GPUs, and when it was granted.

## Common mistakes

- **One account for everything.** A dev experiment then shares limits, keys and blast radius with prod.
- **Budget alerts that only fire at 100%.** By then the money is spent. The Terraform alerts at 50, 80 and
  100% of actual spend and at 100% of forecast spend.
- **Asking for GPU quota on launch day.** A region can list a GPU type and still have none for you.
- **Forgetting that a budget only alerts.** It does not stop anything. The teardown (step 16) and the
  scale-to-zero GPU pool are what stop the spending.

## Best-practice checklist

- [ ] One account, subscription or project per environment
- [ ] Region chosen from residency, and each needed service checked in it, with the date
- [ ] Budget with alerts at 50, 80 and 100% and a forecast alert
- [ ] GPU quota granted in writing for the step 14 number
- [ ] Tags or labels on everything: project, environment, owner (the Terraform sets them by default)
