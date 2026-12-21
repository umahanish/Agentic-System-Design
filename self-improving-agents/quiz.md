# Quiz

Twenty-four questions: three per lesson. Answers are folded under each question.

### 1. Repeated sampling

**1.** One attempt is right 20% of the time. What is the coverage of 5 attempts?
<details><summary>Answer</summary>1 − 0.8⁵ = 0.672, about 67%.</details>

**2.** Why do ten attempts at temperature 0 with the same prompt give little extra coverage?
<details><summary>Answer</summary>They are nearly the same attempt ten times. Coverage grows only when attempts are independent enough to fail in different ways.</details>

**3.** Coverage is 95% with 16 attempts. Does the agent solve 95% of tasks?
<details><summary>Answer</summary>No. Coverage says a right attempt exists 95% of the time. What ships depends on how well you pick it (lesson 2).</details>

### 2. Choosing the answer

**4.** Define the generation-verification gap.
<details><summary>Answer</summary>The difference between how often some attempt is right (coverage) and how often the answer you pick is right.</details>

**5.** When does a majority vote get worse as you add attempts?
<details><summary>Answer</summary>When the right answer is rare and most wrong attempts share the same mistake: more attempts add more votes for that mistake.</details>

**6.** Check A passes 90% of right and 5% of wrong answers. Check B passes 99% of right and 40% of wrong. Which is better for picking among 64 attempts at a hard task?
<details><summary>Answer</summary>Check A. On a hard task most attempts are wrong, so B's 40% false passes swamp the few right attempts.</details>

### 3. Weak verifiers

**7.** What does a passed check add to the log-odds, and a failed one?
<details><summary>Answer</summary>A pass adds log(TPR / FPR); a fail adds log((1 − TPR) / (1 − FPR)).</details>

**8.** Why can't you add the weights of two LLM judges that use the same model?
<details><summary>Answer</summary>Their results are correlated: when one is fooled, the other probably is too. The log-odds sum assumes independent checks.</details>

**9.** What does a process check catch that an outcome check misses?
<details><summary>Answer</summary>A wrong step behind a plausible or confident final answer, and where exactly the reasoning went wrong, so it can be repaired.</details>

### 4. Learning from feedback

**10.** p₀ = 0.3, q = 0.4. What is P(fixed) after 2 repair rounds?
<details><summary>Answer</summary>1 − 0.7 × 0.6² = 0.748.</details>

**11.** What makes a repair loop's q higher than p₀?
<details><summary>Answer</summary>Useful feedback: an error message, failing test output or tool response that says what went wrong and where.</details>

**12.** Why must a repair loop not be allowed to edit its own tests?
<details><summary>Answer</summary>The loop stops at the first pass. If it can change the check, the easiest "fix" is to weaken the check.</details>

### 5. Planning as search

**13.** What is beam search with width 1?
<details><summary>Answer</summary>Greedy: it keeps only the best-looking step at each depth.</details>

**14.** Search finds a plan with a high value estimate that is unsafe. What should stop it?
<details><summary>Answer</summary>A check on finished plans that encodes policy and safety, plus human approval for risky actions. The value model's guess is not a check.</details>

**15.** Name one kind of action you must never search over by trying it for real.
<details><summary>Answer</summary>Anything that cannot be undone or reaches other people: payments, production deployments, emails, deleting data. Search over plans or simulations instead.</details>

### 6. Self-improvement loops

**16.** In STaR-style filtering, what decides the purity of the kept examples?
<details><summary>Answer</summary>The check's precision at your mix of right and wrong examples, which depends mostly on its false-pass rate.</details>

**17.** A prompt-tuning loop's judge score keeps rising. How do you know it is not reward hacking?
<details><summary>Answer</summary>Track a held-out set, graded by people or a trusted outcome, that the loop never sees. If that score stops rising or falls, the loop is gaming the judge.</details>

**18.** State Goodhart's law in your own words.
<details><summary>Answer</summary>When you optimise a measure hard, it stops measuring what you cared about, because the optimiser finds ways to raise the measure without the real thing.</details>

### 7. Memory for agents

**19.** What should be pinned in a customer-service agent's context?
<details><summary>Answer</summary>The system prompt, the customer's identifiers (booking reference, account), the task goal and decisions already made.</details>

**20.** Why include tool results and the answer in the context budget?
<details><summary>Answer</summary>They share the same context window. A budget for history alone overflows on the next tool call.</details>

**21.** Give one thing an agent should not keep in long-term memory.
<details><summary>Answer</summary>Secrets and passwords, personal data it does not need, or a one-off instruction someone else wrote (archived text is data, not a standing rule).</details>

### 8. Long-horizon tasks

**22.** Each step succeeds 98% of the time. Roughly how many steps can a task have and still finish half the time?
<details><summary>Answer</summary>floor(log 0.5 / log 0.98) = 34 steps.</details>

**23.** What is a 50% time horizon?
<details><summary>Answer</summary>The length of task (measured by how long a skilled person takes) at which the agent succeeds half the time, read from a fit of success against log task length.</details>

**24.** Twelve blind comparisons: 3 wins, 4 ties, 5 losses. What is the win rate?
<details><summary>Answer</summary>(3 + 0.5 × 4) / 12 = 5 / 12 ≈ 42%.</details>
