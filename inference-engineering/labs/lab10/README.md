# Lab 10: A clinical STE rewriter agent

Build an agent that rewrites clinical text in Simplified Technical English (STE), and measure what each design choice costs in tokens, time and money. Time: 45 minutes. It brings together lessons [7](../../lessons/07-inference-for-agents.md) (agents and caching), [8](../../lessons/08-concise-output.md) (the STE rule and linter) and [9](../../lessons/09-token-economics.md) (cost per task).

> **Sample text only.** The texts, rewrites and word lists here are for teaching. No clinician or regulatory reviewer has checked them. Do not use this lab, or its output, for real patient information, trial documents or regulatory submissions.

![The clinical rewriter graph and what each design costs](../../assets/clinical-ste-agent.svg)

## What you build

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
| `human_review` | A person | Take the text when the drafts run out or a model refuses | Never ship a draft that failed its checks. |

The code is in [`infer/ste_agent.py`](../infer/ste_agent.py) and the demo is [`lab10_clinical_ste_agent.py`](../lab10_clinical_ste_agent.py). The same graph runs on LangGraph when it is installed, or on `MiniGraph`, a 40-line engine in the standard library with the same `add_node`, `add_edge`, `add_conditional_edges`, `compile` and `invoke` calls.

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

## Run the lab

**Step 1.** Run `python3 lab10_clinical_ste_agent.py`. The first sample goes through the graph (the output below leaves out the source and the final draft):

```text
SAMPLE TEXT ONLY: these rewrites are for teaching, not for real clinical or regulatory use.
Graph engine: mini. Models: offline (scripted models, simulated tokens and time).

step  node      model              result
----  --------  -----------------  -----------------------------------------------------------------------------------------------
   1  triage    haiku 5.5          4 terms kept, dropped (not in source): randomized controlled trial
   2  rewriter  sonnet 5.5         draft 1
   3  linter    python (no model)  2 errors: missing protected term "vaccine": copy it exactly; banned word "evaluate": use "test"
   4  rewriter  sonnet 5.5         draft 2 with linter feedback
   5  linter    python (no model)  approved, adherence 100%

status: approved after 2 draft(s)
```

With LangGraph installed, the first line says `Graph engine: langgraph`; every number stays the same.

✅ **Checkpoint 1.** The triage model listed "randomized controlled trial". Why must the graph drop it before the rewriter sees it? What does the linter send back with its errors, and why both?

**Step 2.** What each node cost (`usd_per_1000` is the cost of 1,000 runs like this one):

```text
node      model              input  cache_write  cache_read  output  seconds  usd_per_1000
--------  -----------------  -----  -----------  ----------  ------  -------  ------------
triage    haiku 5.5            160            0           0      32    0.380         0.032
rewriter  sonnet 5.5            96          902           0      70     1.50          3.15
linter    python (no model)      0            0           0       0    <0.01             0
rewriter  sonnet 5.5           205            0         902      78     1.57          1.28
linter    python (no model)      0            0           0       0    <0.01             0
total                          461          902         902     180     3.50          4.46
```

The first rewrite writes the 902-token system prompt to the cache; the retry reads it at a tenth of the input price. The triage prompt is about 88 tokens, below the 512-token minimum, so it is never cached.

✅ **Checkpoint 2.** Why does the retry cost less than the first draft, although its user prompt is twice as long?

**Step 3.** All three samples take a different path:

```text
document            status              drafts  adherence  errors_left  usd_per_1000  seconds
------------------  ------------------  ------  ---------  -----------  ------------  -------
trial-overview.txt  approved                 2  100%                 0          4.46     3.50
dosing-note.txt     approved                 1  100%                 0         0.750     1.50
consent-notice.txt  needs_human_review       3  67%                  2          3.41     4.50
```

The consent notice goes to a person after three drafts. The dosing note shows why the sentence splitter matters: the original code's `re.split(r"[.!?]+")` cuts it into 7 pieces at "2.5 mg", "e.g." and "Dr. Patel"; lab 8's splitter finds 3 sentences.

**Step 4.** What the design saves, for 10,000 documents a month like these three:

```text
plan                                                     usd_per_doc  usd_per_month  model_seconds_per_doc  vs_this_graph
-------------------------------------------------------  -----------  -------------  ---------------------  -------------
this graph: Haiku triage, Sonnet rewrite, Python linter       0.0029           28.7                   3.10  100%
same graph, prompt caching off                                0.0056           55.8                   3.20  194%
Sonnet for triage too                                         0.0034           34.3                   3.60  119%
Sonnet as an LLM judge instead of the Python linter           0.0068           68.0                   7.50  237%
Sonnet everywhere, LLM judge, no caching                       0.013          127.7                   8.10  444%
```

Seconds are simulated from example timings, not measured. Token counts are estimates (about 4 characters per token).

✅ **Checkpoint 3.** Which single choice saves the most here: caching, the small triage model or the Python linter? Run `--max-attempts 1` and `--max-attempts 5`. What does each extra draft buy, and what does it cost?

**Your own text.** `python3 lab10_clinical_ste_agent.py --file my_text.txt` runs any `.md` or `.txt` file in this folder or the one you run from. Offline, the rewriter is a crude rule-based stand-in (it swaps banned words and splits joined clauses), so most texts end at human review. Use the live path for a real rewrite.

## The live path (Claude API, costs a few cents)

```bash
pip install -r lab10/requirements.txt
ant auth login   # or set ANTHROPIC_API_KEY
python3 lab10_clinical_ste_agent.py --live
```

If Claude Code warns that its own `/login` is expiring, run `/login` first. The three samples cost well under one US cent in total at the list prices in [`infer/costs.py`](../infer/costs.py).

What the live path sends:

- **Triage:** `claude-haiku-5-5` with structured output (`output_config.format` with a JSON schema), thinking off and `effort: "low"`. It returns `{"preserved_terms": [...]}`.
- **Rewrite:** `claude-sonnet-5-5` with `effort: "low"` and the system prompt marked `cache_control: {"type": "ephemeral"}`. Server-side fallbacks are on (`fallbacks: "default"` with the `server-side-fallback-2026-07-01` beta): if Sonnet declines a request, the API retries it on a fallback model. If the answer is still a refusal, the graph sends the text to `human_review`.
- **No `temperature`.** Claude Sonnet 5.5 and Haiku 5.5 reject sampling settings with an error. Use the linter and `effort` to control the output instead.

Live numbers differ from the offline ones: real token counts, real latency, and the model decides how many drafts it needs. Step 4 then prices your real token counts under each plan. Output tokens include thinking tokens, which the STE rule does not shorten.

## A small model on your own machine

Run triage on any OpenAI-compatible server on this machine, and the rewrite offline (first command) or on Claude (second). You can put the URL and model name in `lab10/.env` instead of the flags.

```bash
ollama pull llama3.1:8b                  # or start vLLM (port 8000) or llama.cpp's llama-server (port 8080)
python3 lab10_clinical_ste_agent.py --triage local --local-url http://localhost:11434/v1 --local-model llama3.1:8b
python3 lab10_clinical_ste_agent.py --live --triage local --local-url http://localhost:11434/v1 --local-model llama3.1:8b
```

The URL must be `localhost`, `127.0.0.1` or `::1` (lab 8's `local_endpoint` rule); forward a remote GPU box with `ssh -L 8000:localhost:8000 <gpu-box>`. The lab asks for JSON mode and, if the server rejects it, asks again without it and reads the first JSON object from the answer. Small models often wrap JSON in code fences or list terms that are not in the text: grounding drops those. Token cost shows as $0, because you pay for the GPU, not per token (lab 6).

## Exercise

Write `split_sentences()`, `banned_forms()`, `missing_terms()`, `grounded_terms()`, `route_after_linter()` and `cache_saving_usd()` in [`exercises/lab10.py`](../exercises/lab10.py), then run `python3 check.py lab10`.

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

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'infer'` | Run from `inference-engineering/labs` |
| `LangGraph is not installed` with `--engine langgraph` | `pip install -r lab10/requirements.txt`, or leave out `--engine` |
| `pip install anthropic` message with `--live` | Install the requirements, then `ant auth login` or set `ANTHROPIC_API_KEY` |
| `authentication_error` or `401` | Sign in again with `ant auth login`, or check the key in `lab10/.env` |
| `--triage local needs --local-model` | Give the model name your server uses, or set `LOCAL_SLM_MODEL` in `lab10/.env` |
| `Connection refused` with `--triage local` | The local server is not running, or the port is wrong |
| PowerShell says running scripts is disabled | Use `.venv\Scripts\activate.bat` in cmd.exe, or skip the virtual environment for the offline lab |
