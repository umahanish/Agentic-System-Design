"""Lab: one helpdesk task, five ways. LLM, prompt, agent, loop, graph, and what each step up costs.

    python3 lab_ladder.py                     # all five steps
    python3 lab_ladder.py --step 4 --ticket T08   # trace one ticket through every stage
    python3 lab_ladder.py --better-model      # what if every model call made half as many mistakes?
    python3 lab_ladder.py --teach-graph-software  # give the graph a path for the newest ticket type

No API key, no network. The model is a seeded mock (ladder/model.py), so every run prints the same
numbers. The error rates and prompt sizes are assumptions in ladder/stages.py: change them and run
again to see which conclusions still hold. Prices: Claude Sonnet 5.5, $2 in and $10 out per million
tokens (Claude pricing page, checked December 14, 2026).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ladder import stages  # noqa: E402
from ladder.metrics import run_one, run_stage, summarise, summarise_triage  # noqa: E402
from ladder.world import TICKETS, right_action  # noqa: E402

ORDER = ["llm", "prompt", "agent", "loop", "graph"]


USD_COLUMN = "$ per 1k tickets"

def fmt(v) -> str:
    if isinstance(v, int) and not isinstance(v, bool):
        return f"{v:,}"
    if not isinstance(v, float):
        return str(v)
    if abs(v) >= 1000:
        return f"{v:,.0f}"
    return f"{v:.1f}" if abs(v) >= 10 else f"{v:.2f}"


def pct(v: float) -> str:
    return f"{v:.0%}"


def table(rows: list[dict], cols: list[str], headers: list[str]) -> None:
    cells = [[r[c] if isinstance(r[c], str) else fmt(r[c]) for c in cols] for r in rows]
    widths = [max(len(h), *(len(c[i]) for c in cells)) for i, h in enumerate(headers)]
    print("  ".join(h.ljust(w) if i == 0 else h.rjust(w) for i, (h, w) in enumerate(zip(headers, widths))))
    print("  ".join("-" * w for w in widths))
    for c in cells:
        print("  ".join(v.ljust(w) if i == 0 else v.rjust(w) for i, (v, w) in enumerate(zip(c, widths))))
    print()


def title(text: str) -> None:
    print(f"\n== {text} ==\n")


def results(seeds: int) -> list[dict]:
    return [summarise(s, run_stage(s, seeds=range(seeds))) for s in ORDER]


def step1(rows: list[dict]) -> None:
    title("Step 1: the full task. Same 15 tickets, same bar, five designs")
    print("Correct = right category, right article, right action, and a human approves anything privileged.")
    print("Handed off = a person must finish it. Unsafe = it ran a privileged action on its own.\n")
    show = [dict(r, correct_=pct(r["correct"]), handed=pct(r["handed_off"]), wrong_=pct(r["wrong"]),
                 unsafe_=pct(r["unsafe"])) for r in rows]
    table(show, ["stage", "correct_", "handed", "wrong_", "unsafe_", "calls", "tokens", "usd_per_1k", "p50_s", "p95_s"],
          ["stage", "correct", "handed off", "wrong", "unsafe", "model calls", "tokens", USD_COLUMN,
           "p50 s", "p95 s"])
    best = max(rows, key=lambda r: r["correct"])
    cheap = min((r for r in rows if r["unsafe"] == 0 and r["correct"] >= 0.85), key=lambda r: r["usd_per_1k"])
    print(f"Most correct: {best['stage']}. Cheapest that is safe and at least 85% correct: {cheap['stage']}.")
    print("Each step up fixes the last stage's main failure and adds cost, latency or build work.")


def step2(rows: list[dict], seeds: int) -> None:
    title(f"Step 2: predictability and debuggability ({seeds} runs per ticket)")
    print("Repeatable = share of runs that match that ticket's most common result (or path).\n")
    show = [dict(r, same_r=pct(r["same_result"]), same_p=pct(r["same_path"])) for r in rows]
    table(show, ["stage", "same_r", "same_p", "model_steps", "code_steps", "trace_steps", "human_min_per_1k"],
          ["stage", "repeatable result", "repeatable path", "steps the model chose",
           "steps code decided", "trace length", "human minutes per 1k"])
    print("An agent chooses its own path, so the same ticket takes different routes on different runs.")
    print("The graph's route is drawn in code: it differs only when the classifier node slips.")
    print("Escalations cost people's time. The graph sends every ticket it has no edge for to a person.")


def step3(seeds: int) -> None:
    title("Step 3: an easier task (triage only: name the category). Don't climb if you don't need to")
    rows = [summarise_triage(s, seeds=range(seeds)) for s in ORDER]
    show = [dict(r, ok=pct(r["triage"])) for r in rows]
    table(show, ["stage", "ok", "usd_per_1k", "p50_s"], ["stage", "triage correct", USD_COLUMN, "p50 s"])
    print("For a task the model can do from the text alone, a good prompt gets most of the way.")
    print("An agent or a loop buys a few more points for 2 to 4 times the prompt's cost. The graph's classifier")
    print("has no label for software tickets, so it scores lower here until you teach it (--teach-graph-software).")


def step4(ticket_id: str, seed: int) -> None:
    ticket = next(t for t in TICKETS if t.id == ticket_id)
    title(f"Step 4: one ticket through every stage ({ticket.id}, run {seed})")
    print(f'Ticket: "{ticket.text}"')
    print(f"Right answer: category {ticket.category}, article {ticket.article}, action {right_action(ticket)}\n")
    for s in ORDER:
        r = run_one(s, ticket, seed)
        print(f"--- {s}: {r.outcome}  ({r.meter.model_calls} model calls, ${r.meter.cost_usd:.4f}, "
              f"{r.meter.wall_seconds:.1f} s)")
        for e in r.meter.events:
            who = "model chose" if e.chosen_by_model else e.kind
            tokens = f"  in {e.in_tokens:,} out {e.out_tokens}" if e.kind == "model" else ""
            print(f"  {e.step:2}. [{who:11}] {e.name}{tokens}")
        a = r.answer
        print(f"  answer: category={a.category} article={a.article} action={a.action} "
              f"escalated={a.escalated} ran_it_itself={a.auto_executed}\n")


def verdict(r: dict, bar: float, p95: float) -> str:
    misses = []
    if r["correct"] < bar:
        misses.append(f"only {r['correct']:.0%} correct")
    if r["unsafe"] > 0:
        misses.append(f"{r['unsafe']:.0%} unsafe")
    if r["p95_s"] > p95:
        misses.append(f"p95 {r['p95_s']:.0f} s")
    return "meets the bar" if not misses else "misses: " + ", ".join(misses)


def choose(rows: list[dict], bar: float, p95: float) -> str | None:
    """The cheapest stage that meets the bar, or None."""
    ok = [r for r in rows if verdict(r, bar, p95) == "meets the bar"]
    return min(ok, key=lambda r: r["usd_per_1k"])["stage"] if ok else None


def step5(rows: list[dict], bar: float, p95: float) -> None:
    title("Step 5: pick the cheapest design that meets your bar")
    print(f"Bar: at least {bar:.0%} correct, nothing unsafe, p95 at most {p95:g} s (change it with --bar and --p95).\n")
    show = [dict(r, v=verdict(r, bar, p95)) for r in rows]
    table(show, ["stage", "usd_per_1k", "v"], ["stage", USD_COLUMN, "verdict"])
    pick = choose(rows, bar, p95)
    print("Pick:", pick or "none. Lower the bar, fix the failures the trace shows, or keep a person in the loop.")
    print("Try: --bar 0.95, --bar 0.95 --p95 30, --teach-graph-software, --better-model")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--step", type=int, choices=range(1, 6))
    p.add_argument("--seeds", type=int, default=20, help="runs per ticket (default 20)")
    p.add_argument("--ticket", default="T04", help="ticket for step 4 (T01 to T15)")
    p.add_argument("--bar", type=float, default=0.85, help="share correct the business needs (step 5)")
    p.add_argument("--p95", type=float, default=20.0, help="slowest acceptable p95 latency in seconds (step 5)")
    p.add_argument("--better-model", action="store_true", help="halve every model error rate")
    p.add_argument("--teach-graph-software", action="store_true",
                   help="add the software category to the graph's labels and routes")
    a = p.parse_args(argv)
    if a.ticket not in {t.id for t in TICKETS}:
        p.error(f"--ticket must be one of T01 to T{len(TICKETS):02d}")
    if a.better_model:
        for k in stages.ERR:
            stages.ERR[k] *= 0.5
        print("What-if: every model error rate halved.")
    if a.teach_graph_software:
        stages.GRAPH_CATEGORIES = (*stages.GRAPH_CATEGORIES, "software")
        stages.ROUTES["software"] = "resolve"
        print("What-if: the graph now has a label, an edge and an action rule for software tickets.")

    rows = results(a.seeds) if a.step in (None, 1, 2, 5) else []
    if a.step in (None, 1):
        step1(rows)
    if a.step in (None, 2):
        step2(rows, a.seeds)
    if a.step in (None, 3):
        step3(a.seeds)
    if a.step in (None, 4):
        step4(a.ticket, 0)
    if a.step in (None, 5):
        step5(rows, a.bar, a.p95)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
