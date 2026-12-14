"""Lab 10: a clinical STE rewriter agent. Small model for triage, large model to rewrite, Python to check, people for the rest.

    python3 lab10_clinical_ste_agent.py                          # offline: no key, no installs
    python3 lab10_clinical_ste_agent.py --file my_text.txt        # your own text (offline rules are crude)
    python3 lab10_clinical_ste_agent.py --live                    # Claude API: costs a few cents
    python3 lab10_clinical_ste_agent.py --live --triage local --local-model llama3.1:8b   # triage on your machine

The graph and its nodes are in infer/ste_agent.py. The rewriter's system prompt is lab 8's STE rule
(../prompts/ste-system-prompt.txt) plus ../prompts/clinical-ste-addendum.txt. Setup for Windows,
macOS and Linux is in lab10/README.md. API prices: Claude pricing page, checked December 14, 2026.

SAMPLE TEXT ONLY: not for real patient, trial or regulatory documents.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from _cli import table, title
from infer import costs, style, ste_agent as sa
from lab08_concise_output import text_file

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "lab10" / "samples"
DOSING = "dosing-note.txt"   # the sample with decimals and abbreviations
DOCS = ["trial-overview.txt", DOSING, "consent-notice.txt"]
ENV_KEYS = {"ANTHROPIC_API_KEY", "LOCAL_SLM_URL", "LOCAL_SLM_MODEL"}

PLANS = [
    ("this graph: Haiku triage, Sonnet rewrite, Python linter", {}),
    ("same graph, prompt caching off", {"cache": False}),
    ("Sonnet for triage too", {"triage_model": sa.REWRITE_MODEL}),
    ("Sonnet as an LLM judge instead of the Python linter", {"judge_model": sa.REWRITE_MODEL}),
    ("Sonnet everywhere, LLM judge, no caching", {"cache": False, "triage_model": sa.REWRITE_MODEL,
                                                 "judge_model": sa.REWRITE_MODEL}),
]


def load_env(path: Path) -> None:
    """Read KEY=VALUE lines from lab10/.env, if it exists, for the keys in lab10/.env.example only.
    Values already set in the environment win."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        key = key.strip()
        if sep and key in ENV_KEYS and value.strip():
            os.environ.setdefault(key, value.strip().strip('"').strip("'"))


def short(model: str) -> str:
    return model.replace("claude-", "").replace("-5-5", " 5.5")


def make_models(a) -> sa.Models:
    offline = sa.ScriptedModels()
    rewriter = sa.ClaudeModels() if a.live else offline
    if a.triage == "local":
        triage = sa.LocalTriage(a.local_url, a.local_model)
    elif a.triage == "claude" or (a.live and a.triage == "auto"):
        triage = rewriter if isinstance(rewriter, sa.ClaudeModels) else sa.ClaudeModels()
    else:
        triage = offline
    return sa.Models(triage, rewriter)


def trace(state: dict) -> None:
    rows = [{"step": i, "node": c["node"], "model": short(c["model"]), "result": c["note"][:96]}
            for i, c in enumerate(state["calls"], 1)]
    table(rows, ["step", "node", "model", "result"])
    print(f"status: {state['status']} after {state['attempts']} draft(s)")
    if state.get("draft"):
        print(f"\nlast draft:\n  {state['draft']}")


def meter(calls: list[dict]) -> None:
    rows = [{"node": c["node"], "model": short(c["model"]), "input": c["input"], "cache_write": c["cache_write"],
             "cache_read": c["cache_read"], "output": c["output"],
             "seconds": "<0.01" if c["node"] == "linter" else round(c["latency_s"], 2), "usd_per_1000": c["usd"] * 1000}
            for c in calls if c["node"] != "human_review"]
    t = sa.totals(calls)
    rows.append({"node": "total", "model": "", "input": t["input"], "cache_write": t["cache_write"],
                 "cache_read": t["cache_read"], "output": t["output"], "seconds": round(t["latency_s"], 1),
                 "usd_per_1000": t["usd"] * 1000})
    table(rows, ["node", "model", "input", "cache_write", "cache_read", "output", "seconds", "usd_per_1000"])
    print("usd_per_1000 is the cost of 1,000 runs like this one, in US dollars.")


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--file", help="rewrite this .md or .txt file instead of the three samples")
    p.add_argument("--live", action="store_true", help="use the Claude API (needs anthropic and credentials)")
    p.add_argument("--triage", default="auto", choices=["auto", "offline", "claude", "local"],
                   help="triage model: auto follows --live; local is an OpenAI-compatible server on this machine")
    p.add_argument("--local-url", default=None, help="local server URL (default LOCAL_SLM_URL or http://localhost:8000/v1)")
    p.add_argument("--local-model", default=None, help="model name on the local server (default LOCAL_SLM_MODEL)")
    p.add_argument("--engine", default="auto", choices=["auto", "langgraph", "mini"],
                   help="graph engine: LangGraph if installed, or the standard-library MiniGraph")
    p.add_argument("--max-attempts", type=int, default=sa.MAX_ATTEMPTS, help="drafts per document before human review")
    p.add_argument("--docs", type=int, default=10_000, help="documents a month, for step 4")
    a = p.parse_args(argv)
    load_env(HERE / "lab10" / ".env")
    a.local_url = a.local_url or os.environ.get("LOCAL_SLM_URL", "http://localhost:8000/v1")
    a.local_model = a.local_model or os.environ.get("LOCAL_SLM_MODEL", "")
    if a.triage == "local" and not a.local_model:
        p.error("--triage local needs --local-model (or LOCAL_SLM_MODEL in lab10/.env)")
    if a.max_attempts < 1:
        p.error("--max-attempts must be 1 or more")
    if a.engine == "langgraph" and not sa.langgraph_available():
        p.error("LangGraph is not installed: pip install -r lab10/requirements.txt, or use --engine mini")
    if a.file:
        try:
            a.texts = {Path(a.file).name: text_file(a.file).read_text(encoding="utf-8")}
        except ValueError as e:
            p.error(str(e))
    else:
        a.texts = {name: (SAMPLES / name).read_text(encoding="utf-8") for name in DOCS}
    return a


def step2(state: dict) -> None:
    title("Step 2: what each node cost")
    meter(state["calls"])
    system = sa.system_prompt()
    print(f"Rewriter system prompt: about {style.estimate_tokens(system)} tokens, cached (minimum {sa.MIN_CACHEABLE}). "
          f"Triage prompt: about {style.estimate_tokens(sa.TRIAGE_PROMPT)} tokens, too short to cache.")
    print("The linter is plain Python: zero tokens and no model call.")


def step3(results: dict, docs: dict) -> None:
    title("Step 3: every document")
    rows = []
    for name, st in results.items():
        t = sa.totals(st["calls"])
        rows.append({"document": name, "status": st["status"], "drafts": st["attempts"],
                     "adherence": f"{st.get('adherence', 0):.0%}", "errors_left": len(st.get("errors", [])),
                     "usd_per_1000": t["usd"] * 1000, "seconds": round(t["latency_s"], 1)})
    table(rows, ["document", "status", "drafts", "adherence", "errors_left", "usd_per_1000", "seconds"])
    for name, st in results.items():
        if st["status"] == "needs_human_review":
            print(f"{name} goes to a person: {st['review_reason']}. Errors on the last draft:")
            for e in st.get("errors", []):
                print(f"  - {e}")
    if DOSING in docs:
        text = docs[DOSING]
        print(f"\nSentence split of {DOSING}: the original code finds {len(sa.naive_split(text))} pieces "
              f"(it breaks \"2.5 mg\", \"e.g.\" and \"Dr. Patel\"); lab 8's splitter finds "
              f"{len(style.split_sentences(text))} sentences.")


def step4(results: dict, docs_a_month: int) -> None:
    title(f"Step 4: what the design saves, per document and per {docs_a_month:,} documents a month")
    calls = [c for st in results.values() for c in st["calls"]]
    n = len(results)
    base = sa.what_if(calls)
    rows = []
    for label, kwargs in PLANS:
        r = sa.what_if(calls, **kwargs)
        rows.append({"plan": label, "usd_per_doc": r["usd"] / n, "usd_per_month": r["usd"] / n * docs_a_month,
                     "model_seconds_per_doc": round(r["seconds"] / n, 1),
                     "vs_this_graph": f"{r['usd'] / base['usd']:.0%}" if base["usd"] else "n/a"})
    table(rows, ["plan", "usd_per_doc", "usd_per_month", "model_seconds_per_doc", "vs_this_graph"])
    hit = sa.what_if(calls, cache=False)["usd"] - base["usd"]
    print(f"Prompt caching saves ${hit / n * docs_a_month:,.2f} a month here. Prices: Claude API list prices "
          f"(Sonnet 5.5 ${costs.API_PRICES[sa.REWRITE_MODEL]['in']:.2f} in, "
          f"${costs.API_PRICES[sa.REWRITE_MODEL]['out']:.2f} out per million tokens).")
    print("Seconds are simulated in every plan, from example timings in infer/ste_agent.py, not measured.")


def main(argv=None):
    a = parse_args(argv)
    models = make_models(a)
    app = sa.build_graph(models, a.engine, a.max_attempts)
    print("SAMPLE TEXT ONLY: these rewrites are for teaching, not for real clinical or regulatory use.")
    print(f"Graph engine: {app.engine}. Models: {models.label}.")

    results = {name: sa.run(app, name, text) for name, text in a.texts.items()}
    first, state = next(iter(results.items()))

    title(f"Step 1: one document through the graph ({first})")
    print(f"source:\n  {a.texts[first].strip()}\n")
    trace(state)
    step2(state)
    step3(results, a.texts)
    step4(results, a.docs)


if __name__ == "__main__":
    main()
