# From LLM to graph: the tradeoffs of each step

A short bridge lesson (about 3 hours with the lab) on the system you build around a model, taught as a
five-rung ladder: **LLM, prompt, agent, loop, graph**. For each rung it shows what you add, what it fixes,
and what it costs in money, latency, reliability, repeatability, debuggability and human time, and when
**not** to climb.

The ladder circulates on X as "Andrej Karpathy's Stanford lecture". His real Stanford talk
(CS25, "Introduction to Transformers", January 10, 2023) does not contain it. The lesson explains what he
did say and treats the ladder as a teaching device, not as his model. See [sources](sources.md).

![From LLM to graph](assets/llm-to-graph.svg)

| | |
|---|---|
| **Level** | Practitioner to advanced |
| **Audience** | Engineers, architects and technical leads who design AI features |
| **Prerequisites** | Prompting basics and one tool-calling agent built or read ([Beyond Prompt Engineering](../beyond-prompt-engineering/README.md) stages 1 to 3 are enough) |
| **Time** | Lesson 75 minutes, lab 60 to 90 minutes, quiz 15 minutes |
| **Runs on** | Python 3.10 or newer, standard library only, no API key, no network |

## Learning objectives

By the end, a learner can:

1. Name the five rungs and say what each adds to the one below it.
2. Explain, with numbers from the lab, how each rung changes cost, latency (p50 and p95), correctness,
   safety, repeatability and human time.
3. Name one failure mode each rung introduces and the control that contains it (guardrails, a checker and
   stop rule, a policy gate, a human fallback).
4. Choose the lowest rung that meets a stated quality, safety and latency bar, and justify it.
5. Explain why "a graph is always the answer" is wrong, and when a loop or an agent node fits better.

## Files

| File | What it is |
|---|---|
| [lesson.md](lesson.md) | The lesson: where the framing comes from, the five rungs, the tradeoffs side by side, how to choose |
| [labs/README.md](labs/README.md) | The lab guide: one helpdesk task solved five ways, five steps, exercises |
| [visual-guide.md](visual-guide.md) | Every picture with a Mermaid or table equivalent |
| [trainer-guide.md](trainer-guide.md) | Session plan, teaching moments, likely questions |
| [quiz.md](quiz.md) | 12 questions with answers |
| [sources.md](sources.md) | What was checked, when, and what is modelled rather than measured |
| [`run_all_checks.py`](run_all_checks.py) | Every offline check for this lesson |

## Quick start

```bash
cd llm-to-graph/labs
python3 lab_ladder.py                 # five steps, about one second
python3 check.py                      # check your exercise answers
python3 ../run_all_checks.py          # all checks for this lesson
```

## Where it fits

It sits between [Beyond Prompt Engineering](../beyond-prompt-engineering/README.md) (which teaches context,
workflows and agents one at a time) and the [Agent Harness Engineering](../agent-harness-engineering/README.md)
and [Inference Engineering](../inference-engineering/README.md) modules (which go deep on the loop and on what
each model call costs). It can also open a System Design cohort as the "why so many boxes?" session.
