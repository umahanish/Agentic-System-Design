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

## Quiz answers

Answers are folded under each question in [quiz.md](quiz.md). The lesson pages have three more check questions each.

## Grading the capstone

Use the rubric in [capstone.md](capstone.md). Ask every team to show the lab command that produced each number on their slides.
