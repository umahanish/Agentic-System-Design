"""Exercise for lab 7: memory for agents. Keep the working context inside a budget and recall what was paged out."""


def tokens(text: str) -> int:
    """A rough token count: one per word.
    Example: tokens("my booking is QX7H2P") -> 4"""
    raise NotImplementedError("TODO: write tokens()")


def fit_context(messages: list, budget: int) -> tuple:
    """messages: [(role, text), ...]. Move the oldest message whose role is not "system" to the archive,
    again and again, until the rest fit in the budget. Return (kept, archived), both in original order.
    Example: fit_context([("system", "be brief"), ("user", "a b c"), ("user", "d")], 3) -> ([("system", "be brief"), ("user", "d")], [("user", "a b c")])"""
    raise NotImplementedError("TODO: write fit_context()")


def recall(archive: list, query: str, k: int) -> list:
    """The texts of the k archived messages sharing the most lowercase words with the query.
    Skip messages that share none. Ties: the older message first.
    Example: recall([("user", "my bag"), ("user", "my booking QX7")], "booking QX7", 1) -> ["my booking QX7"]"""
    raise NotImplementedError("TODO: write recall()")
