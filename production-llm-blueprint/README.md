# Production LLM Blueprint: build it on AWS, Azure or Google Cloud

A step-by-step blueprint that a student can follow on their own, at any time, to take an LLM
application from an empty cloud account to a production setup for **1 million users**: the
Kubernetes cluster and its GPU nodes, sign-in and permissions, guardrails, zero trust, scaling,
three delivery pipelines (infrastructure as code, MLOps and the application), and how to test the
LLM before and after each release.

It uses the course's running example, the **Brightly Bank assistant** from the
[banking agent demo](../agent-demos/banking-agent-demo/) and the
[Problem to Production playbook](../problem-to-production/README.md), and it deploys the code that is
already in this repository: the agent in [`implementations/`](../implementations/), its Kubernetes
files in [`deploy/`](../deploy/README.md), and the self-hosted model tier in
[`problem-to-production/deploy/`](../problem-to-production/deploy/README.md). This module adds the cloud
underneath them, the pipelines around them, and the tests in front of them.

![The sixteen steps, from an empty account to production](assets/blueprint-journey.svg)

| | |
|---|---|
| **Level** | Advanced. Steps 01 and 02 need no code |
| **Audience** | Cloud, platform, ML and application engineers; architects who review such designs |
| **Prerequisites** | [Problem to Production](../problem-to-production/README.md) stages 1 to 5, or the same knowledge. Basic Terraform, Docker and kubectl |
| **Time** | 8 sessions of about 3 hours (two steps per session), plus a capstone. Plan the cloud sessions so that you can [tear down](blueprint/16-go-live-and-teardown.md#teardown) the same day |
| **Runs on** | Every lab, test and check runs offline with Python 3.10 or newer and no cloud account. The Terraform and Kubernetes files apply to your own AWS, Azure or Google Cloud account |

> [!WARNING]
> **The cloud steps cost real money.** A GPU node costs dollars per hour, and a NAT gateway, a load
> balancer or a cluster's control plane cost money every hour they exist, used or not. Before step 05:
> set the budget in [step 02](blueprint/02-accounts-region-budget.md), use the `dev` environment (it
> scales GPUs to zero), apply in one cloud only, and run the [teardown](blueprint/16-go-live-and-teardown.md#teardown)
> at the end of each session. Never use a company production account for the course.

> [!TIP]
> **New to Docker, Kubernetes or pipelines?** Do the **[beginner labs](beginner-labs/README.md)** first:
> seven step-by-step labs, for Windows and Mac/Linux, that build a small working version of this
> blueprint: a model on your laptop, a coding agent, Docker images, a local connection test, MLOps and CI
> pipelines, an infrastructure pipeline for a Kubernetes cluster, and a deploy to your cloud. Labs 1 to 5 are free.

## What "build the LLM" means here

Almost no team pretrains a large language model: it takes thousands of GPUs for months. What teams
build for production is everything around a model: they **call a managed model** (Claude through Amazon
Bedrock, Microsoft Foundry or Google's Gemini platform, formerly Vertex AI), **serve an open-weight model** on their own GPUs where data must
stay in their control, and **adapt** a model (prompts, retrieval, a small fine-tuned adapter) when
measurements show it helps. [Step 01](blueprint/01-decide-what-you-build.md) walks through that choice.
Brightly Bank uses both: Claude for most turns, and a self-hosted model for the 5% of turns that carry
card data and must stay in-country. For every other AI building block (agents, memory, retrieval,
guardrails, documents, speech), the [AI services guide](ai-services/README.md) says when to use each
cloud's managed service and when to run a cloud-native part yourself.

## The blueprint, one page per step

Each page has the same parts: **why**, **do it** on each cloud, **check it worked**, **common mistakes**,
and a **best-practice checklist**. Read them in order the first time.

| Step | You leave with | Lab or tool |
|---|---|---|
| [01 Decide what you build](blueprint/01-decide-what-you-build.md) | An ADR: managed model, self-hosted, fine-tuned, or a mix | |
| [02 Accounts, region and budget](blueprint/02-accounts-region-budget.md) | An account per environment, a region chosen for residency, budget alerts, GPU quota | [Lab 1](labs/README.md#lab-1-cost-guard-and-teardown) |
| [03 Terraform state and pipeline sign-in](blueprint/03-terraform-state-and-pipeline-sign-in.md) | Remote state with locking; GitHub signs in with OIDC, no cloud keys | [Lab 2](labs/README.md#lab-2-the-plan-gate), [`bootstrap/`](terraform/README.md) |
| [04 Network](blueprint/04-network.md) | Private subnets, controlled egress, private endpoints, flow logs | [`terraform/`](terraform/README.md) |
| [05 Kubernetes cluster and GPU nodes](blueprint/05-kubernetes-cluster.md) | EKS, AKS or GKE: private API, three zones, a CPU pool and a GPU pool that scales to zero | [`terraform/`](terraform/README.md) |
| [06 Platform add-ons](blueprint/06-platform-add-ons.md) | Gateway, service mesh, policy engine, autoscaler, secrets, monitoring, GitOps | [`k8s/`](k8s/README.md) |
| [07 Identity: sign-in and permissions](blueprint/07-identity.md) | Customer sign-in with OIDC and scopes, tool permissions in code, workload identity | [Lab 3](labs/README.md#lab-3-authentication-and-authorization) |
| [08 Zero trust and supply chain](blueprint/08-zero-trust-and-supply-chain.md) | mTLS between services, default-deny network, signed images only, secrets from the vault | [Lab 4](labs/README.md#lab-4-zero-trust-between-services) |
| [09 Model serving](blueprint/09-model-serving.md) | Claude on your cloud with workload identity; vLLM on GPUs; one API for both | |
| [10 Guardrails](blueprint/10-guardrails.md) | Four guardrail layers, a managed guardrail per cloud, fail closed | [Lab 5](labs/README.md#lab-5-layered-guardrails), [`guardrails/`](guardrails/) |
| [11 MLOps](blueprint/11-mlops.md) | Checked data, a model bundle with lineage, a registry, one-step promotion | [Lab 7](labs/README.md#lab-7-the-model-registry), [`mlops/`](mlops/) |
| [12 Testing the LLM](blueprint/12-testing-the-llm.md) | Golden, safety and PII suites, an eval gate, an LLM judge, load and canary tests | [Lab 6](labs/README.md#lab-6-the-eval-gate), [`evals/`](evals/) |
| [13 Pipelines: IaC, MLOps and the app](blueprint/13-pipelines.md) | Three pipelines that meet in Git; Argo CD deploys | [`pipelines/`](pipelines/) |
| [14 Scaling to 1 million users](blueprint/14-scaling-to-1m-users.md) | A sizing from customers to pods, GPUs and tokens a minute; quotas asked for; a load test | [Lab 8](labs/README.md#lab-8-gpu-autoscaling) |
| [15 Observability, SLOs and cost](blueprint/15-observability-slos-cost.md) | SLOs with burn-rate alerts, traces per turn, cost per conversation | |
| [16 Go-live, operations and teardown](blueprint/16-go-live-and-teardown.md) | A readiness review, a canary with rules, runbooks, and a clean teardown | [Lab 1](labs/README.md#lab-1-cost-guard-and-teardown) |

Also: [the same building blocks on each cloud](cloud-map.md) · [AI services: managed or cloud-native?](ai-services/README.md) · [one request, end to end](blueprint/09-model-serving.md#one-request-end-to-end) · [capstone](capstone.md) · [quiz](quiz.md) · [trainer guide](trainer-guide.md) · [visual guide](visual-guide.md) · [cheat sheet](cheat-sheet.md) · [sources](sources.md)

## Files

| Folder | What it is | Tested here? |
|---|---|---|
| [`terraform/`](terraform/README.md) | One Terraform root per cloud (network, cluster, GPU pool, identity, registry, keys, guardrail, budget) and a `bootstrap/` root each (state and GitHub OIDC) | Parsed offline; `terraform validate` runs in CI on every pull request. Never applied by the course checks |
| [`k8s/`](k8s/README.md) | Kustomize overlays per cloud on top of the repository's agent and model tiers, plus policies, mTLS, autoscaling, secrets and Argo CD | Rendered and checked against the blueprint rules; schema-checked with kubeconform in CI |
| [`pipelines/`](pipelines/) | Three GitHub Actions pipelines (IaC, MLOps, app deploy), kept here so they do not run until you copy them | Read-through only: they need your cloud accounts |
| [`evals/`](evals/) | The eval harness: golden, safety and PII suites, the gate, an LLM-judge helper | Yes, offline against the built-in model; runs against any OpenAI-compatible endpoint |
| [`guardrails/`](guardrails/) | One function for Bedrock Guardrails, Prompt Shields and Model Armor, fail closed | Request and response shapes unit-tested offline; not called against a live cloud |
| [`mlops/`](mlops/) | Dataset checks, a file-based model registry with lineage and promotion | Yes, offline |
| [`ai-services/`](ai-services/README.md) | Which AI services each cloud offers, and when to use them or cloud-native parts instead, with a page per cloud and a catalog | Lab 9 and the catalog table are checked offline; names checked against vendor pages on the date given |
| [`labs/`](labs/README.md) | Nine labs with exercises, reference solutions, `check.py` and tests | Yes |
| [`beginner-labs/`](beginner-labs/README.md) | Seven step-by-step labs from a local model to a cloud deploy, with the agent, Dockerfiles, Compose, Kubernetes files, pipelines and a smoke test | Unit tests and file checks offline; images, Compose and the smoke test were run with Docker; pipelines and cloud steps run in your fork |
| [`tools/`](tools/) | Plan gate, manifest checks, image pinning, the 1M-user sizing, picture generator | Yes |

The starter agent gained one setting for this module: `LLM_PROVIDER` (`anthropic`, `bedrock`, `vertex`
or `foundry`) picks the Claude client, so the same image runs on every cloud with workload identity
([settings](../implementations/README.md#models-and-settings)).

## Quick start (offline, no cost)

```bash
cd production-llm-blueprint/labs
python3 lab01_cost_guard.py              # each lab prints its demo with the reference solution
python3 check.py lab01                   # then write exercises/lab01.py until this passes
python3 ../evals/run_evals.py --target builtin                      # the eval gate: PROMOTE
python3 ../evals/run_evals.py --target builtin --variant regressed  # a broken candidate: BLOCK
python3 ../tools/size_for_1m.py          # customers to pods, GPUs and tokens a minute
python3 lab09_service_tier.py            # managed or self-hosted: where the bills cross
python3 ../run_all_checks.py             # every check in this module
```

## Quick start (your cloud account)

Pick one cloud. The commands for each are on the step pages; in short:

```bash
cd production-llm-blueprint/terraform/aws/bootstrap     # or azure/bootstrap, gcp/bootstrap
terraform init && terraform apply -var region=me-central-1 -var github_repository=you/your-fork
cd ..                                                   # the main root
cp backend.hcl.example backend.hcl && cp terraform.tfvars.example terraform.tfvars   # then edit both
terraform init -backend-config=backend.hcl
terraform plan -out=tfplan && terraform show -json tfplan > plan.json
python3 ../../tools/plan_gate.py plan.json --environment dev      # lab 2's rules on your own plan
terraform apply tfplan
```

Then follow steps 06 to 16. When you finish for the day, run the [teardown](blueprint/16-go-live-and-teardown.md#teardown).

## Learning objectives

By the end, a learner can:

1. Choose between calling a managed model, serving an open-weight model and fine-tuning, and write the
   choice as an ADR with the residency, cost and quality facts behind it (step 01).
2. Build the foundation on any of the three clouds as code: accounts, budget, remote state, OIDC for
   pipelines, private networking (steps 02 to 04).
3. Build a production Kubernetes cluster with a GPU pool, and install the platform add-ons (steps 05, 06).
4. Separate authentication from authorization, enforce tool permissions in code, and give every
   workload its own identity with no keys (step 07).
5. Apply zero trust inside the cluster: mutual TLS identities, default-deny traffic, signed images only,
   and secrets from a vault (step 08).
6. Serve Claude through a cloud platform and an open-weight model with vLLM behind one API (step 09).
7. Layer guardrails that fail closed, using each cloud's managed guardrail (step 10).
8. Run MLOps: check data, version the model bundle with lineage, promote it one stage at a time (step 11).
9. Test an LLM with suites and an eval gate, an LLM judge checked against people, load tests and canaries (step 12).
10. Build the IaC, MLOps and application pipelines and connect them through GitOps (step 13).
11. Size a system for 1 million users, from customers to pods, GPUs and tokens a minute, and scale it (step 14).
12. Run it: SLOs, traces, cost per conversation, a go-live review, and a clean teardown (steps 15, 16).
13. Choose, per component, between a cloud's managed AI service and a cloud-native part you run, from
    residency, your own weights, the eval gate, cost and the team, and record it as an ADR ([AI services guide](ai-services/README.md), lab 9).

## Where it fits

```mermaid
flowchart LR
    BPE[Beyond Prompt Engineering] --> P2P[Problem to Production<br/>8 stages, one bank agent]
    P2P --> PLB[Production LLM Blueprint<br/>the same agent on AWS, Azure, GCP]
    IMPL[implementations/<br/>the agent code] -.-> PLB
    DEP[deploy/<br/>agent tier on Kubernetes] -.-> PLB
    MT[problem-to-production/deploy<br/>vLLM model tier] -.-> PLB
    IE[Inference Engineering] -.-> PLB
    AHE[Agent Harness Engineering] -.-> PLB
```

This is teaching material, not advice for a real bank. A real deployment needs your company's own
security, legal and risk reviews, and its regulator's rules.
