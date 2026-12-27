"""channels/cli.py: chat with the agent in your terminal.

Run it (from coding-agent/):  python -m channels.cli
Commands: /tools  /notes  /run print(1+1)  /tool word_count {"text": "a b c"}  /quit
"""

from __future__ import annotations

from agent import Agent
from middleware.limits import LimitReached


def show_dependencies(agent: Agent) -> None:
    for name, dep in agent.check_dependencies().items():
        print(f"  {'OK  ' if dep['ok'] else 'FAIL'} {name}: {dep['detail']}")


def describe(result: dict) -> str:
    """The reply, plus which skills and tools the turn used."""
    extras = []
    if result["skills"]:
        extras.append("skills: " + ", ".join(result["skills"]))
    if result["tools"]:
        extras.append("tools: " + ", ".join(result["tools"]))
    return f"agent> {result['reply']}" + (f"\n       [{', '.join(extras)}]" if extras else "")


def read_line() -> str | None:
    try:
        return input("\nyou> ").strip()
    except (EOFError, KeyboardInterrupt):
        return None


def main() -> None:
    agent = Agent()
    print(f"Coding agent (model: {agent.model.name}). Type /quit to stop.")
    show_dependencies(agent)
    while (text := read_line()) not in (None, "/quit", "/exit"):
        if not text:
            continue
        try:
            print(describe(agent.run("terminal", text)))
        except (LimitReached, OSError) as err:
            print(f"agent> (error) {err}")


if __name__ == "__main__":
    main()
