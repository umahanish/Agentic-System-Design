"""Lab 5: planning as search, greedy against a beam and best-first search over a plan tree.

    python3 lab05_planning_search.py
    python3 lab05_planning_search.py --width 3 --budget 12
"""

from _cli import parser, table, title
from sia import search
from sia.data import REWARD, TREE


def show_tree(node="start", depth=0):
    for child, est in TREE.get(node, []):
        leaf = f"   reward {REWARD[child]:.2f}" if child in REWARD else ""
        print(f"  {'    ' * depth}- {child} (estimate {est:.2f}){leaf}")
        show_tree(child, depth + 1)


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--width", type=int, default=2, help="beam width")
    p.add_argument("--budget", type=int, default=9, help="nodes best-first search may look at")
    a = p.parse_args(argv)

    title("Step 1: the plan tree for 'the payment service is failing'")
    print("  start")
    show_tree()
    print("Estimates come from a value model (a guess). Rewards are checked at the end (did payments recover safely?).")

    title("Step 2: three ways to search it")
    rows = []
    path, seen = search.greedy(TREE, "start")
    rows.append({"search": "greedy", "plan": " > ".join(path[1:]), "reward": REWARD.get(path[-1], 0), "nodes": seen})
    path, seen = search.beam(TREE, "start", a.width, REWARD)
    rows.append({"search": f"beam, width {a.width}", "plan": " > ".join(path[1:]), "reward": REWARD.get(path[-1], 0), "nodes": seen})
    for budget in sorted({4, a.budget}):
        path, seen = search.best_first(TREE, "start", budget, REWARD)
        rows.append({"search": f"best-first, budget {budget}", "plan": " > ".join(path[1:]),
                     "reward": REWARD.get(path[-1], 0), "nodes": seen})
    table(rows, ["search", "plan", "reward", "nodes"])
    print("Checkpoint: greedy trusts the first guess ('restart pods'). What did it never look at?")
    print("Checkpoint: 'disable TLS check' has a high estimate but reward 0. Who catches that, the search or the check?")

    title("Step 3: wider or deeper?")
    for w in (1, 2, 3):
        path, seen = search.beam(TREE, "start", w, REWARD)
        print(f"  width {w}: looks at {seen:>2} nodes, best plan reward {REWARD.get(path[-1], 0):.2f}")
    print("Wider costs more calls to the value model; deeper (more steps per plan) costs time and risk.")
    print("Design: search when a wrong first move is expensive and a step can be checked; otherwise act and observe.")


if __name__ == "__main__":
    main()
