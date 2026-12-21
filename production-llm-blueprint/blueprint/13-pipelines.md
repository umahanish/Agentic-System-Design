# Step 13: Pipelines: IaC, MLOps and the application

[Blueprint](../README.md) · previous: [12 Testing](12-testing-the-llm.md) · next: [14 Scaling](14-scaling-to-1m-users.md)

**Goal:** three pipelines, one for each kind of change, that all reach production the same way: a
reviewed change in Git, and Argo CD making the cluster match.

![Three pipelines meet in Git](../assets/three-pipelines.svg)

## The three pipelines

| | IaC (`pipelines/iac.yml`) | MLOps (`pipelines/mlops.yml`) | App (`pipelines/app-deploy.yml`) |
|---|---|---|---|
| Starts on | A pull request that touches `terraform/` | A manual run (new data or base model) | A push to `implementations/` |
| Checks | `terraform fmt`, `validate`, Checkov, plan, plan gate (lab 2) | Dataset check, candidate evals, eval gate (lab 6) | Unit tests, mock evals, guardrail evals, manifest checks |
| Builds | A reviewed plan | An image with weights, SBOM, provenance, signature | An image with SBOM, provenance, Trivy scan, signature |
| Ships by | `terraform apply` after a reviewer approves the `production` environment | A pull request that pins the new digest (registry, lab 7) | A pull request that pins the new digest (`tools/set_image.py`) |
| Signs in with | OIDC: plan role on pull requests, apply role in the environment | GitHub's token for the registry; OIDC for cloud training jobs | GitHub's token for the registry |

The pipeline files live in `pipelines/` and do not run until you copy them to `.github/workflows/`.
Before you do: delete the clouds you do not use, set the repository variables from step 03, and pin
every third-party action to a full commit SHA (a tag can be moved; a SHA cannot).

## GitOps: how a change reaches the cluster

1. A pipeline opens a pull request that changes one line: an image digest in `k8s/overlays/<cloud>/kustomization.yaml`.
2. A person reviews it with the eval report or the scan results attached, and merges.
3. Argo CD sees `main` change and syncs the cluster (`k8s/argocd/brightly-<cloud>.yaml`, with
   `selfHeal` so a manual change in the cluster is put back).
4. Kyverno admits the new pods only if their image is signed by the app pipeline on `main`.
5. The canary (step 16) moves traffic in steps; a failed check rolls back.

Nobody runs `kubectl apply` against production, and nobody needs cluster-admin to deploy.
A rollback is `git revert` of that one commit.

## Do it

```bash
mkdir -p .github/workflows
cp production-llm-blueprint/pipelines/iac.yml .github/workflows/
cp production-llm-blueprint/pipelines/app-deploy.yml .github/workflows/
cp production-llm-blueprint/pipelines/mlops.yml .github/workflows/
# Repository variables (Settings > Secrets and variables > Actions > Variables): the bootstrap outputs,
# TF_BACKEND_<cloud> and TF_VARS_<cloud> (contents of backend.hcl and terraform.tfvars, no secrets in them).
kubectl apply -n argocd -f production-llm-blueprint/k8s/argocd/brightly-aws.yaml   # once
```

This repository runs a safe subset on every pull request already: `blueprint-iac-checks` runs
`terraform fmt`, `init -backend=false` and `validate` for all six roots and kubeconform on every
overlay, with no cloud sign-in.

## Check it worked

- A pull request that opens `0.0.0.0/0` fails at the plan gate.
- A pull request that changes `evals/datasets/safety.jsonl` so a case fails stops the app pipeline.
- `argocd app get brightly-bank` shows `Synced` and `Healthy`, at the commit you merged.

## Common mistakes

- **Pipelines that push to the cluster.** Then the pipeline needs cluster-admin, and the cluster's state
  is whatever the last job did. Let Argo CD pull from Git.
- **Applying a plan that nobody read.** The apply job runs only in a protected environment with a reviewer.
- **Third-party actions by tag.** Pin them by SHA and let Dependabot update them.

## Best-practice checklist

- [ ] Every change through a pull request; three pipelines, one path to production
- [ ] OIDC everywhere; plan and apply separated; apply behind an environment with reviewers
- [ ] Images scanned, signed, with SBOM and provenance; deployed by digest
- [ ] Argo CD with self-heal; rollback by revert, tested
- [ ] The eval gate and the plan gate are code, run in the pipeline, not a checklist
