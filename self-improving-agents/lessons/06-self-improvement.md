# Lesson 6: Self-improvement loops

> **Goal:** keep only checked work when an agent learns from its own output, and spot reward hacking before it ships.

![Self-improvement loops](../assets/06-self-improvement.svg)

## The idea in one minute

An agent can improve itself by a loop: **generate** candidates (answers, prompts, code, whole agent designs), **evaluate** them, **keep the best**, repeat. Two families:

- **Learn from checked work** (the STaR idea): generate worked examples, keep only those whose answer passes a check, and use them as few-shot examples or training data.
- **Evolve against an evaluator** (AlphaEvolve, automated design of agentic systems): mutate the best candidates and keep what scores higher.

Both are only as good as the evaluator. A loop optimises **whatever the evaluator rewards**, including its blind spots. That is Goodhart's law ("when a measure becomes a target, it ceases to be a good measure"), called **reward hacking** in AI.

## The rule, piece by piece

**repeat: generate → evaluate → keep the best; stop when a held-out score stops rising**

| Part | Question to ask |
|---|---|
| Generate | Are candidates varied enough to find something new? |
| Evaluate | What does the evaluator reward that you do not want? |
| Keep | Purity of what you keep = precision of the check (lesson 3) |
| Stop | Measured on a set the loop never sees, graded by people |

## Worked example

**Filtering.** 400 generated examples, 30% right. Keep those that pass unit tests (pass 90% of right, 5% of wrong): 118 kept, **92%** really right. Keep those that pass a type check (98% and 60%): 280 kept, only **43%** right. The agent would learn more wrong examples than right ones.

**Evolving.** A loop tunes a ticket-summary prompt (steps, knowledge-base link, politeness, length). An automatic judge that likes long answers scores the best prompt 3.8, then 4.2, 6.2 and 7.4. A careful human score rises to 5.0 at generation 3, then falls to −0.3 as the summaries grow to 440 words. The same loop against the human-graded evaluator stops at 120 words and 5.0.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Prompt and agent tuning** | Automatic prompt optimisers and agent-design search are this loop. Guard them with a held-out set |
| **Few-shot libraries** | Add an example only after it passes a strict check, never because the agent said it worked |
| **Synthetic training data** | Filter by a verifier; report its precision |
| **Algorithm and code search** | Systems like AlphaEvolve evolve code against automatic evaluators that measure real outcomes (speed, correctness) |

## Pitfalls

- **Letting the loop grade itself.** A model judging its own output shares its blind spots.
- **Optimising a proxy.** Length, keyword hits and "sounds confident" are easy to game.
- **No stopping rule.** Stop when the held-out score stops rising, not when the training score does.
- **No human review of what the loop learned.** Read samples of what it keeps.

## In Python

```python
def keep_verified(examples):           # [(name, passed_check)]
    return [name for name, ok in examples if ok]
def stalled(best_scores, patience):
    return len(best_scores) > patience and max(best_scores[-patience:]) <= best_scores[-patience - 1]
```

## In the lab

[Lab 6](../labs/README.md#lab-6-self-improvement-loops) filters 400 examples with each check, evolves a prompt against a lazy judge and a careful evaluator, and shows the scores part ways. The exercise asks you to write `keep_verified()`, `purity()`, `select_top()` and `stalled()`.

## From the course

CS329A's sessions on train-time scaling and on open-ended evolution of self-improving agents read *STaR: Bootstrapping Reasoning With Reasoning*, *Automated Design of Agentic Systems*, *The AI Scientist* and *AlphaEvolve*. This module covers the run-time and data side; training a model with reinforcement learning (also in the course) is out of scope.

## Check yourself

1. Why does the type check make a bad filter for training examples?
2. What is the simplest guard against reward hacking?
3. Name a proxy in your own work that a loop could game.

<details><summary>Answers</summary>

1. It passes 60% of wrong answers, so when most examples are wrong, most kept examples are wrong too.
2. A held-out set, graded by people or a trusted outcome, that the loop never sees and that decides when to stop.
3. For example: tickets closed (close without fixing), test coverage (tests that assert nothing), CSAT on the first reply (promise anything).

</details>
