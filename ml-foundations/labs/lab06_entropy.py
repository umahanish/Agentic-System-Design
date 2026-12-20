"""Lab 6: entropy, how unsure a router is, and cross-entropy, the loss every LLM is trained on.

    python3 lab06_entropy.py
    python3 lab06_entropy.py --max-bits 0.8
"""

from _cli import bar, parser, table, title
from mlmath.entropy import binary_entropy, cross_entropy, entropy, softmax

INTENTS = ["billing", "access", "hardware", "shipping"]
ROUTER_OUTPUTS = {
    "Refund the double charge": [0.94, 0.02, 0.02, 0.02],
    "Password reset link fails": [0.05, 0.85, 0.05, 0.05],
    "Charged for a parcel that never came": [0.48, 0.02, 0.02, 0.48],
    "Locked out and charged twice": [0.40, 0.40, 0.10, 0.10],
    "Thanks for the help": [0.25, 0.25, 0.25, 0.25],
}


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--max-bits", type=float, default=1.0, help="send to a person above this entropy")
    a = p.parse_args(argv)

    title("Step 1: binary entropy, H(p) = -p log2 p - (1 - p) log2 (1 - p)")
    table([{"p": q, "H(p) bits": binary_entropy(q), "": bar(binary_entropy(q), 1, 30)}
           for q in (0.0, 0.05, 0.1, 0.25, 0.5, 0.75, 0.802, 0.9, 1.0)], ["p", "H(p) bits", ""])
    print("p = 0.802 is lab 5's sigmoid at z = 1.4: an 80% 'yes' still leaves 0.72 bits of doubt.")
    print("Checkpoint: a fair coin (p = 0.5) carries 1 bit of uncertainty; a sure thing carries 0.")

    title(f"Step 2: a four-way router, and when to ask a person (H > {a.max_bits} bits)")
    rows = []
    for text, probs in ROUTER_OUTPUTS.items():
        h = entropy(probs)
        top = max(range(len(probs)), key=probs.__getitem__)
        rows.append({"ticket": text, "top": INTENTS[top], "p_top": probs[top], "H_bits": h,
                     "action": "ask a person" if h > a.max_bits else f"route to {INTENTS[top]}"})
    table(rows, ["ticket", "top", "p_top", "H_bits", "action"])
    print("A clean 50/50 split between two teams is 1 bit; spread over all four intents it is log2(4) = 2 bits.")
    print("Checkpoint: 'billing' is the top guess for the last three, but the router does not know. Entropy says so.")

    title("Step 3: cross-entropy, the surprise when the true answer arrives")
    probs = softmax([2.0, 0.5, 0.1, -1.0])
    print("Model's next-token probabilities: " + ", ".join(f"{w} {q:.2f}" for w, q in zip(["refund", "fee", "the", "cat"], probs)))
    table([{"true_next_token": w, "p_model": probs[i], "loss_bits = -log2 p": cross_entropy(i, probs)}
           for i, w in enumerate(["refund", "fee", "the", "cat"])], ["true_next_token", "p_model", "loss_bits = -log2 p"])
    print("Pre-training an LLM is gradient descent (lab 9) on exactly this number, averaged over trillions of tokens.")
    print("Confident and wrong is punished hardest. Perplexity = 2^(average bits).")

    title("Step 4: temperature reshapes the same scores")
    rows = []
    for temp in (0.2, 0.5, 1.0, 2.0):
        q = softmax([2.0, 0.5, 0.1, -1.0], temp)
        rows.append({"temperature": temp, "p(refund)": q[0], "entropy_bits": entropy(q)})
    table(rows, ["temperature", "p(refund)", "entropy_bits"])
    print("Low temperature: sharp and repeatable (good for routing and extraction). High: varied (brainstorming).")


if __name__ == "__main__":
    main()
