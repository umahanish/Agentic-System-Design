"""channels/cli.py: chat with the agent in your terminal.

Run it (from coding-agent/):  python -m channels.cli
Commands: /tools  /notes  /run print(1+1)  /tool word_count {"text": "a b c"}  /quit
"""

from __future__ import annotations

from agent import Agent
from middleware.limits import LimitReached


def main() -> None:
    agent = Agent()
    print(f"Coding agent (model: {agent.model.name}). Type /quit to stop.")
    for name, dep in agent.check_dependencies().items():
        print(f"  {'OK  ' if dep['ok'] else 'FAIL'} {name}: {dep['detail']}")
    while True:
        try:
            text = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text in ("/quit", "/exit"):
            break
        if not text:
            continue
        try:
            result = agent.run("terminal", text)
        except (LimitReached, OSError) as err:
            print(f"agent> (error) {err}")
            continue
        extra = ", ".join(filter(None, [("skills: " + ", ".join(result["skills"])) if result["skills"] else "",
                                        ("tools: " + ", ".join(result["tools"])) if result["tools"] else ""]))
        print(f"agent> {result['reply']}" + (f"\n       [{extra}]" if extra else ""))


if __name__ == "__main__":
    main()
