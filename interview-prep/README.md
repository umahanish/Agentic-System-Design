# Interview preparation: scenario-based Agentic AI and ML questions for Architects and FDEs

This part prepares students with 4 to 8 years of experience for **AI Architect** and **Forward
Deployed Engineer (FDE)** interviews. Every question is a real-world scenario, not a definition: a system
that misbehaves, a client who pushes back, a bill that tripled, a design for millions of users. Each one
comes with a strong model answer, what separates a strong answer from a weak one, and the follow-ups an
interviewer will ask next.

![93 scenario questions in 11 topics, by role](assets/question-map.svg)

| | |
|---|---|
| **Roles** | AI or agentic solutions architect; forward deployed engineer (also called solutions engineer or deployment engineer at some companies) |
| **Experience** | Core: 4 to 6 years. Senior: 6 to 8 years |
| **What you get** | 93 scenario questions with model answers, 6 full whiteboard cases, 13 questions on the newest threats to AI systems, an answer framework, a scoring rubric, a mock interview guide, a four-week study plan and the numbers to know |
| **Time** | Four weeks at about 8 hours a week for a student; one 3-hour classroom session for a trainer to introduce it |
| **Runs on** | Reading only. The optional mock picker needs Python 3.10 or newer, standard library only |

## How the two roles differ in an interview

| | AI Architect | Forward deployed engineer |
|---|---|---|
| **The job** | Owns the design across teams: architecture, standards, trade-offs, reviews | Makes AI work inside a customer's organisation: discovery, building, deploying, hand-over |
| **What interviews weigh most** | System design at scale, security, cost, evaluation, influence | Practical engineering, integration, customer handling, judgement under pressure |
| **Typical extra rounds** | A second design round, a stakeholder round | Coding, an open-ended case, a customer role-play |
| **Where to start here** | [Whiteboard cases](banks/10-whiteboard-cases.md), [architecture](banks/01-agent-architecture.md), [cost and scale](banks/05-inference-cost-and-scale.md) | [Customer scenarios](banks/08-fde-customer-scenarios.md), [RAG](banks/02-rag-and-knowledge.md), [operations](banks/06-observability-and-incidents.md) |

![What an interview loop usually contains](assets/interview-loops.svg)

## Start here

1. Read the **[answer framework](answer-framework.md)**: six steps that work for any scenario.
2. Learn the **[numbers to know](numbers-to-know.md)**: sizing, latency, cost and reliability.
3. Work through the banks below with the **[four-week prep plan](prep-plan.md)**.
4. Get scored in mock interviews with the **[scoring rubric](scoring-rubric.md)** and the
   **[mock interview guide](mock-interview-guide.md)**.
5. Find any question in the **[question index](question-index.md)**.

## The question banks

| # | Bank | Questions | What it covers |
|---|---|---|---|
| 1 | [Agent architecture, tools, MCP and multi-agent](banks/01-agent-architecture.md) | AR-01 to AR-10 | Workflow or agent, loops, multi-agent, tool design, MCP platforms, durable workflows, memory, context, A2A, approvals |
| 2 | [RAG and knowledge](banks/02-rag-and-knowledge.md) | RG-01 to RG-08 | Debugging retrieval, freshness, permissions, tables, fine-tuning versus RAG, Arabic and English, multi-hop, citations |
| 3 | [Evaluation and quality](banks/03-evaluation-and-quality.md) | EV-01 to EV-07 | Eval gates, model judges, no test data, trajectory evals, model switches, offline versus online, flaky tests |
| 4 | [Security, guardrails and zero trust](banks/04-security-and-guardrails.md) | SG-01 to SG-08 | Indirect prompt injection, zero trust per turn, data leaks through tools, chatbot promises, PII, red teaming, EU AI Act, coding agents |
| 5 | [Inference, cost and scale](banks/05-inference-cost-and-scale.md) | SC-01 to SC-08 | Sizing 1 million requests a day, cost spikes, self-hosting, voice latency, rate limits, KV cache, pricing, 20 times surges |
| 6 | [Observability, incidents and operations](banks/06-observability-and-incidents.md) | OB-01 to OB-07 | Tracing, drift, SLOs and burn rates, incident response, prompt canaries, circuit breakers, cost alerts |
| 7 | [ML fundamentals in scenario form](banks/07-ml-fundamentals.md) | ML-01 to ML-10 | Imbalance, leakage, training-serving skew, drift, LLM or classifier, fine-tuning small models, embeddings, A/B tests, explanations, few labels |
| 8 | [Forward deployed: customer scenarios](banks/08-fde-customer-scenarios.md) | FD-01 to FD-10 | Discovery, scoping, security blocks, messy data, resistant teams, demo pressure, saying no, client networks, hand-over, business cases |
| 9 | [Behavioural scenarios](banks/09-behavioural.md) | BH-01 to BH-06 | Mistakes in production, disagreement, customer expectations, leading without authority, trade-offs, why this role |
| 10 | [Whiteboard design cases](banks/10-whiteboard-cases.md) | WB-01 to WB-06 | 45-minute rounds: bank customer agent, enterprise knowledge assistant, multi-agent claims, eight weeks at a hospital, a secure tool platform for agents, a private GPU platform for a ministry |
| 11 | [Emerging threats: AI supply chain, cyber and infrastructure](banks/11-emerging-threats.md) | TH-01 to TH-13 | Malicious MCP servers, tool poisoning, MCP client exploits, invented packages, poisoned agent skills, AI-run attacks, agent identities, model weights, exposed inference servers, memory poisoning, browser agents, deepfake approvals, and a drill for an attack you have never seen |

Every question has the same parts, so students always know where to look:

- **Role, level and time** for the answer.
- **The scenario**, as the interviewer would say it.
- **What the interviewer is testing.**
- **A model answer**, in numbered steps.
- **Strong versus weak**: a table of what each kind of answer does.
- **Follow-ups**: the next questions to expect.
- **Go deeper**: links to the modules in this repo that teach the topic properly.

## For trainers

- Run mocks with the picker. The same seed always gives the same balanced set:

  ```bash
  python3 interview-prep/tools/questions.py mock --role fde --level senior --minutes 60 --seed 7
  python3 interview-prep/tools/questions.py stats
  ```

- Score every answer on the same dimensions with the [scoring rubric](scoring-rubric.md).
- Ask students to answer before they read the model answer; the value is in the attempt.
- Use the [question index](question-index.md) to build your own sets by topic, role and level.

![Scoring rubric](assets/scoring-rubric.svg)

## How this part links to the rest of the repo

The model answers are short on purpose. Each "Go deeper" line points to the module that teaches the
topic in full:

| Topic in an interview | Where to study it |
|---|---|
| The layers of an agentic system | [Reference architecture](../00-reference-architecture/README.md) |
| From demo to production | [Problem to Production playbook](../problem-to-production/README.md) |
| Tokens, serving, latency and cost | [Inference Engineering](../inference-engineering/README.md) |
| The agent loop, tools, permissions and hooks | [Agent Harness Engineering](../agent-harness-engineering/README.md) |
| When an agent is the wrong answer | [From LLM to graph](../llm-to-graph/README.md) |
| Context, workflows, evals and business cases | [Beyond Prompt Engineering](../beyond-prompt-engineering/README.md) |
| Domain examples | [Healthcare](../01-healthcare/README.md), [Banking](../02-banking/README.md), [E-commerce](../04-ecommerce/README.md), [Insurance](../05-insurance/README.md) and the [agent demos](../agent-demos/README.md) |
| Shorter discussion prompts | [Interview and discussion questions](../docs/interview-questions.md) |

## Keeping it current

Facts that change, such as protocol versions, prices and regulation dates, are listed with their
sources and the date they were checked in [sources](sources.md). Check them again before each course.

Run the checks after any change:

```bash
python3 interview-prep/run_all_checks.py
```

The checks fail if a question is missing a part, an ID is reused, the index or a picture is out of date,
or a link or section name is broken. To add a question, copy one from a bank, give it the next ID, then
run `python3 interview-prep/tools/questions.py index` and `python3 interview-prep/tools/gen_visuals.py`.
