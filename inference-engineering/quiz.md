# Quiz

Thirty-two questions across the nine lessons and lab 10. Answers are folded under each question.

### Lesson 1: How a token is made

**1.** Which phase sets time to first token, and what hardware limit usually bounds it?
<details><summary>Answer</summary>Prefill (plus any queue wait). It is usually compute-bound: the whole prompt runs through the model in one parallel pass.</details>

**2.** Llama 3.1 8B in bf16 is 16 GB. What is the fastest one decode step can be on an H100 (3.35 TB/s)?
<details><summary>Answer</summary>About 16 ÷ 3,350 GB/s ≈ 4.8 ms, so at most about 200 tokens per second for one sequence.</details>

**3.** Why does decoding a batch of 64 sequences take far less than 64 times as long as one?
<details><summary>Answer</summary>Each step reads the weights once for the whole batch. Only each sequence's own KV cache adds reads.</details>

### Lesson 2: The KV cache

**4.** Write the formula for KV cache bytes per token.
<details><summary>Answer</summary>2 × layers × KV heads × head size × bytes per value. Llama 3.1 8B in bf16: 2 × 32 × 8 × 128 × 2 = 128 KiB.</details>

**5.** A GPU holds 400,000 tokens of KV cache. How many users with 50,000-token contexts fit?
<details><summary>Answer</summary>8.</details>

**6.** What problem does paged attention solve?
<details><summary>Answer</summary>Memory wasted by reserving the maximum length per request. Blocks are handed out as tokens arrive, so more sequences fit.</details>

### Lesson 3: Batching and scheduling

**7.** In one sentence, what is continuous batching?
<details><summary>Answer</summary>The scheduler rebuilds the batch at every step, so finished sequences leave and waiting ones join immediately.</details>

**8.** Long uploads make other users' streams stutter. Which feature helps?
<details><summary>Answer</summary>Chunked prefill.</details>

**9.** You raise the max batch size from 64 to 256. What happens to throughput and to TPOT?
<details><summary>Answer</summary>Throughput usually rises; TPOT rises too, because each step reads more KV cache. Stop where TPOT meets the target.</details>

### Lesson 4: Speed-ups

**10.** Why do per-group scales make int4 quantization much more accurate?
<details><summary>Answer</summary>A few large outliers no longer set the scale for the whole tensor, so small weights are not rounded to zero.</details>

**11.** With acceptance 0.8 and 4 draft tokens, how many tokens does each target pass produce on average?
<details><summary>Answer</summary>(1 − 0.8⁵) ÷ (1 − 0.8) ≈ 3.36.</details>

**12.** Does speculative decoding change the output? Does quantization?
<details><summary>Answer</summary>Speculative decoding, verified by the target: no. Quantization: it can, so evaluate it.</details>

**13.** What is the one rule that makes prefix and prompt caching work?
<details><summary>Answer</summary>Stable content first, changing content last; keep the prefix byte-for-byte identical.</details>

### Lesson 5: Metrics and SLOs

**14.** Define goodput.
<details><summary>Answer</summary>Requests per second that met both the TTFT and the TPOT targets.</details>

**15.** Why test with a fixed request rate instead of "send the next when one finishes"?
<details><summary>Answer</summary>A closed loop never builds a queue, so it hides the latency users will see at real load.</details>

**16.** An agent makes 10 calls per task. If each call has a 1% chance of being slow, what share of tasks see at least one slow call?
<details><summary>Answer</summary>1 − 0.99¹⁰ ≈ 9.6%.</details>

### Lesson 6: Serving choices and cost

**17.** Name two Claude API cost levers that keep the same model and the same answers.
<details><summary>Answer</summary>Prompt caching and the Batch API (they stack).</details>

**18.** Which serving engine's own README now says it is in maintenance mode?
<details><summary>Answer</summary>Hugging Face TGI (Text Generation Inference), as of December 2026.</details>

### Lesson 7: Agents at scale

**19.** Why is caching more valuable for agents than for single chat turns?
<details><summary>Answer</summary>Every turn re-sends the whole history, so most input tokens are repeats of earlier turns.</details>

**20.** Calls of one agent task are spread across many self-hosted replicas. What breaks, and what fixes it?
<details><summary>Answer</summary>Prefix-cache hits fall because each replica sees only part of the task. Session affinity: route a task's calls to one replica.</details>

### Lesson 8: Concise output

**21.** A style rule halves the output tokens of your answers. Which of TTFT and TPOT changes, and what happens to end-to-end time?
<details><summary>Answer</summary>Neither changes much per token. TTFT depends on the prompt and TPOT on the model and batch. End-to-end time drops by about half of the decode part, because there are half as many decode steps.</details>

**22.** Your STE rule is 300 tokens. On Claude Sonnet 5.5 ($2 input, $0.10 cache read, $10 output per million tokens), how many output tokens must it save per call, uncached and cached?
<details><summary>Answer</summary>Uncached: 300 × 2 ÷ 10 = 60. Cached: 300 × 0.10 ÷ 10 = 3. Keep the rule in the cached system prompt.</details>

**23.** An 8-turn agent saves 150 output tokens per turn with the rule. How many re-read input tokens does that remove?
<details><summary>Answer</summary>150 × 8 × 7 ÷ 2 = 4,200, in addition to the 1,200 output tokens saved.</details>

**24.** A one-line answer passes every STE check and costs almost nothing. Why can it still be the wrong answer?
<details><summary>Answer</summary>It can drop the facts the user needs. Concise means fewer words per fact, not fewer facts. Check fact coverage or task quality on an eval set, not only token counts.</details>

### Lesson 9: Token economics

**25.** Name the four pillars of token economics and the question each one answers.
<details><summary>Answer</summary>Utility: what is a task worth to the user? Demand: how many tokens a day, and how many per second at the peak? Supply: what does a token cost to make, and is there capacity at the peak? Monetization: what do users pay, and what margin is left after the tokens?</details>

**26.** 3,000 users, 2 sessions a day, 4 tasks a session, 6,000 tokens per task, peak 3× average. How many tokens a day, and how many tokens per second at the peak?
<details><summary>Answer</summary>3,000 × 2 × 4 × 6,000 = 144 million tokens a day. 144,000,000 ÷ 86,400 × 3 = 5,000 tokens per second at the peak.</details>

**27.** A seat costs $10 a month and an average task costs $0.0125 in tokens. Why can the product still lose money on some users at a 76% average margin?
<details><summary>Answer</summary>A seat breaks even at 800 tasks a month, and usage is uneven. Power users who run many times the average number of tasks cost more than their seat. Use a fair-use limit, a price per heavy task, or a price per outcome.</details>

### Lab 10: A clinical STE rewriter agent

**28.** The rewriter's system prompt is 902 tokens and the same on every call. Sonnet 5.5 input costs $2.00 per million tokens and a cache read $0.10. How much does one cache read save, and why is the 88-token triage prompt never cached?
<details><summary>Answer</summary>902 × (2.00 − 0.10) ÷ 1,000,000 ≈ $0.0017 per call. The triage prompt is below the 512-token minimum cacheable prefix, so the API does not cache it at all. Caching only pays for a long prefix that stays byte-for-byte the same.</details>

**29.** Why does the graph check that each "protected term" from the triage model appears in the source text before the rewriter sees it?
<details><summary>Answer</summary>A model can list a term that is not there (in the lab, "randomized controlled trial"). If the graph trusted it, the rewriter would be told to keep a term the source never had, and could add a false fact. A plain string check catches this for free.</details>

**30.** Replacing the Python linter with an LLM judge more than doubles the cost and time per document (in lab 10 without the audit node). When is a model or a person still needed?
<details><summary>Answer</summary>Use code for rules a program can check: terms and numbers kept, banned words, sentence length. A model or a person is still needed to judge meaning, for example whether a rewrite changed what a dose instruction says. That is why the graph ends in human review, not in "approve anyway".</details>

**31.** Lab 10's linter allows 2 retries. What does the circuit breaker do after the third failed draft, and why not let the rewriter keep trying?
<details><summary>Answer</summary>It stops the loop and sends the text to a person (human review). Each retry costs a rewriter call, and a model that keeps making the same mistake may never pass. Without a limit, one bad document could loop and spend without end. A fixed number of retries makes the worst-case cost per document known.</details>

**32.** In lab 10, the Opus 5.5 audit has a TTFT of about 7.5 seconds but a TPOT close to the rewriter's. Why, and why does the audit run after the linter rather than before it?
<details><summary>Answer</summary>Opus 5.5 always thinks before it answers, and that hidden thinking happens before the first visible token, so it adds to TTFT; once it writes, each token comes at a normal speed. The audit is the slowest and dearest node (about three quarters of the bill), so it runs once, only on a draft the free Python linter has already passed. Auditing drafts the linter would reject wastes the dearest call.</details>
