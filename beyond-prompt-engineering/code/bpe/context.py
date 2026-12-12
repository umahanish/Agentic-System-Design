"""Context engineering in code: assemble what the model sees, within a token budget.

A prompt is one string you write by hand. A context is assembled by a program
on every turn from several sources, each with a priority:

    instructions  (who you are, rules, output format)     never dropped
    memory        (facts about this user, this session)    high
    retrieved     (documents found for this question)      medium, trimmed first by rank
    history       (recent turns, older ones summarised)    low
    question      (what the user just asked)               never dropped
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import kb


def estimate_tokens(text: str) -> int:
    """Rough rule of thumb: about 4 characters per token for English. Use the
    count_tokens endpoint when you need an exact number for a real model."""
    return max(1, len(text) // 4)


# ---------------------------------------------------------------------------
# Memory
# ---------------------------------------------------------------------------

FACT_RULES: list[tuple[str, re.Pattern[str], str]] = [
    ("role", re.compile(r"\bI(?:'m| am) an? (contractor|employee|engineer|manager)\b", re.I), "{0}"),
    ("location", re.compile(r"\bI work (remotely|from home|in the office)\b", re.I), "{0}"),
    ("device_age_years", re.compile(r"\bmy laptop is (\d+) years?\b", re.I), "{0}"),
    ("site", re.compile(r"\b(?:in|at) the (\w+) office\b", re.I), "{0}"),
]


@dataclass
class SessionMemory:
    """Two kinds of memory:

    * facts: durable key/value facts about the user (long-term memory)
    * turns: the conversation so far (short-term memory); old turns are summarised
    """

    facts: dict[str, str] = field(default_factory=dict)
    turns: list[tuple[str, str]] = field(default_factory=list)
    keep_last: int = 4

    def remember(self, user_text: str) -> list[str]:
        learned = []
        for key, pattern, fmt in FACT_RULES:
            m = pattern.search(user_text)
            if m:
                value = fmt.format(*[g.lower() for g in m.groups()])
                if self.facts.get(key) != value:
                    self.facts[key] = value
                    learned.append(f"{key}={value}")
        return learned

    def add_turn(self, role: str, text: str) -> None:
        self.turns.append((role, text))

    def summary(self) -> str:
        old = self.turns[:-self.keep_last] if len(self.turns) > self.keep_last else []
        if not old:
            return ""
        # A real system asks a small model to summarise. Here: first 12 words of each old turn.
        return " | ".join(f"{r}: {' '.join(t.split()[:12])}" for r, t in old)

    def recent(self) -> list[tuple[str, str]]:
        return self.turns[-self.keep_last:]


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------

SYSTEM_RULES = """You are the IT service desk assistant for Orbit Systems (a fictional company).
Rules:
1. Answer only from the documents in <documents>. If they do not contain the answer, say "I don't know" and suggest contacting the service desk.
2. Cite the source file after each fact, like [vpn-access.md].
3. Never ask for, repeat or store passwords, card numbers or other secrets.
4. Keep answers under 80 words, in plain language, with steps when the user must act."""


@dataclass
class Section:
    name: str
    text: str
    priority: int     # higher survives longer
    droppable: bool = True

    @property
    def tokens(self) -> int:
        return estimate_tokens(self.text)


@dataclass
class AssembledContext:
    system: str
    user: str
    sections: list[Section]
    dropped: list[str]
    retrieved: list[kb.Chunk]

    @property
    def tokens(self) -> int:
        return estimate_tokens(self.system) + estimate_tokens(self.user)

    def report(self) -> str:
        rows = [f"  {s.name:<22} {s.tokens:>5} tokens  priority {s.priority}" for s in self.sections]
        rows.append(f"  {'TOTAL':<22} {self.tokens:>5} tokens")
        if self.dropped:
            rows.append(f"  dropped to fit budget: {', '.join(self.dropped)}")
        return "\n".join(rows)


def retrieval_query(question: str, memory: SessionMemory | None) -> str:
    """Query rewriting: add remembered facts so a follow-up like 'how long does my access last?'
    still finds the contractor rule."""
    if not memory or not memory.facts:
        return question
    return question + " " + " ".join(memory.facts.values())


def assemble(question: str, memory: SessionMemory | None = None, k: int = 4, budget: int = 1200,
             instructions: str = SYSTEM_RULES) -> AssembledContext:
    query = retrieval_query(question, memory)
    chunks = kb.search(query, k=k)

    sections = [Section("instructions", instructions, 100, droppable=False)]
    if memory and memory.facts:
        facts = "\n".join(f"- {k}: {v}" for k, v in memory.facts.items())
        sections.append(Section("memory.facts", f"<user_facts>\n{facts}\n</user_facts>", 80))
    for rank, c in enumerate(chunks):
        sections.append(Section(f"doc#{rank + 1} {c.doc}",
                                f'<document source="{c.doc}">\n# {c.title}\n{c.text}\n</document>', 60 - rank))
    if memory and memory.summary():
        sections.append(Section("history.summary", f"<earlier_conversation>{memory.summary()}</earlier_conversation>", 30))
    if memory and memory.recent():
        recent = "\n".join(f"{r}: {t}" for r, t in memory.recent())
        sections.append(Section("history.recent", f"<recent_turns>\n{recent}\n</recent_turns>", 40))
    sections.append(Section("question", f"<question>{question}</question>", 100, droppable=False))

    dropped: list[str] = []
    while sum(s.tokens for s in sections) > budget:
        candidates = [s for s in sections if s.droppable]
        if not candidates:
            break
        victim = min(candidates, key=lambda s: s.priority)
        sections.remove(victim)
        dropped.append(victim.name)

    kept_docs = [c for c in chunks if any(s.name.endswith(c.doc) and c.text in s.text for s in sections)]
    system = sections[0].text
    body = [s.text for s in sections[1:] if s.name.startswith(("memory", "history"))]
    docs = [s.text for s in sections if s.name.startswith("doc#")]
    user = ""
    if docs:
        user += "<documents>\n" + "\n".join(docs) + "\n</documents>\n"
    if body:
        user += "\n".join(body) + "\n"
    user += sections[-1].text
    return AssembledContext(system=system, user=user, sections=sections, dropped=dropped, retrieved=kept_docs)
