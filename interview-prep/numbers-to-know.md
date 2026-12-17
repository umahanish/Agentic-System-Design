# Numbers to know

Interviewers expect you to put numbers on a design without a calculator. Learn the formulas, round
freely and say your assumptions out loud. Prices and limits change: check [sources](sources.md) before
an interview.

## Traffic and sizing

| Rule | Formula or value | Example |
|---|---|---|
| Seconds in a day | 86,400 (round to 100,000 for quick sums) | 1 million requests a day is about 11.6 a second |
| Peak versus average | Peak is usually 3 to 6 times the average | 11.6 a second average, about 70 at a 6 times peak |
| Little's law | Requests in flight = arrival rate x time in the system | 70 a second x 8 seconds per agent turn = 560 in flight |
| Pods needed | In-flight requests / requests one pod handles, plus 30 to 50% headroom | 560 / 40 per pod = 14, about 20 with headroom |
| Tokens per minute | Requests a minute x tokens per request | 4,200 a minute x 3,000 input tokens = 12.6 million input tokens a minute at peak |

## Latency people notice

| Experience | Target to say |
|---|---|
| Chat: time to first token | Under 1 to 2 seconds |
| Voice: time to first audio | Under about 800 milliseconds end to end |
| Agent that uses tools | Show progress within 2 seconds; whole task in seconds to minutes, not silent |
| Batch jobs | Minutes to hours; optimise cost, not latency |

## Cost of a request

Cost = input tokens x input price + output tokens x output price, with cached input charged at the much
lower cache-read price. Prices per million tokens as listed in this repo's
[tokenomics deep dive](../problem-to-production/deep-dives/tokenomics-and-inference.md) (checked
December 2026):

| Model | Input | Cache read | Output |
|---|---|---|---|
| Claude Fable 5.2 | $8.00 | $0.20 | $40.00 |
| Claude Opus 5.5 | $4.00 | $0.20 | $20.00 |
| Claude Sonnet 5.5 | $2.00 | $0.10 | $10.00 |
| Claude Haiku 5.5 (prompts up to 100K tokens) | $0.10 | $0.01 | $0.50 |

Worked example with Sonnet 5.5, 3,000 input and 300 output tokens per turn:

- Without caching: 3,000 x $2 / 1M + 300 x $10 / 1M = $0.006 + $0.003 = **$0.009 a turn**.
- With 2,500 of the input tokens read from cache: 2,500 x $0.10 / 1M + 500 x $2 / 1M + $0.003 =
  **about $0.0043 a turn**, roughly half.
- At 1 million turns a day: about $9,000 a day without caching, about $4,300 with it.

Output tokens cost five times input tokens here, so shorter answers and fewer agent steps are often the
biggest saving.

## Memory for self-hosting

| Rule | Value |
|---|---|
| Model weights | Parameters x bytes per parameter: 2 bytes in 16-bit, 1 byte in 8-bit, about 0.5 in 4-bit |
| Example | A 70-billion-parameter model is about 140 GB in 16-bit, about 35 GB in 4-bit |
| KV cache | Grows with context length x concurrent requests; it, not the weights, usually limits concurrency |

## Reliability

| Target | Downtime a 30-day month |
|---|---|
| 99% | About 7 hours 12 minutes |
| 99.9% | About 43 minutes |
| 99.99% | About 4 minutes |

Fast-burn alert: a burn rate of 14.4 over 1 hour (confirmed over 5 minutes) uses 2% of a 30-day error
budget, and would use all of it in about 2 days. See
[SLOs and load testing](../problem-to-production/deep-dives/slos-and-load-testing.md).

## Retrieval

| Rule | Value |
|---|---|
| Vector size | Dimensions x 4 bytes (32-bit float); 1,024 dimensions is 4 KB per chunk |
| 40 million chunks | About 160 GB of raw vectors before compression or quantisation |
| Chunk size people use | A few hundred tokens with some overlap; tune it with evals, not by habit |

## ML evaluation

| Rule | Value |
|---|---|
| Precision | Of what we flagged, how much was right |
| Recall | Of what was really there, how much we found |
| Rare classes | With 0.1% fraud, a model that says "never fraud" is 99.9% accurate and useless |
| A/B tests | Detecting a small uplift needs a large sample; decide the sample size and the metric before you start |
