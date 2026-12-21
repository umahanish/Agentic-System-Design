# Self-Improving Agents: test-time compute, verification, search and evaluation

How an agent gets better answers **while it runs**: make several attempts, check them, pick well, repair from feedback, search instead of guessing, remember what matters, learn only from checked work, and be measured on whole tasks. Eight lessons for IT professionals who build or review agentic systems, each with an animated picture, the one formula behind it, and an offline lab.

![Self-improving agents: eight ideas, one picture each](assets/self-improving-poster.svg)

> **Why this matters for agents.** A model call is a sample, not an answer. Teams that ship reliable agents spend extra compute on purpose (retries, tests, search) and spend it where it pays. The hard part is rarely generating a right answer: it is **knowing which answer is right**. Every lesson here comes back to the check you trust, because the check sets the ceiling.

| | |
|---|---|
| **Level** | Practitioner |
| **Audience** | Engineers, architects and technical leads who build, review or buy agentic AI systems |
| **Pictures** | An animated picture for each lesson, a [one-page poster](assets/self-improving-poster.svg) and a [map of the loop](assets/self-improving-loop.svg); all in the [visual guide](visual-guide.md) |
| **Prerequisites** | Python basics. Helpful: lessons 4 to 6 of [Machine Learning Foundations](../ml-foundations/README.md) (Bayes, logistic regression, entropy) |
| **Time** | One day (about 7 hours with labs), or three 2.5-hour sessions. See the [trainer guide](trainer-guide.md) |
| **Runs on** | Python 3.10 or newer, standard library only, no API key, no network, no GPU |

## Where it comes from

The topics follow Stanford's **CS329A: Self-Improving AI Agents** (Autumn 2025, Prof. Aakanksha Chowdhery and Prof. Azalia Mirhoseini), whose syllabus is public at [cs329a.stanford.edu](https://cs329a.stanford.edu/). That course is a research seminar on recent papers; this module turns its ideas into practice for people who build agents at work. The text, examples, pictures and data are original. See [sources](sources.md) for the papers each lesson draws on, and what is made up for teaching.

## The eight lessons

| # | Lesson | You will be able to | In an agent | Lab |
|---|---|---|---|---|
| 1 | [Repeated sampling](lessons/01-repeated-sampling.md) | Compute coverage for k attempts and what they cost | Retries, parallel attempts, best-of-N | [Lab 1](labs/README.md#lab-1-repeated-sampling) |
| 2 | [Choosing the answer](lessons/02-choosing-the-answer.md) | Explain the generation-verification gap; pick by vote or by check | Picking among attempts, self-consistency | [Lab 2](labs/README.md#lab-2-choosing-the-answer) |
| 3 | [Weak verifiers](lessons/03-weak-verifiers.md) | Combine noisy checks in log-odds; check steps, not just results | Tests, LLM judges, reward models, process checks | [Lab 3](labs/README.md#lab-3-weak-verifiers) |
| 4 | [Learning from feedback](lessons/04-feedback-loops.md) | Model a repair loop; decide when to stop | ReAct, run-the-tests loops, coding agents | [Lab 4](labs/README.md#lab-4-learning-from-feedback) |
| 5 | [Planning as search](lessons/05-planning-search.md) | Compare greedy, beam and best-first search; choose wider or deeper | Multi-step plans, incident runbooks | [Lab 5](labs/README.md#lab-5-planning-as-search) |
| 6 | [Self-improvement loops](lessons/06-self-improvement.md) | Filter generated work by a check; spot reward hacking | Prompt and agent tuning, synthetic data | [Lab 6](labs/README.md#lab-6-self-improvement-loops) |
| 7 | [Memory for agents](lessons/07-agent-memory.md) | Keep a context inside a token budget; page out and recall | Long chats, long-running agents | [Lab 7](labs/README.md#lab-7-memory-for-agents) |
| 8 | [Long-horizon tasks](lessons/08-long-horizon.md) | Explain compounding error; read a 50% time horizon; grade pairwise | Evaluating agents on real work | [Lab 8](labs/README.md#lab-8-long-horizon-tasks) |

**Lab 9** puts lessons 1, 2 and 4 together: a [compute budget for a coding agent](labs/README.md#lab-9-a-compute-budget-for-a-coding-agent) that shares attempts across tasks of different difficulty, stops as soon as the tests pass, and shows what a looser cap or a weaker check costs.

## Learning objectives

By the end, a learner can:

1. Compute how many attempts a task needs for a target success rate, and what they cost.
2. Explain why picking the right attempt is harder than generating one, and why a majority vote fails on a common mistake.
3. Combine several imperfect checks into one confidence, weighting each by its true and false pass rates.
4. Design a repair loop with execution feedback, a cap on rounds and a hand-over to a person.
5. Choose between acting greedily and searching over plans, and explain what the final check adds.
6. Explain reward hacking (Goodhart's law) in a self-improvement loop and how a held-out, human-graded set guards against it.
7. Keep an agent's working context inside a token budget with pinning, paging and recall.
8. Explain why per-step reliability compounds, and read a "50% time horizon" or a pairwise win rate critically.

## Run it in two minutes

```bash
cd self-improving-agents/labs
python3 lab01_repeated_sampling.py
python3 lab02_choosing_the_answer.py
python3 lab06_self_improvement.py
python3 lab09_compute_budget.py       # the capstone
python3 check.py lab01                # after you write the exercise
python3 ../run_all_checks.py          # pre-flight: tests, labs, pictures, links
```

## How the ideas fit together

```mermaid
flowchart LR
    T[Task] --> S["1 Attempt k times"]
    S --> V["3 Check each attempt<br/>tests, judges, steps"]
    V --> P["2 Pick: vote among<br/>attempts that pass"]
    P -->|passed| OUT[Ship]
    P -->|nothing passed| R["4 Repair with the error"]
    R --> V
    R -->|cap reached| H[Hand over to a person]
    T -.->|multi-step| PL["5 Search over plans"]
    PL --> S
    M["7 Memory: budget, page, recall"] -.-> S
    OUT -.->|checked work only| L["6 Learn: examples, prompts"]
    L -.-> S
    E["8 Evaluate whole tasks<br/>time horizon, pairwise"] -.-> OUT
    B["Lab 9: spend attempts<br/>where they help"] -.-> S
```

![How an agent improves itself at run time](assets/self-improving-loop.svg)

## What is in this folder

| File or folder | Use it for |
|---|---|
| [`lessons/`](lessons/) | Eight lessons: the idea, the formula, a worked example, uses in agents, pitfalls and self-check questions |
| [`labs/`](labs/README.md) | Nine labs, exercises with a checker that names the fix, solutions and tests |
| [`visual-guide.md`](visual-guide.md) | Every picture in one place, with a text equivalent, for slides |
| [`cheat-sheet.md`](cheat-sheet.md) | The formulas, the design rules and the numbers to remember on one page |
| [`quiz.md`](quiz.md) | 24 questions with folded answers |
| [`trainer-guide.md`](trainer-guide.md) | Timings, teaching moments, likely questions and a 5-minute live demo |
| [`sources.md`](sources.md) | The course and papers behind each lesson, and what is made up for teaching |
| [`run_all_checks.py`](run_all_checks.py) | One command that checks everything before you teach |
| [`tools/`](tools/) | Generators for the pictures and the exercise files |

## Where it fits

Take it after [Agent Harness Engineering](../agent-harness-engineering/README.md) (the loop, tools and evals it builds on) and alongside [Inference Engineering](../inference-engineering/README.md) (what each extra attempt costs in tokens and latency). It deepens stage 4 of [Beyond Prompt Engineering](../beyond-prompt-engineering/README.md) (evaluation) and feeds the evaluation and cost questions in [Interview preparation](../interview-prep/README.md).

All tasks, check rates and results are small, made up for teaching, and the same on every laptop. They are not measurements of any real model; see [sources](sources.md).
