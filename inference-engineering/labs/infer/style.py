"""Check text against Simplified Technical English (ASD-STE100) style rules, and estimate its tokens.

The rules are the seven in ../../prompts/ste-system-prompt.txt:

    1. sentence length      procedural <= 20 words, descriptive <= 25 words
    2. one idea per sentence
    3. active voice
    4. simple tenses (no "-ing" participles)
    5. simple, consistent words (use, not utilize)
    6. no filler or hedging
    7. scannable structure (steps in a numbered list)

This is a heuristic linter for teaching, built from regular expressions. It is not the
ASD-STE100 standard, which has a controlled dictionary of about 900 approved words. It
misses some problems and flags some good sentences. Use it to compare two answers, not to
grade one answer to the decimal point.

Token counts here are estimates (about 4 characters per token). For exact counts on a
Claude model, use the API's token counting endpoint (`messages.count_tokens`) with the
model you will run: the Claude 4.7 and later tokenizer gives about 30% more tokens for
the same text than older ones. Do not use another vendor's tokenizer for Claude.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

CHARS_PER_TOKEN = 4.0
PROCEDURAL_LIMIT = 20
DESCRIPTIVE_LIMIT = 25

RULES = {
    1: "sentence length",
    2: "one idea per sentence",
    3: "active voice",
    4: "simple tenses",
    5: "simple words",
    6: "no filler",
    7: "scannable structure",
}

# Words that start an instruction. A sentence that starts with one is procedural.
IMPERATIVES = set("""
add apply ask avoid call cancel change check choose click close compare confirm continue copy count cut
delete deploy disable do don't enable find fix follow give go keep list look lower make measure monitor move
never open put raise read record remove replace restart return review roll route run select send set split
start stop take tell test try turn update use verify wait watch write
""".split())

# Rule 5: complex word -> simple word. The first four come from the prompt itself.
SIMPLE_WORDS = {
    "utilize": "use", "utilise": "use", "utilizing": "use", "utilization of": "use of",
    "initiate": "start", "initiating": "start", "terminate": "stop", "terminating": "stop",
    "facilitate": "help", "facilitating": "help", "leverage": "use", "commence": "start",
    "endeavor": "try", "endeavour": "try", "approximately": "about", "subsequently": "then",
    "prior to": "before", "in order to": "to", "numerous": "many", "sufficient": "enough",
    "assist": "help", "obtain": "get", "ascertain": "find", "demonstrate": "show", "modify": "change",
}

# Rule 6: filler and hedging phrases.
FILLER = [
    "great question", "good question", "it is important to note", "it's important to note",
    "it is worth noting", "it's worth noting", "please note", "i hope this helps", "feel free",
    "let me know", "as mentioned", "as i said", "in summary", "to summarize", "in conclusion",
    "first of all", "needless to say", "at the end of the day", "basically", "actually",
    "certainly", "of course", "i would recommend", "it would be a good idea", "it might be best",
    "you might want to", "you may want to", "probably", "potentially", "perhaps", "quite a few",
    "it would be worth",
]

# Rule 3: be/get + past participle. Regular participles end in -ed; these are the common irregular ones.
_IRREGULAR = ("made built done sent set put kept read run written given taken shown known found held left lost "
              "paid sold told thought brought bought caught cut hit met seen begun chosen broken spoken driven "
              "frozen hidden stolen forgotten")
_NOT_PARTICIPLE = {"need", "speed", "feed", "seed", "bed", "red", "shed", "embed", "indeed", "exceed",
                   "proceed", "succeed", "bleed", "breed"}
_PASSIVE = re.compile(r"\b(?:am|is|are|was|were|be|been|being|get|gets|got)\s+(?:\w+ly\s+)?(\w+ed|"
                      + "|".join(_IRREGULAR.split()) + r")\b", re.I)

# Rule 4: words ending in -ing that are not participles, and domain nouns the prompt says to keep.
_NOT_ING = {"thing", "things", "string", "strings", "nothing", "something", "anything", "everything", "during",
            "morning", "evening", "king", "ring", "bring", "sing", "spring", "wing", "ceiling", "meeting",
            "meetings", "building", "setting", "settings", "ing"}
DOMAIN_ING = {"caching", "batching", "streaming", "routing", "logging", "pricing", "thinking", "scheduling",
              "sampling", "billing", "networking", "onboarding", "training", "computing", "programming",
              "encoding", "embedding", "embeddings", "rendering", "tracing", "monitoring", "testing",
              "padding", "pooling", "prompting", "quantizing", "serving", "tokenizing"}

# Rule 2: words and marks that join two clauses.
_JOINERS = re.compile(r";|,\s*(?:and|but|so|which|while|because|since|whereas)\b|\b(?:because|so that|which means)\b",
                      re.I)

_LIST_ITEM = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s+")
_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[\"'(A-Z0-9])")
# Abbreviations whose full stop does not end a sentence. "Dr. Patel" is one sentence, not two.
ABBREVIATIONS = ("e.g.", "i.e.", "vs.", "approx.", "dr.", "mr.", "mrs.", "ms.", "prof.", "fig.")
_ABBREV = re.compile(r"(?<![\w.])(?:" + "|".join(re.escape(a) for a in ABBREVIATIONS) + r")(?=\s)", re.I)
_HELD_DOT = "\u2024"  # stands in for the dot of an abbreviation while the line is split
_CODE = re.compile(r"```.*?```", re.S)
_INLINE_CODE = re.compile(r"`[^`]*`")


@dataclass
class Sentence:
    text: str
    kind: str              # "procedural" or "descriptive"
    words: int
    list_item: bool = False


@dataclass
class Violation:
    rule: int
    sentence: int          # index into the sentence list, or -1 for the whole answer
    detail: str


@dataclass
class Report:
    sentences: list[Sentence]
    violations: list[Violation] = field(default_factory=list)

    @property
    def adherence(self) -> float:
        """Share of sentences with no sentence-level violation. The prompt asks for about 80%."""
        if not self.sentences:
            return 1.0
        bad = {v.sentence for v in self.violations if v.sentence >= 0}
        return 1 - len(bad) / len(self.sentences)

    def by_rule(self) -> dict[int, int]:
        out = {r: 0 for r in RULES}
        for v in self.violations:
            out[v.rule] += 1
        return out


def estimate_tokens(text: str) -> int:
    """About 4 characters per token. Use messages.count_tokens when you need the real number."""
    return round(len(text) / CHARS_PER_TOKEN) if text else 0


def count_words(text: str) -> int:
    """Whitespace-separated pieces that hold at least one letter or digit."""
    return sum(1 for w in text.split() if any(ch.isalnum() for ch in w))


def _kind(text: str) -> str:
    first = re.sub(r"[^a-z']", "", text.split()[0].lower()) if text.split() else ""
    if first in IMPERATIVES:
        return "procedural"
    if first == "if" and "," in text:
        after = text.split(",", 1)[1].split()
        if after and re.sub(r"[^a-z']", "", after[0].lower()) in IMPERATIVES:
            return "procedural"
    return "descriptive"


def split_sentences(text: str) -> list[Sentence]:
    """Split Markdown or plain text into sentences. Each list item counts as its own sentence (or more).

    A full stop ends a sentence only when a space and a capital letter, digit or quote follow it, so
    "2.5 mg" stays whole. The dots in ABBREVIATIONS ("e.g.", "Dr.") never end a sentence."""
    text = _CODE.sub(" ", text)
    out = []
    for line in text.splitlines():
        line = line.strip().lstrip("#").strip()
        if not line or line.startswith("|"):
            continue
        is_item = bool(_LIST_ITEM.match(line))
        line = _LIST_ITEM.sub("", line)
        line = _ABBREV.sub(lambda m: m.group(0).replace(".", _HELD_DOT), line)
        for part in _SPLIT.split(line):
            part = part.replace(_HELD_DOT, ".").strip()
            if count_words(part):
                out.append(Sentence(part, _kind(part), count_words(part), is_item))
    return out


def lint(text: str) -> Report:
    sentences = split_sentences(text)
    rep = Report(sentences)
    add = rep.violations.append
    for i, s in enumerate(sentences):
        low = s.text.lower()
        plain = _INLINE_CODE.sub(" ", s.text)
        limit = PROCEDURAL_LIMIT if s.kind == "procedural" else DESCRIPTIVE_LIMIT
        if s.words > limit:
            add(Violation(1, i, f"{s.words} words in a {s.kind} sentence (limit {limit})"))
        joins = _JOINERS.findall(plain)
        if len(joins) >= 2:
            add(Violation(2, i, f"{len(joins)} clauses joined in one sentence"))
        for m in _PASSIVE.finditer(plain):
            if m.group(1).lower() not in _NOT_PARTICIPLE:
                add(Violation(3, i, f"passive: \"{m.group(0)}\""))
        for w in re.findall(r"[A-Za-z]+ing\b", plain):
            if w.lower() not in _NOT_ING and w.lower() not in DOMAIN_ING and w.lower() not in SIMPLE_WORDS:
                add(Violation(4, i, f"-ing form: \"{w}\""))
        for word, simple in SIMPLE_WORDS.items():
            if re.search(rf"\b{re.escape(word)}\b", low):
                add(Violation(5, i, f"\"{word}\" -> \"{simple}\""))
        for phrase in FILLER:
            if re.search(rf"\b{re.escape(phrase)}\b", low):
                add(Violation(6, i, f"filler: \"{phrase}\""))
    run = longest = 0
    for s in sentences:
        run = run + 1 if s.kind == "procedural" and not s.list_item else 0
        longest = max(longest, run)
    if longest >= 3:
        add(Violation(7, -1, f"{longest} instructions in a row written as prose; use a numbered list"))
    return rep


def coverage(text: str, facts: dict[str, str]) -> dict[str, bool]:
    """Which required facts (name -> regular expression) the text still contains."""
    return {name: bool(re.search(pattern, text, re.I)) for name, pattern in facts.items()}
