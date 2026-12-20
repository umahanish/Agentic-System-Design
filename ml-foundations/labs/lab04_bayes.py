"""Lab 4: Bayes' rule, why a 95%-accurate guardrail is still wrong most of the time it fires.

    python3 lab04_bayes.py
    python3 lab04_bayes.py --prior 0.05 --fpr 0.01
"""

from _cli import bar, parser, table, title
from mlmath import bayes
from mlmath.data import INJECTION, SPAM


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--prior", type=float, default=INJECTION["prior"], help="share of tool results that are attacks")
    p.add_argument("--recall", type=float, default=INJECTION["recall"], help="P(flag | attack)")
    p.add_argument("--fpr", type=float, default=INJECTION["false_positive_rate"], help="P(flag | clean)")
    a = p.parse_args(argv)

    title(f"Step 1: the spam filter, counted by hand (word = {SPAM['word']!r})")
    n, s = SPAM["emails"], SPAM["spam"]
    prior = s / n
    p_w_s, p_w_o = SPAM["spam_with_word"] / s, SPAM["other_with_word"] / (n - s)
    print(f"P(spam) = {s}/{n} = {prior:.2f}. P(word | spam) = {p_w_s:.3f}. P(word | other) = {p_w_o:.3f}.")
    print(f"P(word) = {bayes.evidence(prior, p_w_s, p_w_o):.3f}  "
          f"(= {SPAM['spam_with_word'] + SPAM['other_with_word']} of {n} emails contain it)")
    post = bayes.posterior(prior, p_w_s, p_w_o)
    print(f"P(spam | word) = P(word | spam) P(spam) / P(word) = {post:.3f}.")
    print(f"Checkpoint: the word raises spam from {prior:.0%} to {post:.0%}, not to P(word | spam) = {p_w_s:.0%}.")

    title("Step 2: a prompt-injection guardrail in front of an agent")
    c = bayes.expected_counts(a.prior, a.recall, a.fpr, INJECTION["volume"])
    post = bayes.posterior(a.prior, a.recall, a.fpr)
    print(f"Of {INJECTION['volume']:,} tool results, {c['bad']:.0f} are attacks (prior {a.prior:.1%}).")
    print(f"The detector catches {a.recall:.0%} of attacks and wrongly flags {a.fpr:.0%} of clean results.\n")
    top = max(c["caught"], c["false_alarms"], c["missed"])
    for key, label in (("caught", "attacks flagged"), ("false_alarms", "clean flagged"), ("missed", "attacks missed")):
        print(f"  {label:16} {c[key]:7.1f}  {bar(c[key], top)}")
    print(f"\nP(attack | flagged) = {post:.1%}. Most alarms are false although the detector is '95% accurate'.")

    title("Step 3: what moves the answer")
    rows = []
    for prior in (0.001, 0.005, 0.05, 0.2):
        for fpr in (0.02, 0.002):
            rows.append({"attack_rate": prior, "false_positive_rate": fpr,
                         "P(attack|flag)": bayes.posterior(prior, a.recall, fpr)})
    table(rows, ["attack_rate", "false_positive_rate", "P(attack|flag)"])
    print("Checkpoint: when the thing is rare, the false-positive rate matters more than recall.")
    print("Design: block only on high confidence; send other flags to a quarantine queue a person reviews.")

    title("Step 4: two independent signals, one after the other")
    p1 = bayes.posterior(a.prior, a.recall, a.fpr)
    p2 = bayes.posterior(p1, 0.90, 0.05)
    print(f"After the detector: {p1:.1%}. A second, independent check (90% recall, 5% false alarms) also flags it: {p2:.1%}.")
    print("Today's posterior is tomorrow's prior. Independent evidence stacks; correlated evidence does not.")


if __name__ == "__main__":
    main()
