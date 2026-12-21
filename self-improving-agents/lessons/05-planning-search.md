# Lesson 5: Planning as search

> **Goal:** compare acting greedily with searching over plans, and decide when search is worth its cost.

![Planning as search](../assets/05-planning-search.svg)

## The idea in one minute

A multi-step task is a tree: each step opens several next steps. A **greedy** agent always takes the step that looks best right now. That is fast, and it is how most agents run. But the step that looks best is a guess (from the model, or a value model that scores partial plans), and a wrong first move can lead to a dead end.

**Search** keeps several plans open and lets a final **check** choose. Beam search keeps the best *w* plans at each depth. Best-first search always expands the most promising open plan anywhere in the tree, until a budget runs out. Tree search methods such as Monte Carlo tree search add simulated roll-outs and reflection.

## The rule, piece by piece

**Beam search: at each depth, expand every kept plan, score the children, keep the best w. At the leaves, pick by the checked reward.**

| Choice | Effect |
|---|---|
| Width w = 1 | Greedy |
| Wider (larger w) | More plans looked at; more calls to the value model; less chance of missing the good branch |
| Deeper | Longer plans; more chance to fix things, more steps that can fail (lesson 8) |
| The final check | Decides among finished plans. Without it, search just finds what the value model likes |

## Worked example

"The payment service is failing." The value model likes "restart pods" (0.70) more than "read error logs" (0.55). Greedy restarts, restarts again, and gets reward 0.10. A beam of width 2 also keeps "read error logs", finds the expired certificate and renews it: reward **1.00**, after looking at 9 nodes instead of 5.

Under "find expired cert", "disable TLS check" has a high estimate (0.75) but a reward of 0: it would restore payments unsafely. The value model cannot see that; a policy check at the end can.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Incident response** | Generate several hypotheses, gather evidence for each, act on the best supported one |
| **Coding agents** | Try several approaches in separate branches, keep the one whose tests pass |
| **Decompose as needed** | Try the task directly; split it into subtasks only when the direct attempt fails (the ADaPT idea) |
| **Parallel planning** | Run independent subtasks of a plan at the same time to cut wall-clock time |

## Pitfalls

- **Searching without a check.** Without a reliable way to score finished plans, search amplifies the value model's mistakes.
- **Searching over actions you cannot undo.** Search over plans, simulations or branches, never over real payments, deployments or emails.
- **Paying for width you do not need.** If the first guess is usually right and mistakes are cheap, act greedily and observe (lesson 4).

## In Python

```python
def beam(tree, root, width):
    frontier, leaves = [(root, 1.0)], []
    while frontier:
        kids = [c for node, _ in frontier for c in tree.get(node, [])]
        leaves += [node for node, _ in frontier if not tree.get(node)]
        frontier = sorted(kids, key=lambda c: -c[1])[:width]
    return leaves
```

## In the lab

[Lab 5](../labs/README.md#lab-5-planning-as-search) prints the plan tree, runs greedy, beam and best-first search, and compares widths. The exercise asks you to write `greedy_path()`, `beam_leaves()` and `best_leaf()`.

## From the course

CS329A's multi-step reasoning and planning session reads *Language Agent Tree Search Unifies Reasoning, Acting and Planning in Language Models*, *ADaPT: As-Needed Decomposition and Planning with Language Models*, *SPRINT* (interleaved planning and parallel execution) and *Wider or Deeper? Scaling LLM Inference-Time Compute with Adaptive Branching Tree Search*.

## Check yourself

1. When is greedy the right choice?
2. Search found "disable TLS check". What should have stopped it?
3. You have budget for 12 value-model calls. Wider or deeper?

<details><summary>Answers</summary>

1. When the first guess is usually right, steps are cheap to observe and undo, and a wrong step shows up quickly.
2. A check on finished plans that encodes policy (no disabling security controls), plus a human approval for risky actions.
3. It depends where mistakes happen. If the first move is the risky one (as here), go wider near the root; if early moves are easy and later ones hard, go deeper.

</details>
