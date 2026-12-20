# Machine Learning Foundations: the maths behind agentic systems

Nine ideas from machine learning, one formula each, taught for IT professionals who build agents: what each formula means in plain words, a small worked example, an animated picture, and where it shows up in a real agentic system (RAG retrieval, routing, guardrails, escalation, evaluation, cost and training). Ten offline labs let every learner compute it on their own laptop.

![The maths behind machine learning, and where agents use it](assets/ml-maths-poster.svg)

> **Why this matters for agents.** Every agent you build leans on these ideas, often hidden inside a library: cosine similarity picks what goes into the prompt, nearest neighbours and logistic regression route and escalate, Bayes' rule says how far to trust a guardrail, entropy says when the agent should ask, regression budgets time and tokens, and gradient descent trained the model you call. Knowing the maths lets you set thresholds on purpose, explain decisions and spot the failure modes.

| | |
|---|---|
| **Level** | Foundation to practitioner |
| **Audience** | Engineers, architects, analysts and technical leads who build or review agentic AI systems |
| **Prerequisites** | Python basics (functions, lists, loops). School algebra. No calculus or statistics needed beforehand |
| **Time** | One day (about 7 hours with labs), or three 2.5-hour sessions. See the [trainer guide](trainer-guide.md) |
| **Runs on** | Python 3.10 or newer, standard library only, no API key, no network, no GPU |

## The nine lessons

| # | Lesson | You will be able to | In an agent | Lab |
|---|---|---|---|---|
| 1 | [Cosine similarity](lessons/01-cosine-similarity.md) | Compute cosine by hand; set a retrieval floor and a cache threshold | RAG retrieval, semantic cache | [Lab 1](labs/README.md#lab-1-cosine-similarity) |
| 2 | [Nearest neighbours](lessons/02-nearest-neighbours.md) | Label by a k-NN vote; choose k and the distance | Routing by example, few-shot selection, vector search | [Lab 2](labs/README.md#lab-2-nearest-neighbours) |
| 3 | [PCA projection](lessons/03-pca-projection.md) | Project onto principal components; read variance retained | See clusters, gaps and drift in embeddings | [Lab 3](labs/README.md#lab-3-pca) |
| 4 | [Bayes' rule](lessons/04-bayes-rule.md) | Update a prior with evidence; explain base-rate effects | How far to trust a guardrail alarm | [Lab 4](labs/README.md#lab-4-bayes-rule) |
| 5 | [Logistic regression](lessons/05-logistic-regression.md) | Turn a score into a probability; choose a threshold from precision and recall | Escalation to a person, model routing | [Lab 5](labs/README.md#lab-5-logistic-regression) |
| 6 | [Binary entropy and cross-entropy](lessons/06-binary-entropy.md) | Measure uncertainty in bits; read a cross-entropy loss | When the agent should ask; how LLMs are trained | [Lab 6](labs/README.md#lab-6-entropy) |
| 7 | [Linear regression and MSE](lessons/07-linear-regression.md) | Fit a line, score it with MSE, and use it | Budget latency, max_tokens and cost | [Lab 7](labs/README.md#lab-7-linear-regression) |
| 8 | [Partial derivatives](lessons/08-partial-derivative.md) | Derive and numerically check the slopes of a loss | What autograd computes during training | [Lab 8](labs/README.md#lab-8-partial-derivatives) |
| 9 | [Gradient descent](lessons/09-gradient-descent.md) | Train parameters step by step; choose a learning rate | How your classifiers, and LLMs, are trained | [Lab 9](labs/README.md#lab-9-gradient-descent) |

**Lab 10** puts lessons 1, 2, 5 and 6 together: a [ticket router for an agent](labs/README.md#lab-10-a-ticket-router-for-an-agent) that retrieves an article, votes on the team, measures its own doubt and decides whether to answer, route or hand over to a person, with every decision backed by a number you can log and tune.

## Learning objectives

By the end, a learner can:

1. State each of the nine formulas in plain words and compute a small example by hand.
2. Explain where each idea appears in an agentic system, with one concrete use.
3. Choose and justify a threshold (retrieval floor, cache hit, escalation, abstain) from the cost of each kind of mistake.
4. Explain why an accurate detector of a rare event is wrong most of the time it fires, and design around it.
5. Describe how a model is trained (loss, partial derivatives, gradient descent, learning rate) and read a training curve.
6. Implement each idea in about ten lines of Python, and name the library call they would use at work.

## Run it in two minutes

```bash
cd ml-foundations/labs
python3 lab01_cosine_similarity.py
python3 lab04_bayes.py
python3 lab09_gradient_descent.py
python3 lab10_ticket_router.py       # the agent router
python3 check.py lab01               # after you write the exercise
python3 ../run_all_checks.py         # pre-flight: tests, labs, pictures, links
```

## How the ideas fit together

```mermaid
flowchart LR
    Q[User question] --> E[Embed<br/>vector]
    E -->|"1 cosine"| R[Retrieve articles<br/>semantic cache]
    E -->|"2 k-NN"| RT[Route to a team]
    RT -->|"6 entropy"| U{Router sure?}
    U -->|no| P[Ask a person]
    U -->|yes| X{"5 logistic<br/>needs a person?"}
    X -->|yes| P
    X -->|no| A[Answer or route]
    G["4 Bayes<br/>guardrail alarms"] -.-> A
    B["7 regression<br/>time and token budget"] -.-> A
    M["3 PCA<br/>monitor drift"] -.-> E
    T["8 partial derivatives<br/>9 gradient descent"] -.->|train| RT
    T -.->|train| X
```

## What is in this folder

| File or folder | Use it for |
|---|---|
| [`lessons/`](lessons/) | Nine lessons, each with an animated picture, the formula piece by piece, a worked example, agentic uses, pitfalls, library one-liners and self-check questions |
| [`labs/`](labs/README.md) | Ten labs, exercises with a checker that names the fix, solutions and tests |
| [`visual-guide.md`](visual-guide.md) | Every picture in one place, with a text equivalent, for slides |
| [`cheat-sheet.md`](cheat-sheet.md) | The nine formulas, their agentic uses and the numbers to remember on one page |
| [`glossary.md`](glossary.md) | Every term, in one line each |
| [`quiz.md`](quiz.md) | 30 questions with folded answers |
| [`trainer-guide.md`](trainer-guide.md) | Timings, teaching moments, likely questions and a 5-minute live demo |
| [`sources.md`](sources.md) | What the material is based on, and what is made up for teaching |
| [`run_all_checks.py`](run_all_checks.py) | One command that checks everything before you teach |
| [`tools/`](tools/) | Generators for the pictures and the exercise files |

## Where it fits

Take it before the [Inference Engineering](../inference-engineering/README.md) and [Agent Harness Engineering](../agent-harness-engineering/README.md) modules, or alongside [Beyond Prompt Engineering](../beyond-prompt-engineering/README.md) stages 1 to 3: it explains the numbers those modules use (similarity scores, thresholds, probabilities, losses). It is also good preparation for the ML fundamentals questions in [Interview preparation](../interview-prep/banks/07-ml-fundamentals.md).

All datasets are small, made up for teaching, and the same on every laptop. They are not measurements of any real system; see [sources](sources.md).
