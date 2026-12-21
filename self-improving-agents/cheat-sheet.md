# Cheat sheet

| # | Idea | Formula or rule | Design rule | Number to remember |
|---|---|---|---|---|
| 1 | Repeated sampling | coverage@k = 1 − (1 − p)^k | Attempts must differ to add coverage. Budget them like any cost | p = 0.25 needs 9 attempts for 90% |
| 2 | Choosing the answer | Vote among the attempts that pass a check; none pass → repair or hand over | The check's false-pass rate sets the ceiling. Majority vote fails on a common mistake | T7 at 64 attempts: vote 0%, tests 94% |
| 3 | Weak verifiers | log-odds += log(TPR / FPR) on a pass, log((1 − TPR) / (1 − FPR)) on a fail | Measure every check on labelled data. Check steps, not just the end | A 98% / 60% check: a pass adds only 0.49 |
| 4 | Learning from feedback | P(fixed by r) = 1 − (1 − p₀)(1 − q)^r | Useful errors (q > p₀), a cap, a hand-over, and checks the agent cannot edit | p₀ 0.25, q 0.35: 79% by round 3 |
| 5 | Planning as search | Keep the best w plans per depth; a final check picks | Search plans, never irreversible actions. Value estimates are guesses | Greedy 0.10, beam of 2 finds 1.00 |
| 6 | Self-improvement loops | Generate → evaluate → keep the best → repeat | The loop optimises the evaluator, blind spots included. Stop on a held-out, human-graded score | Judge up 3.8 → 7.4, human 5.0 → −0.3 |
| 7 | Memory for agents | Pinned + newest ≤ budget; page out the oldest; recall on demand | Pin IDs and decisions. Budget for tool results and the answer. Archived text is data | 112 tokens into 60: recall finds QX7H2P |
| 8 | Long-horizon tasks | P(all n) = pⁿ; 50% horizon = 2^(−b / a) minutes | Grade whole tasks of known length; blind pairwise when there is no single answer | 99% per step: 68 steps at 50% |
| 9 | Compute budget | Give each next attempt to the largest p(1 − p)^k; stop on a pass | Stopping on a strict pass halves the cost; a bigger cap ships more right and more wrong | 48 attempts → about 24 used |

**The one rule behind them all:** generating a right answer is easier than knowing which answer is right. Invest in the check.
