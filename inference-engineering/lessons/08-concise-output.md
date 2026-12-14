# Lesson 8: Concise output with a style rule

> **Goal:** measure what output length costs in decode time, dollars and capacity, and use a Simplified Technical English (STE) style rule to cut it without losing the answer.

![Concise output](../assets/concise-output.svg)

## The idea in one minute

Lessons 1 to 7 make each token cheaper and faster to serve: caching, batching, routing. This lesson makes the model write fewer tokens.

Output tokens are the expensive tokens:

- **Time.** Decode writes one token per step (lesson 1). Answer time = TTFT + (output tokens − 1) × TPOT. Half the tokens is about half the decode time.
- **Money.** On current Claude models, output costs 5× input. On Claude Opus 5.5 and Sonnet 5.5 it costs 100× a cache read.
- **Capacity.** A request holds a batch slot and its KV cache until its last token (lessons 2 and 3). Shorter answers leave sooner, so one replica serves more requests inside the SLO.
- **Agents.** Each turn's output becomes input for every later turn (lesson 7). An agent pays for a wordy turn again and again.

A style rule in the system prompt is the cheapest way to get shorter output. This lesson uses the ASD-STE100 rules (Simplified Technical English). STE comes from aerospace maintenance manuals. It asks for short sentences, one idea per sentence, active voice, simple verbs and no filler. The rule file is [`prompts/ste-system-prompt.txt`](../prompts/ste-system-prompt.txt).

## Three answers, one question

The question: *"Our support agent's p99 response time doubled after yesterday's release. What should we check first?"* A good answer must give six facts (split TTFT and TPOT, cache hit rate, a changed prefix, tool result size, output tokens per call, roll back). The three answers are in `labs/samples/`.

| Answer | Output tokens (estimate) | Facts kept | Time to write at batch 32* | Sonnet 5.5 output, per 1,000 answers |
|---|---|---|---|---|
| Verbose (no rule) | 439 | 6 of 6 | 4.2 s | $4.39 |
| STE rule | 154 | 6 of 6 | 1.5 s | $1.54 |
| Too short | 10 | 1 of 6 | 0.1 s | $0.10 |

\* Llama 3.1 8B on one H100, from the roofline model in `labs/infer/roofline.py`. Prices checked December 14, 2026.

The STE answer keeps every fact in 65% fewer tokens. The shortest answer is not the best: it is cheap because it does not answer the question. **Concise means fewer words per fact, not fewer facts.**

## Where the saving goes

```mermaid
flowchart LR
    R[STE rule in the<br/>cached system prompt] --> O[Fewer output tokens]
    O --> D[Less decode time<br/>per answer]
    O --> C[Lower output cost]
    O --> K[Smaller KV cache,<br/>slot free sooner]
    K --> G[More requests per<br/>replica inside the SLO]
    O --> A[Less re-read input<br/>on later agent turns]
    R -. costs .-> I[About 300 input tokens<br/>per call, mostly cached]
```

On the self-hosted replica in lab 8, the STE answers double the request rate the replica serves inside the SLO (TTFT 1 s, TPOT 25 ms): 12 requests per second instead of 6.

In an 8-turn agent where 60% of each turn's output is prose, the rule takes output from 3,200 to 1,952 tokens per task and decode time from 64 s to 37 s. The 156 tokens it saves per turn are also 4,368 fewer input tokens, because later turns re-read them:

```
re-read input saved = tokens saved per turn × turns × (turns − 1) ÷ 2
```

## The rule is not free

The rule itself is about 300 input tokens on every call. It pays for itself when:

```
saved output tokens per call > rule tokens × input price ÷ output price
```

| Rule in the prompt | Break-even on Claude Sonnet 5.5 |
|---|---|
| Not cached | 61 saved output tokens per call |
| Cached system prompt | 3 saved output tokens per call |

So put the rule in the stable system prompt, above the cache breakpoint. Do not add or remove it per call: that changes the prefix and breaks the cache (lesson 7, rule 1). On short prompts the rule may be below the minimum cacheable prefix; it is then cached only as part of a longer system prompt.

## Design rules for concise output

1. **Put the style rule in the system prompt, once.** Keep it byte-stable so it stays in the cache.
2. **Apply it to prose only.** Code, JSON, tool calls, SQL and quoted logs keep their own format. Say so in the prompt if the model starts to shorten code.
3. **Measure facts, not only tokens.** A shorter answer that drops a step is a regression. Keep an eval set and check task quality before and after the rule.
4. **Do not use `max_tokens` as a style rule.** It cuts the answer in the middle (`stop_reason: max_tokens`). It is a safety limit, not a way to be concise.
5. **Thinking tokens are separate.** On current Claude models, thinking is billed as output but a style rule does not shape it. Use the `effort` setting to control thinking depth, and measure `usage.output_tokens`, which includes it.
6. **Count with the right tokenizer.** The lab uses about 4 characters per token. For exact counts, call the Claude API's `count_tokens` endpoint. Do not use another vendor's tokenizer for Claude: newer Claude tokenizers give different counts.
7. **Do not over-apply the standard.** The rule asks for about 80% adherence. Keep a technical term when the simple word changes the meaning ("caching" is a domain term, not an -ing form to remove).

## Trade-offs

| Gain | Risk | Check |
|---|---|---|
| Less decode time and cost | Lost detail or nuance | Fact coverage on an eval set |
| Short sentences, easy to scan | Stiff tone for customer chat | Use the rule for internal and technical answers; test the tone for users |
| Shorter agent context | The model drops a reason that a later step needs | Task success rate on full agent runs |
| Simple vocabulary for non-native readers | Simple words can be less precise | Keep the approved domain terms |

## In the lab

[Lab 8](../labs/README.md#lab-8-concise-output) lints the three sample answers against the seven rules, prices them, adds the rule's own input cost, runs the agent loop with and without the rule, and runs the simulator to find the request rate inside the SLO. Lint your own text with `--file`. The exercise asks you to write `words()`, `too_long()`, `adherence()`, `reread_tokens()` and `net_saving_usd()`.

The linter in `labs/infer/style.py` is a heuristic for teaching, not an ASD-STE100 checker. It finds long sentences, passive voice, -ing forms, complex words, filler and steps written as prose.

## Check yourself

1. A style rule cuts your answers from 600 to 300 output tokens. On a self-hosted replica, what happens to TTFT, to decode time per answer, and to the request rate inside the SLO?
2. Your rule is 300 tokens and is not cached. On Claude Sonnet 5.5 ($2 input, $10 output per million tokens), how many output tokens must it save per call to pay for itself? And if it is cached ($0.10 per million)?
3. A 10-turn agent saves 100 output tokens per turn with the rule. How many input tokens does that remove over the task?
4. A teammate sets `max_tokens: 150` to make answers shorter. What goes wrong?

<details><summary>Answers</summary>

1. TTFT stays about the same: the prompt did not change. Decode time per answer is about half. The request rate inside the SLO goes up, because each request leaves its batch slot and frees its KV cache sooner.
2. 300 × 2 ÷ 10 = 60 tokens uncached. Cached: 300 × 0.10 ÷ 10 = 3 tokens.
3. 100 × 10 × 9 ÷ 2 = 4,500 input tokens, in addition to the 1,000 output tokens saved.
4. Long answers stop in the middle (`stop_reason: max_tokens`), so users get half an answer. The model does not plan a shorter answer; it is cut off. Use a style rule for length and keep `max_tokens` as a safety limit.

</details>
