"""Exercise for lab 1 (stage 1, requirements): find the requirements that nobody can test.

A requirement is only useful if a tester can say pass or fail. "The agent shall be fast" can't be
tested. "The agent shall answer 95% of balance questions within 2 s" can. These functions are the
start of a requirements linter you can run on every pull request that touches requirements.md.
"""

from __future__ import annotations

import re

VAGUE_WORDS = (
    "fast", "quick", "quickly", "secure", "scalable", "robust", "user-friendly", "easy", "seamless",
    "efficient", "reliable", "flexible", "intuitive", "appropriate", "adequate", "as needed",
    "as soon as possible", "etc", "and/or", "best", "state of the art", "minimal",
)

NOT_EARS = "not EARS"

# A number followed by a unit a tester can measure.
UNITS = r"(ms|s|sec|seconds|minutes|min|hours|h|%|percent|rps|requests|users|customers|tokens|usd|\$|days|gb|mb)"
MEASURE = re.compile(r"(\$\s?\d[\d,.]*|\d[\d,.]*\s*" + UNITS + r"\b|\d[\d,.]*" + UNITS + ")", re.I)


def vague_words(text: str) -> list[str]:
    """Every word or phrase from VAGUE_WORDS that appears in `text` as a whole word, lower case,
    sorted, each listed once. "Fast" and "fast." both count; "breakfast" does not."""
    raise NotImplementedError("TODO: write vague_words()")


def is_measurable(text: str) -> bool:
    """True if the text holds at least one number with a unit (2 s, 99.9%, 300 ms, $0.01, 500 rps)."""
    raise NotImplementedError("TODO: write is_measurable()")


def ears_pattern(text: str) -> str:
    """Name the EARS pattern (Easy Approach to Requirements Syntax, Mavin et al., 2009) that a
    requirement follows, by its opening words:

    "While ..."            -> "state-driven"
    "When ..."             -> "event-driven"
    "Where ..."            -> "optional feature"
    "If ... then ..."      -> "unwanted behaviour"
    "The <system> shall"   -> "ubiquitous"
    anything else          -> "not EARS"

    Every EARS requirement also contains the word "shall"; without it, return "not EARS".
    """
    raise NotImplementedError("TODO: write ears_pattern()")


def lint(text: str, kind: str) -> list[str]:
    """Problems with one requirement. `kind` is "functional" or "non-functional".

    - one "vague: <word>" line for each vague word, in sorted order
    - "not EARS" if ears_pattern() says so
    - for non-functional requirements only: "not measurable" if is_measurable() is False
    An empty list means the requirement passes.
    """
    raise NotImplementedError("TODO: write lint()")
