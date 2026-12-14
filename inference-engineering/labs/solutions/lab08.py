"""Lab 8: concise output. Check text against the STE rules, then count what shorter answers save."""


def words(sentence: str) -> int:
    """Number of words in a sentence: whitespace-separated pieces that hold at least one letter or digit.
    A lone "-" or "|" is not a word.
    "Check the cache - now." -> 4"""
    return sum(1 for piece in sentence.split() if any(ch.isalnum() for ch in piece))


def too_long(n_words: int, procedural: bool, procedural_limit: int = 20, descriptive_limit: int = 25) -> bool:
    """True if a sentence breaks rule 1. Procedural sentences (instructions) may have up to 20 words,
    descriptive sentences up to 25. A sentence exactly at the limit is fine."""
    return n_words > (procedural_limit if procedural else descriptive_limit)


def adherence(violated: list[bool]) -> float:
    """Share of sentences that break no rule. violated[i] is True if sentence i breaks at least one rule.
    No sentences means nothing was broken: return 1.0."""
    if not violated:
        return 1.0
    return 1 - sum(violated) / len(violated)


def reread_tokens(saved_per_turn: int, turns: int) -> int:
    """Input tokens an agent saves over one task when each turn writes `saved_per_turn` fewer output tokens.
    The output of turn t is read again as input on every later turn (turns - t of them), so the saving
    is saved_per_turn x (turns - 1) + saved_per_turn x (turns - 2) + ... + 0."""
    return saved_per_turn * turns * (turns - 1) // 2


def net_saving_usd(saved_output_tokens: int, instruction_tokens: int, output_price: float,
                   instruction_price: float) -> float:
    """Dollars saved per call by adding a style instruction. Prices are USD per million tokens.
    You save the output tokens you no longer write, and you pay for reading the instruction on every call
    (at the input price, or at the cache read price when the instruction sits in a cached prefix).
    The result is negative when the instruction costs more than it saves."""
    return (saved_output_tokens * output_price - instruction_tokens * instruction_price) / 1e6
