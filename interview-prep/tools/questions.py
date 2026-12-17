#!/usr/bin/env python3
"""Read the question banks, build the question index, and pick a mock interview.

Standard library only. Run from anywhere:

    python3 interview-prep/tools/questions.py index                 # rewrite question-index.md
    python3 interview-prep/tools/questions.py mock --role fde --level core --minutes 60 --seed 7
    python3 interview-prep/tools/questions.py stats

Every question in banks/*.md starts with a heading like `### AR-01: Title` and has a
**Role:** line, a **Level:** line, a scenario, a model answer, a strong-vs-weak table, follow-ups and
a "Go deeper" line. `problems()` lists anything missing, and run_all_checks.py fails on it.
"""

from __future__ import annotations

import argparse
import random
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

MODULE = Path(__file__).resolve().parent.parent
BANKS = MODULE / "banks"
INDEX = MODULE / "question-index.md"

TOPICS = {
    "AR": "Agent architecture, tools, MCP and multi-agent",
    "RG": "RAG and knowledge",
    "EV": "Evaluation and quality",
    "SG": "Security, guardrails and zero trust",
    "SC": "Inference, cost and scale",
    "OB": "Observability, incidents and operations",
    "ML": "ML fundamentals in scenario form",
    "FD": "Forward deployed: customer scenarios",
    "BH": "Behavioural scenarios",
    "WB": "Whiteboard design cases",
    "TH": "Emerging threats: AI supply chain, cyber and infrastructure",
}
ROLES = ("Architect", "FDE")
LEVELS = {"Core": "Core (4 to 6 years)", "Senior": "Senior (6 to 8 years)"}
REQUIRED = ("> **Scenario:**", "**What the interviewer is testing:**", "**Model answer**",
            "**Strong vs weak**", "**Follow-ups**", "**Go deeper:**")
HEADING = re.compile(r"^### ([A-Z]{2})-(\d{2}): (.+)$")
META = re.compile(r"^\*\*Role:\*\* (.+?) · \*\*Level:\*\* (.+?) · \*\*Time:\*\* (\d+) minutes$")


@dataclass
class Question:
    qid: str
    title: str
    file: Path
    roles: tuple[str, ...] = ()
    level: str = ""
    minutes: int = 0
    body: str = ""
    problems: list[str] = field(default_factory=list)

    @property
    def topic(self) -> str:
        return self.qid[:2]

    @property
    def anchor(self) -> str:
        """GitHub's anchor for the heading `ID: Title`."""
        text = re.sub(r"[`*_]", "", f"{self.qid}: {self.title}".strip().lower())
        text = re.sub(r"[^\w\- ]", "", text)
        return text.replace(" ", "-")

    @property
    def follow_ups(self) -> list[str]:
        part = self.body.split("**Follow-ups**", 1)[-1].split("**Go deeper:**", 1)[0]
        return [line[2:].strip() for line in part.splitlines() if line.startswith("- ")]


def load(banks: Path = BANKS) -> list[Question]:
    questions: list[Question] = []
    for md in sorted(banks.glob("*.md")):
        current: Question | None = None
        lines: list[str] = []
        for line in md.read_text(encoding="utf-8").splitlines() + ["### END"]:
            if line.startswith("### "):
                if current:
                    current.body = "\n".join(lines)
                    questions.append(current)
                current, lines = None, []
                m = HEADING.match(line)
                if m:
                    current = Question(f"{m[1]}-{m[2]}", m[3].strip(), md)
                elif line != "### END":
                    questions.append(Question("??", line, md, problems=[f"bad heading `{line}`"]))
                continue
            if current is not None:
                lines.append(line)
                meta = META.match(line)
                if meta and not current.roles:
                    current.roles = tuple(r.strip() for r in meta[1].split(","))
                    current.level = meta[2].strip()
                    current.minutes = int(meta[3])
    for q in questions:
        if q.qid == "??":
            continue
        if q.topic not in TOPICS:
            q.problems.append(f"unknown topic prefix {q.topic}")
        if not q.roles:
            q.problems.append("no **Role:** · **Level:** · **Time:** line")
        bad_roles = [r for r in q.roles if r not in ROLES]
        if bad_roles:
            q.problems.append(f"unknown role {', '.join(bad_roles)}")
        if q.roles and q.level not in LEVELS.values():
            q.problems.append(f"level must be one of {', '.join(LEVELS.values())}")
        missing = [part for part in REQUIRED if part not in q.body]
        if missing:
            q.problems.append("missing " + ", ".join(missing))
        if "**Strong vs weak**" in q.body and "| A strong answer | A weak answer |" not in q.body:
            q.problems.append("strong-vs-weak table needs the header `| A strong answer | A weak answer |`")
        if len(q.follow_ups) < 2:
            q.problems.append("needs at least two follow-ups")
    return questions


def problems(questions: list[Question]) -> list[str]:
    found = [f"{q.file.name} {q.qid}: {p}" for q in questions for p in q.problems]
    seen: dict[str, str] = {}
    for q in questions:
        if q.qid in seen:
            found.append(f"{q.qid} is used twice ({seen[q.qid]} and {q.file.name})")
        seen[q.qid] = q.file.name
    return found


def level_key(level: str) -> str:
    return next((k for k, v in LEVELS.items() if v == level), level)


def index_markdown(questions: list[Question]) -> str:
    out = ["# Question index", "",
           "Every question in the banks, generated by `python3 interview-prep/tools/questions.py index`.",
           "Do not edit this file by hand: change the banks and run the command again.", ""]
    total = len(questions)
    arch = sum("Architect" in q.roles for q in questions)
    fde = sum("FDE" in q.roles for q in questions)
    core = sum(level_key(q.level) == "Core" for q in questions)
    out += [f"**{total} questions:** {arch} for Architects, {fde} for FDEs (many are for both), "
            f"{core} core and {total - core} senior.", ""]
    out += ["| Topic | Questions | Architect | FDE | Core | Senior |", "|---|---|---|---|---|---|"]
    for code, name in TOPICS.items():
        qs = [q for q in questions if q.topic == code]
        if not qs:
            continue
        out.append(f"| {name} | {len(qs)} | {sum('Architect' in q.roles for q in qs)} | "
                   f"{sum('FDE' in q.roles for q in qs)} | {sum(level_key(q.level) == 'Core' for q in qs)} | "
                   f"{sum(level_key(q.level) == 'Senior' for q in qs)} |")
    for code, name in TOPICS.items():
        qs = [q for q in questions if q.topic == code]
        if not qs:
            continue
        out += ["", f"## {name}", "", "| ID | Scenario | Role | Level | Minutes |", "|---|---|---|---|---|"]
        for q in qs:
            out.append(f"| {q.qid} | [{q.title}](banks/{q.file.name}#{q.anchor}) | {', '.join(q.roles)} | "
                       f"{level_key(q.level)} | {q.minutes} |")
    return "\n".join(out) + "\n"


# Topics an interview loop should touch, by role. The picker takes at least one from each, in order,
# then fills the time with the rest.
MUST = {
    "Architect": ["WB", "AR", "SG", "SC", "EV", "BH", "TH"],
    "FDE": ["FD", "AR", "RG", "EV", "OB", "BH", "TH"],
}


def pick(questions: list[Question], role: str, level: str, minutes: int, seed: int) -> list[Question]:
    """A balanced set for one mock interview: one per must-have topic, then fill the time."""
    rng = random.Random(seed)
    wanted = LEVELS[level]
    pool = [q for q in questions if role in q.roles and (q.level == wanted or level == "Senior")]
    rng.shuffle(pool)
    chosen: list[Question] = []
    used = 0
    for topic in MUST[role]:
        options = [q for q in pool if q.topic == topic and q not in chosen]
        options.sort(key=lambda q: q.level != wanted)  # questions at the asked level first
        if options and used + options[0].minutes <= minutes:
            chosen.append(options[0])
            used += options[0].minutes
    for q in pool:
        if q not in chosen and used + q.minutes <= minutes and q.topic != "WB":
            chosen.append(q)
            used += q.minutes
    return chosen


def mock_text(chosen: list[Question], role: str, level: str, minutes: int, seed: int) -> str:
    used = sum(q.minutes for q in chosen)
    lines = [f"Mock interview: {role}, {LEVELS[level]}, {minutes} minutes (seed {seed})",
             f"{len(chosen)} questions, {used} minutes of questions; keep the rest for the candidate's questions.",
             "Score each answer with scoring-rubric.md. Read the model answer only after the candidate answers.", ""]
    for n, q in enumerate(chosen, 1):
        lines.append(f"{n}. {q.qid} {q.title} ({q.minutes} min, {TOPICS[q.topic]})")
        lines.append(f"   banks/{q.file.name}#{q.anchor}")
        for f in q.follow_ups[:2]:
            lines.append(f"   follow-up: {f}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("index", help="rewrite question-index.md")
    sub.add_parser("stats", help="print counts and any problems")
    m = sub.add_parser("mock", help="pick a balanced set of questions for one mock interview")
    m.add_argument("--role", choices=["architect", "fde"], default="architect")
    m.add_argument("--level", choices=["core", "senior"], default="core")
    m.add_argument("--minutes", type=int, default=60)
    m.add_argument("--seed", type=int, default=1)
    args = ap.parse_args(argv)
    questions = load()
    found = problems(questions)
    if args.cmd == "index":
        INDEX.write_text(index_markdown(questions), encoding="utf-8")
        print(f"wrote {INDEX.relative_to(MODULE.parent)} ({len(questions)} questions)")
    elif args.cmd == "stats":
        print(f"{len(questions)} questions in {len(list(BANKS.glob('*.md')))} banks")
        for code, name in TOPICS.items():
            print(f"  {code} {sum(q.topic == code for q in questions):3}  {name}")
    else:
        role = "FDE" if args.role == "fde" else "Architect"
        level = args.level.capitalize()
        print(mock_text(pick(questions, role, level, args.minutes, args.seed), role, level, args.minutes, args.seed))
    for p in found:
        print("PROBLEM", p, file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
