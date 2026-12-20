"""Lab 5: logistic regression, a probability that a ticket needs a person, and where to set the threshold.

    python3 lab05_logistic_regression.py
    python3 lab05_logistic_regression.py --contacts 4 --threshold 0.7
"""

from _cli import bar, parser, table, title
from mlmath import logistic
from mlmath.data import ESCALATION


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--contacts", type=float, default=3, help="earlier contacts for the new ticket")
    p.add_argument("--threshold", type=float, default=0.5)
    a = p.parse_args(argv)

    title("Step 1: the sigmoid turns any score z into a probability")
    table([{"z": z, "p = 1/(1+e^-z)": logistic.sigmoid(z), "": bar(logistic.sigmoid(z), 1, 30)}
           for z in (-6, -4, -2, -1, 0, 1, 1.4, 2, 4, 6)], ["z", "p = 1/(1+e^-z)", ""])
    print("Checkpoint: z = 0 gives exactly 0.5; big positive z approaches 1 but never reaches it.")

    title("Step 2: learn w and b from 24 past tickets")
    xs = [x for x, _ in ESCALATION]
    ys = [y for _, y in ESCALATION]
    w, b = logistic.train(xs, ys)
    ps = [logistic.sigmoid(w * x + b) for x in xs]
    print(f"z = w x + b with w = {w:.3f}, b = {b:.3f}. Log loss {logistic.log_loss(ys, ps):.3f} (a coin flip is 0.693).")
    rows = []
    for x in range(0, 9):
        prob = logistic.sigmoid(w * x + b)
        seen = [y for xx, y in ESCALATION if xx == x]
        rows.append({"contacts": x, "z": w * x + b, "p(person)": prob, "seen": f"{sum(seen)}/{len(seen)}",
                     "": bar(prob, 1, 30)})
    table(rows, ["contacts", "z", "p(person)", "seen", ""])
    z = w * a.contacts + b
    print(f"New ticket with {a.contacts:g} earlier contacts: z = {z:.2f}, p = {logistic.sigmoid(z):.1%}.")

    title("Step 3: the threshold is a business decision, not a maths one")
    rows = []
    for t in (0.3, 0.5, 0.7, 0.9):
        c = logistic.confusion(ys, ps, t)
        rows.append({"threshold": t, "sent_to_person": c["tp"] + c["fp"], "needed_person_missed": c["fn"],
                     "precision": c["precision"], "recall": c["recall"]})
    table(rows, ["threshold", "sent_to_person", "needed_person_missed", "precision", "recall"])
    c = logistic.confusion(ys, ps, a.threshold)
    print(f"At {a.threshold}: precision {c['precision']:.0%}, recall {c['recall']:.0%}.")
    print("Checkpoint: lower the threshold and fewer upset customers slip past, but people handle more tickets.")
    print("In an agent: route to a person (or a larger model) when p >= threshold; log p for every decision.")


if __name__ == "__main__":
    main()
