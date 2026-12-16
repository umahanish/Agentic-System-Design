# Problem to production: the playbook for shipping an agent to millions of users

Most AI courses stop when the demo works. This one starts there. You take one agent, the Brightly Bank
assistant from the [banking agent demo](../agent-demos/banking-agent-demo/), through the eight stages a
real team goes through, from a one-page problem statement to a canary release in front of five million
customers. At every stage you do the work yourself, with a lab that runs on a laptop, a template you
fill in, and a gate you must pass before you move on.

![The eight stages, from problem to production](assets/stage-map.svg)

**New: [the visual journey](visual-journey/README.md).** One picture per phase, from requirements to a
canary in production, each with a student panel and a trainer panel. It also shows how the Docker images
are built and promoted ([Docker flow](visual-journey/docker-flow.md)) and which cloud suits which situation
([cloud guide](visual-journey/cloud-guide.md)).

| | |
|---|---|
| **Level** | Advanced, with a practitioner on-ramp (stages 1 and 2 need no code) |
| **Audience** | Engineers, architects, tech leads and the product people who work with them |
| **Prerequisites** | Python basics; one tool-calling agent built or read. [Beyond Prompt Engineering](../beyond-prompt-engineering/README.md) stages 1 to 3 or [My-Anthropic-Training](https://github.com/umahanish/My-Anthropic-Training) Modules 1 to 4 are enough |
| **Time** | 8 sessions of about 3 hours (one per stage), plus a capstone of 1 to 2 days. A 2-day intensive version is in the [trainer guide](trainer-guide.md) |
| **Runs on** | Python 3.10 or newer, standard library only, no API key, no network. Optional: Docker (stages 4 to 6) to serve a real open-weight model with vLLM on a CPU |

## What makes this different

- **One story, end to end.** Every stage moves the same bank agent forward. The requirements you write in
  stage 1 are the SLOs you alert on in stage 7 and the gates your canary must pass in stage 8.
- **Numbers, not adjectives.** "Fast" becomes "p95 under 3 s". "Millions of users" becomes 104 turns per
  second at peak. "Affordable" becomes $0.014 per conversation. You compute each one in a lab.
- **A real model server.** You build a small open-weight model folder, bake it into a Docker image and serve
  it with vLLM through the same API you would use for Claude through a gateway. It runs on a laptop CPU.
- **Things break on purpose.** Each stage has a failure drill: a provider outage, a rate limit, a prompt
  injection, a canary that gets slower. You see the control work before you trust it.
- **Real incidents.** Air Canada's chatbot, a $1 car, a chatbot that swore at a customer, an agent that
  deleted a production database. Each one maps to the stage where it would have been caught.
- **A capstone you can show an employer**: a production readiness pack for an agent of your choice.

## Learning objectives

By the end, a learner can:

1. Turn a business problem into testable requirements: functional requirements in EARS form and
   non-functional requirements with a number and a unit (stage 1).
2. Build a business case in tokens: cost per task, monthly cost, value, and the break-even point between an
   enterprise API and a self-hosted open-weight model (stage 2).
3. Design the system: architecture, ADRs, a threat model against the OWASP Top 10 for LLM Applications and
   for Agentic Applications, and a capacity model from customer count to replicas (stage 3).
4. Stand up a sandbox with the same API as production: a mock model, an open-weight model in vLLM, secrets
   kept out of Git, and a smoke test (stage 4).
5. Build with zero trust and layered guardrails: a default-deny tool gateway, step-up and approval, PII
   routing, injection screening, and evals that run on every change (stage 5).
6. Prove the system in preprod: step load tests read as percentiles and goodput, failure injection, red
   teaming (stage 6).
7. Run a production readiness review: SLOs, error budgets, multiwindow burn-rate alerts, fallbacks, runbooks
   in Simplified Technical English, and a go or no-go decision (stage 7).
8. Release safely and keep it healthy: an eval gate, a canary with written rules, automatic rollback,
   postmortems and the loop back to stage 1 (stage 8).

## The eight stages

| Stage | You leave with | Lab | Failure drill or real incident |
|---|---|---|---|
| [1. Problem and requirements](stages/01-requirements.md) | Problem statement, requirements anyone can test | Requirements linter | Air Canada's chatbot invents a refund policy |
| [2. Planning](stages/02-planning.md) | Business case in tokens, model strategy, plan and risk register | Tokenomics | The retry loop with no cap (illustrative) |
| [3. Design](stages/03-design.md) | Architecture, ADRs, threat model, capacity model, draft SLOs | Capacity for millions | The $1 car |
| [4. Sandbox](stages/04-sandbox.md) | Environments, mock and open-weight model servers, smoke test, CI | Smoke test, vLLM in Docker | vLLM killed by its own KV cache |
| [5. Development](stages/05-development.md) | The agent, behind a zero-trust tool gateway, with evals | Zero trust and PII routing | Prompt injection asks for a transfer |
| [6. Preprod](stages/06-preprod.md) | Load, soak, chaos and red-team results against the SLOs | Load test and the knee | DPD's update that made a chatbot swear |
| [7. Production readiness](stages/07-production-readiness.md) | SLOs, alerts, runbooks, a signed go or no-go | Burn rates and provider failover | Replit's agent deletes a production database |
| [8. Go-live and beyond](stages/08-go-live.md) | Canary rules, rollback, hypercare, postmortem | Canary decisions | The canary that got slower at 25% |

Deep dives for the topics that cut across stages:

| Deep dive | Covers |
|---|---|
| [Model supply: open weight to enterprise](deep-dives/model-supply.md) | Choosing a model, adapting it (prompt, RAG, fine-tune), evaluating it, packaging it in Docker, serving it with vLLM, signing and promoting it, and routing between it and Claude |
| [Tokenomics and inference engineering](deep-dives/tokenomics-and-inference.md) | The cost and latency levers in order: caching, routing, output length, batching, effort, self-hosting |
| [Zero trust for agents](deep-dives/zero-trust.md) | Identity for people, workloads and agents; the tool gateway; network policy; secrets; supply chain |
| [Harness, guardrails and STE](deep-dives/harness-guardrails-ste.md) | The loop, tool design, layered guardrails, and Simplified Technical English for answers and runbooks |
| [SLOs, load testing and capacity](deep-dives/slos-and-load-testing.md) | SLIs that matter for agents, goodput, step and soak tests, reading the knee |
| [Rollout and rollback](deep-dives/rollout-and-rollback.md) | Shadow, canary, flags, what to version, how to roll back a model or a prompt |

## Files

| File | What it is |
|---|---|
| [stages/](stages/) | The eight stage guides: goal, steps, deliverables, lab, drill, exit gate |
| [templates/](templates/) | Blank templates for every deliverable, from problem statement to postmortem |
| [worked-example/](worked-example/README.md) | Every template filled in for Brightly Bank, so learners see the standard expected |
| [labs/README.md](labs/README.md) | The lab guide: eight labs, `run_stage.py`, `check.py`, the smoke test and the load generator |
| [deploy/README.md](deploy/README.md) | Mock model server, tiny open-weight model, Docker Compose profiles, Kubernetes model tier |
| [capstone.md](capstone.md) | The capstone brief and rubric |
| [quiz.md](quiz.md) | 32-question assessment with answers and the stage each tests |
| [trainer-guide.md](trainer-guide.md) | Timings, what to say, where learners get stuck, how to run the drills |
| [visual-journey/](visual-journey/README.md) | One picture per phase in the bank demo style, with student and trainer panels; the Docker image flow; the cloud choice guide |
| [visual-guide.md](visual-guide.md) | Every picture with a text or Mermaid equivalent |
| [sources.md](sources.md) | Where every price, version and incident came from, with the date checked, and what was not tested |
| [`run_all_checks.py`](run_all_checks.py) | Pre-flight: unit tests, every lab and demo, exercises in sync, pictures, links, compose file |

## Quick start

```bash
cd problem-to-production/labs
python3 run_stage.py all          # every stage's demo with the reference solutions, about 15 seconds
python3 check.py lab01            # then write exercises/lab01.py until this passes
python3 run_stage.py 1 --mine     # and see your own code run the stage
```

With Docker, serve a real open-weight model stack on your laptop (no GPU, no download from Hugging Face):

```bash
pip install numpy tokenizers safetensors
cd problem-to-production/deploy/tiny-model && python3 make_tiny_model.py
cd ../compose && docker compose --profile vllm-cpu up -d
cd ../../labs && python3 -m p2p.smoke --base-url http://127.0.0.1:8001
python3 run_stage.py 6 --base-url http://127.0.0.1:8001     # the load test, against vLLM
```

## Where it fits

This module is the spine that joins the other courses in this repository. Each stage links out to the
module that teaches its topic in depth rather than repeating it:

```mermaid
flowchart LR
    S1[1 Requirements] --> S2[2 Planning] --> S3[3 Design] --> S4[4 Sandbox]
    S4 --> S5[5 Development] --> S6[6 Preprod] --> S7[7 Readiness] --> S8[8 Go-live]
    S8 -. what we learned .-> S1
    BPE[Beyond Prompt Engineering<br/>stage 5: business problems] -.-> S1
    LTG[From LLM to graph] -.-> S1
    IE[Inference Engineering<br/>lessons 6, 8, 9] -.-> S2
    RA[Reference architecture<br/>and domain designs] -.-> S3
    DEP[deploy/: agent tier<br/>Compose, K8s, gateway] -.-> S4
    AHE[Agent Harness Engineering] -.-> S5
    SEC[Security and guardrails] -.-> S5
    PR[Production readiness] -.-> S7
```

Take it after Beyond Prompt Engineering and alongside Agentic System Design; the programme guide shows
where it sits on each role's path.
