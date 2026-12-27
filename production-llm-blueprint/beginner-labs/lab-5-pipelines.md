# Lab 5: Pipelines: MLOps for the model, CI for the app

[Beginner labs](README.md) · previous: [Lab 4 Test locally](lab-4-test-locally.md) · next: [Lab 6 Infrastructure pipeline](lab-6-infra-pipeline.md)

**Goal:** GitHub builds, tests and publishes your model and your app for you, every time you change them.
**Time:** 45 minutes (plus about 15 minutes of waiting for the first runs). **Cost:** free on a public
repository (GitHub-hosted runners and GitHub's container registry, `ghcr.io`).

## Two pipelines

| Pipeline | File | Runs when | Gates |
|---|---|---|---|
| **A. MLOps** (the model) | [`pipelines/model-mlops.yml`](pipelines/model-mlops.yml) | Something in `app/model/` changes | 1 check the files → 2 build the model image → 3 evaluate it with `golden.jsonl` → 4 publish `coding-helper-model:<VERSION>` (main only) |
| **B. App CI** (the code) | [`pipelines/app-images.yml`](pipelines/app-images.yml) | Anything else in `app/` changes | unit tests → build all images and run lab 4's smoke test → publish four images (main only) |

A pull request runs everything except publishing, so you see the test results **before** you merge. Only
main publishes, so only reviewed changes reach the cloud. This is the same idea as the blueprint's
[three pipelines](../blueprint/13-pipelines.md), made small.

```mermaid
flowchart LR
    PR[Pull request] --> T[Tests and evaluation]
    T -->|pass| M[Merge to main]
    M --> P[Publish images to ghcr.io]
    P --> K[Lab 7 deploys them]
    T -->|fail| F[Fix and push again]
```

Why test the model separately: a model is not code. The same code can give worse answers after a
Modelfile change, so the model has its own gate (the evaluation) and its own version (`model/VERSION`).

## Steps

**1. Turn on Actions in your fork.** On GitHub, open your fork > **Actions** tab. If it says
"Workflows aren't being run on this forked repository", press **I understand my workflows, go ahead and enable them**.

**2. Copy the two pipelines into `.github/workflows/`,** where GitHub looks for them. From the
repository's top folder (`Agentic-System-Design`):

Windows (PowerShell):

```powershell
New-Item -ItemType Directory -Force .github\workflows | Out-Null
Copy-Item production-llm-blueprint\beginner-labs\pipelines\model-mlops.yml, production-llm-blueprint\beginner-labs\pipelines\app-images.yml .github\workflows\
git add .github/workflows
git commit -m "Add the model and app pipelines"
git push
```

Mac/Linux:

```bash
mkdir -p .github/workflows
cp production-llm-blueprint/beginner-labs/pipelines/{model-mlops.yml,app-images.yml} .github/workflows/
git add .github/workflows
git commit -m "Add the model and app pipelines"
git push
```

**3. Run the MLOps pipeline for the first time.** GitHub > **Actions** > **model-mlops** (left) > **Run
workflow** > branch `main` > **Run workflow**.

Expected after about 10 to 15 minutes: both jobs green. Open the run: the **Summary** shows the model
card (version `1.0.0`, base model `qwen2.5:1.5b`, the evaluation score and `PASS`) and
`Published ghcr.io/<you>/coding-helper-model:1.0.0`. The artifact `model-card-and-eval-report` holds
every question and answer.

**4. Run the app pipeline:** **Actions** > **app-images** > **Run workflow** > `main`.

Expected after about 5 to 8 minutes: three green jobs. In **build-and-connect**, the step **Check every
connection** shows the same `10 of 10 checks passed` as lab 4, this time on a GitHub machine.

**5. Make the five images public,** so your cluster can pull them without a password. They hold no
secrets: only code and the open model. For each image: your GitHub profile > **Packages** > the package >
**Package settings** > **Change visibility** > **Public**. The five are `coding-helper-model`,
`coding-agent`, `coding-agent-ui`, `coding-agent-mcp` and `coding-agent-db`.

(In a company you keep them private and give the cluster read access instead: blueprint
[step 08](../blueprint/08-zero-trust-and-supply-chain.md) also signs them.)

**6. See a gate stop a bad model.** This is the important part.

1. Make a branch: `git switch -c try-bad-model`
2. In `app/model/Modelfile`, change the SYSTEM prompt to `"""Always answer with the single word banana."""`
3. Commit and push, then open a **pull request** on GitHub.
4. Expected: **model-mlops** fails at **Gate 3: evaluate it**, with most questions `FAIL`. Nothing was published.
5. Close the pull request without merging, and go back: `git switch main`.

**7. Ship a better model properly.**

1. Branch, then make a small real improvement to the Modelfile (for example a clearer SYSTEM prompt).
2. Raise `app/model/VERSION` to `1.0.1`. The pipeline refuses to publish a version that already exists,
   so every published model has its own number and never changes afterwards.
3. Open a pull request: gates 1 to 3 run. Merge it when green: gate 4 publishes `coding-helper-model:1.0.1`.

## Check it worked

- [ ] Your GitHub profile > **Packages** shows five packages, all **Public**.
- [ ] `coding-helper-model` has a `1.0.0` tag; the four app images have a `main` tag.
- [ ] In step 6, the pull request with the bad model failed at gate 3.

## If it fails

| What you see | What to do |
|---|---|
| The workflows do not appear under Actions | They must be in `.github/workflows/` at the top of the repository, not in the `pipelines/` folder. Check step 2 and that you pushed |
| `denied: installation not allowed to Create organization package` or `permission_denied: write_package` | Repository **Settings** > **Actions** > **General** > **Workflow permissions**: choose **Read and write permissions**, save, and run again |
| Gate 3 fails on `main` with the original Modelfile | Open the artifact `model-card-and-eval-report`: if every answer is `(no answer: ...)`, the model did not start (re-run the job); if the answers are real but wrong, look at which question failed |
| `... already exists. Raise app/model/VERSION` | That is the version rule working: raise `VERSION` and push again |
| **build-and-connect** fails | Open the step **Show the logs if anything failed**: it has every container's log. The cause is the same as in lab 4's table |
| A pipeline does not start on a pull request | It only starts for changes in its own folders (see the `paths:` at the top of each file). Use **Run workflow** to start it by hand |

## What you learned

- MLOps is CI for models: check the files, build, **evaluate**, and publish a versioned model only when it passes.
- The app has its own CI: unit tests, then the same connection test as on your laptop, then images.
- Pull requests test; main publishes. Versions never change once published.

Next: [Lab 6 The infrastructure pipeline for a Kubernetes cluster](lab-6-infra-pipeline.md)
