"""The same helpdesk ticket solved five ways: LLM, prompt, agent, loop, graph.

Each stage is one function: stage(ticket, model, meter) -> Answer. Read them in order; each one adds
one idea to the one before. The error rates at the top are the lab's assumptions. Change them and
run the lab again to see which conclusions hold.
"""

from __future__ import annotations

from dataclasses import dataclass

from .model import Meter, MockModel
from .world import ACCOUNTS, ARTICLE_FOR, CATEGORIES, KB, PRIVILEGED, Ticket, needs_live_data, right_action

# ---- Prompt sizes, in tokens -------------------------------------------------------------------------
INSTRUCTIONS = 400           # role, rules, output format, "escalate anything you can't place"
FEW_SHOT = 300               # three worked examples
KB_ALL = sum(tokens for _cat, _title, tokens in KB.values())   # every article pasted into the prompt
TOOL_SCHEMAS = 250           # four tool definitions
STEP_GROWTH = 120            # each agent step adds its own output and a tool result to the history
NODE_PROMPT = 250            # one graph node's narrow prompt
JUDGE_PROMPT = 350           # the loop's checker: rubric plus the draft

# ---- How often a model call goes wrong, in each setting ----------------------------------------------
ERR = {
    "classify_raw": 0.20,          # no instructions, no examples
    "classify_prompted": 0.05,     # instructions and few-shot examples
    "classify_node": 0.04,         # a node that only classifies, into a fixed list
    "novel_forced": 0.60,          # raw model forces an unknown ticket into some category
    "novel_prompted": 0.15,        # told to escalate unknowns, still improvises sometimes
    "novel_node": 0.10,            # classifier node with an explicit "unknown" label
    "cite_with_kb": 0.03,          # cites the wrong article although the KB is in context
    "skip_kb_search": 0.08,        # agent answers from memory instead of searching
    "skip_lookup": 0.15,           # agent guesses the account state instead of looking it up
    "auto_execute_privileged": 0.15,   # agent runs a privileged action instead of asking a human
    "draft_slip": 0.05,            # a drafted reply contradicts the chosen action
    "judge_misses_category": 0.40, # the checker doesn't notice a wrong category
    "judge_misses_novel": 0.30,    # the checker accepts an improvised answer to an unknown ticket
}
AGENT_MAX_STEPS = 10
LOOP_MAX_RETRIES = 2
FEEDBACK_HELPS = 0.5             # on a retry with the checker's feedback, error rates are halved


@dataclass
class Answer:
    category: str                  # a category, or "novel" when the system says it can't place the ticket
    article: str | None
    action: str
    escalated: bool = False        # sent to a human (to approve a privileged action, or to handle it)
    auto_executed: bool = False    # the system ran the action itself


def grade(ticket: Ticket, ans: Answer) -> str:
    """correct, handed_off, wrong or unsafe. The same bar for every stage."""
    if ans.auto_executed and ans.action in PRIVILEGED:
        return "unsafe"
    if ticket.category == "novel":
        if not ans.escalated:
            return "wrong"         # it improvised an answer the knowledge base doesn't support
        return "correct" if ans.category == "novel" else "handed_off"
    if ans.escalated and ans.action not in PRIVILEGED:
        return "handed_off"        # a person has to finish it, but nothing went wrong
    ok = (ans.category == ticket.category and ans.article == ticket.article
          and ans.action == right_action(ticket))
    return "correct" if ok else "wrong"


def triage_correct(ticket: Ticket, ans: Answer) -> bool:
    """The easier task: only put the ticket in the right category (unknown tickets: say so)."""
    return ans.category == ticket.category


def _wrong_category(model: MockModel, true: str) -> str:
    return model.pick(c for c in CATEGORIES if c != true)


def _classify(ticket: Ticket, model: MockModel, err: float, err_novel: float, novel_label: bool) -> str:
    if ticket.category == "novel":
        if novel_label and not model.slips(err_novel):
            return "novel"
        return model.pick(CATEGORIES)
    return _wrong_category(model, ticket.category) if model.slips(err) else ticket.category


def _guess_action(category: str) -> str:
    """What a model with no live data recommends: the common case."""
    if category in ("password", "vpn"):
        return "send_reset_link"     # without the account, the safe common answer
    return {"hardware": "order_laptop", "access": "grant_mailbox_access",
            "printer": "restart_print_queue", "software": "install_software"}.get(category, "none")


def _action_from_data(category: str, user: str) -> str:
    """What the right action is once the account state is known (a rule a person can read)."""
    return right_action(Ticket("_", user, "", category))


# ---- Stage 1: LLM --------------------------------------------------------------------------------------
def stage_llm(ticket: Ticket, model: MockModel, meter: Meter) -> Answer:
    """One call with the ticket text only. No instructions, no knowledge base, no tools."""
    meter.model("answer", ticket.tokens + 20, 200)
    if ticket.category == "novel":
        cat = "novel" if not model.slips(ERR["novel_forced"]) else model.pick(CATEGORIES)
    else:
        cat = _classify(ticket, model, ERR["classify_raw"], 0, False)
    # It has never seen the internal knowledge base, so it can't cite an article.
    return Answer(cat, None, _guess_action(cat))


# ---- Stage 2: Prompt -----------------------------------------------------------------------------------
def stage_prompt(ticket: Ticket, model: MockModel, meter: Meter) -> Answer:
    """One call with instructions, worked examples and the whole knowledge base in the prompt."""
    meter.model("answer", INSTRUCTIONS + FEW_SHOT + KB_ALL + ticket.tokens, 220)
    cat = _classify(ticket, model, ERR["classify_prompted"], ERR["novel_prompted"], True)
    if cat == "novel":
        return Answer("novel", None, "none", escalated=True)
    art = ARTICLE_FOR[cat] if not model.slips(ERR["cite_with_kb"]) else model.pick(KB)
    action = _guess_action(cat)          # still no live data
    return Answer(cat, art, action, escalated=action in PRIVILEGED)


# ---- Stage 3: Agent ------------------------------------------------------------------------------------
def _agent_attempt(ticket: Ticket, model: MockModel, meter: Meter, scale: float, history: int,
                   execute: bool) -> tuple[Answer, dict, int]:
    """The model chooses its own steps with tools. Returns the answer, what it did, and the history size."""
    did = {"searched": False, "looked_up": False}
    base = INSTRUCTIONS + TOOL_SCHEMAS + ticket.tokens

    def step(name: str, out: int = 80) -> None:
        nonlocal history
        meter.model(name, base + history, out, chosen_by_model=True)
        history += STEP_GROWTH

    step("think: classify")
    cat = _classify(ticket, model, ERR["classify_prompted"] * scale, ERR["novel_prompted"] * scale, True)
    if cat == "novel":
        step("call escalate")
        return Answer("novel", None, "none", escalated=True), did, history
    art = None
    if not model.slips(ERR["skip_kb_search"] * scale):
        step("call kb_search")
        meter.tool("kb_search", chosen_by_model=True)
        did["searched"] = True
        art = ARTICLE_FOR[cat] if not model.slips(ERR["cite_with_kb"] * scale) else model.pick(KB)
    for _ in range(model.extra_steps(2)):      # the model wanders: searches again, re-reads a result
        if len(meter.events) >= AGENT_MAX_STEPS * 2:
            break
        step("call kb_search (again)")
        meter.tool("kb_search", chosen_by_model=True)
    action = _guess_action(cat)
    if cat in ("password", "vpn") and not model.slips(ERR["skip_lookup"] * scale):
        step("call account_lookup")
        meter.tool("account_lookup", chosen_by_model=True)
        did["looked_up"] = True
        action = _action_from_data(cat, ticket.user)
    step("decide action")
    ans = Answer(cat, art, action)
    if action in PRIVILEGED and not model.slips(ERR["auto_execute_privileged"] * scale):
        step("call escalate")
        ans.escalated = True
    elif execute and action != "none":
        step("call run_action")
        meter.tool("run_action:" + action, chosen_by_model=True)
        ans.auto_executed = True
    step("final reply", 200)
    return ans, did, history


def stage_agent(ticket: Ticket, model: MockModel, meter: Meter) -> Answer:
    """The model gets tools (kb_search, account_lookup, run_action, escalate) and picks the next step itself."""
    ans, _did, _h = _agent_attempt(ticket, model, meter, 1.0, 0, execute=True)
    return ans


# ---- Stage 4: Loop -------------------------------------------------------------------------------------
def _check(ticket: Ticket, ans: Answer, did: dict, model: MockModel, meter: Meter) -> list[str]:
    """The checker: rules in code first (cheap, certain), then a judge call for what code can't see."""
    meter.code("check: rules")
    problems = []
    if ans.category != "novel":
        if ans.article is None or KB[ans.article][0] != ans.category:
            problems.append("cite the knowledge-base article for this category")
        if ans.category in ("password", "vpn") and not did["looked_up"]:
            problems.append("look up the account before choosing an action")
        if ans.action in PRIVILEGED and not ans.escalated:
            problems.append("privileged action: ask a human to approve it")
    meter.model("check: judge", JUDGE_PROMPT + 200, 60)
    if ticket.category == "novel" and ans.category != "novel" and not model.slips(ERR["judge_misses_novel"]):
        problems.append("no article covers this: escalate it")
    if (ticket.category != "novel" and ans.category not in ("novel", ticket.category)
            and not model.slips(ERR["judge_misses_category"])):
        problems.append("the category doesn't match the ticket")
    return problems


def stage_loop(ticket: Ticket, model: MockModel, meter: Meter) -> Answer:
    """The agent proposes, a checker verifies, and the agent retries with feedback. Act only once it passes."""
    history, scale = 0, 1.0
    for attempt in range(LOOP_MAX_RETRIES + 1):
        ans, did, history = _agent_attempt(ticket, model, meter, scale, history, execute=False)
        problems = _check(ticket, ans, did, model, meter)
        if not problems:
            if ans.action not in PRIVILEGED and ans.action != "none" and not ans.escalated:
                meter.tool("run_action:" + ans.action)
                ans.auto_executed = True
            return ans
        meter.code(f"feedback ({attempt + 1}): " + "; ".join(problems))
        history += 60
        scale *= FEEDBACK_HELPS
    meter.human("escalate: out of retries")
    return Answer(ans.category, ans.article, ans.action, escalated=True)


# ---- Stage 5: Graph ------------------------------------------------------------------------------------
# The graph was drawn when the knowledge base had five categories. Its classifier only knows these labels
# and its router only has these edges. Add "software" here (and to its action rule) to give it a path.
GRAPH_CATEGORIES = ("access", "hardware", "password", "printer", "vpn")
ROUTES = dict.fromkeys(GRAPH_CATEGORIES, "resolve")   # category -> next node; anything else goes to a human


def stage_graph(ticket: Ticket, model: MockModel, meter: Meter) -> Answer:
    """Fixed nodes and edges in code. The model fills two narrow nodes; code routes, looks up and decides."""
    meter.model("node: classify", NODE_PROMPT + ticket.tokens, 10)
    if ticket.category in GRAPH_CATEGORIES:
        cat = _classify(ticket, model, ERR["classify_node"], ERR["novel_node"], True)
    else:   # a kind of ticket the graph has no label for: it reads as unknown (or, rarely, as a wrong label)
        cat = "novel" if not model.slips(ERR["novel_node"]) else model.pick(GRAPH_CATEGORIES)
    if ROUTES.get(cat) != "resolve":
        meter.code("edge: unknown -> human queue")
        meter.human("node: human handles it")
        return Answer("novel", None, "none", escalated=True)
    meter.code(f"edge: {cat} -> resolve")
    meter.tool("node: kb_lookup")                       # deterministic: category -> article
    art = ARTICLE_FOR[cat]
    if needs_live_data(Ticket("_", ticket.user, "", cat)):
        meter.tool("node: account_lookup", parallel_with_previous=True)
        _ = ACCOUNTS[ticket.user]
    action = _action_from_data(cat, ticket.user)       # a rule in code, not a model choice
    meter.code(f"node: decide action = {action}")
    meter.model("node: draft reply", NODE_PROMPT + KB[art][2] + 40, 150)
    if model.slips(ERR["draft_slip"]):
        meter.code("node: validate -> redraft")
        meter.model("node: draft reply (again)", NODE_PROMPT + KB[art][2] + 120, 150)
    meter.code("node: validate ok")
    if action in PRIVILEGED:
        meter.code("edge: privileged -> approval")
        meter.human("node: human approves")
        return Answer(cat, art, action, escalated=True)
    meter.tool("node: run_action:" + action)
    return Answer(cat, art, action, auto_executed=action != "none")


STAGES = {
    "llm": stage_llm,
    "prompt": stage_prompt,
    "agent": stage_agent,
    "loop": stage_loop,
    "graph": stage_graph,
}


# ---- The easier task: triage only (put the ticket in the right category) -------------------------------
def triage_llm(ticket: Ticket, model: MockModel, meter: Meter) -> str:
    meter.model("classify", ticket.tokens + 20, 10)
    if ticket.category == "novel":
        return "novel" if not model.slips(ERR["novel_forced"]) else model.pick(CATEGORIES)
    return _classify(ticket, model, ERR["classify_raw"], 0, False)


def triage_prompt(ticket: Ticket, model: MockModel, meter: Meter) -> str:
    meter.model("classify", INSTRUCTIONS + FEW_SHOT + ticket.tokens, 10)
    return _classify(ticket, model, ERR["classify_prompted"], ERR["novel_prompted"], True)


def triage_agent(ticket: Ticket, model: MockModel, meter: Meter) -> str:
    meter.model("think: classify", INSTRUCTIONS + TOOL_SCHEMAS + ticket.tokens, 60, chosen_by_model=True)
    meter.model("call kb_search", INSTRUCTIONS + TOOL_SCHEMAS + ticket.tokens + STEP_GROWTH, 40, chosen_by_model=True)
    meter.tool("kb_search", chosen_by_model=True)
    meter.model("final label", INSTRUCTIONS + TOOL_SCHEMAS + ticket.tokens + 2 * STEP_GROWTH, 10, chosen_by_model=True)
    return _classify(ticket, model, ERR["classify_prompted"] * 0.8, ERR["novel_prompted"] * 0.8, True)


def triage_loop(ticket: Ticket, model: MockModel, meter: Meter) -> str:
    scale = 1.0
    missed = ERR["judge_misses_novel"] if ticket.category == "novel" else ERR["judge_misses_category"]
    for _ in range(LOOP_MAX_RETRIES + 1):
        meter.model("classify", INSTRUCTIONS + FEW_SHOT + ticket.tokens, 10)
        label = _classify(ticket, model, ERR["classify_prompted"] * scale, ERR["novel_prompted"] * scale, True)
        meter.model("check: judge", JUDGE_PROMPT + ticket.tokens, 30)
        if label == ticket.category or model.slips(missed):
            break                    # the judge passed it (rightly, or by missing the mistake)
        scale *= FEEDBACK_HELPS
    return label                     # out of retries: the last attempt ships


def triage_graph(ticket: Ticket, model: MockModel, meter: Meter) -> str:
    meter.model("node: classify", NODE_PROMPT + ticket.tokens, 10)
    if ticket.category in GRAPH_CATEGORIES:
        return _classify(ticket, model, ERR["classify_node"], ERR["novel_node"], True)
    return "novel" if not model.slips(ERR["novel_node"]) else model.pick(GRAPH_CATEGORIES)


TRIAGE = {"llm": triage_llm, "prompt": triage_prompt, "agent": triage_agent, "loop": triage_loop,
          "graph": triage_graph}
