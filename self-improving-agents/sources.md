# Sources

## What this module is based on

The topics follow **Stanford CS329A: Self-Improving AI Agents** (Autumn 2025), taught by Prof. Aakanksha Chowdhery and Prof. Azalia Mirhoseini. Its public site, [cs329a.stanford.edu](https://cs329a.stanford.edu/), lists the schedule, the readings for each session and the guest lectures; several lectures are also on Stanford Online's YouTube channel. The course is a research seminar. This module is a practitioner's companion to it: the text, examples, pictures, code and data here are original, and no slide, figure or number was copied from the course.

| Lesson | CS329A session | Readings it draws on (titles as on the course site) |
|---|---|---|
| 1 Repeated sampling | Test-time compute scaling | Large Language Monkeys: Scaling Inference Compute with Repeated Sampling; Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters; Archon |
| 2 Choosing the answer | Robust verification; agentic frameworks for software engineering | Shrinking the Generation-Verification Gap with Weak Verifiers; Training Verifiers to Solve Math Word Problems; CodeMonkeys: Scaling Test-Time Compute for Software Engineering |
| 3 Weak verifiers | Robust verification | Shrinking the Generation-Verification Gap with Weak Verifiers; Let's Verify Step by Step; Math-Shepherd |
| 4 Learning from feedback | Learning from feedback with tools and code | ReAct: Synergizing Reasoning and Acting in Language Models; RLEF: Grounding Code LLMs in Execution Feedback with Reinforcement Learning; Constitutional AI: Harmlessness from AI Feedback |
| 5 Planning as search | Multi-step reasoning and planning | Language Agent Tree Search; ADaPT: As-Needed Decomposition and Planning with Language Models; SPRINT; Wider or Deeper? Scaling LLM Inference-Time Compute with Adaptive Branching Tree Search |
| 6 Self-improvement loops | Train-time scaling; open-ended evolution of self-improving agents | STaR: Bootstrapping Reasoning With Reasoning; Automated Design of Agentic Systems; The AI Scientist; AlphaEvolve |
| 7 Memory for agents | Augmenting agents with memory | MemGPT: Towards LLMs as Operating Systems; Cartridges; CacheBlend |
| 8 Long-horizon tasks | Agentic evaluations and long-horizon tasks | Measuring AI Ability to Complete Long Tasks (METR); GDPval; DeepScholar-Bench |

Not covered here: training models with reinforcement learning (DeepSeekMath, DAPO, SWiRL), GPU kernel generation (KernelBench) and robotics, which matter to model builders more than to teams building agents on hosted models.

For the maths these lessons lean on (Bayes' rule, logistic regression, entropy, gradient descent), see this repository's [Machine Learning Foundations](../ml-foundations/README.md) module.

## What is made up for teaching

Everything in [`labs/sia/data.py`](labs/sia/data.py) is small and invented so the effects are easy to see and the numbers are the same on every laptop:

- The **eight tasks**, their chance of being right and their spread of wrong answers are a simulation, not measurements of any model.
- The **check rates** (unit tests pass 90% of right and 5% of wrong answers, and so on) are example inputs, not measurements of any product.
- The **plan tree**, the **ticket-summary scoring rules**, the **airline chat** and the **booking reference** are fictional.
- The **two agents' long-task results** and the **pairwise outcomes** are invented. The time-horizon method follows METR's published approach, but the 31- and 88-minute horizons describe no real model.
- The **$0.03 per attempt** and **$15 per million tokens** are illustrative. Check current pricing before you budget.

## A claim this module does not repeat

A widely shared social media post paired a clip of a CS329A lecture with the caption that someone "built an AI agent in 20 minutes and sold it to Anthropic for $100k". We found nothing to support it: the course's public schedule has no such talk, the same caption has appeared on other accounts, and a fact-checking site rated it false. It is not used anywhere in this module.
