# Lab 10: A clinical STE rewriter agent

Build an agent that rewrites clinical text in Simplified Technical English (STE), and measure what each design choice costs in tokens, time and money. Time: 45 minutes, plus 10 minutes if you run the [classroom demo](#classroom-demo-10-minutes) first. The lab follows six steps, from model configuration to a test run, and it brings together lessons [7](../../lessons/07-inference-for-agents.md) (agents and caching), [8](../../lessons/08-concise-output.md) (the STE rule and linter) and [9](../../lessons/09-token-economics.md) (cost per task).

> **Sample text only.** The texts, rewrites and word lists here are for teaching. No clinician or regulatory reviewer has checked them. Do not use this lab, or its output, for real patient information, trial documents or regulatory submissions.

![The clinical rewriter graph and what each design costs](../../assets/clinical-ste-agent.svg)

![The six steps of lab 10: four nodes with their TTFT and TPOT, the circuit breaker, and what each node costs](../../assets/clinical-ste-six-steps.svg)

## What you build

The graph has four nodes, as in the architecture diagram the lab started from: a small model for triage, a frontier model to rewrite, a Python linter, and a reasoning model that audits the meaning. The audit runs only on drafts that passed the cheap linter.

```mermaid
flowchart LR
    S([START]) --> T[1 triage<br/>small model<br/>terms to keep,<br/>words to replace]
    T --> R[2 rewriter<br/>frontier model<br/>cached system prompt]
    R --> L{3 linter<br/>plain Python<br/>0 tokens}
    L -- passed --> A{4 audit<br/>reasoning model<br/>same meaning?}
    L -- errors, retries left --> R
    L -- 2 retries used:<br/>breaker open --> H[human_review<br/>a person decides]
    A -- same meaning --> E([END])
    A -- meaning changed --> H
    R -- model refused --> H
    T -- model refused --> H
    H --> E
```

Without the audit node (`--no-audit`), the graph is the one this lab first shipped with:

```mermaid
flowchart LR
    S([START]) --> T[triage<br/>small model<br/>terms to keep]
    T --> R[rewriter<br/>large model<br/>cached system prompt]
    R --> L{linter<br/>plain Python<br/>0 tokens}
    L -- approved --> E([END])
    L -- errors, drafts left --> R
    L -- no drafts left --> H[human_review<br/>a person decides]
    R -- model refused --> H
    T -- model refused --> H
    H --> E
```

| Node | Runs on | Its job | Why there |
|---|---|---|---|
| `triage` | Claude Haiku 5.5, or a small model on your machine | List the exact terms the rewrite must keep (drug names, trial phases, regulation numbers). Terms that are not in the source are dropped. | Extraction is easy work: a small model does it for a fraction of the price. |
| `rewriter` | Claude Sonnet 5.5 | Rewrite in STE with lab 8's rule plus the [clinical addendum](../../prompts/clinical-ste-addendum.txt) | Rewriting without changing meaning is the hard step: pay for a larger model here only. Its long system prompt is cached. |
| `linter` | Python, no model | Check the draft: protected terms and numbers kept, no banned word in any form, no long sentence, at least 80% STE adherence | Deterministic checks cost zero tokens and take under a millisecond. |
| `linter` (active voice) | Python, or also a small model on your machine (`--grammar local`) | Block passive verbs such as "was collected" with lab 8's pattern; a local model can add the passives the pattern misses | The diagram's "small model for active voice". Python catches most of them for free. |
| `audit` | Claude Opus 5.5, adaptive thinking, `effort: "medium"` | Compare the rewrite with the source, item by item, with the [audit checklist](../../prompts/clinical-audit-checklist.txt): dose, timing and order, conditions, obligations, warnings, rights, roles, references, no new facts | Only a model can judge meaning. It is the slowest and dearest node, so it runs once, after the free linter has passed the draft. |
| `human_review` | A person | Take the text when the drafts run out or a model refuses | Never ship a draft that failed its checks. |

The code is in [`infer/ste_agent.py`](../infer/ste_agent.py), in six sections marked `# ==== STEP 1` to `# ==== STEP 6`, and the demo is [`lab10_clinical_ste_agent.py`](../lab10_clinical_ste_agent.py). The same graph runs on LangGraph when it is installed, or on `MiniGraph`, a 40-line engine in the standard library with the same `add_node`, `add_edge`, `add_conditional_edges`, `compile` and `invoke` calls.

## Lab 10 in six steps

The lab follows six steps. Each one is a section of [`infer/ste_agent.py`](../infer/ste_agent.py), and the demo prints each one before the test run.

| Step | Code section | What the demo prints | The point to teach |
|---|---|---|---|
| 1. Model configuration (optimizing TTFT and TPOT) | `NODE_CONFIG`, `PROFILES`, `local_slm_floor()` | Each node's model, effort, thinking, cached prompt and TTFT and TPOT goals, and lab 2's roofline floor for an 8B model on an H100 | TTFT falls with a short or cached prompt and no thinking; TPOT falls with a smaller model. Pick the model per node, not per app. |
| 2. Graph state and structured schemas | `State`, `TRIAGE_SCHEMA`, `AUDIT_SCHEMA`, the prompts | Every key in the state, the status values, both JSON schemas, and which prompts are long enough to cache | Structured output makes a model's answer something code can route on. |
| 3. Graph nodes | `make_nodes()`, `ScriptedModels`, `ClaudeModels`, `LocalTriage`, `LocalGrammar`, `lint_draft()` | What each node does and what runs it | A node reads the state and returns only the keys it changes. |
| 4. Routing edges (circuit breaker logic) | `route_after_triage()`, `route_after_rewriter()`, `route_after_linter()`, `route_after_audit()`, `MAX_RETRIES = 2` | Every edge and its condition | After 2 retries the breaker opens and a person takes over, so a failing model cannot loop and spend. |
| 5. Compile the graph | `build_graph()`, `MiniGraph` | The engine, the nodes and the number of edges | `compile()` checks the wiring once; `invoke()` runs one document. |
| 6. Test run | `run()`, `path()`, `totals()`, `what_if()` | 6a one document with TTFT and TPOT per node, 6b cost per node, 6c all four samples, 6d what each design costs a month | Measure, then decide: the audit is most of the cost, and the linter is free. |

## Set up

You need Python 3.10 or newer. Nothing else for the offline lab.

**macOS and Linux**

```bash
cd inference-engineering/labs
python3 --version                        # 3.10 or newer
python3 lab10_clinical_ste_agent.py      # offline: no installs, no key
```

**Windows (PowerShell)**

```powershell
cd inference-engineering\labs
py -3 --version                          # 3.10 or newer
py -3 lab10_clinical_ste_agent.py        # offline: no installs, no key
```

**Optional: LangGraph and the Claude API.** Make a virtual environment in the `labs` folder, then install the two packages in [`requirements.txt`](requirements.txt).

```bash
# macOS and Linux
python3 -m venv .venv
source .venv/bin/activate
pip install -r lab10/requirements.txt
cp lab10/.env.example lab10/.env         # only if you use a local model or an API key
```

```powershell
# Windows (PowerShell). In cmd.exe, run .venv\Scripts\activate.bat instead of the second line.
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r lab10\requirements.txt
copy lab10\.env.example lab10\.env       # only if you use a local model or an API key
```

With the virtual environment active, use `python` in place of `python3` or `py -3`. The script reads only the three keys in [`.env.example`](.env.example) from `lab10/.env`, and the repository's `.gitignore` keeps `.env` out of Git.

## Classroom demo (10 minutes)

Show the whole lab to a class from one command. It needs no API key, no network and nothing beyond Python 3.10, and it finishes in under a second, so nothing can stall in front of the room.

```bash
cd inference-engineering/labs
python3 lab10_clinical_ste_agent.py --pause      # Windows: py -3 lab10_clinical_ste_agent.py --pause
```

`--pause` waits for Enter before each step, so you can talk through one step at a time. Without it, everything prints at once. Here is what the class sees, and what to say:

| You press Enter for | Students see | Say |
|---|---|---|
| (start) | Two "teaching material" lines, then Step 1: a table of the four nodes with their model, effort, thinking, cached prompt and TTFT and TPOT goals, and a roofline table (8B model on one H100: TTFT 8.15 ms, TPOT 6.01 ms in bf16) | "Each node gets the cheapest model that can do its job. A short prompt and no thinking make TTFT small; a small model makes TPOT small." |
| Step 2 | The 14 keys of the graph state, how `status` moves, the two JSON schemas, and the prompt sizes (rewriter about 902 tokens and audit about 812, both cached; triage about 88, too short to cache) | "The state is the only thing nodes share. Structured output turns a model's answer into data the graph can route on." |
| Step 3 | The five nodes and what runs each one | "The linter is plain Python: zero tokens, same answer every time." |
| Step 4 | The 11 edges, including `linter -> human_review` when "3 drafts written (breaker open)" | "This is the circuit breaker: at most 2 retries, then a person. A model that keeps failing cannot loop and spend." |
| Step 5 | `Engine: mini. Nodes: triage, rewriter, linter, audit, human_review. Edges: 11.` | "`compile()` checks the wiring once. LangGraph gives the same result if it is installed." |
| Step 6 | 6a: the trial overview passes on its second draft, and the audit has a TTFT of about 7.5 seconds because it thinks first. 6b: the audit is about 70% of the cost. 6c: the consent notice opens the breaker after 3 drafts, and the fasting note passes the linter but fails the audit. 6d: the monthly cost of each design. | "The linter caught the missing word. Only the audit caught that 'before the blood draw' became 'after'. That is why the dear model sits at the end, after the free checks." |

The numbers are simulated offline, the same on every run, except the linter's own milliseconds, which are measured. To show the graph before the audit was added, run `--no-audit`; to show the breaker open sooner, run `--max-attempts 1`.

## Run the lab

Run `python3 lab10_clinical_ste_agent.py`. It prints Steps 1 to 5 (see [Lab 10 in six steps](#lab-10-in-six-steps)), then the test run, Step 6, in four parts. Add `--pause` to stop before each step.

**Step 6a.** The first sample goes through the graph (the output below leaves out the source and the final draft):

```text
SAMPLE TEXT ONLY: these rewrites are for teaching, not for real clinical or regulatory use.
The audit checklist is teaching material, not an FDA or EMA standard operating procedure.
Graph engine: mini. Models: offline (scripted models, simulated tokens and time).

step  node      model              ttft_ms  tpot_ms  total_ms  next      result
----  --------  -----------------  -------  -------  --------  --------  --------------------------------------------------------------------------------
   1  triage    haiku 5.5          203      5.6      381       rewriter  4 terms kept, 1 to replace, dropped (not in source): randomized controlled trial
   2  rewriter  sonnet 5.5         500      14.3     1,500     linter    draft 1
   3  linter    python (no model)  -        -        1.5       rewriter  2 errors: missing protected term "vaccine": copy it exactly; banned word "eva...
   4  rewriter  sonnet 5.5         461      14.3     1,575     linter    draft 2 (retry 1 of 2) with linter feedback
   5  linter    python (no model)  -        -        1.2       audit     passed, adherence 100%
   6  audit     opus 5.5           7,544    22.2     7,722     END       passed: the rewrite means the same as the source

step 3 linter in full: 2 errors: missing protected term "vaccine": copy it exactly; banned word "evaluate": use "test"
words to replace (found by Python, not a model): evaluate
route: triage -> rewriter -> linter -> rewriter (retry 1) -> linter -> audit -> END
status: approved after 2 draft(s), 1 retry (at most 2)
```

With LangGraph installed, the third line says `Graph engine: langgraph`; every number stays the same, except the linter's milliseconds, which are measured on your machine. The audit's TTFT is long because Opus 5.5 thinks before it writes its first token; its TPOT is close to the rewriter's.

✅ **Checkpoint 1.** The triage model listed "randomized controlled trial". Why must the graph drop it before the rewriter sees it? What does the linter send back with its errors, and why both?

**Step 6b.** What each node cost, with its TTFT and TPOT (`usd_per_1000` is the cost of 1,000 runs like this one):

```text
node      model              input  cache_write  cache_read  output  ttft_ms  tpot_ms  seconds  usd_per_1000
--------  -----------------  -----  -----------  ----------  ------  -------  -------  -------  ------------
triage    haiku 5.5            160            0           0      32  203      5.6        0.380         0.032
rewriter  sonnet 5.5           105          902           0      70  500      14.3        1.50          3.17
linter    python (no model)      0            0           0       0  -        -          <0.01             0
rewriter  sonnet 5.5           214            0         902      78  461      14.3        1.57          1.30
linter    python (no model)      0            0           0       0  -        -          <0.01             0
audit     opus 5.5             156          812           0     308  7,544    22.2        7.72          10.8
total                          635        1,714         902     488                       11.2          15.3
```

The first rewrite writes the 902-token system prompt to the cache; the retry reads it at a tenth of the input price, and its TTFT is lower too. The triage prompt is about 88 tokens, below the 512-token minimum, so it is never cached. The audit's 812-token checklist is written to the cache on the first audit and read on every audit after it. The audit's 308 output tokens include about 300 thinking tokens, which you pay for as output. With `--live` every call streams, so `ttft_ms` and `tpot_ms` are measured, not simulated.

✅ **Checkpoint 2.** Why does the retry cost less than the first draft, although its user prompt is twice as long?

**Step 6c.** All four samples take a different path:

```text
document            status              drafts  audit   adherence  errors_left  usd_per_1000  seconds
------------------  ------------------  ------  ------  ---------  -----------  ------------  -------
trial-overview.txt  approved                 2  passed  100%                 0          15.3     11.2
dosing-note.txt     approved                 1  passed  100%                 0          7.55     9.10
consent-notice.txt  needs_human_review       3  -       67%                  3          3.52     4.50
fasting-note.txt    needs_human_review       1  failed  100%                 0          8.35     10.2

trial-overview.txt: triage -> rewriter -> linter -> rewriter (retry 1) -> linter -> audit -> END
dosing-note.txt: triage -> rewriter -> linter -> audit -> END
consent-notice.txt: triage -> rewriter -> linter -> rewriter (retry 1) -> linter -> rewriter (retry 2) -> linter -> human_review
fasting-note.txt: triage -> rewriter -> linter -> audit -> human_review
```

The consent notice goes to a person after three drafts: the circuit breaker opened after 2 retries. One of its 3 errors left is the passive "be entitled", which the linter now blocks. The fasting note's draft passes every linter rule, but it says "Do not eat for 8 hours after the blood draw" where the source says "prior to": the audit catches the change in timing (item 3 of the checklist) and sends it to a person. No rule a program can check would catch that. The dosing note shows why the sentence splitter matters: the original code's `re.split(r"[.!?]+")` cuts it into 7 pieces at "2.5 mg", "e.g." and "Dr. Patel"; lab 8's splitter finds 3 sentences.

**Step 6d.** What the design saves, for 10,000 documents a month like these four:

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

The audit is about three quarters of the bill: the graph without it costs 27% as much. Whether that is worth paying is the question for Checkpoint 4.

Seconds are simulated from example timings, not measured. Token counts are estimates (about 4 characters per token).

✅ **Checkpoint 3.** Which single choice saves the most here: caching, the small triage model or the Python linter? Run `--max-attempts 1` and `--max-attempts 5`. What does each extra draft buy, and what does it cost?

✅ **Checkpoint 4.** The audit costs about three times as much as the rest of the graph. Run `--no-audit`: which document is now approved that should not be? Why does the audit run after the linter and not before it? What would it cost to audit every draft, including the ones the linter rejects?

**Your own text.** `python3 lab10_clinical_ste_agent.py --file my_text.txt` runs any `.md` or `.txt` file in this folder or the one you run from. Offline, the rewriter is a crude rule-based stand-in (it swaps banned words and splits joined clauses), so most texts end at human review. Offline, the audit cannot judge new text either: it fails any text it has no script for and says a person must check it. Use the live path for a real rewrite and a real audit.

## The live path (Claude API, costs a few cents)

```bash
pip install -r lab10/requirements.txt
ant auth login   # or set ANTHROPIC_API_KEY
python3 lab10_clinical_ste_agent.py --live
```

If Claude Code warns that its own `/login` is expiring, run `/login` first. The four samples cost about 3 to 4 US cents in total at the list prices in [`infer/costs.py`](../infer/costs.py), most of it for the audit. Add `--no-audit` to leave the audit out, and the cost falls to well under one US cent.

What the live path sends:

- **Triage:** `claude-haiku-5-5` with structured output (`output_config.format` with a JSON schema), thinking off and `effort: "low"`. It returns `{"preserved_terms": [...]}`.
- **Rewrite:** `claude-sonnet-5-5` with `effort: "low"` and the system prompt marked `cache_control: {"type": "ephemeral"}`. Server-side fallbacks are on (`fallbacks: "default"` with the `server-side-fallback-2026-07-01` beta): if Sonnet declines a request, the API retries it on a fallback model. If the answer is still a refusal, the graph sends the text to `human_review`.
- **Audit:** `claude-opus-5-5` with adaptive thinking, `effort: "medium"`, `max_tokens: 8000`, the [audit checklist](../../prompts/clinical-audit-checklist.txt) as a cached system prompt, and structured output `{"passed": ..., "findings": [...]}`. Server-side fallbacks are on here too. Thinking cannot be turned off on Opus 5.5, which is why its TTFT is long.
- **Streaming everywhere:** every call streams. The lab takes TTFT at the first text token and TPOT as the time after it divided by the output tokens, so Step 6a shows measured numbers for each node.
- **No `temperature`.** Claude Sonnet 5.5 and Haiku 5.5 reject sampling settings with an error. Use the linter and `effort` to control the output instead.

Live numbers differ from the offline ones: real token counts, real latency, and the model decides how many drafts it needs. Step 4 (now Step 6d) then prices your real token counts under each plan. Output tokens include thinking tokens, which the STE rule does not shorten.

## A small model on your own machine

Run triage on any OpenAI-compatible server on this machine, and the rewrite offline (first command) or on Claude (second). You can put the URL and model name in `lab10/.env` instead of the flags.

```bash
ollama pull llama3.1:8b                  # or start vLLM (port 8000) or llama.cpp's llama-server (port 8080)
python3 lab10_clinical_ste_agent.py --triage local --local-url http://localhost:11434/v1 --local-model llama3.1:8b
python3 lab10_clinical_ste_agent.py --live --triage local --local-url http://localhost:11434/v1 --local-model llama3.1:8b
```

To have the small model also check for passive verbs (the diagram's "small model for active voice"), add `--grammar local`. It runs inside the linter node, after lab 8's Python pattern, and adds any passive sentence the pattern missed:

```bash
python3 lab10_clinical_ste_agent.py --triage local --grammar local --local-url http://localhost:11434/v1 --local-model llama3.1:8b
```

Both local calls stream when the server supports it, so their TTFT and TPOT are measured too.

The URL must be `localhost`, `127.0.0.1` or `::1` (lab 8's `local_endpoint` rule); forward a remote GPU box with `ssh -L 8000:localhost:8000 <gpu-box>`. The lab asks for JSON mode and, if the server rejects it, asks again without it and reads the first JSON object from the answer. Small models often wrap JSON in code fences or list terms that are not in the text: grounding drops those. Token cost shows as $0, because you pay for the GPU, not per token (lab 6).

## Exercise

Write `split_sentences()`, `banned_forms()`, `missing_terms()`, `grounded_terms()`, `route_after_linter()` and `cache_saving_usd()` in [`exercises/lab10.py`](../exercises/lab10.py), then run `python3 check.py lab10`. `route_after_linter()` is Step 4's circuit breaker: it sends a draft that passed the linter to the audit, a failed draft back to the rewriter while retries are left, and the rest to a person.

## What this lab fixes in the code it started from

The lab began as a LangGraph script shared in a chat. Each fix below is a teaching point; the [trainer guide](../../trainer-guide.md#lab-10-teaching-moments) has the full list.

| In the original | What goes wrong | In this lab |
|---|---|---|
| `if retry_count >= 2` after the count was already raised, with the comment "Max 2 retries" | One draft plus one retry, not two retries | `attempts` counts drafts; `MAX_ATTEMPTS = 3` means one draft plus two retries |
| `return "__end__"` and a `"failed"` status that no comment lists | A magic string, and a status the routes never name | `END` from the graph library, and four statuses in a `Literal` |
| `re.split(r"[.!?]+", text)` | "2.5 mg" and "Dr. Patel" become two sentences each | Lab 8's splitter, which now skips abbreviations |
| No check that clinical terms survive | A draft that drops "vaccine" is approved | The linter blocks a missing term or number |
| Triage terms used as they come back | A made-up term is "protected" | `grounded_terms()` keeps only terms in the source |
| `\butilize\b` only | "administered" and "assessed" pass | Every form of each banned word |
| `"efficacy": "effectiveness"` in the banned list | It changes a regulatory meaning | Removed; the addendum says to keep it |
| Prompt asks for 80% adherence, linter demands 100% | Retries are spent on sentences the prompt allowed | The linter also asks for 80% |
| `return {**state, ...}` in every node | It would duplicate any list a reducer appends to | Nodes return only the keys they change |
| The rewriter gets the errors, not its previous draft | It starts again from scratch each time | It gets the previous draft and the errors |
| `temperature=0.1` on the frontier model | Current Claude models reject it with an error | No sampling settings; `effort` instead |
| "Placed first for caching" on a short prompt | About 150 tokens never caches (minimum 512) | A stable system prompt of about 900 tokens, marked for caching |
| Clients built when the file is imported | Importing the module needs a server and a key | Clients are made only when you run `--live` |
| "Max 2 retries" on the diagram, with no code that stops the loop | A model that keeps failing loops and spends | `MAX_RETRIES = 2` in Step 1, and a circuit breaker in `route_after_linter()` that sends the text to a person |
| Claude 3.5, Claude 3.7 and GPT models on the diagram | Older models cost more and some are retired | Haiku 5.5 for triage, Sonnet 5.5 to rewrite, Opus 5.5 to audit |
| TTFT and TPOT goals on the diagram, never measured | Nobody knows if the goals are met | Every call streams; Step 6a and 6b show TTFT and TPOT per node |
| A "regulatory audit" node with no checklist | A model asked "is this compliant?" answers vaguely | A cached, numbered checklist of meaning checks, and a pass or fail answer with findings |
| Passive voice left to the rewrite prompt | A passive draft is approved | The linter blocks passive verbs; `--grammar local` adds a small model |

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'infer'` | Run from `inference-engineering/labs` |
| `LangGraph is not installed` with `--engine langgraph` | `pip install -r lab10/requirements.txt`, or leave out `--engine` |
| `pip install anthropic` message with `--live` | Install the requirements, then `ant auth login` or set `ANTHROPIC_API_KEY` |
| `authentication_error` or `401` | Sign in again with `ant auth login`, or check the key in `lab10/.env` |
| `--triage local needs --local-model` | Give the model name your server uses, or set `LOCAL_SLM_MODEL` in `lab10/.env` |
| `Connection refused` with `--triage local` | The local server is not running, or the port is wrong |
| `--grammar local` makes every draft fail | The small model lists active sentences as passive; check its answers, or use the default `--grammar python` |
| The audit sends every new text to a person offline | Offline mode cannot judge new text; use `--live`, or `--no-audit` to leave the audit out |
| `--pause` does not wait | Input is not a terminal (for example a pipe); run it in a terminal |
| PowerShell says running scripts is disabled | Use `.venv\Scripts\activate.bat` in cmd.exe, or skip the virtual environment for the offline lab |
