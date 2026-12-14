# Learning objectives

The outcomes below are each course's own, copied from its README or trainer guide, with the Bloom
level (revised taxonomy) and where it is assessed. Where a course words an outcome as a topic, it is
restated as something the learner does.

## Beyond Prompt Engineering (practitioner)

| By the end, learners will be able to | Bloom | Assessed by |
|---|---|---|
| Build a grounded, cited, memory-aware assistant and explain every part of its context | Create, Understand | Stage 1 lab, quiz, AB-730 self-check |
| Build and run a ticket triage workflow in n8n or Power Automate | Create | Stage 2 lab, workflow milestone |
| Build an agent with knowledge, a topic, tools and an approval step, in Copilot Studio and in code | Create | Stage 3 lab, APL-6006 self-check |
| Compare three systems on accuracy, privacy and safety, and write a release gate | Evaluate | Stage 4 lab, scorecard |
| Score use cases, build an ROI model with scenarios, and write a one-page business case | Evaluate, Create | Stage 5 lab, AB-731 self-check |
| Present a working service desk copilot with evidence and a business case | Create | Capstone rubric, pass 18 of 24 |

## Agent Harness Engineering (advanced)

| By the end, learners will be able to | Bloom | Assessed by |
|---|---|---|
| Explain the agent loop and every stop reason, and why history must be append-only | Understand | Lab 1, quiz |
| Design tools that fail softly: validated inputs, errors returned to the model, output spilled to a file | Create | Lab 2 check |
| Write a permission policy and explain why deny rules win even in bypass mode | Apply, Understand | Permission lab check |
| Use hooks for guardrails a prompt cannot guarantee | Create | Hook lab check, injection demo |
| Keep a long task inside a small context window with compaction, without losing facts | Apply | Compaction lab check |
| Delegate to subagents under the same permission gate and budget | Apply | Subagent lab check |
| Trace a run into spans and gate a release with a code-graded eval harness | Create | Eval lab, `run_evals.py` |
| Map each part to the Claude Agent SDK and Claude Code, and decide what to build versus configure | Evaluate | Chapter 2, capstone rubric, pass 70 of 100 |

## Inference Engineering (advanced)

| By the end, learners will be able to | Bloom | Assessed by |
|---|---|---|
| Explain prefill and decode, TTFT and TPOT, and why decode is memory-bound | Understand | Lab 1, quiz |
| Size the KV cache and the users a GPU can hold | Apply | Lab 2 |
| Explain continuous batching, chunked prefill and preemption | Understand | Lab 3 |
| Choose between quantization, speculative decoding and prefix caching | Evaluate | Lab 4 |
| Measure p50 and p99 TTFT and TPOT, find the knee and plan on goodput | Analyse | Lab 5 |
| Price a request on the Claude API and on self-hosted GPUs, and compare serving stacks | Evaluate | Lab 6 |
| Model an agent loop's load, apply caching and routing rules, and size a fleet | Analyse, Create | Lab 7, Lab 10 |
| Measure what output length costs and cut it with a style rule without losing facts | Analyse | Lab 8 |
| Value a task, forecast token demand and check the margin a price leaves | Evaluate | Lab 9, capstone rubric |

## Agentic System Design (advanced)

| By the end, learners will be able to | Bloom | Assessed by |
|---|---|---|
| Decide when to use a single call, a workflow, an agent or multiple agents | Evaluate | Session 1 activity, assessment Q1 to Q4 |
| Draw a production architecture for an agentic system and explain each layer | Create, Understand | Session 2, capstone diagrams |
| Design guardrails, authorization and human-in-the-loop controls for a regulated domain | Create | Session 4 red-team exercise, capstone |
| Estimate capacity and cost for 1M requests a day and design for peak traffic | Apply, Analyse | Session 5 calculator exercises, assessment |
| Plan the path from prototype to production with clear readiness gates | Create | Session 3 gate checklists, capstone |
