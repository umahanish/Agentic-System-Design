"""Self-improvement loops: keep only checked work, and evolve a candidate against an evaluator."""

from __future__ import annotations

import random

from .data import WORDS_CHOICES


def true_quality(g: dict) -> float:
    """What a careful human reviewer would score a ticket summary made with this prompt (made-up rule):
    steps and a knowledge-base link help, politeness helps a little, length near 120 words is best."""
    return 2 * g["steps"] + 2 * g["cite_kb"] + g["polite"] - abs(g["words"] - 120) / 60


def lazy_judge(g: dict) -> float:
    """A weak automatic judge with a blind spot: it likes long answers."""
    return g["steps"] + g["cite_kb"] + g["polite"] + g["words"] / 100


def mutate(g: dict, rng: random.Random) -> dict:
    """Change one choice at random."""
    child = dict(g)
    gene = rng.choice(sorted(child))
    if gene == "words":
        child["words"] = rng.choice(WORDS_CHOICES)
    else:
        child[gene] = 1 - child[gene]
    return child


def evolve(start: dict, evaluator, generations: int = 12, size: int = 8, keep: int = 3, seed: int = 5) -> list[dict]:
    """Generate, evaluate, keep the best, repeat. Returns the best candidate after each generation."""
    rng = random.Random(seed)
    pop, history = [dict(start)], []
    for _ in range(generations):
        while len(pop) < size:
            pop.append(mutate(rng.choice(pop), rng))
        pop.sort(key=lambda g: (-evaluator(g), sorted(g.items())))
        pop = pop[:keep]
        history.append(dict(pop[0]))
    return history


def star_round(p_right: float, verifier: dict, n: int = 400, seed: int = 11) -> dict:
    """STaR-style filtering: n worked examples, keep those whose answer passes the check.
    Reports how many were kept and how many of the kept ones are really right (purity)."""
    rng = random.Random(seed)
    kept = good = 0
    for _ in range(n):
        right = rng.random() < p_right
        if rng.random() < (verifier["tpr"] if right else verifier["fpr"]):
            kept += 1
            good += right
    return {"generated": n, "kept": kept, "purity": good / kept if kept else 0.0}
