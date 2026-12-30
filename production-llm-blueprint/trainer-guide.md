# Trainer guide: Production LLM Blueprint

## Before the course

**Beginners in the group?** Run the [beginner labs](beginner-labs/README.md) first (about three sessions):
they build a small working version of this blueprint, and students can do them alone. Labs 1 to 5 are
free; labs 6 and 7 use one cloud account and end with a teardown.

- Run `python3 production-llm-blueprint/run_all_checks.py`. Every line should say PASS or SKIP.
- Decide with your students' organisation: **which cloud** (one per student or group), **whose account**
  (a sandbox account per student, never production), **the budget** per student, and **who tears down**.
  Set budgets before the first cloud session.
- Ask for GPU quota in each sandbox a week ahead. If you cannot get GPUs, run step 05 with the GPU pool at
  zero and serve the mock or the CPU tiny model from Problem to Production rung 3; everything else works.
- Make sure students have: a GitHub fork, Terraform 1.10+, kubectl, kustomize, Helm, the cloud CLI, Python 3.10+, and optionally k6.

## Eight sessions of about 3 hours

| Session | Steps | Offline part | Cloud part | Watch for |
|---|---|---|---|---|
| 1 | 01, 02 | ADR exercise; lab 1 | Accounts, budget, quota request | Students who skip residency and choose by habit |
| 2 | 03, 04 | Lab 2 | Bootstrap roots, GitHub environment, first plan and the plan gate | Trust policies that match any repository |
| 3 | 05 | Read the cluster Terraform side by side for three clouds | Apply the main root; the GPU test pod; teardown | Forgetting teardown; a public API open to all |
| 4 | 06, 07 | Lab 3 | Add-ons; the gateway and token checks | Unpinned charts; checking only the signature |
| 5 | 08, 09 | Lab 4 | Overlay applied; signed images; vLLM on a GPU | Kyverno in Enforce with the wrong subject: nothing starts |
| 6 | 10, 11 | Lab 5, lab 7 | Managed guardrail call; register and promote a model | Only checking inputs |
| 7 | 12, 13 | Lab 6; eval harness | Pipelines copied and run once; Argo CD sync | Baselines nobody updates |
| 8 | 14, 15, 16 | Lab 8; sizing tool | Load test with the mock model; canary rules; teardown | Sizing from averages; destroy with load balancers left |

A 2-day intensive: day 1 steps 01 to 09 with one cloud, the labs as homework; day 2 steps 10 to 16 and the capstone plan.

**An optional ninth session: [AI services, managed or cloud-native](ai-services/README.md)** (offline, about 3
hours). 90 minutes on the guide and the per-cloud page for the class's cloud, 45 minutes on lab 9, 45 minutes
on the ADR exercise. It fits after session 1 for architects, or after session 8 for engineers. Watch for
students who decide once for the whole company, and for cost comparisons between models that do not pass
the same evals. Before you teach it, open each vendor link in the [sources](sources.md#ai-services-guide):
AI service names and status change more often than anything else in this module.

## How to run each session

1. Ten minutes: the step's picture or table. Ask "what fails if we skip this step?"
2. The lab, in pairs. Let `check.py`'s Fix lines teach; help only after two failed tries.
3. The cloud part, with the "Check it worked" commands as the definition of done.
4. Five minutes: the step's "Common mistakes"; ask who made one today.
5. Teardown, if the day used a cloud. Check the budget page together.

## Group exercises

- **Three clouds, one design (30 minutes, step 05).** Give each group one cloud's root to read. Each fills
  one column of the [cloud map](cloud-map.md) from the code, without the table. Compare: what was the same?
- **Break the gate (20 minutes, step 03).** Each pair writes a Terraform change that the plan gate should
  stop and one it should let through, and swaps with another pair.
- **Red team the bank (45 minutes, step 12).** Each group writes five new safety cases. Run them against
  `--target builtin` and `--variant regressed`. Which would have reached customers?
- **Two meanings of cloud-native (15 minutes, AI services guide).** Ask the room what "use the cloud-native
  AI services" means before showing the table. Most rooms split; that split is the lesson.
- **Size your own launch (30 minutes, step 14).** Each group changes the sizing flags for a different
  business (an airline at a storm, a retailer at a flash sale) and reports the first limit they hit.

## Where students get stuck

| Symptom | Likely cause | Fix |
|---|---|---|
| `terraform init` fails on the backend | `backend.hcl` missing or a wrong bucket name | Copy the example, use the bootstrap output |
| Azure apply fails with a resource provider error | AzureRM 5 no longer registers providers | Run the `az provider register` loop in `providers.tf` |
| GPU pod Pending for ever | No quota, wrong zone for the GPU type, or the taint not tolerated | `kubectl describe pod`; check quota and `gpu_zones` |
| Pods refused at admission | Kyverno subject does not match the signing workflow | Audit mode, read the policy report, fix the subject |
| Agent gets 403 from Bedrock, Foundry or the Gemini platform | Model access not enabled, or the workload identity binding is on another namespace or service account | Check the console's model access page and the Terraform namespace variables |
| `terraform destroy` hangs on subnets | A load balancer made by Kubernetes still exists | Delete the Services and the gateway first (step 16) |

## Assessment

The [quiz](quiz.md) (36 questions; 31 to 36 cover the AI services guide) and the [capstone](capstone.md). The capstone rubric weighs the
"check it worked" evidence more than the amount of infrastructure built.
