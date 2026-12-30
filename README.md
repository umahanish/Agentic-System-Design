# Agentic System Design: From Prototype to Production (1M Requests)

A teaching repository that shows how to design **agentic AI systems** the way an enterprise architect would: starting from a weekend prototype and ending with a production platform that serves **about 1 million requests a day**, with security, guardrails, compliance, cost control and failover designed in.

The same reference architecture is applied to **five domains**, so students can see what stays the same and what each industry changes.

| # | Scenario | The agent does | What makes it hard | Peak driver |
|---|---|---|---|---|
| 0 | [Reference architecture](00-reference-architecture/README.md) | The shared blueprint every scenario builds on | Getting the layers right once | n/a |
| 1 | [Healthcare](01-healthcare/README.md) | Care navigation, clinician copilot, prior authorization | PHI, HIPAA, clinical safety, never diagnose | 4x (clinic opening rush) |
| 2 | [Banking](02-banking/README.md) | Servicing, payments, fraud and AML operations | Money movement, PCI DSS, strong customer authentication | 6x (payday, month-end) |
| 3 | [Airline](03-airline/README.md) | Disruption rebooking, customer service, ops copilot | 20x surges during irregular operations, passenger-rights law | 20x (storm, ground stop) |
| 4 | [E-commerce](04-ecommerce/README.md) | Shopping assistant, order support, returns | Indirect prompt injection from reviews and listings, flash sales | 25x (flash sale) |
| 5 | [Insurance](05-insurance/README.md) | First notice of loss (FNOL), coverage checks, underwriting | Fair-treatment rules, explainability, catastrophe surges | 15x (hurricane, hail) |

Each scenario folder has the same four files, so you can compare them side by side:

| File | What it covers |
|---|---|
| `README.md` | Business context, use cases, the prototype-to-production journey, the high-level design (HLD) diagram, the main request flow |
| `lld.md` | Low-level design (LLD) of every component: responsibilities, APIs, data model, state machines, tool contracts |
| `security-guardrails.md` | Threat model, guardrails at every layer, human-in-the-loop rules, domain compliance mapping |
| `scale-1m.md` | Capacity math for 1M requests a day, autoscaling, rate limiting, caching, model routing, failover, SLOs and cost |
| `production-readiness.md` | Going live: who signs in and how (OAuth 2.0, OIDC, SSO), tool scopes, rate limits and token budgets, guardrails in production, Kubernetes deployment, sizing for 1M, 2M and 5M requests a day |

## How to read this repository

1. Start with the **[reference architecture](00-reference-architecture/README.md)**. It introduces each building block in the order a request meets it: API gateway and auth, guardrails, semantic cache, data freshness (CDC), human in the loop, model router and orchestrator, fallback provider, observability.
2. Read **[prototype to production](00-reference-architecture/01-prototype-to-production.md)** to understand the four maturity stages and the gates between them.
3. Pick a domain. Each one reuses the blueprint and only explains what changes.
4. Run the **[capacity calculator](tools/capacity_calculator.py)** (`python3 tools/capacity_calculator.py`) and change the assumptions. Every number in the `scale-1m.md` files comes from it.
5. Finish with the **[interview and discussion questions](docs/interview-questions.md)** and the **[teaching guide](docs/teaching-guide.md)**. Preparing for a job interview? Use **[Interview preparation](interview-prep/README.md)**: scenario questions with model answers for AI Architect and FDE roles.
6. Open each scenario's **visual guide** (`visual-guide.md`) for animated diagrams, mind maps, journeys, state machines and decision trees.
7. Build it: run the **[starter code](implementations/README.md)** for any domain with no API key, then extend it with Claude Code.
8. Ship it: read **[production readiness](00-reference-architecture/05-production-readiness.md)** and deploy with the files in **[`deploy/`](deploy/README.md)** (Docker, Kubernetes, gateway, autoscaling).
9. Build it on a cloud: follow the **[Production LLM Blueprint](production-llm-blueprint/README.md)** on AWS, Azure or Google Cloud, from an empty account to 1 million users.
10. Build the healthcare scenario on Google Cloud in Doha: the **[healthcare GCP build guide](01-healthcare/gcp-agentic-platform/README.md)** goes from landing zone to disaster recovery in six phases, with a clinical safety gate and PHI redaction you can run offline.

## Running it as a training programme

This repository holds four courses: Beyond Prompt Engineering, Agent Harness Engineering, Inference
Engineering and Agentic System Design. The **[programme guide](programme/README.md)** puts them on one
learning path with hours, levels, prerequisites, measurable [learning objectives](programme/learning-objectives.md),
delivery formats, completion criteria, a [pre-course diagnostic](programme/assessments/pre-course-diagnostic.md),
an [architecture assessment](programme/assessments/architecture-assessment.md) and an evaluation plan.
It links to [My-Anthropic-Training](https://github.com/umahanish/My-Anthropic-Training) as the
foundation track. See also [Accessibility](ACCESSIBILITY.md).

Check everything offline, with no API key: `python run_all_checks.py`

## Course: Beyond Prompt Engineering

New to agentic AI at work? Start with the **[Beyond Prompt Engineering course](beyond-prompt-engineering/README.md)**: five stages for IT professionals (context engineering, workflow automation, agent development, responsible AI and evaluation, AI business problem solving), each with a lesson, a live demo script, a lab with solutions and a cert prep page, plus a trainer guide and a capstone. All demos run offline with no API key.

Want to know what happens after an agent calls the model? The **[Inference Engineering module](inference-engineering/README.md)** explains how tokens are made and served (prefill and decode, KV cache, batching, quantization, speculative decoding, latency, cost and capacity for agents, concise output with a Simplified Technical English style rule, and token economics: utility, demand, supply and margin), with animated diagrams and ten labs that run on a laptop with no GPU or API key, the last a clinical STE rewriter agent that runs on LangGraph or plain Python.

Want to know what runs around the model? The **[Agent Harness Engineering module](agent-harness-engineering/README.md)** opens up the harness behind agents like Claude Code and the Claude Agent SDK (the agent loop, tools, permission rules and modes, hooks, compaction, subagents, tracing and the eval harness), with animated diagrams and nine labs that build a working harness offline with no API key.

Heard that AI engineering is "LLM, prompt, agent, loop, graph"? The short **[From LLM to graph lesson](llm-to-graph/README.md)** teaches that ladder honestly: what each step adds, what it costs in money, latency, reliability and human time, and when not to climb. It checks the framing against Andrej Karpathy's real Stanford talk, and its offline lab solves one helpdesk task five ways and picks the cheapest design that meets your bar.

New to the maths behind it all? The **[Machine Learning Foundations module](ml-foundations/README.md)** teaches nine ideas, one formula each: cosine similarity, nearest neighbours, PCA, Bayes' rule, logistic regression, entropy, linear regression, partial derivatives and gradient descent. Each lesson has an animated picture, a worked example and where the idea shows up in an agent (RAG retrieval, semantic cache, routing, guardrail alarms, escalation, abstaining, token budgets and training). Ten offline labs need no installs or API key; the last builds a ticket router that decides to answer, route or hand over, with a number behind every decision.

![The maths behind machine learning, and where agents use it](ml-foundations/assets/ml-maths-poster.svg)

Want an agent that gets better answers while it runs? The **[Self-Improving Agents module](self-improving-agents/README.md)** turns the ideas of Stanford's CS329A course (Self-Improving AI Agents) into practice for agent builders: repeated sampling and what coverage costs, choosing the answer (why a majority vote fails and a strict check wins), combining weak verifiers and checking steps, repair loops with execution feedback, planning as search, self-improvement loops and reward hacking, memory with paging and recall, and measuring long tasks by time horizon and pairwise grading. Eight lessons with animated pictures and nine offline labs; the last shares an attempt budget across a coding agent's tasks and stops as soon as the tests pass.

![Self-improving agents: eight ideas, one picture each](self-improving-agents/assets/self-improving-poster.svg)

Ready to take an agent from an idea to millions of users? The **[Problem to Production playbook](problem-to-production/README.md)** walks the Brightly Bank agent through eight stages (requirements, planning, design, sandbox, development, preprod, production readiness and go-live), each opening with a real incident and ending with an exit gate. It adds what the other modules leave out: serving an open-weight model with vLLM in Docker, an enterprise model through a gateway, zero trust, SLOs and burn-rate alerts, load testing, canary rollout and rollback, with templates, a worked example, eight offline labs, a quiz and a capstone.

Ready to build it on a real cloud? The **[Production LLM Blueprint](production-llm-blueprint/README.md)** takes the same Brightly Bank agent onto AWS, Azure or Google Cloud in sixteen steps a student can follow on their own: Terraform for the network, an EKS, AKS or GKE cluster with a GPU pool that scales to zero, OIDC sign-in for pipelines with no cloud keys, customer sign-in and tool permissions, zero trust with mTLS and signed images, Claude on each cloud with workload identity next to vLLM on GPUs, each cloud's managed guardrail, MLOps with a model registry, how to test an LLM (golden, safety and PII suites with an eval gate, an LLM judge, load tests, canaries), three pipelines (IaC, MLOps and the app) joined by GitOps, and the sizing for 1 million users. Every step says how to check it worked, with nine offline labs, a quiz, a trainer guide and a capstone. New to all of this? Start with the **[beginner labs](production-llm-blueprint/beginner-labs/README.md)**: seven step-by-step labs for Windows and Mac/Linux that go from a model running on your laptop (Ollama), to a coding agent in the standard agent folder layout, Docker images, a local connection test with Docker Compose, MLOps and CI pipelines in GitHub Actions, an infrastructure pipeline for a Kubernetes cluster, and a deploy to Google Cloud, AWS or Azure. A companion [AI services guide](production-llm-blueprint/ai-services/README.md) lists each cloud's AI services and says, component by component, when an enterprise should use the managed service and when a cloud-native part it runs itself.

![The production LLM blueprint, step by step](production-llm-blueprint/assets/blueprint-journey.svg)

Want the shared MCP servers your company runs, on your own laptop? The **[Local MCP hub](local-mcp-hub/README.md)** runs four MCP servers that stand in for the DevOps tools teams share (SAST findings from SARIF, DAST alerts from OWASP ZAP, a Nexus-style artifact repository with a release policy check, and a DevOps knowledge base) as plain processes on Windows, with no Docker. A gateway in front gives apps one front door: OAuth 2.0 client credentials and API keys, a registry of servers, scopes per tool, rate limits, an audit log, and servers that only trust the gateway. A sample release gate app, an AI assistant, Node.js and PowerShell clients, and Claude Code all consume the same endpoints. It includes Task Scheduler, Windows service (WinSW) and systemd set-ups, nine labs, and 36 end-to-end tests that run on Windows and Linux, all with the Python standard library and no API key.

| | |
|---|---|
| ![The five stages](beyond-prompt-engineering/assets/roadmap.svg) | ![The helpdesk agent loop](beyond-prompt-engineering/assets/agent-loop-approval.svg) |

## Interview preparation: Architect and FDE

Going for an AI Architect or Forward Deployed Engineer role? **[Interview preparation](interview-prep/README.md)** has 93 scenario-based Agentic AI and ML questions for 4 to 8 years of experience, each with a strong model answer, a strong-versus-weak table and the follow-ups an interviewer asks next. It covers agent architecture and MCP, RAG, evaluation, security and zero trust, cost and scale, operations, ML fundamentals, customer scenarios, behavioural questions, the newest threats to AI systems (malicious MCP servers, poisoned agent skills, AI-run attacks, exposed inference servers) and six full 45-minute whiteboard cases, plus an [answer framework](interview-prep/answer-framework.md), a [scoring rubric](interview-prep/scoring-rubric.md), a [mock interview guide](interview-prep/mock-interview-guide.md) for trainers and a four-week [prep plan](interview-prep/prep-plan.md).

| | |
|---|---|
| ![Questions per topic and role](interview-prep/assets/question-map.svg) | ![Answer any scenario in six steps](interview-prep/assets/answer-framework.svg) |

## Learn it with pictures

Every picture below is an animated SVG: open it on GitHub and watch a request move through the system.

| | |
|---|---|
| ![One request through the reference architecture](assets/request-lifecycle.svg) | ![The agent loop](assets/agent-loop.svg) |
| ![Prototype to production](assets/prototype-to-production.svg) | ![Guardrail layers](assets/guardrail-layers.svg) |
| ![Semantic cache](assets/semantic-cache.svg) | ![Model router](assets/model-router.svg) |
| ![Fallback provider](assets/fallback.svg) | ![Human in the loop levels](assets/hitl-levels.svg) |
| ![Scaling to 1M requests a day](assets/scale-1m.svg) | ![How the starter code maps to the design](assets/code-map.svg) |

Production readiness, also animated:

| | |
|---|---|
| ![Sign-in and tokens](assets/auth-flow.svg) | ![Rate limits and token budgets](assets/rate-limit-layers.svg) |
| ![From pull request to production](assets/deploy-pipeline.svg) | ![Growing from 1M to 5M requests a day](assets/scale-growth.svg) |

One animated story per domain, each in ten steps:

| Healthcare | Banking | Airline |
|---|---|---|
| ![Healthcare flow](assets/healthcare-flow.svg) | ![Banking flow](assets/banking-flow.svg) | ![Airline flow](assets/airline-flow.svg) |

| E-commerce | Insurance |
|---|---|
| ![E-commerce flow](assets/ecommerce-flow.svg) | ![Insurance flow](assets/insurance-flow.svg) |

Visual guides with more diagrams: [reference architecture](00-reference-architecture/visual-guide.md) · [healthcare](01-healthcare/visual-guide.md) · [banking](02-banking/visual-guide.md) · [airline](03-airline/visual-guide.md) · [e-commerce](04-ecommerce/visual-guide.md) · [insurance](05-insurance/visual-guide.md). The SVGs are generated by `python3 tools/gen_visuals.py`, so students can change them too.

## Build it: starter code

The [`implementations/`](implementations/README.md) folder has a runnable Python agent for each domain on one shared core that follows this blueprint: input and output guardrails, PII tokenization, semantic cache, model router, agent loop with budgets, tool gateway with idempotency, approval levels L0 to L4, and an audit trace.

```bash
cd implementations
python run.py --domain banking --mock --demo     # no API key needed
python -m unittest discover tests -v             # every domain's evals
pip install -r requirements.txt && python run.py --domain banking   # real Claude API
```

It comes with a `CLAUDE.md`, so students can open it in Claude Code and ask for new tools, new domains or production upgrades. Each domain's README lists exercises.

## Step by step: one agent demo per domain

The [`agent-demos/`](agent-demos/README.md) folder has a small Node.js app for each domain that grows from one LLM call into a production-shaped agent in 14 steps, with a picture and the code for every step: domain sub-agents, a coordinator, MCP servers, authentication, authorization with OTP and human approval, session memory, PII routing to a self-hosted model, evals, tracing, cost limits and edge security.

| Domain | Demo |
|---|---|
| Healthcare | [healthcare-agent-demo](agent-demos/healthcare-agent-demo/README.md) |
| Banking | [banking-agent-demo](agent-demos/banking-agent-demo/README.md) |
| Airline | [airline-agent-demo](agent-demos/airline-agent-demo/README.md) |
| E-commerce | [ecommerce-agent-demo](agent-demos/ecommerce-agent-demo/README.md) |
| Insurance | [insurance-agent-demo](agent-demos/insurance-agent-demo/README.md) |

```bash
cd agent-demos/banking-agent-demo && npm install
npm start        # http://localhost:3000, no API key needed
npm test && npm run evals
```

## Ship it: production readiness

The same code runs in production shape: sign-in with JWT checks, per-user rate limits and token budgets, health checks, Prometheus metrics and graceful shutdown are built into `server.py`. The [`deploy/`](deploy/README.md) folder takes it from a laptop to Kubernetes:

```bash
docker build -t agent-starter:local implementations          # one container
cd deploy/compose && cp .env.example .env && docker compose up --build   # 3 replicas behind a load balancer
kubectl apply -k deploy/k8s/overlays/demo-mock               # a cluster, no API key
python3 tools/capacity_calculator.py --growth                # pods, tokens and cost at 1M, 2M and 5M a day
```

Read the [production-readiness guide](00-reference-architecture/05-production-readiness.md), then each domain's page: [healthcare](01-healthcare/production-readiness.md) · [banking](02-banking/production-readiness.md) · [airline](03-airline/production-readiness.md) · [e-commerce](04-ecommerce/production-readiness.md) · [insurance](05-insurance/production-readiness.md).

## The blueprint in one picture

```mermaid
flowchart LR
    U["Users and channels<br/>web, mobile, voice, partner API"] --> GW["API gateway<br/>auth, rate limits, WAF"]
    GW --> IG["Input guardrails<br/>PII, injection, policy"]
    IG --> SC{"Semantic cache<br/>hit?"}
    SC -- "hit" --> OG
    SC -- "miss" --> RT["Model router<br/>intent and complexity"]
    RT --> OR["Agent orchestrator<br/>plan, act, observe loop"]
    OR <--> TL["Tool layer<br/>MCP servers, policy engine"]
    OR <--> KM["Knowledge and memory<br/>RAG, session, long-term"]
    OR <--> MG["Model gateway<br/>small, balanced, frontier tiers<br/>fallback provider"]
    TL --> HITL["Human in the loop<br/>approvals for risky actions"]
    TL --> SOR[("Systems of record")]
    SOR -. "CDC events" .-> KM
    OR --> OG["Output guardrails<br/>grounding, PII, schema"]
    OG --> U
    OR -.-> OBS["Observability, evals,<br/>audit, cost"]
```

## Example model stack

Where a model is named, the designs use current Claude models in three tiers. The tier matters more than the exact name: models change, the routing pattern stays.

| Tier | Example model | Used for |
|---|---|---|
| Small and fast | Claude Haiku 5.5 (`claude-haiku-5-5`) | Intent routing, guardrail classifiers, simple FAQ answers, extraction |
| Balanced | Claude Sonnet 5.5 (`claude-sonnet-5-5`) | The main agent loop, tool use, most conversations |
| Frontier | Claude Fable 5.2 (`claude-fable-5-2`) | Rare, hard reasoning: complex cases, escalations, offline analysis |

The orchestrator examples use the **Claude Agent SDK** (the Claude Code agent harness as a library) or a plain tool-use loop on the **Messages API**, with tools exposed through **MCP (Model Context Protocol)** servers. Prices in the calculator are illustrative list prices for teaching. Check the current pricing page and your organization's rate limits before using them for a real budget, and check which services your contracts cover for regulated data (for example a HIPAA business associate agreement).

## Repository map

```
.
├── README.md                          you are here
├── 00-reference-architecture/
│   ├── README.md                      layered blueprint, request lifecycle
│   ├── 01-prototype-to-production.md  maturity stages and readiness gates
│   ├── 02-component-lld.md            low-level design of every shared component
│   ├── 03-security-and-guardrails.md  threat model, OWASP LLM Top 10, layered guardrails
│   ├── 04-scaling-to-1m-requests.md   capacity math, autoscaling, cost, failover
│   ├── 05-production-readiness.md     sign-in (OAuth 2.0, OIDC, SSO), rate limits, guardrails, Kubernetes, 1M to 5M
│   └── visual-guide.md                animated diagrams of every component
├── 01-healthcare/                     README, lld, security-guardrails, scale-1m, visual-guide, production-readiness
│   └── gcp-agentic-platform/          build it on Google Cloud in Doha: 6 phases, Terraform, GKE, MCP, safety gate, DR
├── 02-banking/
├── 03-airline/
├── 04-ecommerce/
├── 05-insurance/
├── assets/                            19 animated SVG diagrams
├── agent-demos/                       one Node.js demo per domain, built in 14 steps with a picture per step
├── beyond-prompt-engineering/         five-stage course: lessons, demo scripts, labs, cert prep, trainer guide, capstone
├── llm-to-graph/                      short lesson: LLM, prompt, agent, loop, graph, with tradeoffs and an offline lab
├── ml-foundations/                    the maths behind ML for agent builders: nine lessons, animated pictures, ten offline labs
├── self-improving-agents/             test-time compute, verifiers, repair loops, search, memory, long-horizon evals: eight lessons, nine offline labs
├── problem-to-production/             playbook: eight stages from problem statement to go-live, with labs, templates and Docker
├── interview-prep/                    93 scenario interview questions with model answers for AI Architect and FDE roles, rubric, mock guide
├── implementations/                   runnable starter code (see its README)
│   ├── agentcore/                     shared core: guardrails, cache, router, agent loop, tool gateway, policy
│   ├── domains/                       healthcare, banking, airline, ecommerce, insurance
│   ├── run.py, server.py              CLI and an HTTP API with sign-in, rate limits, health checks and metrics
│   ├── Dockerfile                     non-root, read-only container image (shared; each domain folder has its own too)
│   ├── tests/                         unit tests and every domain's evals
│   └── CLAUDE.md                      notes for building on it with Claude Code
├── deploy/                            Docker Compose, Kubernetes (per-domain overlays, HPA), Envoy Gateway, CI example
├── docs/
│   ├── teaching-guide.md              lesson plan and student exercises
│   ├── interview-questions.md         system design interview questions with hints
│   └── glossary.md
└── tools/
    ├── capacity_calculator.py         capacity and cost model behind every scale-1m.md (--growth for 1M, 2M, 5M)
    ├── check_deploy.py                offline check of the deploy/ files
    ├── gen_agent_demos.py             generates agent-demos/ from agent_demo_templates/ and agent_demo_specs.py
    ├── gen_course_visuals.py          generates the course's animated SVGs in beyond-prompt-engineering/assets/
    ├── gen_n8n_workflows.py           generates the course's n8n workflows from its triage rules
    └── gen_visuals.py                 generates the animated SVGs in assets/
```

## Design principles used everywhere

1. **Start simple.** Use a single model call or a fixed workflow when it is enough. Reach for an agent only when the task needs open-ended, multi-step decisions.
2. **The model proposes, deterministic code disposes.** Money, medicine, safety and legal decisions are checked by rules engines and people, never by the model alone.
3. **Least agency.** Each agent gets only the tools it needs, each tool gets only the permissions it needs, and every write is scoped to the end user's identity.
4. **Defence in depth.** Guardrails sit at the gateway, before the model, around every tool call, after the model and in the audit trail.
5. **Everything is a trace.** Every prompt, tool call, decision and cost is observable and replayable.
6. **Evals are the test suite.** No prompt, model or tool change ships without passing the offline evaluation gate.
7. **Design for the surge, pay for the average.** Queues, caches and model routing absorb peaks; autoscaling and tiered models keep the bill proportional to real work.

## Disclaimer

This is educational material. The architectures are illustrative, not legal, medical or compliance advice. Regulations named here (HIPAA, PCI DSS, EU261, the EU AI Act and others) change; confirm current requirements with qualified counsel before building a real system.
