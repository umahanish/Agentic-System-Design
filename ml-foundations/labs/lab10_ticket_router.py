"""Lab 10: put it together, a ticket router for an agent built from labs 1, 2, 5 and 6.

    python3 lab10_ticket_router.py
    python3 lab10_ticket_router.py --max-bits 1.5 --escalate-at 0.95 --answer-at 0.9
    python3 lab10_ticket_router.py --ticket "Courier lost my parcel and I want a refund"

For each new ticket it embeds the text (lab 1), asks its k nearest labelled tickets for a vote and turns
the vote into probabilities (lab 2), measures the router's doubt with entropy (lab 6), predicts whether
the customer needs a person with logistic regression (lab 5), retrieves an article by cosine (lab 1),
and then decides: answer with the article, route to a team, or hand to a person.
"""

from collections import Counter

from _cli import parser, table, title
from mlmath import knn, logistic, vectors as vec
from mlmath.data import ESCALATION, KB, NEW_CONTACTS, NEW_TICKETS, TICKETS
from mlmath.embed import embed
from mlmath.entropy import entropy

INTENTS = ["billing", "access", "hardware", "shipping"]


def intent_probs(text: str, k: int) -> list[float]:
    """Share of the k nearest labelled tickets per intent (a vote turned into probabilities)."""
    q = embed(text)
    if vec.norm(q) <= 0.0:
        return [1 / len(INTENTS)] * len(INTENTS)  # no known words: no idea at all
    near = knn.neighbours(q, [embed(t) for t, _ in TICKETS], k, knn.cosine_distance)
    votes = Counter(TICKETS[i][1] for i, _d in near)
    return [votes[i] / k for i in INTENTS]


def best_article(text: str) -> tuple[str, float]:
    q = embed(text)
    return max(((k, vec.cosine(q, embed(t + " " + body))) for k, (t, body) in KB.items()), key=lambda p: p[1])


def decide(probs, p_person, article_score, max_bits, escalate_at, answer_at):
    """The routing policy, in order: a person when the customer needs one or the router is unsure,
    an automatic answer when an article fits well, otherwise the team with the most votes."""
    if p_person >= escalate_at:
        return "person: customer needs one"
    if entropy(probs) > max_bits:
        return "person: router unsure"
    team = INTENTS[max(range(len(probs)), key=probs.__getitem__)]
    if article_score >= answer_at:
        return f"answer with article ({team})"
    return f"route to {team} team"


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--k", type=int, default=5)
    p.add_argument("--max-bits", type=float, default=1.0)
    p.add_argument("--escalate-at", type=float, default=0.8)
    p.add_argument("--answer-at", type=float, default=0.95)
    p.add_argument("--ticket", help="route one ticket of your own (with 0 earlier contacts)")
    a = p.parse_args(argv)

    w, b = logistic.train([x for x, _ in ESCALATION], [y for _, y in ESCALATION])
    tickets = [(a.ticket, 0)] if a.ticket else list(zip(NEW_TICKETS, NEW_CONTACTS))

    title(f"Route {len(tickets)} new tickets (k={a.k}, entropy limit {a.max_bits} bits, "
          f"person at p>={a.escalate_at}, answer at cosine>={a.answer_at})")
    rows, counts = [], Counter()
    for text, contacts in tickets:
        probs = intent_probs(text, a.k)
        p_person = logistic.sigmoid(w * contacts + b)
        art, score = best_article(text)
        action = decide(probs, p_person, score, a.max_bits, a.escalate_at, a.answer_at)
        counts[action.split(" (")[0].split(":")[0]] += 1
        rows.append({"ticket": text[:44], "votes": "/".join(f"{x:.1f}" for x in probs), "H_bits": entropy(probs),
                     "p_person": p_person, "article": f"{art} {score:.2f}", "action": action})
    table(rows, ["ticket", "votes", "H_bits", "p_person", "article", "action"])
    print("votes = share of the k nearest examples for " + "/".join(INTENTS) + ".")
    print("\nSummary: " + ", ".join(f"{v} {k}" for k, v in counts.most_common()))
    print("Checkpoint: every decision has a number behind it that you can log, chart and tune.")
    print("Look at the phishing ticket: there is no security label in the examples, so k-NN can only vote for")
    print("a team it has seen. Nearest neighbours never invent a class; add labelled examples for new ones.")
    print("Swap embed() for a real embedding model and the logistic model for one trained on your tickets;")
    print("the policy and the maths stay the same.")


if __name__ == "__main__":
    main()
