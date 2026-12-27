# Beginner labs: from your laptop to the cloud, step by step

Seven hands-on labs that take you from **a model running on your own laptop** to **the same agent
running on Kubernetes in Google Cloud, AWS or Azure**, with pipelines that build and test everything for
you. Each lab is a numbered list of commands for **Windows** and **Mac/Linux**, what you should see after
each step, a **check it worked** section and an **if it fails** section, so you can work through them
on your own.

They are the hands-on companion to the [Production LLM Blueprint](../README.md): the blueprint explains
the full production design in sixteen steps; these labs build a small, working version of it first.

![From your laptop to the cloud in seven labs](../assets/beginner-labs-journey.svg)

## The seven labs

Do them in this order. Labs 1 to 5 are **free** and run on your laptop or on GitHub. Only labs 6 and 7
use a cloud account, and they end with removing everything again.

| Lab | You build | Where | Cost | Time |
|---|---|---|---|---|
| [0 Set up your laptop](00-setup.md) | Docker, Git, Python, Ollama, an editor | Laptop | Free | 30 to 60 min |
| [1 Run and create a model locally](lab-1-local-model.md) | An open-weight model running in Ollama, then **your own model** (`coding-helper`) built from a Modelfile and tested with an evaluation | Laptop | Free | 45 min |
| [2 Build the agent](lab-2-build-the-agent.md) | A coding agent in the standard agent folder layout: `agent.py`, `instructions.md`, `skills/`, `sandbox/`, `middleware/`, `tools/mcp.py`, `channels/`, `schedules/`, `memory.py` | Laptop | Free | 60 min |
| [3 Put each part in a Docker image](lab-3-docker-images.md) | Five images: UI, agent (backend), database, model, MCP tool server | Laptop | Free | 45 min |
| [4 Test that the parts connect, locally](lab-4-test-locally.md) | All five containers together with Docker Compose, and a smoke test that proves UI → agent → database, model and MCP server all connect | Laptop | Free | 30 min |
| [5 Pipelines: MLOps for the model, CI for the app](lab-5-pipelines.md) | Two GitHub Actions pipelines: one evaluates and publishes your model, one tests and publishes the app images | GitHub | Free on public repos | 45 min |
| [6 The infrastructure pipeline for a Kubernetes cluster](lab-6-infra-pipeline.md) | A pipeline that builds (and removes) a Kubernetes cluster in your cloud with Terraform, with no cloud keys in GitHub | GitHub + your cloud | **Costs money** while the cluster exists | 60 to 90 min |
| [7 Deploy to Google Cloud, AWS or Azure](lab-7-deploy-to-cloud.md) | A rehearsal on a free local cluster (kind), then the same app on your cloud cluster, then the teardown | Laptop + your cloud | **Costs money** while the cluster exists | 60 min |

## How the labs build on each other

```mermaid
flowchart LR
    L1[Lab 1<br/>local model<br/>coding-helper] --> L2[Lab 2<br/>agent code<br/>uses the model]
    L2 --> L3[Lab 3<br/>Docker images<br/>UI, agent, DB, model, MCP]
    L3 --> L4[Lab 4<br/>Compose + smoke test<br/>everything connects]
    L4 --> L5[Lab 5<br/>pipelines publish<br/>model + app images]
    L5 --> L7[Lab 7<br/>deploy on kind,<br/>then on your cloud]
    L6[Lab 6<br/>infra pipeline<br/>K8s cluster] --> L7
```

The same five parts appear in every lab, only in a different place each time:

| Part | Lab 2 (your terminal) | Labs 3 and 4 (Docker) | Lab 7 (Kubernetes) |
|---|---|---|---|
| Model (`coding-helper` in Ollama) | Ollama app on your laptop | `model` container | `model` Deployment |
| MCP tool server | `python server.py` | `mcp-tools` container | `mcp-tools` Deployment |
| Agent (the backend API) | `python -m channels.web` | `agent` container | `agent` Deployment |
| Database (memory) | a SQLite file | `db` container (PostgreSQL) | `db` StatefulSet with a disk |
| UI (the frontend) | not needed yet | `ui` container (nginx) | `ui` Deployment |

## If your request was "seven steps"

The labs cover each of these, in an order where everything free and local comes before the cloud:

| Step | Lab |
|---|---|
| 1. Create an LLM model on a local system | Lab 1 |
| 2. Create a GitHub pipeline for MLOps | Lab 5, part A |
| 3. Create an infrastructure pipeline for a Kubernetes cluster in a public cloud | Lab 6 |
| 4. Deploy to GCP, AWS or Azure | Lab 7, part B |
| 5. Create agents locally, in the `coding-agent/` folder layout | Lab 2 |
| 6. Create Docker images for the agent app (UI/frontend, backend, database) | Lab 3 |
| 7. First test locally that the parts connect (app to database and so on) | Lab 4, and lab 7 part A on a local cluster |

## What is in this folder

| Path | What it is |
|---|---|
| [`app/model/`](app/model/) | The `Modelfile` for your model, the golden questions, the evaluation script and the model's Dockerfile |
| [`app/coding-agent/`](app/coding-agent/) | The agent, in the folder layout of Claude Managed Agents (see lab 2) |
| [`app/mcp-server/`](app/mcp-server/) | A small MCP server with three tools |
| [`app/ui/`](app/ui/) | The web page and its nginx configuration |
| [`app/db/`](app/db/) | The database image: PostgreSQL plus the agent's tables |
| [`app/compose.yaml`](app/compose.yaml) | All five containers together (lab 4); `compose.offline.yaml` runs them without the model download |
| [`app/smoke_test.py`](app/smoke_test.py) | The connection test you run in labs 4 and 7 |
| [`app/k8s/`](app/k8s/) | Kubernetes files: `base/`, and overlays for kind and for your cloud (lab 7) |
| [`app/tests/`](app/tests/) | Unit tests: `python -m unittest discover -s tests` from `app/` |
| [`pipelines/`](pipelines/) | The three GitHub Actions pipelines for labs 5 and 6. They do not run until you copy them to `.github/workflows/` in your fork |

## The model: why a small open-weight model

The labs use **Qwen2.5 1.5B** through **Ollama**: about 1 GB to download, it answers on a normal laptop
without a GPU, and it needs no API key and no paid account. In lab 1 you turn it into your own model,
`coding-helper`, with a Modelfile (base weights + settings + system prompt). That is what "creating a
model" means for most teams: almost nobody trains a large model from scratch
([blueprint step 01](../blueprint/01-decide-what-you-build.md)). The same agent code also works with a
bigger model on a cloud GPU (vLLM) by changing two settings (`MODEL_PROVIDER=openai`, `MODEL_URL`).

A laptop with **8 GB of memory** is enough. With less, or on a slow connection, every lab has an
**offline** way to run (`MODEL_PROVIDER=fake`, `compose.offline.yaml`, the `kind-offline` overlay): every
part and every connection still runs, only the answers are not clever.

## Money and safety

> [!WARNING]
> **Labs 6 and 7 cost real money** while the cluster exists: the control plane, the nodes, the NAT
> gateway and the disks are billed by the hour, used or not. Expect a few US dollars for a three-hour
> session in the `dev` setup, and much more if you forget it overnight. Set a budget alert first
> ([blueprint step 02](../blueprint/02-accounts-region-budget.md)), use one cloud only, and **run the
> teardown at the end of every session** (lab 7, part C). Never use a company production account.

- No password, key or token ever goes into Git. The database password lives in `.env` (which Git
  ignores) on your laptop and in a Kubernetes Secret in the cluster. GitHub signs in to the cloud with
  OIDC, so it holds no cloud keys either.
- Everything listens on `127.0.0.1` (your laptop only), and in the cloud the app has no public address:
  you reach it through `kubectl port-forward`.

## For the trainer

- Before class: run `python -m unittest discover -s tests` in `app/` and
  `python3 ../run_all_checks.py` (the blueprint's checks include these labs).
- Suggested split over three sessions: labs 0 to 2; labs 3 to 5; labs 6 and 7 (cloud day, with the
  teardown in the last 20 minutes).
- The most common problems are in each lab's **if it fails** section: Docker not running, too little
  memory for Docker, a busy port, and on Windows the PowerShell execution policy.
- **Tested** (27 December 2026): the agent, memory, sandbox, middleware, web API, eval gate and file
  checks by the unit tests; all five images built; Docker Compose with `compose.offline.yaml` passing all
  10 smoke-test checks; the same containers run as non-root on a read-only file system, the way the
  Kubernetes files run them, also passing 10 of 10; the Kubernetes files rendered with kustomize and
  schema-checked with kubeconform; the pipelines checked with actionlint. **Not run here:** the real
  model download (so the model image build and the eval against the real model run first in the lab 5
  pipeline), a kind cluster, and any cloud apply or deploy.
