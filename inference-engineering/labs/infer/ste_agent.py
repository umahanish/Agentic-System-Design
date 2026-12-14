"""A clinical text rewriter agent, built as a small graph, with a meter on every model call.

    triage (small model) -> rewriter (large model) -> linter (Python, zero tokens)
                                ^                         |
                                |   errors, drafts left   |   approved -> END
                                +-------------------------+   no drafts left -> human_review -> END

1. triage     A small, fast model lists the terms the rewrite must keep exactly (drug names,
              trial phases, regulation numbers). Terms that are not in the source are dropped.
2. rewriter   A larger model rewrites the text in Simplified Technical English (STE). Its system
              prompt is lab 8's STE rule plus a clinical addendum, long enough to be cached.
3. linter     Plain Python checks the draft: protected terms and numbers kept, no banned words in
              any form, no long sentences, and at least 80% STE adherence (lab 8's linter).
4. retry      Errors go back to the rewriter, with its previous draft, at most MAX_ATTEMPTS drafts.
5. human      When the drafts run out, or the model refuses, a person reviews the text.

The graph runs on LangGraph when it is installed, or on MiniGraph below, which has the same
add_node / add_edge / add_conditional_edges / compile / invoke shape and needs only the
standard library. Three kinds of model plug into the same nodes:

    ScriptedModels  offline, no key: scripted drafts for the samples, simulated tokens and time
    ClaudeModels    the Claude API: Claude Haiku 5.5 for triage, Claude Sonnet 5.5 to rewrite
    LocalTriage     any OpenAI-compatible server on this machine (vLLM, llama.cpp, Ollama) for triage

SAMPLE TEXT ONLY. This is a teaching lab. Its rewrites are not checked by a clinician or a
regulatory reviewer, and must not be used for real patient, trial or regulatory documents.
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

START, END = "__start__", "__end__"   # the same values as langgraph.graph.START and END
MAX_ATTEMPTS = 3                       # drafts per document: the first one and two retries
MIN_ADHERENCE = 0.8                    # the STE rule asks for about 80%, so the linter does too
MIN_CACHEABLE = 512                    # shortest prompt prefix that Claude Sonnet 5.5 and Haiku 5.5 cache
TRIAGE_MODEL = "claude-haiku-5-5"
REWRITE_MODEL = "claude-sonnet-5-5"
LINTER = "python (no model)"

Status = Literal["pending", "approved", "needs_revision", "needs_human_review"]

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


def system_prompt() -> str:
    """The rewriter's system prompt: lab 8's STE rule, then the clinical addendum. Byte-stable, so it caches."""
    ste = (PROMPTS / "ste-system-prompt.txt").read_text(encoding="utf-8").strip()
    addendum = (PROMPTS / "clinical-ste-addendum.txt").read_text(encoding="utf-8").strip()
    return f"{ste}\n\n{addendum}\n"


def user_prompt(raw_text: str, terms: list[str], previous: str = "", errors: list[str] | None = None) -> str:
    """The changing part of the rewriter's prompt. It comes after the cached system prompt."""
    parts = ["PROTECTED TERMS: " + ("; ".join(terms) if terms else "(none)"), "", "SOURCE TEXT:", raw_text.strip()]
    if errors:
        parts += ["", "PREVIOUS DRAFT:", previous.strip(), "",
                  "LINTER FEEDBACK (fix each problem in a new draft):"] + [f"- {e}" for e in errors]
    return "\n".join(parts)


# ---------------------------------------------------------------- the linter (zero tokens)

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
    if report.adherence < min_adherence:
        rules = sorted({style.RULES[v.rule] for v in report.violations if v.sentence >= 0})
        errors.append(f"STE adherence {report.adherence:.0%} is below {min_adherence:.0%} ({', '.join(rules)})")
    if not draft.strip():
        errors.append("the draft is empty")
    return LintResult(errors, report.adherence, len(report.sentences))


# ---------------------------------------------------------------- state and routing

class State(TypedDict, total=False):
    doc_id: str
    raw_text: str
    clinical_terms: list[str]
    dropped_terms: list[str]
    draft: str
    errors: list[str]
    adherence: float
    attempts: int              # drafts written so far
    status: Status
    review_reason: str
    calls: Annotated[list[dict], operator.add]   # one entry per node visit; the reducer appends


def route_after_rewriter(state: dict) -> str:
    return "human_review" if state.get("status") == "needs_human_review" else "linter"


def route_after_linter(state: dict, max_attempts: int = MAX_ATTEMPTS) -> str:
    """Approved -> END. Not approved with drafts left -> rewriter. No drafts left -> human_review."""
    if state.get("status") == "approved":
        return END
    if state.get("attempts", 0) >= max_attempts:
        return "human_review"
    return "rewriter"


# ---------------------------------------------------------------- metering

@dataclass
class Usage:
    input: int = 0             # uncached input tokens
    cache_write: int = 0
    cache_read: int = 0
    output: int = 0


def call_record(node: str, model: str, usage: Usage, latency_s: float, note: str = "") -> dict:
    price_model = model if model in costs.API_PRICES else None
    usd = costs.api_cost(price_model, usage.input, usage.output, usage.cache_read, usage.cache_write) if price_model else 0.0
    return {"node": node, "model": model, "input": usage.input, "cache_write": usage.cache_write,
            "cache_read": usage.cache_read, "output": usage.output, "latency_s": latency_s, "usd": usd, "note": note}


class Refused(Exception):
    """The model declined the request (stop_reason "refusal"). A person reviews the text instead."""


# ---------------------------------------------------------------- offline models (no key, no network)

@dataclass
class Profile:
    ttft_s: float              # fixed time to first token
    prefill_s_per_token: float  # extra time per uncached input token
    decode_tok_s: float        # output tokens per second


# Example timings for the simulation. They are not measurements: use the live path for real numbers.
PROFILES = {
    "claude-haiku-5-5": Profile(0.20, 0.00002, 180.0),
    "claude-sonnet-5-5": Profile(0.45, 0.00005, 70.0),
}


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


class ScriptedModels:
    """Offline models. For the sample texts they return scripted answers that show each path of the graph.
    For any other text they fall back to rule_based_terms and rule_based_rewrite. Tokens and time are
    simulated from the real prompt sizes, with a simulated prompt cache."""

    label = "offline (scripted models, simulated tokens and time)"

    def __init__(self, cache: PromptCache | None = None):
        self.cache = cache or PromptCache()
        self.scripts = _load_scripts()
        self.system = system_prompt()

    def _script(self, raw_text: str) -> dict | None:
        return self.scripts.get(_norm(raw_text))

    def triage(self, raw_text: str) -> tuple[list[str], dict]:
        script = self._script(raw_text)
        terms = script["triage"] if script else rule_based_terms(raw_text)
        answer = json.dumps({"preserved_terms": terms})
        usage = self.cache.usage(TRIAGE_MODEL, TRIAGE_PROMPT, raw_text, answer)
        return terms, call_record("triage", TRIAGE_MODEL, usage, simulated_latency(TRIAGE_MODEL, usage))

    def rewrite(self, raw_text: str, terms: list[str], previous: str, errors: list[str]) -> tuple[str, dict]:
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
        usage = self.cache.usage(REWRITE_MODEL, self.system, user_prompt(raw_text, terms, previous, errors), draft)
        return draft, call_record("rewriter", REWRITE_MODEL, usage, simulated_latency(REWRITE_MODEL, usage))


# ---------------------------------------------------------------- the Claude API

def _usage(msg) -> Usage:
    u = msg.usage
    return Usage(u.input_tokens, getattr(u, "cache_creation_input_tokens", 0) or 0,
                 getattr(u, "cache_read_input_tokens", 0) or 0, u.output_tokens)


def _text(msg) -> str:
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()


class ClaudeModels:
    """Claude Haiku 5.5 for triage, Claude Sonnet 5.5 for the rewrite. Needs `pip install anthropic` and
    credentials (`ant auth login`, or ANTHROPIC_API_KEY). Clients are made here, not at import time."""

    label = "live (Claude API)"

    def __init__(self, client=None, triage_model: str = TRIAGE_MODEL, rewrite_model: str = REWRITE_MODEL):
        if client is None:  # pragma: no cover - needs the package and credentials
            try:
                import anthropic
            except ImportError as e:
                raise SystemExit("pip install anthropic   (then: ant auth login   # or set ANTHROPIC_API_KEY)") from e
            client = anthropic.Anthropic()
        self.client, self.triage_model, self.rewrite_model = client, triage_model, rewrite_model
        self.system = system_prompt()

    def triage(self, raw_text: str) -> tuple[list[str], dict]:
        t0 = time.perf_counter()
        msg = self.client.messages.create(
            model=self.triage_model, max_tokens=1024,
            thinking={"type": "disabled"},                       # a list of terms needs no thinking
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": TRIAGE_SCHEMA}},
            system=TRIAGE_PROMPT,                                # about 100 tokens: too short to cache
            messages=[{"role": "user", "content": raw_text}],
        )
        if msg.stop_reason == "refusal":
            raise Refused("triage model declined the request")
        terms = json.loads(_text(msg))["preserved_terms"]
        return terms, call_record("triage", msg.model or self.triage_model, _usage(msg), time.perf_counter() - t0)

    def rewrite(self, raw_text: str, terms: list[str], previous: str, errors: list[str]) -> tuple[str, dict]:
        t0 = time.perf_counter()
        msg = self.client.beta.messages.create(
            model=self.rewrite_model, max_tokens=2000,
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",   # retry on a fallback model if declined
            output_config={"effort": "low"},
            system=[{"type": "text", "text": self.system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user_prompt(raw_text, terms, previous, errors)}],
        )
        if msg.stop_reason == "refusal":
            raise Refused("rewriter model declined the request")
        model = msg.model if msg.model in costs.API_PRICES else self.rewrite_model
        return _text(msg), call_record("rewriter", model, _usage(msg), time.perf_counter() - t0)


# ---------------------------------------------------------------- a small model on your own machine

def _first_json_object(text: str) -> dict:
    text = re.sub(r"^```(?:json)?", "", text.strip(), flags=re.M)    # an opening code fence
    text = re.sub(r"```$", "", text, flags=re.M).strip()               # a closing code fence
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError(f"no JSON object in the model's answer: {text[:80]!r}")
    return json.loads(text[start:end + 1])


class LocalTriage:
    """Triage on an OpenAI-compatible server on this machine, such as vLLM, llama.cpp or Ollama.
    The URL must be localhost; forward a remote port with ssh -L. Token cost is $0 here: you pay for the GPU."""

    def __init__(self, url: str, model: str, timeout: float = 60):
        self.url, self.model, self.timeout = realpath.local_endpoint(url), model, timeout   # .../chat/completions

    def _post(self, body: dict) -> dict:
        req = urllib.request.Request(self.url, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:  # noqa: S310 - local_endpoint allows localhost only
            return json.loads(r.read())

    def triage(self, raw_text: str) -> tuple[list[str], dict]:
        body = {"model": self.model, "temperature": 0, "stream": False, "max_tokens": 400,
                "messages": [{"role": "system", "content": TRIAGE_PROMPT + ' Answer with JSON only: {"preserved_terms": [...]}'},
                             {"role": "user", "content": raw_text}],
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
        terms = _first_json_object(data["choices"][0]["message"]["content"]).get("preserved_terms", [])
        usage = data.get("usage") or {}
        rec = call_record("triage", f"local:{self.model}",
                          Usage(input=usage.get("prompt_tokens", 0), output=usage.get("completion_tokens", 0)),
                          time.perf_counter() - t0)
        return [str(t) for t in terms if isinstance(t, (str, int, float))], rec


class Models:
    """The triage model and the rewrite model the graph uses. Mix them: local triage, Claude rewrite."""

    def __init__(self, triage, rewriter):
        self.triage_model, self.rewriter_model = triage, rewriter

    @property
    def label(self) -> str:
        return getattr(self.rewriter_model, "label", type(self.rewriter_model).__name__)


# ---------------------------------------------------------------- the nodes

def make_nodes(models: Models) -> dict[str, Callable[[dict], dict]]:
    """Each node returns only the keys it changes. The graph merges them, and appends to `calls`."""

    def triage(state: dict) -> dict:
        try:
            terms, rec = models.triage_model.triage(state["raw_text"])
        except Refused as e:
            return {"status": "needs_human_review", "review_reason": str(e), "clinical_terms": [], "attempts": 0,
                    "calls": [call_record("triage", TRIAGE_MODEL, Usage(), 0.0, "refused")]}
        kept = grounded_terms(terms, state["raw_text"])
        dropped = [t for t in terms if t.strip() not in kept]
        rec["note"] = f"{len(kept)} terms kept" + (f", dropped (not in source): {'; '.join(dropped)}" if dropped else "")
        return {"clinical_terms": kept, "dropped_terms": dropped, "attempts": 0, "status": "pending", "calls": [rec]}

    def rewriter(state: dict) -> dict:
        attempt = state.get("attempts", 0)
        try:
            draft, rec = models.rewriter_model.rewrite(state["raw_text"], state.get("clinical_terms", []),
                                                       state.get("draft", ""), state.get("errors", []))
        except Refused as e:
            return {"status": "needs_human_review", "review_reason": str(e), "attempts": attempt + 1,
                    "calls": [call_record("rewriter", REWRITE_MODEL, Usage(), 0.0, "refused")]}
        rec["note"] = f"draft {attempt + 1}" + (" with linter feedback" if state.get("errors") else "")
        return {"draft": draft, "attempts": attempt + 1, "status": "pending", "calls": [rec]}

    def linter(state: dict) -> dict:
        t0 = time.perf_counter()
        result = lint_draft(state.get("draft", ""), state["raw_text"], state.get("clinical_terms", []))
        status = "approved" if result.approved else "needs_revision"
        note = f"approved, adherence {result.adherence:.0%}" if result.approved else \
            f"{len(result.errors)} errors: " + "; ".join(result.errors)
        rec = call_record("linter", LINTER, Usage(), time.perf_counter() - t0, note)
        # What an LLM judge would read besides its instructions: the draft, the source and the terms.
        rec["judge_tokens"] = style.estimate_tokens(state.get("draft", "") + state["raw_text"]
                                                    + "; ".join(state.get("clinical_terms", [])))
        return {"errors": result.errors, "adherence": result.adherence, "status": status, "calls": [rec]}

    def human_review(state: dict) -> dict:
        n, e = state.get("attempts", 0), len(state.get("errors", []))
        reason = state.get("review_reason") or \
            f"{n} draft{'s' * (n != 1)}, still {e} error{'s' * (e != 1)}"
        rec = call_record("human_review", "a person", Usage(), 0.0, reason)
        return {"status": "needs_human_review", "review_reason": reason, "calls": [rec]}

    return {"triage": triage, "rewriter": rewriter, "linter": linter, "human_review": human_review}


def route_after_triage(state: dict) -> str:
    return "human_review" if state.get("status") == "needs_human_review" else "rewriter"


# ---------------------------------------------------------------- the graph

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


def build_graph(models: Models, engine: str = "auto", max_attempts: int = MAX_ATTEMPTS):
    """Wire the four nodes. engine: "langgraph", "mini" or "auto" (LangGraph if it is installed)."""
    if engine == "auto":
        engine = "langgraph" if langgraph_available() else "mini"
    if engine == "langgraph":
        from langgraph.graph import END as LG_END, START as LG_START, StateGraph
        assert (LG_START, LG_END) == (START, END)
        graph = StateGraph(State)
    else:
        graph = MiniGraph(State)
    for name, fn in make_nodes(models).items():
        graph.add_node(name, fn)
    graph.add_edge(START, "triage")
    graph.add_conditional_edges("triage", route_after_triage, {"rewriter": "rewriter", "human_review": "human_review"})
    graph.add_conditional_edges("rewriter", route_after_rewriter, {"linter": "linter", "human_review": "human_review"})
    graph.add_conditional_edges("linter", lambda s: route_after_linter(s, max_attempts),
                                {"rewriter": "rewriter", "human_review": "human_review", END: END})
    graph.add_edge("human_review", END)
    app = graph.compile()
    app.engine = engine
    return app


def run(app, doc_id: str, raw_text: str) -> dict:
    return app.invoke({"doc_id": doc_id, "raw_text": raw_text, "calls": []}, {"recursion_limit": 25})


def totals(calls: list[dict]) -> dict:
    keys = ("input", "cache_write", "cache_read", "output", "latency_s", "usd")
    return {k: sum(c[k] for c in calls) for k in keys}


def naive_split(text: str) -> list[str]:
    """The original code's splitter: every full stop ends a sentence, even in "2.5 mg" and "Dr. Patel"."""
    return [p for p in re.split(r"[.!?]+", text) if p.strip()]


JUDGE_OUTPUT = 120   # output tokens for a pass/fail verdict with reasons, if a model did the linter's job


def what_if(calls: list[dict], cache: bool = True, triage_model: str = TRIAGE_MODEL,
            rewrite_model: str = REWRITE_MODEL, judge_model: str | None = None) -> dict:
    """Price the same token counts under another plan. Seconds use the simulated PROFILES.
    judge_model: replace the Python linter with a model that reads the rewriter's system prompt."""
    prefix = style.estimate_tokens(system_prompt())
    models = {"triage": triage_model, "rewriter": rewrite_model, "linter": judge_model}
    usd = seconds = 0.0
    judge_written = False
    for c in calls:
        model = models.get(c["node"])
        if not model or c["note"] == "refused":
            continue                                  # the Python linter, human review or a refused call
        if c["node"] == "linter":                     # an LLM judge reads the cached prompt, then the draft
            write = 0 if judge_written else prefix
            u = Usage(c["judge_tokens"], write, prefix - write, JUDGE_OUTPUT)
            judge_written = True
        else:
            u = Usage(c["input"], c["cache_write"], c["cache_read"], c["output"])
        if not cache or u.cache_write + u.cache_read < MIN_CACHEABLE:
            u = Usage(u.input + u.cache_write + u.cache_read, 0, 0, u.output)
        usd += costs.api_cost(model, u.input, u.output, u.cache_read, u.cache_write)
        seconds += simulated_latency(model, u) if model in PROFILES else 0.0
    return {"usd": usd, "seconds": seconds}
