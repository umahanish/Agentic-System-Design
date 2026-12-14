"""A clinical text rewriter agent, built as a small graph, with a meter on every model call.

    clinical protocol
          |
    1 triage (small fast model)        tags the clinical terms; Python flags the words STE does not allow
          |
    2 rewriter (frontier model)  <------------------------------+
          |                                                     |  fails a rule, retries left
    3 linter (Python, plus an optional small grammar model) ----+  (at most MAX_RETRIES = 2 retries)
          |  passes every rule                                  |
    4 audit (reasoning model)                                   |  no retries left: the circuit breaker opens
          |  meaning matches the source                         v
         END                          a changed meaning -> human_review -> END

1. triage     A small, fast model lists the terms the rewrite must keep exactly (drug names,
              trial phases, regulation numbers). Terms that are not in the source are dropped.
              Python flags the source words that STE does not allow, so the rewriter knows them.
2. rewriter   A larger model rewrites the text in Simplified Technical English (STE). Its system
              prompt is lab 8's STE rule plus a clinical addendum, long enough to be cached.
3. linter     Plain Python checks the draft: protected terms and numbers kept, no banned words in
              any form, no long sentences, active voice, and at least 80% STE adherence (lab 8's
              linter). An optional small model on your machine checks active voice as well.
4. retry      Errors go back to the rewriter, with its previous draft, at most MAX_RETRIES times.
5. audit      A reasoning model checks that the rewrite means the same as the source (dose, timing,
              conditions, warnings, rights). It runs only on drafts that passed the cheap linter.
6. human      When the retries run out (the circuit breaker), the audit finds a change in meaning,
              or a model refuses, a person reviews the text.

The code is in the six steps of the lab, in this order:

    STEP 1  model configuration: which model each node uses, and the settings that set TTFT and TPOT
    STEP 2  graph state and structured schemas: what the nodes share and the JSON the models return
    STEP 3  graph nodes: the models (offline, Claude, local) and the five node functions
    STEP 4  routing edges: where the graph goes after each node, with the circuit breaker
    STEP 5  compile the graph: LangGraph, or MiniGraph below with the same API
    STEP 6  test run: run documents through the graph and price the run under other plans

The graph runs on LangGraph when it is installed, or on MiniGraph below, which has the same
add_node / add_edge / add_conditional_edges / compile / invoke shape and needs only the
standard library. Several kinds of model plug into the same nodes:

    ScriptedModels  offline, no key: scripted drafts for the samples, simulated tokens and time
    ClaudeModels    the Claude API: Claude Haiku 5.5 for triage, Claude Sonnet 5.5 to rewrite,
                    Claude Opus 5.5 to audit
    LocalTriage     any OpenAI-compatible server on this machine (vLLM, llama.cpp, Ollama) for triage
    LocalGrammar    the same kind of server, for the linter's active-voice check

SAMPLE TEXT ONLY. This is a teaching lab. Its rewrites are not checked by a clinician or a
regulatory reviewer, and must not be used for real patient, trial or regulatory documents.
The audit checklist (prompts/clinical-audit-checklist.txt) is teaching material, not an FDA or
EMA standard operating procedure.
"""

from __future__ import annotations

import hashlib
import json
import operator
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Callable, Literal, TypedDict, get_type_hints

from . import costs, realpath, style

HERE = Path(__file__).resolve().parent
PROMPTS = HERE.parent.parent / "prompts"
SAMPLES = HERE.parent / "lab10" / "samples"


# ================================================================ STEP 1: model configuration (TTFT and TPOT)
#
# TTFT (time to first token) is set by the prompt the model must read before it writes: a short prompt,
# a cached prompt prefix and no thinking keep it low. TPOT (time per output token) is set by the model's
# size and the server: a small model writes each token faster. The total time of a call is about
# TTFT + output_tokens x TPOT, so the other way to save time is to ask for fewer output tokens:
# structured output (a short JSON answer), low effort, and a plain Python check where a model is not needed.

START, END = "__start__", "__end__"   # the same values as langgraph.graph.START and END
MAX_RETRIES = 2                        # rewrites after the first draft, before the circuit breaker opens
MAX_ATTEMPTS = 1 + MAX_RETRIES         # drafts per document: the first one and two retries
MIN_ADHERENCE = 0.8                    # the STE rule asks for about 80%, so the linter does too
MIN_CACHEABLE = 512                    # shortest prompt prefix that Claude Opus 5.5, Sonnet 5.5 and Haiku 5.5 cache
TRIAGE_MODEL = "claude-haiku-5-5"
REWRITE_MODEL = "claude-sonnet-5-5"
AUDIT_MODEL = "claude-opus-5-5"
LINTER = "python (no model)"
AUDIT_THINKING_SIM = 300               # thinking tokens the offline audit pretends to spend (they are billed as output)


@dataclass
class NodeConfig:
    node: str
    model: str
    effort: str                # output_config effort: fewer output tokens at "low"
    thinking: str              # thinking adds output tokens before the answer, so it adds to TTFT
    cached_prompt: bool        # a cached system prompt cuts TTFT and input cost on every later call
    output: str                # what the node writes: short structured output keeps the time down
    ttft_goal: str             # the architecture diagram's goal for this node
    tpot_goal: str
    why: str


NODE_CONFIG = [
    NodeConfig("triage", TRIAGE_MODEL, "low", "off", False, "JSON list of terms",
               "~60 ms on a local 8B model", "~5 ms",
               "a small fast model: short prompt, short answer, no thinking"),
    NodeConfig("rewriter", REWRITE_MODEL, "low", "adaptive (Sonnet 5.5 cannot turn it off)", True, "the draft",
               "~350 ms with the cached prompt", "~20 ms",
               "a frontier model for the hard part: rewriting without changing the meaning"),
    NodeConfig("linter", LINTER, "-", "-", False, "a list of errors",
               "< 50 ms in total", "-",
               "rules a program can check need no model: zero tokens, same answer every time"),
    NodeConfig("audit", AUDIT_MODEL, "medium", "adaptive (on)", True, "JSON pass or fail with findings",
               "seconds: thinking comes first", "~25 ms",
               "a reasoning model, only for drafts that passed the cheap linter"),
]


@dataclass
class Profile:
    ttft_s: float              # fixed time to first token
    prefill_s_per_token: float  # extra time per uncached input token
    decode_tok_s: float        # output tokens per second

    @property
    def tpot_s(self) -> float:
        return 1.0 / self.decode_tok_s


# Example timings for the simulation. They are not measurements: use the live path for real numbers.
PROFILES = {
    "claude-haiku-5-5": Profile(0.20, 0.00002, 180.0),
    "claude-sonnet-5-5": Profile(0.45, 0.00005, 70.0),
    "claude-opus-5-5": Profile(0.80, 0.00008, 45.0),
}


def local_slm_floor(prompt_tokens: int = 250, output_tokens: int = 40) -> list[dict]:
    """The roofline floor for the diagram's triage model, Llama 3.1 8B on one H100 (lab 2's model).
    A real server adds queueing, batching and network time on top of these numbers."""
    from . import hardware, models, roofline
    rows = []
    for dtype in ("bf16", "fp8"):
        r = roofline.single_request(models.get("llama-3.1-8b"), hardware.get("H100-SXM"),
                                    prompt_tokens, output_tokens, weight_dtype=dtype)
        rows.append({"weights": dtype, "ttft_ms": r["ttft_s"] * 1000, "tpot_ms": r["tpot_s"] * 1000,
                     "e2e_ms": r["e2e_s"] * 1000})
    return rows


# ================================================================ STEP 2: graph state and structured schemas

Status = Literal["pending", "passed_linter", "approved", "needs_revision", "needs_human_review"]


class State(TypedDict, total=False):
    doc_id: str
    raw_text: str
    clinical_terms: list[str]
    dropped_terms: list[str]
    flagged_words: list[str]   # source words STE does not allow, found by Python in the triage node
    draft: str
    errors: list[str]
    adherence: float
    attempts: int              # drafts written so far
    status: Status
    audit_passed: bool
    audit_findings: list[str]
    review_reason: str
    calls: Annotated[list[dict], operator.add]   # one entry per node visit; the reducer appends


# Clinical words with a simpler STE word. Lab 8's SIMPLE_WORDS are checked too.
# "efficacy" is not here on purpose: "effectiveness" means something else in a trial.
CLINICAL_SIMPLE_WORDS = {
    "administer": "give", "discontinue": "stop", "evaluate": "test", "assess": "check",
    "commence": "start", "initiate": "start", "terminate": "stop", "utilize": "use",
    "facilitate": "help", "prior to": "before", "subsequent to": "after", "in order to": "to",
    "approximately": "about", "demonstrate": "show", "obtain": "get",
}

TRIAGE_PROMPT = (
    "You read clinical and regulatory text. List the exact terms that a plain-language rewrite must "
    "keep unchanged: drug and device names, diseases, anatomy, trial phases, roles such as investigator, "
    "document names, and regulation numbers. Copy each term exactly as it appears in the text. "
    "Do not add terms that are not in the text. Do not list common words."
)
TRIAGE_SCHEMA = {
    "type": "object",
    "properties": {"preserved_terms": {"type": "array", "items": {"type": "string"}}},
    "required": ["preserved_terms"],
    "additionalProperties": False,
}
AUDIT_SCHEMA = {
    "type": "object",
    "properties": {"passed": {"type": "boolean"}, "findings": {"type": "array", "items": {"type": "string"}}},
    "required": ["passed", "findings"],
    "additionalProperties": False,
}
GRAMMAR_PROMPT = (
    "You check English grammar. List every sentence of the text that is in the passive voice, copied exactly. "
    "A sentence in the passive voice has a form of 'be' or 'get' and a past participle, such as 'was collected' "
    "or 'is to be given'. Do not list sentences in the active voice. "
    'Answer with JSON only: {"passive": ["sentence", ...]}'
)


def system_prompt() -> str:
    """The rewriter's system prompt: lab 8's STE rule, then the clinical addendum. Byte-stable, so it caches."""
    ste = (PROMPTS / "ste-system-prompt.txt").read_text(encoding="utf-8").strip()
    addendum = (PROMPTS / "clinical-ste-addendum.txt").read_text(encoding="utf-8").strip()
    return f"{ste}\n\n{addendum}\n"


def audit_prompt() -> str:
    """The audit's system prompt: the meaning checklist. Byte-stable and over 512 tokens, so it caches."""
    return (PROMPTS / "clinical-audit-checklist.txt").read_text(encoding="utf-8").strip() + "\n"


def user_prompt(raw_text: str, terms: list[str], previous: str = "", errors: list[str] | None = None,
                flagged: list[str] | None = None) -> str:
    """The changing part of the rewriter's prompt. It comes after the cached system prompt."""
    parts = ["PROTECTED TERMS: " + ("; ".join(terms) if terms else "(none)")]
    if flagged:
        parts.append("WORDS TO REPLACE: " + "; ".join(f"{w} -> {BANNED.get(w.lower(), '?')}" for w in flagged))
    parts += ["", "SOURCE TEXT:", raw_text.strip()]
    if errors:
        parts += ["", "PREVIOUS DRAFT:", previous.strip(), "",
                  "LINTER FEEDBACK (fix each problem in a new draft):"] + [f"- {e}" for e in errors]
    return "\n".join(parts)


def audit_user_prompt(raw_text: str, draft: str) -> str:
    return f"SOURCE TEXT:\n{raw_text.strip()}\n\nREWRITE:\n{draft.strip()}"


# The record every node adds to state["calls"]: the meter behind each table in step 6.

@dataclass
class Usage:
    input: int = 0             # uncached input tokens
    cache_write: int = 0
    cache_read: int = 0
    output: int = 0


def call_record(node: str, model: str, usage: Usage, latency_s: float, note: str = "",
                ttft_s: float | None = None, tpot_s: float | None = None) -> dict:
    """One node visit: tokens, seconds, US dollars. ttft_s and tpot_s are None where no model wrote tokens."""
    price_model = model if model in costs.API_PRICES else None
    usd = costs.api_cost(price_model, usage.input, usage.output, usage.cache_read, usage.cache_write) if price_model else 0.0
    return {"node": node, "model": model, "input": usage.input, "cache_write": usage.cache_write,
            "cache_read": usage.cache_read, "output": usage.output, "latency_s": latency_s, "usd": usd, "note": note,
            "ttft_s": ttft_s, "tpot_s": tpot_s}


class Refused(Exception):
    """The model declined the request (stop_reason "refusal"). A person reviews the text instead."""


# ================================================================ STEP 3: graph nodes
#
# 3a. The linter's checks (zero tokens)

def banned_forms(word: str) -> list[str]:
    """The forms of a banned word that the linter looks for. "assess" -> assess, assessed, assesses, assessing.
    A phrase such as "prior to" has one form."""
    if " " in word:
        return [word]
    if word.endswith("e"):
        forms = {word, word + "s", word + "d", word[:-1] + "ing"}
    elif word.endswith(("s", "x", "ch", "sh")):
        forms = {word, word + "es", word + "ed", word + "ing"}
    else:
        forms = {word, word + "s", word + "ed", word + "ing"}
    return sorted(forms)


def _banned_table() -> dict[str, str]:
    table = {}
    for word, simple in {**style.SIMPLE_WORDS, **CLINICAL_SIMPLE_WORDS}.items():
        for form in banned_forms(word):
            table.setdefault(form, simple)
    return table


BANNED = _banned_table()
_NUMBER = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)?(?![\w])")


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def grounded_terms(terms: list[str], source: str) -> list[str]:
    """Keep the terms that appear in the source text (case and spacing ignored), in order, without repeats.
    A model can list a term that is not in the text; the rewriter must not be told to keep it."""
    src, seen, out = _norm(source), set(), []
    for term in terms:
        key = _norm(term)
        if key and key in src and key not in seen:
            seen.add(key)
            out.append(term.strip())
    return out


def missing_terms(draft: str, terms: list[str]) -> list[str]:
    """Protected terms that the draft lost or changed (case and spacing ignored)."""
    text = _norm(draft)
    return [t for t in terms if _norm(t) not in text]


def _mask_terms(text: str, terms: list[str]) -> tuple[str, dict[str, str]]:
    """Replace each protected term with one placeholder word, so the style rules do not judge it.
    Returns the masked text and placeholder -> term, to put the terms back into messages."""
    names = {}
    for i, term in enumerate(sorted(terms, key=len, reverse=True)):
        name = "TERM" + chr(ord("A") + i % 26) * (1 + i // 26)
        pattern = r"\s+".join(re.escape(w) for w in term.split())
        text, n = re.subn(rf"(?<!\w){pattern}(?!\w)", name, text, flags=re.I)
        if n:
            names[name] = term
    return text, names


def _unmask(text: str, names: dict[str, str]) -> str:
    for name, term in names.items():
        text = text.replace(name, term)
    return text


def flag_words(text: str, terms: list[str]) -> list[str]:
    """The banned word forms in a text, outside the protected terms, in the order they appear.
    The triage node passes them to the rewriter as WORDS TO REPLACE. Plain Python: zero tokens."""
    low = _mask_terms(text, terms)[0].lower()
    found = []
    for form in BANNED:
        m = re.search(rf"\b{re.escape(form)}\b", low)
        if m:
            found.append((m.start(), form))
    return [form for _, form in sorted(found)]


@dataclass
class LintResult:
    errors: list[str]          # each one blocks approval
    adherence: float           # lab 8's share of sentences with no STE violation
    sentences: int

    @property
    def approved(self) -> bool:
        return not self.errors


def lint_draft(draft: str, source: str, terms: list[str], min_adherence: float = MIN_ADHERENCE) -> LintResult:
    """Check a draft without a model. Every error says what to fix, so it can go back to the rewriter."""
    errors = [f'missing protected term "{t}": copy it exactly' for t in missing_terms(draft, terms)]
    source_numbers = _NUMBER.findall(_mask_terms(source, terms)[0])   # numbers inside a term are checked above
    kept_numbers = set(_NUMBER.findall(draft))
    errors += [f'missing number "{n}" from the source' for n in dict.fromkeys(source_numbers) if n not in kept_numbers]
    masked, names = _mask_terms(draft, terms)
    low = masked.lower()
    for form, simple in BANNED.items():
        if re.search(rf"\b{re.escape(form)}\b", low):
            errors.append(f'banned word "{form}": use "{simple}"')
    report = style.lint(masked)
    for s in report.sentences:
        limit = style.PROCEDURAL_LIMIT if s.kind == "procedural" else style.DESCRIPTIVE_LIMIT
        if s.words > limit:
            errors.append(f'sentence has {s.words} words (limit {limit}), split it: "{_unmask(s.text, names)[:48]}..."')
    for v in report.violations:
        if v.rule == 3:                               # lab 8's passive-voice pattern, such as "was collected"
            errors.append(f"{_unmask(v.detail, names)}: write it in the active voice")
    if report.adherence < min_adherence:
        rules = sorted({style.RULES[v.rule] for v in report.violations if v.sentence >= 0})
        errors.append(f"STE adherence {report.adherence:.0%} is below {min_adherence:.0%} ({', '.join(rules)})")
    if not draft.strip():
        errors.append("the draft is empty")
    return LintResult(errors, report.adherence, len(report.sentences))


# 3b. The offline models (no key, no network)

class PromptCache:
    """A simulated prompt cache: the first call writes a prefix, later calls with the same prefix read it.
    Prefixes shorter than MIN_CACHEABLE tokens are never cached, as on the real API."""

    def __init__(self):
        self.seen: set[tuple[str, str]] = set()

    def usage(self, model: str, prefix: str, rest: str, output: str) -> Usage:
        p, r, o = style.estimate_tokens(prefix), style.estimate_tokens(rest), style.estimate_tokens(output)
        if p < MIN_CACHEABLE:
            return Usage(input=p + r, output=o)
        key = (model, hashlib.sha256(prefix.encode()).hexdigest())
        if key in self.seen:
            return Usage(input=r, cache_read=p, output=o)
        self.seen.add(key)
        return Usage(input=r, cache_write=p, output=o)


def simulated_latency(model: str, usage: Usage) -> float:
    prof = PROFILES[model]
    uncached = usage.input + usage.cache_write
    return prof.ttft_s + uncached * prof.prefill_s_per_token + usage.output / prof.decode_tok_s


def simulated_timing(model: str, usage: Usage, hidden_output: int = 0) -> tuple[float, float, float]:
    """(TTFT, TPOT, total seconds) for the simulation. hidden_output tokens, such as thinking, are written
    before the first visible token, so they count in TTFT."""
    prof = PROFILES[model]
    ttft = prof.ttft_s + (usage.input + usage.cache_write) * prof.prefill_s_per_token + hidden_output * prof.tpot_s
    return ttft, prof.tpot_s, simulated_latency(model, usage)


def _load_scripts() -> dict[str, dict]:
    path = SAMPLES / "scripts.json"
    if not path.is_file():
        return {}
    scripts = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for name, script in scripts.items():
        sample = SAMPLES / name
        if name.startswith("_"):
            continue
        if sample.is_file():
            out[_norm(sample.read_text(encoding="utf-8"))] = script
    return out


_LEXICON = re.compile(
    r"\b(?:clinical trials?|placebo|informed consent(?: form)?|adverse events?|serious adverse events?|"
    r"study drug|investigators?|protocol|case report form|healthy volunteers|vaccines?|dose|"
    r"Phase (?:I|II|III|IV)\b|Week \d+|Day \d+|Dr\. [A-Z][a-z]+|\d+ CFR [\d.]+\d)", re.I)


def rule_based_terms(text: str) -> list[str]:
    """Offline triage for text that has no script: a short list of known clinical patterns."""
    return grounded_terms([m.group(0) for m in _LEXICON.finditer(text)], text)


def rule_based_rewrite(text: str, terms: list[str]) -> str:
    """Offline stand-in for the rewriter: swap banned words and split joined clauses. It is crude on purpose;
    use the live path to see a real rewrite."""
    out = text.strip()
    for form, simple in sorted(BANNED.items(), key=lambda kv: -len(kv[0])):
        if not any(form in t.lower() for t in terms):
            out = re.sub(rf"\b{re.escape(form)}\b", simple, out, flags=re.I)
    out = re.sub(r";\s*|,\s+(?:and|but|which)\s+", ". ", out)
    return re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), out)


OFFLINE_AUDIT_FINDING = "offline mode cannot audit the meaning of new text: a person must check it (use --live)"


class ScriptedModels:
    """Offline models. For the sample texts they return scripted answers that show each path of the graph.
    For any other text they fall back to rule_based_terms and rule_based_rewrite, and the audit sends the
    text to a person. Tokens and time are simulated from the real prompt sizes, with a simulated prompt cache."""

    label = "offline (scripted models, simulated tokens and time)"

    def __init__(self, cache: PromptCache | None = None):
        self.cache = cache or PromptCache()
        self.scripts = _load_scripts()
        self.system = system_prompt()
        self.audit_system = audit_prompt()

    def _script(self, raw_text: str) -> dict | None:
        return self.scripts.get(_norm(raw_text))

    def triage(self, raw_text: str) -> tuple[list[str], dict]:
        script = self._script(raw_text)
        terms = script["triage"] if script else rule_based_terms(raw_text)
        answer = json.dumps({"preserved_terms": terms})
        usage = self.cache.usage(TRIAGE_MODEL, TRIAGE_PROMPT, raw_text, answer)
        ttft, tpot, total = simulated_timing(TRIAGE_MODEL, usage)
        return terms, call_record("triage", TRIAGE_MODEL, usage, total, ttft_s=ttft, tpot_s=tpot)

    def rewrite(self, raw_text: str, terms: list[str], previous: str, errors: list[str],
                flagged: list[str] | None = None) -> tuple[str, dict]:
        script = self._script(raw_text)
        if script:
            drafts = script["drafts"]
            # The next scripted draft after the one the graph sent back (the first one on the first call).
            attempt = drafts.index(previous) + 1 if previous in drafts else 0
            draft = drafts[min(attempt, len(drafts) - 1)]
            if draft == "REFUSE":
                raise Refused("scripted refusal")
        else:
            draft = rule_based_rewrite(raw_text, terms)
        usage = self.cache.usage(REWRITE_MODEL, self.system, user_prompt(raw_text, terms, previous, errors, flagged), draft)
        ttft, tpot, total = simulated_timing(REWRITE_MODEL, usage)
        return draft, call_record("rewriter", REWRITE_MODEL, usage, total, ttft_s=ttft, tpot_s=tpot)

    def audit(self, raw_text: str, draft: str) -> tuple[bool, list[str], dict]:
        script = self._script(raw_text)
        if script:
            verdict = script.get("audit", {"passed": True, "findings": []})
        else:
            verdict = {"passed": False, "findings": [OFFLINE_AUDIT_FINDING]}
        usage = self.cache.usage(AUDIT_MODEL, self.audit_system, audit_user_prompt(raw_text, draft), json.dumps(verdict))
        usage.output += AUDIT_THINKING_SIM
        ttft, tpot, total = simulated_timing(AUDIT_MODEL, usage, hidden_output=AUDIT_THINKING_SIM)
        return verdict["passed"], list(verdict["findings"]), call_record("audit", AUDIT_MODEL, usage, total,
                                                                         ttft_s=ttft, tpot_s=tpot)


# 3c. The Claude API

def _usage(msg) -> Usage:
    u = msg.usage
    return Usage(u.input_tokens, getattr(u, "cache_creation_input_tokens", 0) or 0,
                 getattr(u, "cache_read_input_tokens", 0) or 0, u.output_tokens)


def _text(msg) -> str:
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()


def _stream(api, **kwargs) -> tuple[object, float, float, float]:
    """Stream one request and time it. Returns (message, TTFT, TPOT, total seconds).
    TTFT is the time to the first text token; TPOT spreads the rest of the time over the other visible tokens.
    With thinking on and hidden (the default), the thinking time is inside TTFT. usage.output_tokens also counts
    the thinking tokens, so when the answer has thinking blocks the visible tokens are estimated from its text."""
    t0 = time.perf_counter()
    first = None
    with api.stream(**kwargs) as stream:
        for event in stream:
            if first is None and getattr(event, "type", "") == "content_block_delta" \
                    and getattr(getattr(event, "delta", None), "type", "") == "text_delta":
                first = time.perf_counter()
        msg = stream.get_final_message()
    end = time.perf_counter()
    out = msg.usage.output_tokens
    blocks = getattr(msg, "content", None) or []
    if any(getattr(b, "type", "") == "thinking" for b in blocks):
        out = style.estimate_tokens("".join(getattr(b, "text", "") for b in blocks if getattr(b, "type", "") == "text"))
    tpot = (end - first) / (out - 1) if first is not None and out > 1 else 0.0
    return msg, (first if first is not None else end) - t0, tpot, end - t0


class ClaudeModels:
    """Claude Haiku 5.5 for triage, Claude Sonnet 5.5 for the rewrite, Claude Opus 5.5 for the audit.
    Needs `pip install anthropic` and credentials (`ant auth login`, or ANTHROPIC_API_KEY).
    Every call streams, so each node's TTFT and TPOT are measured. Clients are made here, not at import time."""

    label = "live (Claude API)"
    FALLBACK = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}   # retry on another model if declined

    def __init__(self, client=None, triage_model: str = TRIAGE_MODEL, rewrite_model: str = REWRITE_MODEL,
                 audit_model: str = AUDIT_MODEL):
        if client is None:  # pragma: no cover - needs the package and credentials
            try:
                import anthropic
            except ImportError as e:
                raise SystemExit("pip install anthropic   (then: ant auth login   # or set ANTHROPIC_API_KEY)") from e
            client = anthropic.Anthropic()
        self.client, self.triage_model, self.rewrite_model = client, triage_model, rewrite_model
        self.audit_model = audit_model
        self.system = system_prompt()
        self.audit_system = audit_prompt()

    def _priced(self, msg, default: str) -> str:
        return msg.model if getattr(msg, "model", None) in costs.API_PRICES else default

    def triage(self, raw_text: str) -> tuple[list[str], dict]:
        msg, ttft, tpot, total = _stream(
            self.client.messages,
            model=self.triage_model, max_tokens=1024,
            thinking={"type": "disabled"},                       # a list of terms needs no thinking: lower TTFT
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": TRIAGE_SCHEMA}},
            system=TRIAGE_PROMPT,                                # about 100 tokens: too short to cache
            messages=[{"role": "user", "content": raw_text}],
        )
        if msg.stop_reason == "refusal":
            raise Refused("triage model declined the request")
        terms = json.loads(_text(msg))["preserved_terms"]
        return terms, call_record("triage", self._priced(msg, self.triage_model), _usage(msg), total,
                                  ttft_s=ttft, tpot_s=tpot)

    def rewrite(self, raw_text: str, terms: list[str], previous: str, errors: list[str],
                flagged: list[str] | None = None) -> tuple[str, dict]:
        msg, ttft, tpot, total = _stream(
            self.client.beta.messages,
            model=self.rewrite_model, max_tokens=2000, **self.FALLBACK,
            output_config={"effort": "low"},
            system=[{"type": "text", "text": self.system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user_prompt(raw_text, terms, previous, errors, flagged)}],
        )
        if msg.stop_reason == "refusal":
            raise Refused("rewriter model declined the request")
        return _text(msg), call_record("rewriter", self._priced(msg, self.rewrite_model), _usage(msg), total,
                                       ttft_s=ttft, tpot_s=tpot)

    def audit(self, raw_text: str, draft: str) -> tuple[bool, list[str], dict]:
        msg, ttft, tpot, total = _stream(
            self.client.beta.messages,
            model=self.audit_model, max_tokens=8000, **self.FALLBACK,
            thinking={"type": "adaptive"},                       # the audit is the step that needs reasoning
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": AUDIT_SCHEMA}},
            system=[{"type": "text", "text": self.audit_system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": audit_user_prompt(raw_text, draft)}],
        )
        if msg.stop_reason == "refusal":
            raise Refused("audit model declined the request")
        verdict = json.loads(_text(msg))
        return bool(verdict["passed"]), [str(f) for f in verdict["findings"]], call_record(
            "audit", self._priced(msg, self.audit_model), _usage(msg), total, ttft_s=ttft, tpot_s=tpot)


# 3d. A small model on your own machine

def _first_json_object(text: str) -> dict:
    text = re.sub(r"^```(?:json)?", "", text.strip(), flags=re.M)    # an opening code fence
    text = re.sub(r"```$", "", text, flags=re.M).strip()               # a closing code fence
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError(f"no JSON object in the model's answer: {text[:80]!r}")
    return json.loads(text[start:end + 1])


def _read_sse(resp) -> tuple[dict, float | None]:
    """Read a streamed /chat/completions answer. Returns the same shape as a plain answer, and the time of
    the first content chunk."""
    first, pieces, usage = None, [], {}
    for raw in resp:
        line = raw.decode("utf-8", "replace").strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        try:
            chunk = json.loads(data)
        except json.JSONDecodeError:
            continue
        usage = chunk.get("usage") or usage
        choices = chunk.get("choices") or [{}]
        text = (choices[0].get("delta") or {}).get("content")
        if text:
            first = first or time.perf_counter()
            pieces.append(text)
    return {"choices": [{"message": {"content": "".join(pieces)}}], "usage": usage}, first


class LocalChat:
    """A chat call to an OpenAI-compatible server on this machine, such as vLLM, llama.cpp or Ollama.
    The URL must be localhost; forward a remote port with ssh -L. Token cost is $0 here: you pay for the GPU.
    It asks for a streamed answer, to time the first token; a server that answers in one piece works too."""

    def __init__(self, url: str, model: str, timeout: float = 60):
        self.url, self.model, self.timeout = realpath.local_endpoint(url), model, timeout   # .../chat/completions
        self.first_token_at: float | None = None

    def _post(self, body: dict) -> dict:
        req = urllib.request.Request(self.url, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:  # noqa: S310 - local_endpoint allows localhost only
            if "text/event-stream" in (r.headers.get("Content-Type") or ""):
                data, self.first_token_at = _read_sse(r)
                return data
            self.first_token_at = None
            return json.loads(r.read())

    def _chat(self, system: str, user: str, max_tokens: int) -> tuple[dict, float]:
        body = {"model": self.model, "temperature": 0, "stream": True, "stream_options": {"include_usage": True},
                "max_tokens": max_tokens, "messages": [{"role": "system", "content": system},
                                                       {"role": "user", "content": user}],
                "response_format": {"type": "json_object"}}
        t0 = time.perf_counter()
        try:
            data = self._post(body)
        except urllib.error.HTTPError as e:
            e.close()
            if e.code != 400:
                raise
            body.pop("response_format")              # some servers do not support JSON mode
            data = self._post(body)
        return data, t0

    def _record(self, node: str, data: dict, t0: float, note: str = "") -> dict:
        end = time.perf_counter()
        usage = data.get("usage") or {}
        out = usage.get("completion_tokens", 0)
        first = self.first_token_at
        ttft = (first or end) - t0
        tpot = (end - first) / (out - 1) if first and out > 1 else None
        return call_record(node, f"local:{self.model}", Usage(input=usage.get("prompt_tokens", 0), output=out),
                           end - t0, note, ttft_s=ttft, tpot_s=tpot)


class LocalTriage(LocalChat):
    """Triage on a small model on this machine: the diagram's "fast SLM" for node 1."""

    def triage(self, raw_text: str) -> tuple[list[str], dict]:
        data, t0 = self._chat(TRIAGE_PROMPT + ' Answer with JSON only: {"preserved_terms": [...]}', raw_text, 400)
        terms = _first_json_object(data["choices"][0]["message"]["content"]).get("preserved_terms", [])
        rec = self._record("triage", data, t0)
        return [str(t) for t in terms if isinstance(t, (str, int, float))], rec


class LocalGrammar(LocalChat):
    """The linter's optional active-voice check on a small model on this machine (3B to 8B is enough).
    It catches passive sentences that lab 8's pattern misses, such as "the dose is to be lowered"."""

    def check(self, draft: str) -> tuple[list[str], dict]:
        data, t0 = self._chat(GRAMMAR_PROMPT, draft, 300)
        found = _first_json_object(data["choices"][0]["message"]["content"]).get("passive", [])
        sentences = [str(s) for s in found if isinstance(s, str) and s.strip()]
        return sentences, self._record("linter", data, t0)


class Models:
    """The models the graph uses. Mix them: local triage, Claude rewrite, Claude audit.
    auditor=None leaves the audit node out; grammar=None leaves the active-voice check to Python alone."""

    def __init__(self, triage, rewriter, auditor=None, grammar=None):
        self.triage_model, self.rewriter_model = triage, rewriter
        self.auditor, self.grammar = auditor, grammar

    @property
    def label(self) -> str:
        return getattr(self.rewriter_model, "label", type(self.rewriter_model).__name__)


# 3e. The node functions

def _triage_node(models: Models, state: dict) -> dict:
    try:
        terms, rec = models.triage_model.triage(state["raw_text"])
    except Refused as e:
        return {"status": "needs_human_review", "review_reason": str(e), "clinical_terms": [], "attempts": 0,
                "calls": [call_record("triage", TRIAGE_MODEL, Usage(), 0.0, "refused")]}
    kept = grounded_terms(terms, state["raw_text"])
    dropped = [t for t in terms if t.strip() not in kept]
    flagged = flag_words(state["raw_text"], kept)
    rec["note"] = f"{len(kept)} terms kept" + (f", {len(flagged)} to replace" if flagged else "") \
        + (f", dropped (not in source): {'; '.join(dropped)}" if dropped else "")
    return {"clinical_terms": kept, "dropped_terms": dropped, "flagged_words": flagged, "attempts": 0,
            "status": "pending", "calls": [rec]}


def _rewriter_node(models: Models, state: dict) -> dict:
    attempt = state.get("attempts", 0)
    try:
        draft, rec = models.rewriter_model.rewrite(state["raw_text"], state.get("clinical_terms", []),
                                                   state.get("draft", ""), state.get("errors", []),
                                                   state.get("flagged_words", []))
    except Refused as e:
        return {"status": "needs_human_review", "review_reason": str(e), "attempts": attempt + 1,
                "calls": [call_record("rewriter", REWRITE_MODEL, Usage(), 0.0, "refused")]}
    rec["note"] = f"draft {attempt + 1}" + (f" (retry {attempt} of {MAX_RETRIES}) with linter feedback"
                                            if state.get("errors") else "")
    rec["attempt"] = attempt + 1
    return {"draft": draft, "attempts": attempt + 1, "status": "pending", "calls": [rec]}


def _grammar_errors(models: Models, draft: str, errors: list[str]) -> tuple[list[str], list[dict]]:
    """The optional small model, for active voice only. Returns the errors it adds and its meter record."""
    if models.grammar is None:
        return [], []
    passive, grammar_rec = models.grammar.check(draft)
    grammar_rec["note"] = f"grammar model: {len(passive)} passive sentence(s)"
    known = " ".join(errors)
    added = [f'passive voice: "{s[:60]}": write it in the active voice' for s in passive if f'"{s[:60]}"' not in known]
    return added, [grammar_rec]


def _linter_node(models: Models, audit: bool, state: dict) -> dict:
    t0 = time.perf_counter()
    draft = state.get("draft", "")
    result = lint_draft(draft, state["raw_text"], state.get("clinical_terms", []))
    added, calls = _grammar_errors(models, draft, result.errors)
    result.errors += added
    passed = "passed_linter" if audit else "approved"
    status = passed if result.approved else "needs_revision"
    note = f"passed, adherence {result.adherence:.0%}" if result.approved else \
        f"{len(result.errors)} errors: " + "; ".join(result.errors)
    rec = call_record("linter", LINTER, Usage(), time.perf_counter() - t0, note)
    # What an LLM judge would read besides its instructions: the draft, the source and the terms.
    rec["judge_tokens"] = style.estimate_tokens(draft + state["raw_text"] + "; ".join(state.get("clinical_terms", [])))
    return {"errors": result.errors, "adherence": result.adherence, "status": status, "calls": [rec] + calls}


def _audit_node(models: Models, state: dict) -> dict:
    try:
        passed, findings, rec = models.auditor.audit(state["raw_text"], state.get("draft", ""))
    except Refused as e:
        return {"status": "needs_human_review", "review_reason": str(e), "audit_passed": False,
                "calls": [call_record("audit", AUDIT_MODEL, Usage(), 0.0, "refused")]}
    rec["note"] = "passed: the rewrite means the same as the source" if passed else \
        f"{len(findings)} finding(s): " + "; ".join(findings)
    out = {"audit_passed": passed, "audit_findings": findings, "calls": [rec],
           "status": "approved" if passed else "needs_human_review"}
    if not passed:
        out["review_reason"] = f"the audit found {len(findings)} change(s) in meaning"
    return out


def _human_review_node(state: dict) -> dict:
    n, e = state.get("attempts", 0), len(state.get("errors", []))
    reason = state.get("review_reason") or \
        f"{n} draft{'s' * (n != 1)}, still {e} error{'s' * (e != 1)}"
    rec = call_record("human_review", "a person", Usage(), 0.0, reason)
    return {"status": "needs_human_review", "review_reason": reason, "calls": [rec]}


def make_nodes(models: Models, audit: bool = False) -> dict[str, Callable[[dict], dict]]:
    """Each node returns only the keys it changes. The graph merges them, and appends to `calls`.
    audit=True: a draft that passes the linter is "passed_linter" and goes on to the audit node."""

    def triage(state: dict) -> dict:
        return _triage_node(models, state)

    def rewriter(state: dict) -> dict:
        return _rewriter_node(models, state)

    def linter(state: dict) -> dict:
        return _linter_node(models, audit, state)

    def audit_node(state: dict) -> dict:
        return _audit_node(models, state)

    nodes = {"triage": triage, "rewriter": rewriter, "linter": linter}
    if audit:
        nodes["audit"] = audit_node
    nodes["human_review"] = _human_review_node
    return nodes


# ================================================================ STEP 4: routing edges (circuit breaker logic)

def route_after_triage(state: dict) -> str:
    return "human_review" if state.get("status") == "needs_human_review" else "rewriter"


def route_after_rewriter(state: dict) -> str:
    return "human_review" if state.get("status") == "needs_human_review" else "linter"


def route_after_linter(state: dict, max_attempts: int = MAX_ATTEMPTS) -> str:
    """The circuit breaker. Passed the linter -> audit (or END when the graph has no audit node).
    Failed with retries left -> rewriter. Failed with no retries left (attempts >= max_attempts):
    the breaker opens -> human_review, so a model that keeps failing cannot loop and spend forever."""
    status = state.get("status")
    if status == "approved":
        return END
    if status == "passed_linter":
        return "audit"
    if state.get("attempts", 0) >= max_attempts:
        return "human_review"
    return "rewriter"


def route_after_audit(state: dict) -> str:
    """The audit is the last gate: the same meaning -> END; a change in meaning -> a person. No retry here:
    a rewriter that changed the meaning once needs a person to look, not another try."""
    return END if state.get("status") == "approved" else "human_review"


def edges(audit: bool, max_attempts: int = MAX_ATTEMPTS) -> list[tuple[str, str, str]]:
    """The wiring as (from, when, to) rows, for the step 4 and step 5 tables."""
    rows = [(START, "always", "triage"),
            ("triage", "the model refused", "human_review"), ("triage", "otherwise", "rewriter"),
            ("rewriter", "the model refused", "human_review"), ("rewriter", "otherwise", "linter"),
            ("linter", "passed every rule", "audit" if audit else END),
            ("linter", f"failed, fewer than {max_attempts} drafts", "rewriter"),
            ("linter", f"failed, {max_attempts} drafts written (breaker open)", "human_review")]
    if audit:
        rows += [("audit", "same meaning", END), ("audit", "changed meaning or refused", "human_review")]
    return rows + [("human_review", "always", END)]


# ================================================================ STEP 5: compile the graph

class MiniGraph:
    """The part of LangGraph's StateGraph this lab uses, in plain Python.
    Keys annotated with a reducer (Annotated[list, operator.add]) are merged with it; other keys are replaced."""

    def __init__(self, schema: type):
        hints = get_type_hints(schema, include_extras=True)
        self.reducers = {k: h.__metadata__[0] for k, h in hints.items() if getattr(h, "__metadata__", None)}
        self.nodes: dict[str, Callable] = {}
        self.edges: dict[str, Callable[[dict], str]] = {}

    def add_node(self, name: str, fn: Callable[[dict], dict]) -> None:
        self.nodes[name] = fn

    def add_edge(self, src: str, dst: str) -> None:
        self.edges[src] = lambda _state: dst

    def add_conditional_edges(self, src: str, router: Callable[[dict], str], path_map: dict[str, str]) -> None:
        self.edges[src] = lambda state: path_map[router(state)]

    def compile(self) -> MiniGraph:
        missing = [n for n in self.nodes if n not in self.edges]
        if START not in self.edges or missing:
            raise ValueError(f"every node needs an outgoing edge; missing: {missing or [START]}")
        return self

    def invoke(self, state: dict, config: dict | None = None) -> dict:
        limit = (config or {}).get("recursion_limit", 25)
        state, node, steps = dict(state), self.edges[START](state), 0
        while node != END:
            steps += 1
            if steps > limit:
                raise RecursionError(f"graph ran {limit} steps without reaching END")
            for key, value in self.nodes[node](state).items():
                state[key] = self.reducers[key](state.get(key, []), value) if key in self.reducers else value
            node = self.edges[node](state)
        return state


def langgraph_available() -> bool:
    try:
        import langgraph.graph  # noqa: F401
    except ImportError:
        return False
    return True


def build_graph(models: Models, engine: str = "auto", max_attempts: int = MAX_ATTEMPTS, audit: bool | None = None):
    """Wire the nodes. engine: "langgraph", "mini" or "auto" (LangGraph if it is installed).
    audit: add the audit node after the linter; None means "if models has an auditor"."""
    if audit is None:
        audit = models.auditor is not None
    if engine == "auto":
        engine = "langgraph" if langgraph_available() else "mini"
    if engine == "langgraph":
        from langgraph.graph import END as LG_END, START as LG_START, StateGraph
        assert (LG_START, LG_END) == (START, END)
        graph = StateGraph(State)
    else:
        graph = MiniGraph(State)
    nodes = make_nodes(models, audit)
    for name, fn in nodes.items():
        graph.add_node(name, fn)
    graph.add_edge(START, "triage")
    graph.add_conditional_edges("triage", route_after_triage, {"rewriter": "rewriter", "human_review": "human_review"})
    graph.add_conditional_edges("rewriter", route_after_rewriter, {"linter": "linter", "human_review": "human_review"})
    after_linter = {"rewriter": "rewriter", "human_review": "human_review", END: END}
    if audit:
        after_linter["audit"] = "audit"
        graph.add_conditional_edges("audit", route_after_audit, {END: END, "human_review": "human_review"})
    graph.add_conditional_edges("linter", lambda s: route_after_linter(s, max_attempts), after_linter)
    graph.add_edge("human_review", END)
    app = graph.compile()
    app.engine = engine
    app.node_names = list(nodes)
    app.wiring = edges(audit, max_attempts)
    return app


# ================================================================ STEP 6: test run

def run(app, doc_id: str, raw_text: str) -> dict:
    return app.invoke({"doc_id": doc_id, "raw_text": raw_text, "calls": []}, {"recursion_limit": 25})


def path(state: dict) -> str:
    """The route one document took, such as: triage -> rewriter -> linter -> rewriter (retry 1) -> linter -> END."""
    steps = []
    for c in state["calls"]:
        if c["node"] == "linter" and c["model"] != LINTER:
            continue                                  # the grammar model runs inside the linter node
        label = c["node"]
        if c["node"] == "rewriter" and c.get("attempt", 1) > 1:
            label += f" (retry {c['attempt'] - 1})"
        steps.append(label)
    return " -> ".join(steps + ([] if steps and steps[-1] == "human_review" else [END.strip("_").upper()]))


def totals(calls: list[dict]) -> dict:
    keys = ("input", "cache_write", "cache_read", "output", "latency_s", "usd")
    return {k: sum(c[k] for c in calls) for k in keys}


def naive_split(text: str) -> list[str]:
    """The original code's splitter: every full stop ends a sentence, even in "2.5 mg" and "Dr. Patel"."""
    return [p for p in re.split(r"[.!?]+", text) if p.strip()]


JUDGE_OUTPUT = 120   # output tokens for a pass/fail verdict with reasons, if a model did the linter's job


def _plan_usage(c: dict, prefix: int, judge_written: bool, cache: bool) -> Usage:
    """One call's tokens under a plan. An LLM judge in the linter's place reads the cached prompt, then the draft."""
    if c["node"] == "linter":
        write = 0 if judge_written else prefix
        u = Usage(c["judge_tokens"], write, prefix - write, JUDGE_OUTPUT)
    else:
        u = Usage(c["input"], c["cache_write"], c["cache_read"], c["output"])
    if not cache or u.cache_write + u.cache_read < MIN_CACHEABLE:
        u = Usage(u.input + u.cache_write + u.cache_read, 0, 0, u.output)
    return u


def what_if(calls: list[dict], cache: bool = True, triage_model: str = TRIAGE_MODEL,
            rewrite_model: str = REWRITE_MODEL, judge_model: str | None = None,
            audit_model: str | None = AUDIT_MODEL) -> dict:
    """Price the same token counts under another plan. Seconds use the simulated PROFILES.
    judge_model: replace the Python linter with a model that reads the rewriter's system prompt.
    audit_model: the model for the audit node's calls; None prices a graph without the audit."""
    prefix = style.estimate_tokens(system_prompt())
    models = {"triage": triage_model, "rewriter": rewrite_model, "linter": judge_model, "audit": audit_model}
    usd = seconds = 0.0
    judge_written = False
    for c in calls:
        model = models.get(c["node"])
        if not model or c["note"] == "refused" or (c["node"] == "linter" and c["model"] != LINTER):
            continue                                  # the Python linter, human review, a refused call, a local model
        u = _plan_usage(c, prefix, judge_written, cache)
        judge_written = judge_written or c["node"] == "linter"
        usd += costs.api_cost(model, u.input, u.output, u.cache_read, u.cache_write)
        seconds += simulated_latency(model, u) if model in PROFILES else 0.0
    return {"usd": usd, "seconds": seconds}
