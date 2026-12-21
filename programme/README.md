# Programme guide: Agentic AI for the enterprise

This repository holds four courses. This guide puts them on one learning path with hours, levels,
prerequisites, measurable objectives, delivery formats, assessment and completion criteria, so a
training buyer or co-trainer can plan a cohort from one page. Nothing in the courses was changed to
build it.

| Document | What it is for |
|---|---|
| [Learning objectives](learning-objectives.md) | Each course's own outcomes with a Bloom level and where each is assessed |
| [Pre-course diagnostic](assessments/pre-course-diagnostic.md) | Places learners on the right track (not graded) |
| [Architecture track assessment](assessments/architecture-assessment.md) | Post-course test for the System Design track, which had none |
| [Answer key](assessments/answer-key.md) | Keep private for real cohorts |
| [Feedback form](assessments/feedback-form.md) | Kirkpatrick level 1 |
| [Accessibility](../ACCESSIBILITY.md) | What works for learners with disabilities and what to offer instead |
| [`run_all_checks.py`](../run_all_checks.py) | Every offline check in the repository in one command |

## The four courses

| Track | Level | Hours | Audience | Prerequisites | Trainer guide | Assessment |
|---|---|---|---|---|---|---|
| [Beyond Prompt Engineering](../beyond-prompt-engineering/README.md) | Practitioner | 18 (5 stages of 3 hours, capstone 3 hours) | IT professionals who already prompt well | Prompting basics ([My-Anthropic-Training](https://github.com/umahanish/My-Anthropic-Training) Modules 1 to 3 or equivalent) | [trainer-guide.md](../beyond-prompt-engineering/trainer-guide.md) | Stage quizzes, cert-prep self-checks, capstone rubric |
| [Agent Harness Engineering](../agent-harness-engineering/README.md) | Advanced | 7 to 8, capstone 2 to 3 | Engineers who have built a basic tool-calling agent | Python; the agent loop (My-Anthropic-Training Modules 4 and 8) | [trainer-guide.md](../agent-harness-engineering/trainer-guide.md) | Lab checks (`check.py`), quiz, capstone rubric |
| [Inference Engineering](../inference-engineering/README.md) | Advanced | 8 (one day) or two half days, capstone extra | Engineers, platform teams, architects who budget or serve models | Python; API basics (Module 4) | [trainer-guide.md](../inference-engineering/trainer-guide.md) | Lab checks, 32-question [quiz](../inference-engineering/quiz.md), capstone rubric |
| [Agentic System Design](../00-reference-architecture/README.md) | Advanced | 9 (six 90-minute sessions), plus up to 6 for the hands-on labs | Architects, senior engineers, technical leads | REST, databases, queues, cloud basics; an agent built once | [teaching-guide.md](../docs/teaching-guide.md) | [Architecture assessment](assessments/architecture-assessment.md), capstone rubric in the teaching guide |

A short bridge lesson, [From LLM to graph](../llm-to-graph/README.md) (about 3 hours with its lab,
practitioner to advanced), teaches when to use a prompt, an agent, a loop or a graph and what each costs.
It fits after Beyond Prompt Engineering stage 3 or before Agentic System Design, and has its own
[trainer guide](../llm-to-graph/trainer-guide.md) and 12-question [quiz](../llm-to-graph/quiz.md).

A foundation module, [Machine Learning Foundations](../ml-foundations/README.md) (one day or three
2.5-hour sessions, foundation to practitioner), teaches the nine formulas behind retrieval, routing,
guardrail alarms, escalation and model training, each tied to where it appears in an agent, with ten
offline labs. Take it before Inference Engineering or alongside Beyond Prompt Engineering stages 1 to 3.
It has its own [trainer guide](../ml-foundations/trainer-guide.md), 30-question [quiz](../ml-foundations/quiz.md)
and [learning objectives](../ml-foundations/README.md#learning-objectives).

An advanced module, [Self-Improving Agents](../self-improving-agents/README.md) (one day or three
2.5-hour sessions, practitioner), turns the ideas of Stanford's CS329A course into practice: repeated
sampling, choosing and checking answers, repair loops, planning as search, self-improvement loops and
reward hacking, agent memory, and evaluating long tasks, with nine offline labs. Take it after Agent
Harness Engineering, alongside Inference Engineering. It has its own
[trainer guide](../self-improving-agents/trainer-guide.md), 24-question [quiz](../self-improving-agents/quiz.md)
and [learning objectives](../self-improving-agents/README.md#learning-objectives).

A capstone playbook, [Problem to Production](../problem-to-production/README.md) (eight sessions of
about 3 hours plus a capstone, advanced), takes one agent from problem statement to go-live and ties the
four courses together. Take it after Agentic System Design, or alongside it. It has its own
[trainer guide](../problem-to-production/trainer-guide.md), 32-question [quiz](../problem-to-production/quiz.md)
and [capstone](../problem-to-production/capstone.md).

A cloud build-out, the [Production LLM Blueprint](../production-llm-blueprint/README.md) (eight sessions
of about 3 hours plus a capstone, advanced), deploys the same agent on AWS, Azure or Google Cloud in
sixteen steps: Terraform, Kubernetes with GPUs, identity, zero trust, guardrails, MLOps, testing the LLM,
three pipelines and scaling to 1 million users. Take it after Problem to Production stages 1 to 5. It has
its own [trainer guide](../production-llm-blueprint/trainer-guide.md), 30-question
[quiz](../production-llm-blueprint/quiz.md), [capstone](../production-llm-blueprint/capstone.md) and
[learning objectives](../production-llm-blueprint/README.md#learning-objectives).

The final step before job interviews is [Interview preparation](../interview-prep/README.md): 93
scenario-based Agentic AI and ML questions with model answers for AI Architect and Forward Deployed
Engineer roles at 4 to 8 years, with an answer framework, a [scoring rubric](../interview-prep/scoring-rubric.md),
a [mock interview guide](../interview-prep/mock-interview-guide.md) for trainers and a four-week study plan.

The five [domain scenarios](../README.md#repository-map), the [agent demos](../agent-demos) and the
[starter code](../implementations/README.md) support the System Design track and can be used as
case studies in the others.

## Learning path

```mermaid
flowchart LR
    F["Foundations<br/>My-Anthropic-Training M1 to M3"] --> P["Beyond Prompt Engineering<br/>practitioner, 18 h"]
    F --> B["Builder<br/>My-Anthropic-Training M4 to M8"]
    P --> B
    B --> H["Agent Harness Engineering<br/>7 to 10 h"]
    B --> I["Inference Engineering<br/>8 h"]
    H --> A["Agentic System Design<br/>9 to 15 h, capstone"]
    I --> A
    A --> E["Enterprise and operations<br/>My-Anthropic-Training M9, M10"]
```

| Role | Recommended path | Total hours (approx.) |
|---|---|---|
| Business analyst, service desk lead, product owner | Foundations, Beyond Prompt Engineering | 32 |
| Software engineer | Foundations, Builder, Agent Harness Engineering, Inference Engineering | 58 |
| Solution or enterprise architect | Foundations, Builder (Modules 4 and 8), Agent Harness Engineering, Agentic System Design, Modules 9 and 10 | 59 |
| Platform or SRE engineer | Builder (Modules 4 and 7), Inference Engineering, Agentic System Design sessions 5 and 6, Module 10 | 28 |

Hours for My-Anthropic-Training modules come from its syllabus. Check that repository's programme
guide for its current figures.

## Delivery formats

Each track's trainer guide has its own session plans. For a programme:

- **One track per week, part time:** one 3 to 4 hour session twice a week.
- **Bootcamp:** one day per track (Beyond Prompt Engineering needs five days, or six with the capstone).
- **Executive briefing (half a day):** System Design sessions 1 and 4, the inference cost lesson (6), and the Beyond Prompt Engineering ROI stage (5) as demos.

Plan one trainer for up to 16 learners, plus a lab assistant above that.

## Completion criteria

A learner completes a track when they:

1. attend at least 80% of the contact hours,
2. pass every lab check the track has (`check.py`, the lab's own command) or get the trainer's sign-off on the lab,
3. score at least 70% on the track's quiz or assessment, and
4. reach the pass mark of the track's capstone rubric (18 of 24 in Beyond Prompt Engineering, 70 of 100 in Agent Harness Engineering), or 60% where the rubric sets none (Inference Engineering, System Design).

The certificate of completion is the trainer's own. It is not a vendor certification.

## Certification mapping

Beyond Prompt Engineering maps each stage to a vendor credential, checked on December 12, 2026: see
[certifications.md](../beyond-prompt-engineering/certifications.md). For Claude certifications, see the
programme guide in My-Anthropic-Training. Exams change; check the official pages before each cohort.

## Evaluating the programme (Kirkpatrick)

| Level | Measure | Instrument |
|---|---|---|
| 1 Reaction | Relevance, pace, labs, trainer | [Feedback form](assessments/feedback-form.md) |
| 2 Learning | Diagnostic to post-course gain; lab checks; capstone scores | Diagnostic, quizzes, `check.py`, rubrics |
| 3 Behaviour | One design, harness change, inference plan or business case used at work within 90 days | Manager check-in at 30 and 90 days |
| 4 Results | Agreed with the sponsor up front, for example cost per task, incidents stopped by guardrails, time to first production agent | Sponsor report |

## Checking the repository

```bash
python run_all_checks.py
```

Runs every track's offline checks, the starter code tests and mock evals, the deploy file check and a
relative-link check. No API key and no cost. The same command runs on every pull request.
