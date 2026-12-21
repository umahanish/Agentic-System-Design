# Self-improving agents labs

Nine labs: one per lesson, and lab 9, which puts lessons 1, 2 and 4 together in a compute budget for a coding agent. Each runs on a laptop in under a second, with **no GPU, no API key, no network and no installs** beyond Python 3.10 or newer. The "model" is a small, seeded simulation in [`sia/`](sia/), so every laptop prints the same numbers and you can read every line.

```bash
cd self-improving-agents/labs
python3 lab01_repeated_sampling.py     # run a lab's demo
python3 check.py lab01                 # check your exercise answers
python3 check.py all --solution        # check every reference answer
python3 -m unittest discover -s tests  # the module's own tests
python3 ../run_all_checks.py           # pre-flight before teaching
```

On Windows, use `py` or `python` in place of `python3`.

## How every lab works

1. **Run the demo** and compare your output with the *Expected output* below.
2. **Answer the checkpoint questions** in your own words, in pairs.
3. **Try the variations.** Every lab takes flags; add `--help` to see them.
4. **Do the exercise.** Open `exercises/labNN.py`, replace each `raise NotImplementedError` with your code, and run `python3 check.py labNN`. Every failure prints a `Fix:` line. Reference answers are in `solutions/`.

| Folder or file | What is in it |
|---|---|
| `labNN_*.py` | The nine lab demos |
| `sia/` | The engine: sampling, selection, verifiers, repair loops, search, evolution, memory, horizons and budgets |
| `sia/data.py` | The small, made-up tasks, checks, plan tree, chat and results every lab uses |
| `exercises/` | Your exercise files, with signatures, docstrings and TODOs |
| `solutions/` | Reference answers (try first, then compare) |
| `check.py` | Checks an exercise and names the fix |
| `tests/` | Unit tests for the engine, the labs and the checker |

> **About the simulated model.** Each task has a chance `p` that one attempt is right, and a spread of wrong answers (W1, W2, W3). Each check has a true-pass rate (passes a right answer) and a false-pass rate (passes a wrong one). That is all the labs need to show the effects; the same maths applies when the attempts come from a real model and the checks are real tests. To see it live on a Claude Pro plan, ask Claude the same tricky question in five new chats (or ask Claude Code for five fixes to one failing test) and compare the answers: that is lab 1 and lab 2 by hand. The numbers will differ; the shape will not.

---

## Lab 1: Repeated sampling

Lesson: [Repeated sampling](../lessons/01-repeated-sampling.md). Time: 25 minutes.

**Step 1.** Run `python3 lab01_repeated_sampling.py` and read the coverage curve for p = 0.25.

```text
  k =  1  coverage  25.0%
  k =  4  coverage  68.4%
  k =  8  coverage  90.0%
  k = 16  coverage  99.0%
```

✅ **Checkpoint 1.** How much does the fifth attempt add, and how much the fifteenth?

**Step 2.** The formula against 400 simulated runs of each of the eight tasks. T8 (p = 0.04) reaches 0.74 at k = 32; the formula says 0.73.

✅ **Checkpoint 2.** Why is the simulation close to the formula but not equal to it?

**Step 3.** Attempts and dollars for 90% coverage: T1 needs 2 ($0.06), T8 needs 57 ($1.71) at an illustrative $15 per million tokens.

✅ **Checkpoint 3.** Is T8 worth 57 attempts? What else could you do?

**Variations.** `--target 0.99`, `--tokens 8000 --price 3`.

**Exercise.** In `exercises/lab01.py` write `coverage()`, `samples_needed()`, `attempts_cost()` and `k_for_budget()`. Then `python3 check.py lab01`.

---

## Lab 2: Choosing the answer

Lesson: [Choosing the answer](../lessons/02-choosing-the-answer.md). Time: 30 minutes.

**Step 1.** Eight attempts at T7: `W1, W1, W1, W1, OK, W1, W1, W1`. The vote picks W1.

✅ **Checkpoint 1.** A right answer is there. Why does the vote miss it?

**Step 2.** Coverage, vote and "vote among those that pass unit tests", for four tasks and k = 1, 8, 64.

```text
task  k   coverage  vote   check  gap
T7    64     0.997  0.000  0.937  0.060
T8    64     0.920  0.000  0.553  0.367
```

✅ **Checkpoint 2.** On which tasks does the vote get worse as k grows? Why is the gap largest on T8?

**Step 3.** T7 at k = 64 with each check: unit tests 0.94, reward model 0.14, LLM judge 0.06, type check 0.00.

✅ **Checkpoint 3.** The type check passes 98% of right answers. Why does it pick right 0% of the time?

**Variations.** `--task T4`, `--verifier "LLM judge"`.

**Exercise.** In `exercises/lab02.py` write `majority_vote()`, `pick_with_check()` and `selection_gap()`.

---

## Lab 3: Weak verifiers

Lesson: [Weak verifiers](../lessons/03-weak-verifiers.md). Time: 30 minutes.

**Step 1.** What one result of each check adds to the log-odds: a unit-test pass +2.89, a type-check pass +0.49, a type-check fail −3.00.

**Step 2.** One candidate through four checks: 30% → 88.5% → 92.6% → 77.1% (the judge fails it) → 92.6%.

✅ **Checkpoint 1.** The LLM judge failed it. Why is it still likely right?

**Step 3.** 2,000 simulated candidates, four decision rules.

```text
rule                       precision  recall
unit tests only                0.863   0.912
all four must pass             0.988   0.538
most checks pass (3 of 4)      0.903   0.902
log-odds > 0 (weighted)        0.913   0.907
```

✅ **Checkpoint 2.** Which rule would you use for an agent that files insurance claims, and which for one that drafts replies a person reviews?

**Step 4.** A six-step refund answer. The process check flags step 4 (score 0.22); the outcome check sees only a confident "refund 380 QAR".

✅ **Checkpoint 3.** Where in your agent would you check steps, not just the final answer?

**Variations.** `--prior 0.1`, `--step-threshold 0.75`.

**Exercise.** In `exercises/lab03.py` write `weight()`, `combine()` and `first_bad_step()`.

---

## Lab 4: Learning from feedback

Lesson: [Learning from feedback](../lessons/04-feedback-loops.md). Time: 25 minutes.

**Step 1.** One repair loop as a ReAct trace: write a fix, run the tests, read the failure, fix the parser, the tests pass.

✅ **Checkpoint 1.** The agent sees only the Observe lines. What does that mean for how much it can trust "all tests pass"?

**Step 2.** P(fixed by round r) with the error (q = 0.35) against blind retries (q = p₀ = 0.25): 79.4% against 68.4% after 3 rounds.

**Step 3.** 1,000 loops with up to 3 repairs.

```text
loop                   shipped right  shipped wrong  gave up  attempts
repair with the error          0.735          0.067    0.198     2.519
blind retry                    0.641          0.078    0.281     2.653
```

✅ **Checkpoint 2.** Run with `--tests "LLM judge"`. What happens to "shipped wrong", and why?

**Variations.** `--q 0.5`, `--rounds 6`, `--p0 0.6`.

**Exercise.** In `exercises/lab04.py` write `success_after()`, `rounds_needed()` and `loop_outcome()`.

---

## Lab 5: Planning as search

Lesson: [Planning as search](../lessons/05-planning-search.md). Time: 25 minutes.

**Step 1.** The plan tree for "the payment service is failing", with the value model's estimates and the checked rewards at the leaves.

**Step 2.** Three searches.

```text
search                plan                                              reward  nodes
greedy                restart pods > restart again                       0.100      5
beam, width 2         read error logs > find expired cert > renew cert   1.000      9
best-first, budget 4  restart pods > restart again                       0.100      4
best-first, budget 9  read error logs > find expired cert > renew cert   1.000      9
```

✅ **Checkpoint 1.** What did greedy never look at?

✅ **Checkpoint 2.** "disable TLS check" has a high estimate but reward 0. Who catches that, the search or the check?

**Step 3.** Width 1, 2 and 3: 5, 9 and 11 nodes looked at.

**Variations.** `--width 3`, `--budget 6`.

**Exercise.** In `exercises/lab05.py` write `greedy_path()`, `beam_leaves()` and `best_leaf()`.

---

## Lab 6: Self-improvement loops

Lesson: [Self-improvement loops](../lessons/06-self-improvement.md). Time: 30 minutes.

**Step 1.** Keep the examples that pass each check.

```text
check         kept  purity
unit tests     118   0.924
type check     280   0.432
LLM judge      161   0.634
reward model   142   0.683
```

✅ **Checkpoint 1.** With the type check, how many wrong examples would the agent learn from?

**Step 2.** Evolve a ticket-summary prompt against a judge that likes long answers. The judge score climbs 3.8 → 4.2 → 6.2 → 7.4; the human score peaks at 5.0 in generation 3 and ends at −0.33 with 440-word summaries.

✅ **Checkpoint 2.** At which generation would a held-out, human-graded check have stopped the loop?

**Step 3.** The same loop against the careful evaluator stops at 120 words and 5.0.

**Variations.** `--seed 2`, `--generations 20`, `--p-right 0.6`.

**Exercise.** In `exercises/lab06.py` write `keep_verified()`, `purity()`, `select_top()` and `stalled()`.

---

## Lab 7: Memory for agents

Lesson: [Memory for agents](../lessons/07-agent-memory.md). Time: 20 minutes.

**Step 1.** A 13-message airline chat, 112 tokens.

**Step 2.** Fit it into 60 tokens: the system prompt stays pinned, the six oldest messages move to the archive (51 tokens left in context).

**Step 3.** "What was my booking reference again?" The context has lost it; recall brings back the two messages with QX7H2P.

✅ **Checkpoint 1.** What would you pin in this agent besides the system prompt?

✅ **Checkpoint 2.** Recall here matches words. What would embedding recall find that this misses?

**Variations.** `--budget 40`, `--budget 100`, `--recall 3`.

**Exercise.** In `exercises/lab07.py` write `tokens()`, `fit_context()` and `recall()`.

---

## Lab 8: Long-horizon tasks

Lesson: [Long-horizon tasks](../lessons/08-long-horizon.md). Time: 25 minutes.

**Step 1.** Compounding reliability.

```text
per step  10 steps  50 steps  200 steps  max steps at 50%
   0.999     0.990     0.951      0.819               692
   0.990     0.904     0.605      0.134                68
   0.950     0.599     0.077      0.000                13
```

✅ **Checkpoint 1.** 95% per step sounds good. How long a task can it finish half the time?

**Step 2.** Fit success against log₂(minutes) for two invented agents: 50% horizons of 31 and 88 minutes.

✅ **Checkpoint 2.** Why fit against log₂(minutes) and not minutes?

**Step 3.** Pairwise grading: 4 wins, 2 ties, 6 losses, a win rate of 41.7%.

**Variations.** `--target 0.8`.

**Exercise.** In `exercises/lab08.py` write `chain_success()`, `max_steps()`, `horizon_minutes()` and `win_rate()`.

---

## Lab 9: A compute budget for a coding agent

Lessons: [1](../lessons/01-repeated-sampling.md), [2](../lessons/02-choosing-the-answer.md) and [4](../lessons/04-feedback-loops.md). Time: 40 minutes.

Eight tasks, 48 attempts to share, unit tests decide what ships.

**Step 1.** Share the attempts evenly (6 each) or by marginal gain (give each next attempt to the task where it adds most): the gain rule gives T1 3 attempts and T7 11, and raises expected tasks with a right attempt from 6.30 to 6.52.

✅ **Checkpoint 1.** Why does the hardest task (T8) get fewer attempts than T7?

**Step 2.** Four policies over 300 simulated days.

```text
policy                                    right  wrong  none   attempts  dollars
all at once, even                         5.870  0.747  1.383    48.000    1.440
one at a time, stop on pass, even         5.747  0.870  1.383    23.193    0.696
one at a time, stop on pass, by gain      5.883  0.937  1.180    24.570    0.737
one at a time, stop on pass, cap doubled  6.320  1.110  0.570    28.907    0.867
```

✅ **Checkpoint 2.** Stopping on a pass halves the cost. What does doubling the cap buy, and what does it cost?

✅ **Checkpoint 3.** "wrong" rises with more attempts on hard tasks. Which number in the check causes that, and what would you change?

**Variations.** `--budget 32`, `--tests "LLM judge"`, `--tests "reward model"`.

**Exercise.** In `exercises/lab09.py` write `marginal_gain()`, `allocate()` and `expected_solved()`. Then, in pairs, write a one-paragraph policy for a coding agent in your team: attempts per task, the check that decides, the cap, and what goes to a person.
