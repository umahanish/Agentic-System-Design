"""Lab 10: a clinical STE rewriter agent in six steps, offline by default.

Small model for triage, large model to rewrite, Python to check, a reasoning model to audit
the meaning, people for the rest. The demo prints the lab's six steps:

    Step 1  model configuration (optimizing TTFT and TPOT)
    Step 2  graph state and structured schemas
    Step 3  graph nodes
    Step 4  routing edges (circuit breaker logic)
    Step 5  compile the graph
    Step 6  test run

    python3 lab10_clinical_ste_agent.py                          # offline: no key, no installs
    python3 lab10_clinical_ste_agent.py --pause                   # classroom demo: wait for Enter between steps
    python3 lab10_clinical_ste_agent.py --file my_text.txt        # your own text (offline rules are crude)
    python3 lab10_clinical_ste_agent.py --no-audit                # the graph without the audit node
    python3 lab10_clinical_ste_agent.py --live                    # Claude API: costs a few cents
    python3 lab10_clinical_ste_agent.py --live --triage local --local-model llama3.1:8b   # triage on your machine
    python3 lab10_clinical_ste_agent.py --grammar local --local-model llama3.2:3b         # active-voice model

The graph and its nodes are in infer/ste_agent.py, in the same six steps. The rewriter's system prompt is
lab 8's STE rule (../prompts/ste-system-prompt.txt) plus ../prompts/clinical-ste-addendum.txt; the audit's
is ../prompts/clinical-audit-checklist.txt. Setup for Windows, macOS and Linux is in lab10/README.md.
API prices: Claude pricing page, checked December 14, 2026.

SAMPLE TEXT ONLY: not for real patient, trial or regulatory documents.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import get_type_hints

from _cli import table, title
from infer import costs, style, ste_agent as sa
from lab08_concise_output import text_file

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "lab10" / "samples"
DOSING = "dosing-note.txt"   # the sample with decimals and abbreviations
DOCS = ["trial-overview.txt", DOSING, "consent-notice.txt", "fasting-note.txt"]
ENV_KEYS = {"ANTHROPIC_API_KEY", "LOCAL_SLM_URL", "LOCAL_SLM_MODEL"}

PLANS = [
    ("this graph: Haiku triage, Sonnet rewrite, Python linter, Opus audit", {}),
    ("same graph, prompt caching off", {"cache": False}),
    ("Sonnet for triage too", {"triage_model": sa.REWRITE_MODEL}),
    ("Sonnet as an LLM judge instead of the Python linter", {"judge_model": sa.REWRITE_MODEL}),
    ("Sonnet everywhere, LLM judge, no caching", {"cache": False, "triage_model": sa.REWRITE_MODEL,
                                                 "judge_model": sa.REWRITE_MODEL}),
    ("Opus 5.5 everywhere, LLM judge, no caching", {"cache": False, "triage_model": sa.AUDIT_MODEL,
                                                   "rewrite_model": sa.AUDIT_MODEL, "judge_model": sa.AUDIT_MODEL}),
    ("no audit node (the graph before the audit was added)", {"audit_model": None}),
]

# What each key of the graph state is for, printed in step 2.
STATE_NOTES = {
    "doc_id": "the document's name", "raw_text": "the source text", "clinical_terms": "terms to keep exactly (triage)",
    "dropped_terms": "terms the model listed that are not in the source", "flagged_words": "source words STE does not allow",
    "draft": "the latest rewrite", "errors": "the linter's errors on the latest draft", "adherence": "lab 8's STE score",
    "attempts": "drafts written so far (the circuit breaker counts these)", "status": "where the document is",
    "audit_passed": "the audit's verdict", "audit_findings": "each change in meaning the audit found",
    "review_reason": "why a person must review it", "calls": "one meter record per node visit (appended, not replaced)",
}
NODE_JOBS = {
    "triage": "list the terms to keep; Python flags words STE does not allow",
    "rewriter": "rewrite in STE, with the linter's errors on a retry",
    "linter": "check terms, numbers, banned words, sentence length, active voice, adherence",
    "audit": "check the rewrite means the same as the source (dose, timing, conditions...)",
    "human_review": "hand the document to a person, with the reason",
}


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
    auditor = None if a.no_audit else rewriter
    grammar = sa.LocalGrammar(a.local_url, a.local_model) if a.grammar == "local" else None
    return sa.Models(triage, rewriter, auditor, grammar)


def ms(seconds) -> str:
    return "-" if seconds is None else f"{seconds * 1000:,.0f}"


def tpot_ms(seconds) -> str:
    return "-" if seconds is None else f"{seconds * 1000:.1f}"


def trace(state: dict) -> None:
    calls = state["calls"]
    nexts = [c["node"] for c in calls[1:]] + ["END"]
    rows = []
    for i, (c, nxt) in enumerate(zip(calls, nexts), 1):
        rows.append({"step": i, "node": c["node"], "model": short(c["model"]), "ttft_ms": ms(c.get("ttft_s")),
                     "tpot_ms": tpot_ms(c.get("tpot_s")),
                     "total_ms": f"{c['latency_s'] * 1000:,.1f}" if c["node"] == "linter" else ms(c["latency_s"]),
                     "next": nxt, "result": c["note"] if len(c["note"]) <= 80 else c["note"][:77] + "..."})
    table(rows, ["step", "node", "model", "ttft_ms", "tpot_ms", "total_ms", "next", "result"])
    for i, c in enumerate(calls, 1):
        if len(c["note"]) > 80:
            print(f"step {i} {c['node']} in full: {c['note']}")
    retries = max(state.get("attempts", 1) - 1, 0)
    if state.get("flagged_words"):
        print(f"words to replace (found by Python, not a model): {', '.join(state['flagged_words'])}")
    print(f"route: {sa.path(state)}")
    print(f"status: {state['status']} after {state['attempts']} draft(s), {retries} retr{'y' if retries == 1 else 'ies'} "
          f"(at most {sa.MAX_RETRIES})")
    if state.get("draft"):
        print(f"\nlast draft:\n  {state['draft']}")


def meter(calls: list[dict]) -> None:
    rows = [{"node": c["node"], "model": short(c["model"]), "input": c["input"], "cache_write": c["cache_write"],
             "cache_read": c["cache_read"], "output": c["output"], "ttft_ms": ms(c.get("ttft_s")),
             "tpot_ms": tpot_ms(c.get("tpot_s")),
             "seconds": "<0.01" if c["node"] == "linter" else round(c["latency_s"], 2), "usd_per_1000": c["usd"] * 1000}
            for c in calls if c["node"] != "human_review"]
    t = sa.totals(calls)
    rows.append({"node": "total", "model": "", "input": t["input"], "cache_write": t["cache_write"],
                 "cache_read": t["cache_read"], "output": t["output"], "ttft_ms": "", "tpot_ms": "",
                 "seconds": round(t["latency_s"], 1), "usd_per_1000": t["usd"] * 1000})
    table(rows, ["node", "model", "input", "cache_write", "cache_read", "output", "ttft_ms", "tpot_ms", "seconds",
                 "usd_per_1000"])
    print("usd_per_1000 is the cost of 1,000 runs like this one, in US dollars.")


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--file", help="rewrite this .md or .txt file instead of the four samples")
    p.add_argument("--live", action="store_true", help="use the Claude API (needs anthropic and credentials)")
    p.add_argument("--triage", default="auto", choices=["auto", "offline", "claude", "local"],
                   help="triage model: auto follows --live; local is an OpenAI-compatible server on this machine")
    p.add_argument("--grammar", default="python", choices=["python", "local"],
                   help="active-voice check: python (lab 8's pattern) or local (also a small model on this machine)")
    p.add_argument("--no-audit", action="store_true", help="leave the audit node out of the graph")
    p.add_argument("--local-url", default=None, help="local server URL (default LOCAL_SLM_URL or http://localhost:8000/v1)")
    p.add_argument("--local-model", default=None, help="model name on the local server (default LOCAL_SLM_MODEL)")
    p.add_argument("--engine", default="auto", choices=["auto", "langgraph", "mini"],
                   help="graph engine: LangGraph if installed, or the standard-library MiniGraph")
    p.add_argument("--max-attempts", type=int, default=sa.MAX_ATTEMPTS,
                   help=f"drafts per document before human review (default {sa.MAX_ATTEMPTS}: {sa.MAX_RETRIES} retries)")
    p.add_argument("--docs", type=int, default=10_000, help="documents a month, for the savings table")
    p.add_argument("--pause", action="store_true", help="classroom demo: wait for Enter before each step")
    a = p.parse_args(argv)
    load_env(HERE / "lab10" / ".env")
    a.local_url = a.local_url or os.environ.get("LOCAL_SLM_URL", "http://localhost:8000/v1")
    a.local_model = a.local_model or os.environ.get("LOCAL_SLM_MODEL", "")
    if "local" in (a.triage, a.grammar) and not a.local_model:
        p.error("--triage local and --grammar local need --local-model (or LOCAL_SLM_MODEL in lab10/.env)")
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


def pause(a, step: int) -> None:
    if a.pause:
        try:
            input(f"\n[Press Enter for step {step}] ")
        except EOFError:
            print()


def step1_models(models: sa.Models) -> None:
    title("Step 1: model configuration (optimizing TTFT and TPOT)")
    local = {"triage": models.triage_model}
    rows = []
    for cfg in sa.NODE_CONFIG:
        if cfg.node == "audit" and models.auditor is None:
            continue
        model = local[cfg.node].model if isinstance(local.get(cfg.node), sa.LocalChat) else cfg.model
        rows.append({"node": cfg.node, "model": short(model), "effort": cfg.effort, "thinking": cfg.thinking,
                     "cached_prompt": "yes" if cfg.cached_prompt else "no", "output": cfg.output,
                     "ttft_goal": cfg.ttft_goal, "tpot_goal": cfg.tpot_goal})
    table(rows, ["node", "model", "effort", "thinking", "cached_prompt", "output", "ttft_goal", "tpot_goal"])
    for cfg in sa.NODE_CONFIG:
        print(f"  {cfg.node}: {cfg.why}.")
    print("\nTTFT falls with a shorter or cached prompt and no thinking. TPOT falls with a smaller model.")
    print("The total is about TTFT + output tokens x TPOT, so short structured answers save time too.")
    print("\nThe diagram's triage goal is for a small model on your own GPU. Lab 2's roofline floor for")
    print("Llama 3.1 8B on one H100, 250 prompt tokens and 40 output tokens (a real server adds queueing):")
    table(sa.local_slm_floor(), ["weights", "ttft_ms", "tpot_ms", "e2e_ms"])


def _type_name(hint) -> str:
    text = str(hint).replace("typing.", "")
    if text.startswith("Annotated["):
        return text[len("Annotated["):].split(",")[0] + " (appended)"
    return getattr(hint, "__name__", text)


def step2_state() -> None:
    title("Step 2: graph state and structured schemas")
    hints = get_type_hints(sa.State, include_extras=True)
    table([{"key": k, "type": _type_name(h), "what it holds": STATE_NOTES.get(k, "")} for k, h in hints.items()],
          ["key", "type", "what it holds"])
    print("status moves: pending -> needs_revision -> ... -> passed_linter -> approved, or needs_human_review.")
    print(f"Triage answers with this JSON schema: {json.dumps(sa.TRIAGE_SCHEMA['properties'])}")
    print(f"The audit answers with this JSON schema: {json.dumps(sa.AUDIT_SCHEMA['properties'])}")
    system = sa.system_prompt()
    print(f"Rewriter system prompt: about {style.estimate_tokens(system)} tokens, cached (minimum {sa.MIN_CACHEABLE}). "
          f"Audit checklist: about {style.estimate_tokens(sa.audit_prompt())} tokens, cached. "
          f"Triage prompt: about {style.estimate_tokens(sa.TRIAGE_PROMPT)} tokens, too short to cache.")


def step3_nodes(app, models: sa.Models) -> None:
    title("Step 3: graph nodes")
    triage = models.triage_model
    model_of = {"triage": f"local:{triage.model}" if isinstance(triage, sa.LocalChat) else short(sa.TRIAGE_MODEL),
                "rewriter": short(sa.REWRITE_MODEL),
                "linter": "python" + (f" + local:{models.grammar.model}" if models.grammar else ""),
                "audit": short(sa.AUDIT_MODEL), "human_review": "a person"}
    table([{"node": n, "model": model_of[n], "job": NODE_JOBS[n]} for n in app.node_names], ["node", "model", "job"])
    print(f"Models: {models.label}.")
    print("Each node is a plain function: it reads the state and returns only the keys it changes.")
    print("The linter is plain Python: zero tokens and no model call.")


def step4_edges(app) -> None:
    title("Step 4: routing edges (circuit breaker logic)")
    table([{"from": s.strip("_"), "when": w, "to": d.strip("_")} for s, w, d in app.wiring], ["from", "when", "to"])
    print(f"The circuit breaker: a failed draft goes back to the rewriter at most {sa.MAX_RETRIES} times "
          f"({sa.MAX_ATTEMPTS} drafts in all).")
    print("After that the breaker opens and a person takes over, so a model that keeps failing cannot loop and spend.")
    print("A draft that fails the audit goes straight to a person: a change in meaning needs a human eye.")


def step5_compile(app) -> None:
    title("Step 5: compile the graph")
    print(f"Engine: {app.engine}. Nodes: {', '.join(app.node_names)}. Edges: {len(app.wiring)}.")
    print("compile() checks the wiring once; invoke() then runs a document from START to END,")
    print("merging each node's answer into the state and appending to `calls`.")


def step6_trace(first: str, text: str, state: dict) -> None:
    title(f"Step 6: test run. 6a: one document through the graph ({first})")
    print(f"source:\n  {text.strip()}\n")
    trace(state)


def step6_meter(state: dict) -> None:
    title("Step 6b: what each node cost, and its TTFT and TPOT")
    meter(state["calls"])
    print("Offline, tokens and times are simulated from example timings in infer/ste_agent.py, not measured.")
    print("With --live every call streams, so ttft_ms and tpot_ms are measured.")


def step6_documents(results: dict, docs: dict) -> None:
    title("Step 6c: every document")
    rows = []
    for name, st in results.items():
        t = sa.totals(st["calls"])
        rows.append({"document": name, "status": st["status"], "drafts": st["attempts"],
                     "audit": {True: "passed", False: "failed"}.get(st.get("audit_passed"), "-"),
                     "adherence": f"{st.get('adherence', 0):.0%}", "errors_left": len(st.get("errors", [])),
                     "usd_per_1000": t["usd"] * 1000, "seconds": round(t["latency_s"], 1)})
    table(rows, ["document", "status", "drafts", "audit", "adherence", "errors_left", "usd_per_1000", "seconds"])
    for name, st in results.items():
        print(f"{name}: {sa.path(st)}")
    print()
    for name, st in results.items():
        if st["status"] != "needs_human_review":
            continue
        print(f"{name} goes to a person: {st['review_reason']}.")
        findings = st.get("audit_findings") or []
        for f in findings:
            print(f"  - audit: {f}")
        if not findings:
            print("  Errors on the last draft:")
            for e in st.get("errors", []):
                print(f"  - {e}")
    if DOSING in docs:
        text = docs[DOSING]
        print(f"\nSentence split of {DOSING}: the original code finds {len(sa.naive_split(text))} pieces "
              f"(it breaks \"2.5 mg\", \"e.g.\" and \"Dr. Patel\"); lab 8's splitter finds "
              f"{len(style.split_sentences(text))} sentences.")


def step6_savings(results: dict, docs_a_month: int) -> None:
    title(f"Step 6d: what the design saves, per document and per {docs_a_month:,} documents a month")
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
          f"${costs.API_PRICES[sa.REWRITE_MODEL]['out']:.2f} out; Opus 5.5 "
          f"${costs.API_PRICES[sa.AUDIT_MODEL]['in']:.2f} in, ${costs.API_PRICES[sa.AUDIT_MODEL]['out']:.2f} out "
          f"per million tokens).")
    print("Seconds are simulated in every plan, from example timings in infer/ste_agent.py, not measured.")


def main(argv=None):
    a = parse_args(argv)
    models = make_models(a)
    app = sa.build_graph(models, a.engine, a.max_attempts)
    print("SAMPLE TEXT ONLY: these rewrites are for teaching, not for real clinical or regulatory use.")
    print("The audit checklist is teaching material, not an FDA or EMA standard operating procedure.")
    print(f"Graph engine: {app.engine}. Models: {models.label}.")

    step1_models(models)
    pause(a, 2)
    step2_state()
    pause(a, 3)
    step3_nodes(app, models)
    pause(a, 4)
    step4_edges(app)
    pause(a, 5)
    step5_compile(app)
    pause(a, 6)

    results = {name: sa.run(app, name, text) for name, text in a.texts.items()}
    first, state = next(iter(results.items()))
    step6_trace(first, a.texts[first], state)
    step6_meter(state)
    step6_documents(results, a.texts)
    step6_savings(results, a.docs)


if __name__ == "__main__":
    main()
