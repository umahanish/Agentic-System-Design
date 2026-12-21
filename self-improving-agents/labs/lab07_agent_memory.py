"""Lab 7: memory for agents, a working context with a token budget, an archive and recall.

    python3 lab07_agent_memory.py
    python3 lab07_agent_memory.py --budget 40 --recall 3
"""

from _cli import parser, title
from sia import memory
from sia.data import CHAT


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--budget", type=int, default=60, help="tokens the working context may hold")
    p.add_argument("--recall", type=int, default=2, help="archived messages to bring back")
    a = p.parse_args(argv)
    history, question = CHAT[:-1], CHAT[-1]

    title(f"Step 1: the chat so far ({sum(memory.tokens(t) for _, t in history)} tokens)")
    for role, text in history:
        print(f"  {role:6} {text}")

    title(f"Step 2: fit it into {a.budget} tokens")
    kept, archived = memory.fit(history, a.budget)
    print(f"  working context: {len(kept)} messages, {sum(memory.tokens(t) for _, t in kept)} tokens")
    print(f"  archive:         {len(archived)} messages, oldest first:")
    for role, text in archived:
        print(f"    {role:6} {text}")

    title(f"Step 3: the customer asks: '{question[1]}'")
    hit = any("QX7H2P" in t for _, t in kept)
    print(f"  Working context alone: the booking reference is {'there' if hit else 'gone'}.")
    found = memory.recall(archived, question[1], a.recall)
    print(f"  Recall from the archive (top {a.recall}):")
    for role, text in found:
        print(f"    {role:6} {text}")
    print("  The agent answers: your booking reference is QX7H2P." if any("QX7H2P" in t for _, t in found)
          else "  Recall missed it: the agent would have to ask the customer again.")
    print("Checkpoint: recall here matches words. What would an embedding (cosine) recall find that this misses?")
    print("Design: pin what must never be dropped (system prompt, user's IDs), page out the rest, recall on demand.")


if __name__ == "__main__":
    main()
