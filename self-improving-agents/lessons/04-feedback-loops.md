# Lesson 4: Learning from feedback

> **Goal:** model a repair loop that runs the tests, reads the error and tries again, and decide when it should stop.

![Learning from feedback](../assets/04-feedback-loops.svg)

## The idea in one minute

Instead of making many independent attempts, an agent can make one, **observe** what happens (run the tests, call the tool, read the error) and **repair**. This is the ReAct pattern: reason, act, observe, repeat. A repair that reads a good error message is more likely to succeed than a fresh blind attempt. A repair loop also needs a cap and a hand-over, because the agent only sees what the check says, not the truth.

## The formula, piece by piece

**P(fixed by round r) = 1 − (1 − p₀)(1 − q)^r**

| Term | Meaning | Example |
|---|---|---|
| p₀ | First attempt is right | 0.25 |
| q | One repair round, with the error, fixes a failing attempt | 0.35 |
| r | Repair rounds allowed | 3 |
| (1 − p₀)(1 − q)^r | Still broken after r rounds | 0.75 × 0.65³ = 0.21 |

Feedback is worth it when **q > p₀**: the error message must help. A blind retry is the same formula with q = p₀.

## Worked example

p₀ = 0.25, q = 0.35. After 3 rounds: 1 − 0.75 × 0.65³ = **79%** fixed, against 68% for three blind retries. To reach 90% you need **5** rounds.

In lab 4, 1,000 simulated loops with unit tests as the check and up to 3 repairs: 73.5% ship right, 6.7% ship wrong (the tests were fooled), 19.8% give up and go to a person, using 2.5 attempts on average.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Coding agents** | Edit, run tests, read the failure, edit again. Claude Code and similar tools work this way |
| **Tool calls** | A failed API call returns an error; the agent fixes the arguments and retries |
| **Data pipelines** | Validate output against a schema; feed the validation error back |
| **Self-critique** | A model reviews its own draft against written principles and revises (as in Constitutional AI). Weaker than a real test: the critic shares the writer's blind spots |

## Pitfalls

- **No cap.** A loop that never gives up burns tokens and time. Cap the rounds and hand over.
- **Useless errors.** "Error 500" gives q ≈ p₀. Make tools return errors a model can act on.
- **Trusting the check too much.** A loop stops at the first pass, so a check that sometimes passes wrong answers will ship them.
- **Editing the test to pass.** A loop that may change its own checks will. Keep the checks out of the agent's write scope.

## In Python

```python
def success_after(p0, q, rounds):
    return 1 - (1 - p0) * (1 - q) ** rounds
def rounds_needed(p0, q, target, max_rounds):
    return next((r for r in range(max_rounds + 1) if success_after(p0, q, r) >= target), -1)
```

## In the lab

[Lab 4](../labs/README.md#lab-4-learning-from-feedback) prints one loop as a ReAct trace, compares repair with blind retries, and simulates 1,000 loops with a strict and a loose check. The exercise asks you to write `success_after()`, `rounds_needed()` and `loop_outcome()`.

## From the course

CS329A's session on learning from feedback with tools and code reads *ReAct: Synergizing Reasoning and Acting in Language Models*, *RLEF: Grounding Code LLMs in Execution Feedback with Reinforcement Learning* and *Constitutional AI: Harmlessness from AI Feedback*.

## Check yourself

1. q equals p₀. Is the loop worth having?
2. Why does a repair loop ship more wrong answers when the check is loose?
3. What should the agent hand to a person when it gives up?

<details><summary>Answers</summary>

1. It is no better than retrying from scratch, though it still gives you a log and a stopping rule. Improve the error messages first.
2. The loop stops at the first pass. Every round is another chance for the check to pass a wrong answer.
3. The task, every attempt, every observation (test output, errors) and what it tried, so the person does not start again.

</details>
