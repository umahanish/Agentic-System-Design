# Trainer guide

For a trainer teaching IT professionals who build with LLMs. No GPUs or API keys needed in the room: every lab runs on a laptop.

## Before the session

1. Run the pre-flight from the repository root: `python3 inference-engineering/run_all_checks.py`. Every line should say `PASS`.
2. Open the [visual guide](visual-guide.md) in a browser. The pictures animate on GitHub and in any browser.
3. Optional: for the real-path demo, start a local server (Ollama or llama.cpp on a laptop is enough), or sign in to the Claude API with `ant auth login` (the demo costs a few cents).
4. Check the prices in [sources.md](sources.md) are still current if the date is well past December 14, 2026.

## Timings

### One day (about 8 hours of teaching)

| Time | Block | Lesson | Lab | Notes |
|---|---|---|---|---|
| 0:00 | Opening and live demo | | | The 5-minute demo below |
| 0:10 | How a token is made | 1 | Lab 1 (20 min) | Spend time on the roofline picture |
| 1:00 | The KV cache | 2 | Lab 2 (20 min) | The "users at once" table always lands |
| 1:45 | Break | | | |
| 2:00 | Batching and scheduling | 3 | Lab 3 (25 min) | Show the batching animation twice |
| 2:50 | Speed-ups | 4 | Lab 4 (25 min) | |
| 3:45 | Lunch | | | |
| 4:30 | Metrics and SLOs | 5 | Lab 5 (20 min) | Draw the knee on the board |
| 5:15 | Serving choices and cost | 6 | Lab 6 (25 min) | Ask for a real GPU quote from the room |
| 6:00 | Break | | | |
| 6:15 | Agents at scale | 7 | Lab 7 (30 min) | |
| 7:15 | Concise output | 8 | Lab 8 (20 min) | Read the verbose sample aloud, then the STE one |
| 7:55 | Token economics | 9 | Lab 9 (25 min) | Draw the four pillars as a loop on the board. The capstone briefing at the end |
| 8:45 | Quiz and wrap-up | | | 15 questions from [quiz.md](quiz.md) |

### Two half days

Day 1: lessons 1 to 4. Day 2: lessons 5 to 9 and the capstone presentations (allow 10 minutes per team).

### Lab 10: the clinical STE agent (45 minutes)

Lab 10 builds one agent from lessons 7 to 9. In the one-day course, run it instead of the quiz block or as homework. In two half days, run it on day 2 after lab 9. It needs no installs; if the room has internet and Python packages, show `--engine langgraph` too. Say at the start that the clinical texts are sample teaching text, not for real patient or regulatory use.

**Classroom demo (10 minutes).** Run `python3 lab10_clinical_ste_agent.py --pause` from `inference-engineering/labs` (Windows: `py -3 lab10_clinical_ste_agent.py --pause`). It prints the lab's six steps and waits for Enter before each one: 1 model configuration (TTFT and TPOT), 2 graph state and structured schemas, 3 graph nodes, 4 routing edges (the circuit breaker), 5 compile the graph, 6 test run. It needs no key and no network, and every number is the same on every run except the linter's milliseconds. The [lab guide's demo table](labs/lab10/README.md#classroom-demo-10-minutes) says what the class sees and what to say at each step. Rehearse it once: Step 6 prints the most, so scroll back to 6a and 6c while you talk.

## Five-minute live demo

Goal: in five minutes, show that the first token and the rest of the answer are different problems, and that batching and caching change everything.

| Minute | Do | Say |
|---|---|---|
| 0:00 | Show `assets/token-generation.svg` | "Every answer has two phases. The prompt is read in one pass; the answer is written one token at a time." |
| 1:00 | Run `python3 lab01_prefill_decode.py` | "Prefill is compute-bound. Decode is memory-bound: each token reads all 16 GB of weights. That is why one user gets about 160 tokens a second." |
| 2:00 | Point at the batch table | "Batch 64 gives 32 times the throughput while each user keeps half their speed. That is the economics of every inference server." |
| 3:00 | Run `python3 lab03_batching.py` | "Same GPU, same requests. Static batching: 22 seconds to the first token. Continuous batching: 66 milliseconds." |
| 4:00 | Run `python3 lab07_agent_capacity.py`, step 2 | "An 8-turn agent reads 91,000 tokens to write 2,000. With prompt caching, the same task costs a third. Today is about knowing which lever to pull." |

If you have a local server or the Claude API ready, replace minute 4 with `python3 -m infer.realpath ...` and show TTFT falling on the second run as the prefix is cached.

## Talking points that work

- **"Decode is a memory problem."** People expect more FLOPs to mean faster tokens. The roofline picture fixes this in one minute.
- **"Memory decides how many users fit."** The KV table in lab 2 (198 users at 2K tokens, 3 at 128K) is the most quoted slide of the day.
- **"Plan on goodput, not tokens per second."** Show lab 5: the highest throughput row is the one where three in four users miss the target.
- **"Agents re-read everything."** Lab 7's 84% repeat share makes the case for caching and short tool results.
- **"Output tokens are the expensive ones."** Lab 8: the STE answer keeps all six facts in 65% fewer tokens, and the replica serves twice the requests inside the SLO. Then show the "too short" answer: cheaper still, and wrong. Ask the room to lint one of their own prompts' answers with `--file`.
- **"The same product loses money or makes 76%."** Lab 9: only the supply plan changes, and the margin goes from −7% to 76%. Then show the power users at −81%: a flat seat price hides them. Ask each team which of their use cases has the lowest value per million tokens.
- **"Put the cheap check where the loop turns."** Lab 10: the Python linter costs zero tokens and under a millisecond, and replacing it with an LLM judge more than doubles the cost and time per document in the graph without the audit (`--no-audit`). Then show the consent notice going to a person after three drafts: a loop needs a way out that is not "approve anyway".
- **"The dear check goes last."** Lab 10: the Opus 5.5 audit is about three quarters of the bill and has a TTFT of seconds, because it thinks first. It runs once per document, only after the free linter has passed the draft. Then show the fasting note: every linter rule passes, but "prior to the blood draw" became "after", and only the audit catches it.

## Common questions

| Question | Short answer |
|---|---|
| Are the simulator's numbers real? | They are first-order estimates from bandwidth and FLOPs with realistic efficiency factors. Good for comparing options and teaching why; always load-test before buying. |
| Should we self-host to save money? | Only if an open model passes your evals, traffic is high and steady, and you have people to run it. Lab 6 shows how utilization changes the answer. |
| Does quantization hurt quality? | fp8 is usually close to bf16; int4 depends on the method and the task. Run your eval set on both. |
| Why is TGI not recommended? | Its own README says it is in maintenance mode and points to vLLM, SGLang, llama.cpp and MLX (checked December 2026). |
| What is the one change with the biggest payoff for agents? | Make the prompt prefix stable and cache every call. |
| Does a style rule like STE hurt quality? | It can drop detail. Measure fact coverage or task success on an eval set before and after. Keep it for prose; code, JSON and tool calls keep their format. |
| Why not just lower `max_tokens`? | It cuts answers in the middle. A style rule makes the model plan a shorter answer; `max_tokens` is only a safety limit. |
| Where do the values per task in lab 9 come from? | They are example inputs. Use your own: minutes saved × loaded cost, a ticket deflected, revenue per order. Success rates come from your evals. |
| Is token cost the whole cost of an AI product? | No. Lab 9's margin is after tokens only. Add hosting, support, evals, people and sales before you set a price. |
| Why does lab 10 use two Claude models? | Triage only lists terms: Haiku 5.5 does it for a fraction of the price. The rewrite must keep the meaning: pay for Sonnet 5.5 there only. Step 4 prices both choices. |
| Why does the linter not ask a model whether the rewrite is right? | For rules a program can check (terms kept, numbers kept, banned words, sentence length), Python is free, fast and the same every time. A model or a person still has to judge meaning: that is what human review is for. |
| Can we use lab 10 on real patient leaflets? | No. The word lists, prompts and samples are teaching material. Real clinical text needs a qualified reviewer and your own regulatory process. |

## Lab 10 teaching moments

Lab 10 started as a LangGraph script that a learner got from a chat assistant. It looked finished and ran, but it had the bugs below. Show one or two in class and ask the room to find them before you show the fix: it teaches students to review AI-written agent code, not only to run it.

| In the original script | What goes wrong | The fix in lab 10 | Ask the room |
|---|---|---|---|
| `retry_count` is raised, then checked with `>= 2`, under the comment "Max 2 retries" | It allows one retry, not two | Count drafts in `attempts`, with `MAX_ATTEMPTS = 3` | Trace the counter by hand for three bad drafts |
| `return "__end__"`, and a `"failed"` status no route names | Magic strings break when the library changes; a status nobody routes on is a dead end | Import `END`; four statuses in a `Literal` | What happens to a document in state `"failed"`? |
| `re.split(r"[.!?]+", text)` | "2.5 mg", "e.g." and "Dr. Patel" each end a "sentence": 7 pieces instead of 3 | Lab 8's splitter, which now skips decimals and common abbreviations | Run step 3 and compare the counts |
| The linter checks style only | A draft that drops "vaccine" or "Phase III" is approved | The linter blocks a missing protected term or number | Which is worse: a long sentence or a lost drug name? |
| Triage terms are trusted as they come | A term the model made up becomes "protected" and forces the rewriter to add it | `grounded_terms()` keeps only terms found in the source | Why is this a hallucination you can catch for free? |
| `\butilize\b` matches one form | "administered", "assessed" and "evaluating" pass | Match every form of each banned word | |
| "efficacy" must become "effectiveness" | In trials these mean different things (ideal conditions vs real use) | Removed; the addendum says to keep the word | Why must a style rule never change meaning? |
| The prompt asks for 80% adherence, the linter demands 100% | The model is retried for sentences the prompt allowed: wasted tokens | One threshold, 80%, in both | What does a mismatch cost per 10,000 documents? |
| `return {**state, ...}` in every node | With a list reducer, the whole list is added again on each step | Nodes return only the keys they change | |
| The retry gets the errors but not the previous draft | It starts from scratch and can make new mistakes | The user prompt carries the previous draft and the errors | |
| Clients are created at import time | Importing the file needs a server and a key; tests cannot run | Clients are made only for `--live` | |
| `temperature=0.1` on the newest model | Claude Sonnet 5.5 and Haiku 5.5 reject sampling settings with an error | Use `effort` and the linter | |
| "Placed first for caching" on a 150-token prompt | Below the 512-token minimum, nothing is cached | A stable 900-token system prompt with `cache_control` | Run step 2: where is `cache_read`? |
| The local model is asked for JSON with no fallback | Many local servers reject `response_format` or wrap JSON in code fences | Retry without JSON mode and read the first JSON object | |
| gpt-4o and Claude 3.7 Sonnet | Older models at older prices | Current Claude models; prices in `infer/costs.py` with the date checked | |
| The architecture diagram names Claude 3.5, Claude 3.7 and GPT models | Older models, some retired | Haiku 5.5 for triage, Sonnet 5.5 to rewrite, Opus 5.5 to audit | Which node needs the largest model, and why only that one? |
| The diagram says "Max 2 retries", but nothing in the code stops the loop | A failing model loops and spends | `MAX_RETRIES = 2` and a circuit breaker in `route_after_linter()` | Run `--max-attempts 1`: what changes in Step 4's edge table? |
| The diagram's triage TTFT goal (about 60 ms on a local 8B model) is never checked | A goal nobody measures is a guess | Step 1 prints lab 2's roofline floor (8.15 ms TTFT on one H100); live calls stream and measure TTFT and TPOT per node | Why is the real 60 ms so much more than the 8 ms floor? (Queueing, the server, the network.) |
| A "regulatory audit" node that asks "is it compliant?" | A vague question gets a vague answer | A numbered checklist of meaning checks, cached, with a pass or fail answer and findings | Which checklist item catches the fasting note? |
| The audit runs on every draft | The dearest model is paid for drafts the free linter would reject | The audit runs only after the linter passes | What would auditing every draft cost per 10,000 documents? |

## Quiz answers

Answers are folded under each question in [quiz.md](quiz.md). The lesson pages have three more check questions each.

## Grading the capstone

Use the rubric in [capstone.md](capstone.md). Ask every team to show the lab command that produced each number on their slides.
