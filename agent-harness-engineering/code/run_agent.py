#!/usr/bin/env python3
"""Run the harness on a demo task and watch every step.

    python run_agent.py                      # the backup task, mock model, reference solution
    python run_agent.py cleanup              # tries `rm -rf`, gets denied, falls back
    python run_agent.py ticket --mode bypassPermissions --no-hooks   # see a prompt injection succeed
    python run_agent.py ticket --mode bypassPermissions              # ...and a hook stop it
    python run_agent.py audit --window 4000  # watch compaction happen
    python run_agent.py delegate --trace run.jsonl                   # subagent + trace tree
    python run_agent.py backup --impl starter                        # run YOUR code from the labs
    python run_agent.py backup --impl starter --no-gate --no-hooks   # ...after Lab 2, before Labs 3 and 4
    python run_agent.py "Why did the backup fail?" --live            # real Claude (costs money)

Tasks: backup, untested, cleanup, ticket, audit, delegate, recurse, or any text (live mode).
"""

from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("task", nargs="?", default="backup", help="a demo task name, or your own task text")
    p.add_argument("--impl", choices=["solution", "starter"], default="solution",
                   help="run the reference solution or your own code in starter/")
    p.add_argument("--live", action="store_true", help="use real Claude instead of the mock (costs money)")
    p.add_argument("--model", default=None, help="model for --live (default claude-opus-5-5)")
    p.add_argument("--mode", default="default",
                   choices=["default", "acceptEdits", "plan", "dontAsk", "bypassPermissions"])
    p.add_argument("--no-hooks", action="store_true", help="run without hooks (before Lab 4, or to see what they stop)")
    p.add_argument("--no-gate", action="store_true",
                   help="allow every tool call: no permission gate (only for Lab 2, before you build it)")
    p.add_argument("--no-subagents", action="store_true")
    p.add_argument("--window", type=int, default=None, help="context window in tokens; turns on compaction")
    p.add_argument("--max-turns", type=int, default=20)
    p.add_argument("--budget", type=float, default=None, help="stop when the estimated cost passes this (USD)")
    p.add_argument("--trace", default=None, help="write a JSONL trace here and print the span tree")
    p.add_argument("--approve", action="store_true", help="ask me (y/n) when a tool call needs approval")
    args = p.parse_args(argv)

    sys.path[:0] = [os.path.join(HERE, args.impl), os.path.join(HERE, "support")]
    from build import build_harness
    from mock_model import TASKS, MockModel

    task = TASKS.get(args.task, args.task)
    if args.live:
        from live_model import LiveModel

        model = LiveModel(model=args.model)
        print(f"Live mode: {model.name}. Every turn is a paid API call.")
    else:
        model = MockModel()
        if args.task not in TASKS:
            print("The mock model only knows the demo tasks. Use --live for your own task text.")

    def approver(tool_name, tool_input, reason):
        answer = input(f"      APPROVE? {tool_name} {tool_input} ({reason}) [y/N] ")
        return answer.strip().lower() in ("y", "yes")

    window = args.window or (4000 if args.task == "audit" else None)
    harness = build_harness(model, policy="unsafe" if args.no_gate else "rules", mode=args.mode, hooks=not args.no_hooks, subagents=not args.no_subagents,
                            context_window=window, trace_path=args.trace, max_turns=args.max_turns,
                            max_budget_usd=args.budget, approver=approver if args.approve else None,
                            on_event=show)
    print(f"Workspace (a fresh copy): {harness.workspace}\n")
    result = harness.run(task)
    b = harness.budget
    print(f"\nResult: {result.subtype} in {result.turns} turns. Tokens: {b.input_tokens} in, {b.output_tokens} out. "
          f"Estimated cost if this were Claude Opus 5.5: ${b.spent_usd:.4f}")
    if args.trace:
        from tracing import load, render_tree, summarize

        spans = load(args.trace)
        print(f"\nTrace ({args.trace}):\n{render_tree(spans)}\n\nTotals: {summarize(spans)}")
    return 0 if result.ok else 1


def _short(text, n=110):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 3] + "..."


def show(kind, data):
    pad = "    " * data.get("depth", 0)
    who = data.get("agent", "main")
    if kind == "start":
        print(f"{pad}>> [{who}] task: {_short(data['prompt'])}")
    elif kind == "model":
        r = data["response"]
        for b in r["content"]:
            if b.get("type") == "text" and b.get("text"):
                print(f"{pad}   model: {_short(b['text'])}")
            elif b.get("type") == "tool_use":
                print(f"{pad}   model wants: {b['name']}({_short(b['input'], 80)})")
    elif kind == "tool":
        res = data["result"]
        mark = "DENIED" if data["decision"].startswith("deny") else ("error " if res.is_error else "ok    ")
        print(f"{pad}     {mark} {data['name']} [{data['decision']}] -> {_short(res.content, 90)}")
    elif kind == "compact":
        print(f"{pad}   ~~ compacted {data['before']} messages into 1 summary message")
    elif kind == "stop_hook":
        print(f"{pad}   Stop hook sent the model back: {_short(data['reason'])}")
    elif kind == "end":
        r = data["result"]
        print(f"{pad}<< [{who}] {r.subtype}: {_short(r.text, 200)}")


if __name__ == "__main__":
    sys.exit(main())
