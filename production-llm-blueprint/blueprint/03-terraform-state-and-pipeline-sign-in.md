# Step 03: Terraform state and pipeline sign-in

[Blueprint](../README.md) · previous: [02 Accounts](02-accounts-region-budget.md) · next: [04 Network](04-network.md)

**Goal:** Terraform keeps its state in the cloud with locking, and the pipeline signs in to the cloud
with short-lived OIDC tokens, so no cloud key exists anywhere.

## Why

Terraform's state file is the record of what it built. On a laptop it gets lost, overwritten by two
people at once, or committed to Git with secrets in it. Remote state with locking fixes all three.

A pipeline needs to change the cloud. The old way is a long-lived access key stored in GitHub: a key
that never expires and works from anywhere. With OpenID Connect (OIDC), GitHub gives each job a signed
token that says which repository, branch or environment it runs for; the cloud checks it and returns
credentials that expire within the hour. Nothing to steal, nothing to rotate.

## Do it

Each cloud has a small `bootstrap/` root that you apply once from your own terminal. It creates the state
storage and two identities: **plan** (read-only, trusted for pull requests) and **apply** (can change the
account, trusted only for jobs in the protected `production` environment).

| | AWS | Azure | Google Cloud |
|---|---|---|---|
| State storage | S3 bucket, versioned, encrypted; locking with `use_lockfile = true` (Terraform 1.10+) | Storage account and container, Entra ID auth only | GCS bucket, versioned; locking is built in |
| Pipeline identity | IAM OIDC provider for `token.actions.githubusercontent.com`, roles `-github-plan` and `-github-apply` | Two user-assigned managed identities with federated credentials | Workload Identity pool and provider, two service accounts |
| What limits who can use it | The role's trust policy checks the token's `sub` claim | The federated credential's `subject` | The provider's `attribute_condition` and the IAM binding's subject |

```bash
cd production-llm-blueprint/terraform/aws/bootstrap          # or azure/bootstrap, gcp/bootstrap
terraform init
terraform apply -var region=me-central-1 -var github_repository=you/your-fork
#   Azure: -var location=qatarcentral -var subscription_id=... (Doha; check the GPU size is offered there)
terraform output                                              # names to put in GitHub
```

Then in your fork: **Settings > Environments > New environment `production`**, add yourself as a
required reviewer, and add the outputs as repository variables (they are identifiers, not secrets).
Copy each main root's `backend.hcl.example` to `backend.hcl` with the state bucket from the output.

The `sub` claim GitHub sends looks like `repo:you/your-fork:pull_request` for a pull request and
`repo:you/your-fork:environment:production` for a job in that environment
([GitHub: OIDC in AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws),
[in Google Cloud](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-google-cloud-platform)).
Matching the full subject is what stops a fork, another branch or another repository from using the role.

### How much the pipeline may change (least privilege)

The apply identity is the most powerful thing in the whole setup: anyone who can run a job in the
`production` environment acts with its rights. So give it what the main root needs, and no more:

| | Plan identity | Apply identity | What it still cannot do |
|---|---|---|---|
| AWS | `ReadOnlyAccess` | `PowerUserAccess` (every service, no IAM) plus IAM only for roles and policies named `brightly-llm-*`, attaching only AWS `Amazon*` service policies or the project's own | Make any role an administrator, or touch IAM outside the project |
| Azure | `Reader` on the workload resource group | A custom `brightly-llm-deployer` role that covers only the resource types the blueprint builds, plus `Role Based Access Control Administrator` with a condition that allows assigning just the five roles the workloads need, both on that resource group only | Change anything else in the subscription, use other resource types, or make anyone Owner |
| Google Cloud | `roles/viewer` | Nine named roles (GKE, network, firewall, KMS, Artifact Registry, Secret Manager, Model Armor, storage, APIs), not Owner; it may run node pools as the node service account only | Grant any project role, create service accounts, delete the project, or change billing |

On Google Cloud the bootstrap also creates each environment's node service account and grants the
project-level roles (the nodes' logging and monitoring roles, and the agent's Gemini platform and Model Armor
roles). A person does that once, so the pipeline never needs the right to change project IAM, which is
the right that lets an identity make itself Owner. Add an environment to the bootstrap's
`environments` list before you deploy it.

On Azure the bootstrap creates the resource group (`brightly-llm-dev-rg` for `environment = "dev"`), and
the main root only reads it: the pipeline works inside a group it cannot leave. Add an environment to
the bootstrap's `environments` list before you deploy it. A subscription owner still does two things
once by hand, because they are subscription-wide: registering the resource providers (step 02) and the
bootstrap itself.

On Google Cloud the trust itself is narrow too: the Workload Identity provider accepts tokens only from
your repository (`attribute_condition`), each service account accepts only its own GitHub subject, and
both identities may only read and write objects in the state bucket (`roles/storage.objectUser`), not
change its settings or who can use it.

Both state buckets on AWS and Google Cloud also write **access logs** to a bucket of their own: every read
and write of the state, with who did it. State holds the shape of your whole platform, so you want that
trail in an investigation, and nobody who can change the state can erase it. On Google Cloud that log
bucket serves the whole project: the models bucket of each environment logs there too (keep them in the
same region), and the log bucket records its own access as the last link in the chain.

### The plan gate (lab 2)

A plan with 80 changes is hard to review. The plan gate reads it as data and blocks what must never
slip through: deleting a key or a bucket in prod, `0.0.0.0/0` anywhere, public network access switched
on, deletion protection switched off, missing tags. The pipeline runs it on every plan:

```bash
terraform plan -out=tfplan && terraform show -json tfplan > plan.json
python3 ../../tools/plan_gate.py plan.json --environment prod
```

## Check it worked

- `terraform init -backend-config=backend.hcl` in a main root says the backend was configured, and a
  second `terraform plan` from another terminal waits for the lock.
- A pull request's plan job signs in; the same job cannot apply (try it: the plan role has no write rights).
- `git grep -i "secret_access_key\|client_secret\|private_key"` in your fork finds nothing.

## Common mistakes

- **Trusting any repository.** A trust policy that matches `repo:*` or only the audience lets any GitHub
  repository assume your role.
- **One identity for plan and apply.** Then every pull request, including one from a stranger's fork,
  runs with rights to change the account.
- **Committing `terraform.tfvars` or state.** The `.gitignore` in `terraform/` blocks both; keep it.
- **Applying the main roots from a laptop for ever.** Fine for the first lab; after that, applies go
  through the pipeline so every change has a review and a log.

## Best-practice checklist

- [ ] Remote state, versioned, encrypted, locked, and the bucket protected from deletion
- [ ] OIDC for every pipeline; no cloud keys in GitHub
- [ ] Separate plan and apply identities; apply only from a protected environment with reviewers
- [ ] The apply identity has only the rights the main root needs, and cannot grant itself more
- [ ] Access logs on the state bucket, kept in a separate bucket
- [ ] The plan gate runs on every plan, in the pipeline and on your laptop
- [ ] Provider versions pinned with `~>` and a lock file committed (`.terraform.lock.hcl`)
