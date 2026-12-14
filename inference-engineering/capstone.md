# Capstone: an inference plan for an agent platform

## The brief

Your company is launching an IT service desk agent. Expected load: **50,000 agent tasks a day**, peaking at **4×** the average in the morning. Each task averages **10 model calls**. The system prompt and tool definitions are **8,000 tokens**. Tool results average **1,500 tokens**. Each call writes about **300 output tokens**. The product team wants the first token of every call in **under 1 second at p99** and a stream of at least **40 tokens per second** (TPOT 25 ms).

Write a two-page inference plan and a 10-minute presentation that answers:

1. **Load.** Input and output tokens per task and per day. What share of input is a repeat? (Lab 7.)
2. **API option.** Cost per task and per month on the Claude API for one or more models, with and without prompt caching. Which parts of the workload could use the Batch API? (Labs 6 and 7.)
3. **Self-hosted option.** Which open model, GPU and precision would you test, and why? KV memory per user at the longest context; users per replica; replicas for the peak inside the SLO; monthly GPU cost at a GPU price you looked up yourself. (Labs 2, 5, 6, 7.)
4. **Speed-ups.** Which of quantization, speculative decoding and prefix caching would you turn on, and what would you measure to prove each one helps? (Lab 4.)
5. **Recommendation.** API, self-hosted or a mix (for example: API for the hard steps, a small self-hosted model for classification). Include the risks and how you would load-test before launch. (Lesson 5.)

6. **Stretch (not graded): token economics.** Give each kind of task a value, forecast demand for the next six months, and say what seat or usage price keeps a 70% gross margin after tokens, including for the heaviest users. (Lab 9.)

Every number must come with the command that produced it, for example `python3 lab07_agent_capacity.py --prefix 8000 --turns 10 --tool-result 1500 --output 300 --requests-per-day 50000 --peak 4`.

## Deliverables

- A two-page plan (Markdown or a doc).
- Ten slides at most, including one picture from `assets/` or your own Mermaid diagram.
- The commands you ran, in an appendix.

## Rubric (100 points)

| Criterion | Points | Excellent | Adequate | Weak |
|---|---|---|---|---|
| Load model | 15 | Per-turn context, totals and repeat share all correct and explained | Totals right, repeat share missing | Uses chat-style numbers for an agent |
| API cost | 20 | Several models, caching and batch compared; cache write cost included; prices dated and sourced | One model with caching | No caching, or prices from memory |
| Self-hosted sizing | 20 | KV memory, users per replica and replicas derived from the SLO, with headroom | Replicas from throughput only | No link to the SLO |
| Speed-up choices | 15 | Each choice tied to a bottleneck, with a measurement plan and an eval for quality | Choices listed with reasons | Turns on everything |
| Recommendation and risks | 20 | Clear choice, cost and quality trade-off, load-test plan, failover | Clear choice, few risks | No decision |
| Presentation | 10 | Every number traceable to a command; plain language | Mostly traceable | Numbers with no source |

## Hints

- The longest context is on the last turn: about 8,000 + 10 × (1,500 + 300) tokens.
- Route all calls of one task to the same replica, or your prefix cache will not help.
- A self-hosted 8B model and Claude are not the same quality. Say how you would check that the cheaper option passes your evals.
