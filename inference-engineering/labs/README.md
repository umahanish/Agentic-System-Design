# Inference engineering labs

Ten labs: one per lesson, and lab 10, which builds a small agent from lessons 7 to 9. Each runs on a laptop in under three seconds, with **no GPU, no API key and no installs** beyond Python 3.10 or newer. The labs use a small simulator and calculator in [`infer/`](infer/) that model a GPU serving engine from first principles (memory bandwidth, FLOPs, KV cache, continuous batching). An [optional real path](#optional-real-path) times a live server or the Claude API with the same metrics.

```bash
cd inference-engineering/labs
python3 lab01_prefill_decode.py        # run a lab's demo
python3 check.py lab01                 # check your exercise answers
python3 -m unittest discover -s tests  # the module's own tests
python3 ../run_all_checks.py           # pre-flight before teaching
```

## How every lab works

1. **Run the demo** and compare your output with the *Expected output* below. Numbers come from a model, so they are the same on every laptop.
2. **Answer the checkpoint questions** in your own words.
3. **Try the variations.** Every lab takes flags (`--model`, `--gpu`, `--gpus` and more; add `--help`).
4. **Do the exercise.** Open `exercises/labNN.py`, replace each `raise NotImplementedError` with your code, and run `python3 check.py labNN`. Every failure prints a `Fix:` line that says what to change. Reference answers are in `solutions/`; `python3 check.py labNN --solution` checks them.

| Folder or file | What is in it |
|---|---|
| `labNN_*.py` | The ten lab demos |
| `samples/` | Three sample answers to one question, for lab 8 |
| `lab10/` | Lab 10's own guide, setup files and sample clinical texts |
| `exercises/` | Your exercise files, with signatures, docstrings and TODOs |
| `solutions/` | Reference answers (try first, then compare) |
| `check.py` | Checks an exercise and names the fix |
| `infer/` | The simulator and calculators the labs use |
| `tests/` | Unit tests, including a fake local server for the real path |

Models available: `llama-3.1-8b`, `llama-3.3-70b`, `llama-8b-mha` (a hypothetical 8B without grouped-query attention). GPUs: `H100-SXM`, `H200-SXM`, `B200`, `MI300X`. Specs and prices were checked on December 13, 2026; see [sources](../sources.md).

> **What the simulator is and is not.** It is a first-order roofline model with a continuous-batching scheduler, paged KV blocks, prefix caching and preemption. It is accurate enough to teach *why* and to compare options. It is not a benchmark: real engines have kernel overheads, communication costs and many more optimisations. Always load-test the real thing before you buy GPUs.

---

## Lab 1: Prefill vs decode

Lesson: [How a token is made](../lessons/01-how-a-token-is-made.md). Time: 20 minutes.

**Step 1.** Run `python3 lab01_prefill_decode.py`.

Expected output (excerpt):

```text
phase                           ms  flops_per_byte  bound
----------------------------  ----  --------------  -------
prefill (2000 prompt tokens)  67.1           2,032  compute
decode (1 token)              6.10            1.05  memory

Ridge point of NVIDIA H100 SXM: 295 FLOPs per byte. Above it you wait on maths, below it on memory.
TTFT 67 ms, TPOT 6.1 ms, whole answer 1.89 s.
```

✅ **Checkpoint 1.** Prefill is `compute`, decode is `memory`. Why is decode's intensity about 1?

**Step 2.** Read the prompt-length table. Prefill time grows with the prompt and becomes compute-bound above a few hundred tokens.

**Step 3.** Read the batch table.

```text
batch  step_ms  tok_s_per_user  tok_s_total  bound
    1     6.09           164.2        164.2  memory
   64     12.3            81.6        5,222  memory
Checkpoint: batch 64 gives 32x the total throughput of batch 1,
while each user keeps 50% of their speed.
```

✅ **Checkpoint 2.** Why does the step time not grow 64 times?

**Variations.** `--model llama-3.3-70b --gpus 2 --dtype fp8`, `--gpu B200`, `--prompt 32000`.

**Exercise.** In `exercises/lab01.py` write `intensity()`, `bound()` and `decode_floor_ms()`. Then:

```bash
python3 check.py lab01
```

---

## Lab 2: The KV cache

Lesson: [The KV cache and GPU memory](../lessons/02-kv-cache-and-memory.md). Time: 20 minutes.

**Step 1.** Run `python3 lab02_kv_cache.py`.

```text
model                                             kv_heads  KiB_per_token  GB_for_128k_tokens
Llama 3.1 8B                                             8          128.0                16.8
8B with full multi-head attention (hypothetical)        32          512.0                67.1
Llama 3.3 70B                                            8          320.0                41.9
```

✅ **Checkpoint 1.** Grouped-query attention cut the cache to a quarter. Where does the 4 come from?

**Step 2.** The memory budget and users at once:

```text
context_tokens  max_users_at_once
         2,000                198
         8,000                 49
        32,000                 12
       128,000                  3
```

✅ **Checkpoint 2.** What does this mean for an agent whose context grows to 30,000 tokens?

**Step 3.** Contiguous reservation wastes about 81% of the reserved KV memory; 16-token pages waste about 1%.

**Variations.** `--model llama-3.3-70b` (it does not fit: read the message), then `--model llama-3.3-70b --gpus 2 --weight-dtype fp8 --kv-dtype fp8`.

**Exercise.** Write `kv_bytes_per_token()`, `max_concurrent()` and `blocks_needed()` in `exercises/lab02.py`, then `python3 check.py lab02`.

---

## Lab 3: Batching

Lesson: [Batching and scheduling](../lessons/03-batching-and-scheduling.md). Time: 25 minutes.

**Step 1.** Run `python3 lab03_batching.py`.

```text
setup                         ttft_p50_s  ttft_p99_s  tpot_p50_ms  e2e_p50_s  tok_per_s  preempt
static batches                      22.7        41.9         10.4       25.2      1,081        0
continuous                         0.066       0.329         12.1       3.08      1,721        0
continuous + chunked prefill       0.069       0.273         9.33       2.39      1,738        0
```

✅ **Checkpoint 1.** Static batching's TPOT is the best of the three. Why is it still the worst choice?

**Step 2.** With the KV pool forced small, paging admits more requests:

```text
setup                            ttft_p50_s  ttft_p99_s  tpot_p50_ms  e2e_p50_s  tok_per_s  preempt
contiguous, reserve 1024 output        26.7        57.7         9.91       29.5      2,042        0
paged, 16-token blocks                 19.2        43.5         11.3       22.4      2,397        0
```

✅ **Checkpoint 2.** Paged TPOT is a little higher. Why is that a good sign here?

**Variations.** `--rate 12`, `--max-batch 16`, `--max-batch 256`.

**Exercise.** Write `step_ms()`, `decode_throughput()` and `best_batch_under_tpot()` in `exercises/lab03.py`, then `python3 check.py lab03`.

---

## Lab 4: Speed-ups

Lesson: [Speed-ups](../lessons/04-speed-ups.md). Time: 25 minutes.

**Step 1.** Run `python3 lab04_speedups.py`. Quantization:

```text
weights  weights_GB  gpus_needed  tok_s_batch1  tok_s_batch64
bf16           16.1            1         164.2          5,222
fp8            8.03            1         323.2          6,912
int4           4.01            1         626.6          8,246

bits  scales               relative_error
   8  one per tensor       3.3%
   4  one per tensor       49.6%
   4  one per 128 weights  17.2%
   4  one per 32 weights   8.3%
```

✅ **Checkpoint 1.** Batch-1 speed doubles with each halving of bytes. Why does batch 64 gain less?

**Step 2.** Speculative decoding: the formula and a Monte Carlo simulation agree; the best `k` is 7 for a 2.67× speed-up at 75% acceptance.

**Step 3.** Prefix caching: with a shared 3,000-token prefix, TTFT p50 falls from about 1.7 s to 0.04 s.

✅ **Checkpoint 2.** Run `--alpha 0.4 --draft-cost 0.3`. When would you turn speculative decoding off?

**Variations.** `--model llama-3.3-70b`, `--gpu H200-SXM`.

**Exercise.** Write `weights_gb()`, `expected_tokens()` and `speedup()` in `exercises/lab04.py`, then `python3 check.py lab04`.

---

## Lab 5: Metrics and SLOs

Lesson: [Metrics, SLOs and load testing](../lessons/05-metrics-and-slos.md). Time: 20 minutes.

**Step 1.** Run `python3 lab05_metrics.py`.

```text
req_per_s  ttft_p50_s  ttft_p99_s  tpot_p50_ms  tpot_p99_ms  tok_per_s  met_slo  goodput_rps
        8       0.091       0.314         11.4         15.1      2,347  100%            7.72
       12       0.182        1.57         15.6         18.0      3,198  87%             9.17
       16        2.41        7.50         16.4         18.4      3,353  27%             3.00
Checkpoint: this replica keeps 99% of requests inside the SLO up to about 8 requests per second.
```

✅ **Checkpoint 1.** Throughput is highest at 24 requests per second. Why is goodput lowest there?

**Step 2.** Tighten the SLO: `python3 lab05_metrics.py --ttft-slo 0.3 --tpot-slo 0.015`. Where is the knee now?

**Exercise.** Write `ttft()`, `tpot()`, `percentile()` (nearest rank) and `meets_slo()` in `exercises/lab05.py`, then `python3 check.py lab05`.

---

## Lab 6: Cost

Lesson: [Serving choices and cost](../lessons/06-serving-choices-and-cost.md). Time: 25 minutes.

**Step 1.** Run `python3 lab06_cost.py`. Claude API list prices, checked December 13, 2026:

```text
model              plain_usd  cached_usd  cached_and_batch_usd  saved
claude-opus-5-5         42.0        19.2                  9.60  77%
claude-sonnet-5-5       21.0        9.60                  4.80  77%
claude-haiku-5-5        1.05       0.510                 0.255  76%
claude-fable-5-2        84.0        37.2                  18.6  78%
```

**Step 2.** The same traffic on one simulated H100 running Llama 3.1 8B, at an **example** price of $3.00 per GPU hour:

```text
max_req_per_s_in_SLO  tok_per_s  usd_per_1000_requests  usd_per_month_one_replica
                2.50      1,278                  0.556                      2,190
```

✅ **Checkpoint.** Run `--utilization 0.2`, then `--gpu-hour` with a real quote from your cloud. When does self-hosting win, and what does this table leave out?

**Exercise.** Write `api_cost_usd()`, `cached_cost_usd()` and `self_hosted_per_mtok()` in `exercises/lab06.py`, then `python3 check.py lab06`.

---

## Lab 7: Agents at scale

Lesson: [Inference for agents at scale](../lessons/07-inference-for-agents.md). Time: 30 minutes.

**Step 1.** Run `python3 lab07_agent_capacity.py`.

```text
turn  input_tokens  already_seen    new  prefill_ms_no_cache  prefill_ms_prefix_cache
   1         6,300             0  6,300                225.6                    225.6
   8        16,450        15,250  1,200                677.7                     59.1
Checkpoint: 91,000 input tokens for 2,000 output tokens. 84% of the input was already seen on an earlier turn.
```

**Step 2.** Price per task:

```text
model              usd_no_caching  usd_with_caching  usd_per_day_cached
claude-opus-5-5             0.404             0.129              12,876
claude-sonnet-5-5           0.202             0.064               6,438
claude-haiku-5-5            0.010            0.0036               360.1
```

**Step 3.** Fleet size for 100,000 tasks a day: about 13 replicas of Llama 3.1 8B on one H100 each.

✅ **Checkpoint.** Run `--tool-result 3000 --turns 15`. Which number moved most, and which design rule from the lesson would you apply first?

**Exercise.** Write `inputs_per_turn()`, `cacheable_share()` and `replicas_needed()` in `exercises/lab07.py`, then `python3 check.py lab07`.

---

## Lab 8: Concise output

Lesson: [Concise output with a style rule](../lessons/08-concise-output.md). Time: 30 minutes.

**Step 1.** Run `python3 lab08_concise_output.py`. It lints three answers to the same question against the STE rules in [`../prompts/ste-system-prompt.txt`](../prompts/ste-system-prompt.txt) and counts the six facts a good answer must give.

```text
answer     words  est_tokens  sentences  adherence  long  passive  ing  words_rule  filler  facts
verbose      313         439          8  0%            6        4   17           3      15  6/6
ste          115         154         13  100%          0        0    0           0       0  6/6
too_short      7          10          2  100%          0        0    0           0       0  1/6
Checkpoint: the STE answer keeps all 6 facts in 65% fewer tokens.
```

**Step 2.** What each answer costs to write:

```text
answer     output_tokens  e2e_s_alone  e2e_s_batch  opus_usd_per_1000  sonnet_usd_per_1000  haiku_usd_per_1000
verbose              439         2.74         4.21               8.78                 4.39               0.220
ste                  154        0.999         1.48               3.08                 1.54               0.077
```

**Step 3.** The rule is about 307 input tokens per call. On Claude Sonnet 5.5 it pays for itself after 61 saved output tokens uncached, or 3 when the system prompt is cached.

**Step 4.** An 8-turn agent (60% of each turn's output is prose): output 3,200 → 1,952 tokens, decode 64.0 s → 37.1 s per task, and 4,368 fewer re-read input tokens.

**Step 5.** The simulator finds the request rate inside the SLO: 6 req/s without the rule, 12 req/s with it.

✅ **Checkpoint.** Why is the "too short" answer not the winner, even though it passes the linter? Run `--turns 15 --prose-share 0.9` and `--prose-share 0.2`. When is the rule worth the least?

**Your own text.** Lint any `.md` or `.txt` file in this folder or the one you run from: `python3 lab08_concise_output.py --file samples/verbose.md --show 12`. The linter is a heuristic for teaching, not an ASD-STE100 checker. It flags the banned words inside the rule file itself, which shows why you check its findings by eye.

**Exercise.** Write `words()`, `too_long()`, `adherence()`, `reread_tokens()` and `net_saving_usd()` in `exercises/lab08.py`, then `python3 check.py lab08`.

---

## Lab 9: Token economics

Lesson: [Token economics](../lessons/09-token-economics.md). Time: 30 minutes.

The product is an IT service desk assistant sold per seat, with four use cases. Every value, usage and seat-price number is an **example input** in [`infer/economics.py`](infer/economics.py): change them to your own.

**Step 1 (utility).** Run `python3 lab09_token_economics.py`.

```text
use_case               tokens_per_task  value_per_task  value_per_mtok  model       cost_per_task  net_value  alt_model   alt_net_value  keep
FAQ answer                       2,650            1.70           641.5  haiku 5.5          0.0002       1.70  sonnet 5.5           1.70  haiku 5.5
Ticket triage                    3,680           0.712           193.6  haiku 5.5          0.0001      0.712  sonnet 5.5          0.710  haiku 5.5
Troubleshooting agent           93,000            7.20            77.4  sonnet 5.5          0.049       7.15  haiku 5.5            3.00  sonnet 5.5
Nightly report                  23,500            23.8           1,011  sonnet 5.5          0.055       23.7  haiku 5.5            17.5  sonnet 5.5
```

✅ **Checkpoint 1.** Why does the agent keep Sonnet 5.5 although Haiku 5.5 is 17 times cheaper per task?

**Step 2 (demand).** 5,000 users, 2 sessions a day, 3 tasks a session, 5% retries: 31,605 tasks and 807 million tokens a day. The peak hour needs about 1.6 million input and 42,000 output tokens per minute. The forecast table grows the users 15% a month.

**Step 3 (supply).** The same demand on four API plans, and the easy use cases on your own GPUs:

```text
plan                                             usd_per_month  usd_per_task  usd_per_mtok  vs_first_plan
Sonnet 5.5 for everything, no caching                   53,281         0.056          2.20  100%
Sonnet 5.5 for everything, caching on                   13,980         0.015         0.577  26%
cheapest passing model per use case, caching on         11,955         0.013         0.494  22%
routed, plus Batch API for the nightly report           11,868         0.013         0.490  22%

replica_tok_s_in_SLO  peak_tok_s_needed  replicas_with_spare  utilization  self_hosted_usd_month  api_usd_month
               2,617              149.3                    2  1.0%                         4,320          115.5
```

**Step 4 (monetization).** $10 a seat a month gives $50,000 a month. Gross margin after tokens: −7% on the first plan, 76% on the last. By user segment on the last plan:

```text
segment  share_of_users  usage_x_average  token_cost_per_month  seat_price  margin
light    50%                       0.288                 0.697        10.0  93%
typical  35%                       0.962                  2.28        10.0  77%
heavy    12%                        2.40                  5.68        10.0  43%
power    3%                         7.69                  18.1        10.0  -81%
```

✅ **Checkpoint 2.** Run `--users 500000`, then add `--peak 1.5 --gpu-hour 1.50`. When does self-hosting the easy use cases start to pay, and what does the table still leave out?

✅ **Checkpoint 3.** Run `--tasks-per-session 6` and `--seat-price 8`. Which price model from the lesson keeps the power users above a 70% margin?

**Exercise.** Write `value_per_task()`, `value_per_mtok()`, `daily_tokens()`, `peak_tokens_per_s()`, `gross_margin()`, `max_cost_per_task()` and `break_even_tasks()` in `exercises/lab09.py`, then `python3 check.py lab09`.

---

## Lab 10: A clinical STE rewriter agent

Lessons: [Inference for agents](../lessons/07-inference-for-agents.md), [Concise output](../lessons/08-concise-output.md) and [Token economics](../lessons/09-token-economics.md). Time: 45 minutes. The full guide, with setup for Windows and macOS, the live Claude path and a local model, is in [`lab10/README.md`](lab10/README.md).

A four-node graph rewrites clinical text in STE: a small model lists the terms to keep, a larger model rewrites, a Python linter checks the draft and sends errors back, a reasoning model audits the meaning of a draft that passed, and a person takes what still fails after three drafts or fails the audit. The lab measures what each node costs, with its TTFT and TPOT.

The demo follows six steps: 1 model configuration (TTFT and TPOT), 2 graph state and structured schemas, 3 graph nodes, 4 routing edges (the circuit breaker: at most 2 retries), 5 compile the graph, 6 test run. For a class, run it with `--pause` to stop before each step; the [classroom demo](lab10/README.md#classroom-demo-10-minutes) says what to show at each one.

**Steps 1 to 5.** Run `python3 lab10_clinical_ste_agent.py` (or `--pause`). It needs no installs and no key: scripted models play the three model nodes. Read the model table (Step 1), the state and schemas (Step 2), the nodes (Step 3), the edges with the circuit breaker (Step 4) and the compiled graph (Step 5).

**Step 6a.** One document through the graph. Expected output (excerpt):

```text
step  node      model              ttft_ms  tpot_ms  total_ms  next      result
----  --------  -----------------  -------  -------  --------  --------  --------------------------------------------------------------------------------
   1  triage    haiku 5.5          203      5.6      381       rewriter  4 terms kept, 1 to replace, dropped (not in source): randomized controlled trial
   2  rewriter  sonnet 5.5         500      14.3     1,500     linter    draft 1
   3  linter    python (no model)  -        -        1.5       rewriter  2 errors: missing protected term "vaccine": copy it exactly; banned word "eva...
   4  rewriter  sonnet 5.5         461      14.3     1,575     linter    draft 2 (retry 1 of 2) with linter feedback
   5  linter    python (no model)  -        -        1.2       audit     passed, adherence 100%
   6  audit     opus 5.5           7,544    22.2     7,722     END       passed: the rewrite means the same as the source
```

The linter's milliseconds are measured on your machine, so they differ a little.

✅ **Checkpoint 1.** Why must the graph drop "randomized controlled trial" before the rewriter sees it?

**Step 6b.** Read the cost table. The first rewrite writes the 902-token system prompt to the cache and the retry reads it. The audit is most of the cost: 10.8 of the 15.3 dollars per 1,000 runs for this document.

**Step 6c.** Read the four documents: one approved after a retry, one approved at once, one sent to human review after three drafts (the circuit breaker), and one that passes the linter but fails the audit because "before the blood draw" became "after".

**Step 6d.** Read the savings table for 10,000 documents a month:

```text
plan                                                                 usd_per_doc  usd_per_month  model_seconds_per_doc  vs_this_graph
-------------------------------------------------------------------  -----------  -------------  ---------------------  -------------
this graph: Haiku triage, Sonnet rewrite, Python linter, Opus audit       0.0087           86.9                   8.70  100%
same graph, prompt caching off                                             0.012          124.9                   8.80  144%
Sonnet for triage too                                                     0.0092           92.1                   9.20  106%
Sonnet as an LLM judge instead of the Python linter                        0.012          120.0                   12.6  138%
Sonnet everywhere, LLM judge, no caching                                   0.019          187.7                   13.2  216%
Opus 5.5 everywhere, LLM judge, no caching                                 0.030          298.5                   17.6  343%
no audit node (the graph before the audit was added)                      0.0023           23.4                   2.70  27%
```

✅ **Checkpoint 2.** Which choice saves the most: caching, the small triage model or the Python linter? Why?

✅ **Checkpoint 3.** Run `--max-attempts 1` and `--max-attempts 5`. What does each extra draft buy, and what does it cost?

✅ **Checkpoint 4.** Run `--no-audit`. Which document is now approved that should not be, and why does the audit run after the linter rather than before it?

**Variations.** `--pause` (classroom demo), `--no-audit` (the graph before the audit was added), `--engine langgraph` (after `pip install -r lab10/requirements.txt`), `--file my_text.txt`, `--docs 100000`, `--live` (Claude API, a few cents), `--triage local --local-model <name>` (a small model on your machine), `--grammar local` (the same small model also checks for passive verbs).

**Exercise.** Write `split_sentences()`, `banned_forms()`, `missing_terms()`, `grounded_terms()`, `route_after_linter()` and `cache_saving_usd()` in `exercises/lab10.py`, then `python3 check.py lab10`. `route_after_linter()` is the circuit breaker, and it also sends a draft that passed to the audit.

---

## Optional real path

Put real numbers next to the simulator's.

**A local server (free).** Start any OpenAI-compatible server, for example `vllm serve <model>` on a GPU machine, `llama-server -m <model.gguf>` from llama.cpp, or Ollama on a laptop (its OpenAI-compatible endpoint is `http://localhost:11434/v1`). Then:

```bash
python3 -m infer.realpath local --url http://localhost:8000/v1 --model <model-name> --runs 3
```

The first run is cold; later runs reuse the shared system prompt if the server has prefix caching on. Compare TTFT across runs.

The timer only talks to a server on this machine (`localhost`, `127.0.0.1` or `::1`). If the server runs on another machine, forward its port first with `ssh -L 8000:localhost:8000 <gpu-box>` and keep `--url http://localhost:8000/v1`.

**The Claude API (costs a few cents).** Needs the `anthropic` package and credentials:

```bash
pip install anthropic
ant auth login   # or set ANTHROPIC_API_KEY
python3 -m infer.realpath claude --model claude-haiku-5-5 --runs 3
```

Run 1 writes the prompt cache; runs 2 and 3 should show `cache read` tokens and a shorter TTFT. If Claude Code warns that its own `/login` is expiring, run `/login` first.

**Lab 8 on the Claude API (costs a few cents).** Gets exact token counts for the three samples with the free `count_tokens` endpoint, then asks the sample question with and without the STE rule and prints output tokens, TTFT, end-to-end time and the linter's adherence for each answer:

```bash
python3 -m infer.realpath style --model claude-haiku-5-5 --runs 2
```

Output tokens include thinking tokens, which the style rule does not shorten. This path is not covered by the module's tests: it needs a network and credentials.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `SyntaxError` or `TypeError: unsupported operand type(s) for \|` | Use Python 3.10 or newer: `python3 --version` |
| `ModuleNotFoundError: No module named 'infer'` | Run from `inference-engineering/labs` |
| `check.py` says `TODO ... is not written yet` | Replace the `raise NotImplementedError` line in that function |
| Real path: `Connection refused` | The local server is not running, or the URL or port is wrong |
| Real path: `pip install anthropic` message | Install the SDK, then sign in with `ant auth login` or set `ANTHROPIC_API_KEY` |
| Lab 10: `LangGraph is not installed` | `pip install -r lab10/requirements.txt`, or leave out `--engine` to use the built-in graph engine |
| Lab 10: `--triage local needs --local-model` | Give the model name your local server uses, or set `LOCAL_SLM_MODEL` in `lab10/.env` |

