"""Lab 7: memory for agents. Keep the working context inside a budget and recall what was paged out."""


def tokens(text: str) -> int:
    """A rough token count: one per word.
    Example: tokens("my booking is QX7H2P") -> 4"""
    return len(text.split())


def fit_context(messages: list, budget: int) -> tuple:
    """messages: [(role, text), ...]. Move the oldest message whose role is not "system" to the archive,
    again and again, until the rest fit in the budget. Return (kept, archived), both in original order.
    Example: fit_context([("system", "be brief"), ("user", "a b c"), ("user", "d")], 3) -> ([("system", "be brief"), ("user", "d")], [("user", "a b c")])"""
    kept, archived = list(messages), []
    while sum(tokens(t) for _, t in kept) > budget:
        for i, (role, _) in enumerate(kept):
            if role != "system":
                archived.append(kept.pop(i))
                break
        else:
            break
    return kept, archived


def recall(archive: list, query: str, k: int) -> list:
    """The texts of the k archived messages sharing the most lowercase words with the query.
    Skip messages that share none. Ties: the older message first.
    Example: recall([("user", "my bag"), ("user", "my booking QX7")], "booking QX7", 1) -> ["my booking QX7"]"""
    q = set(query.lower().split())
    scored = [(len(q & set(t.lower().split())), i, t) for i, (_, t) in enumerate(archive)]
    scored = [s for s in scored if s[0] > 0]
    scored.sort(key=lambda s: (-s[0], s[1]))
    return [t for _, _, t in scored[:k]]
