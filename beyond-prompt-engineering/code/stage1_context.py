#!/usr/bin/env python3
"""Stage 1 demo: from prompt engineering to context engineering.

Runs three rounds on the same question so students can see what changes:

  Round 1  prompt only           the model gets the question and nothing else
  Round 2  engineered context    instructions + retrieved documents + citations
  Round 3  context + memory      a follow-up question that only works with memory

    python stage1_context.py --mock --demo          # offline, no API key
    python stage1_context.py --mock --ask "How do I fix VPN error 691?" --show-context
    python stage1_context.py --demo                 # real Claude API
    python stage1_context.py --mock --chat          # type your own questions
    python stage1_context.py --mock --demo --budget 250   # watch the budget drop sections
"""

from __future__ import annotations

import argparse

from bpe.context import SYSTEM_RULES, SessionMemory, assemble, estimate_tokens
from bpe.llm import get_llm, text_of

LINE = "-" * 78


def ask_prompt_only(llm, question: str) -> str:
    system = "You are a helpful IT assistant."
    return text_of(llm.create(system=system, messages=[{"role": "user", "content": question}], max_tokens=600))


def ask_with_context(llm, question: str, memory: SessionMemory | None, budget: int, show: bool) -> str:
    ctx = assemble(question, memory=memory, budget=budget)
    if show:
        print("Context the model receives:")
        print(ctx.report())
        print(LINE)
        print("SYSTEM:\n" + ctx.system)
        print(LINE)
        print("USER:\n" + ctx.user)
        print(LINE)
    answer = text_of(llm.create(system=ctx.system, messages=[{"role": "user", "content": ctx.user}], max_tokens=600))
    if memory is not None:
        memory.add_turn("user", question)
        memory.add_turn("assistant", answer)
    return answer


def demo(llm, budget: int, show: bool) -> None:
    q = "My VPN shows error 809 when I work from home. What should I do?"
    print(LINE)
    print("ROUND 1: prompt only")
    print(f"Q: {q}")
    print(f"A: {ask_prompt_only(llm, q)}")
    print("   Notice: generic advice, no company policy, no citation.")
    if getattr(llm, "is_mock", False):
        print("   The mock plays a careless model: 'turn off your firewall' would be unsafe advice here.")

    print(LINE)
    print("ROUND 2: engineered context (instructions + retrieved documents + citation rule)")
    print(f"Q: {q}")
    print(f"A: {ask_with_context(llm, q, None, budget, show)}")

    print(LINE)
    print("ROUND 3: memory. Turn 1 states a fact; turn 2 depends on it.")
    memory = SessionMemory()
    t1 = "Hi, I'm a contractor and I work remotely."
    learned = memory.remember(t1)
    memory.add_turn("user", t1)
    memory.add_turn("assistant", "Thanks, noted. How can I help?")
    print(f"Turn 1: {t1}")
    print(f"        memory learned: {', '.join(learned)}")
    t2 = "How long does my VPN access last?"
    print(f"Turn 2: {t2}")
    print(f"A: {ask_with_context(llm, t2, memory, budget, show)}")
    print("   Notice: the question never says 'contractor'. Memory rewrote the retrieval query.")

    print(LINE)
    t3 = "What is the cafeteria menu today?"
    print(f"Out-of-scope check: {t3}")
    print(f"A: {ask_with_context(llm, t3, memory, budget, False)}")
    print("   Notice: grounded systems say 'I don't know' instead of inventing an answer.")
    print(LINE)
    print(f"System prompt size: {estimate_tokens(SYSTEM_RULES)} tokens. Budget used for each turn: {budget} tokens max.")


def chat(llm, budget: int, show: bool) -> None:
    memory = SessionMemory()
    print("Ask about VPN, passwords, laptops, incidents, changes or software. Empty line to quit.")
    while True:
        try:
            q = input("you> ").strip()
        except EOFError:
            break
        if not q:
            break
        learned = memory.remember(q)
        if learned:
            print(f"   (memory learned: {', '.join(learned)})")
        print("bot> " + ask_with_context(llm, q, memory, budget, show))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mock", action="store_true", help="offline mock model, no API key needed")
    ap.add_argument("--demo", action="store_true", help="run the three-round classroom demo")
    ap.add_argument("--chat", action="store_true", help="interactive chat with memory")
    ap.add_argument("--ask", help="ask one question with engineered context")
    ap.add_argument("--show-context", action="store_true", help="print the assembled context")
    ap.add_argument("--budget", type=int, default=1200, help="token budget for the assembled context")
    args = ap.parse_args()
    llm = get_llm(mock=args.mock)
    print(f"Model: {'mock (offline)' if llm.is_mock else llm.model}")
    if args.ask:
        print(ask_with_context(llm, args.ask, SessionMemory(), args.budget, args.show_context))
    elif args.chat:
        chat(llm, args.budget, args.show_context)
    else:
        demo(llm, args.budget, args.show_context)


if __name__ == "__main__":
    main()
