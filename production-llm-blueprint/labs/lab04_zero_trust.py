"""Lab 4: zero trust between services: mTLS identities, default deny, and learning least privilege.

    python3 lab04_zero_trust.py
    python3 lab04_zero_trust.py --mine
"""

from _cli import load, parser, table, title
from fixtures import CALLS, MESH_POLICY


def main(argv=None):
    a = parser(__doc__.splitlines()[0]).parse_args(argv)
    lab = load("lab04", a.mine)

    title("Step 1: every observed call against the mesh policy")
    rows = [{"from": c["source"] or "(no identity)", "mtls": c["mtls"], "to": f"{c['dest_ns']}:{c['port']}",
             "allowed": lab.allowed(c, MESH_POLICY)} for c in CALLS]
    table(rows, ["from", "mtls", "to", "allowed"])
    ok, denied = lab.audit(CALLS, MESH_POLICY)
    print(f"{ok} allowed, denied calls: {denied}")

    title("Step 2: learn a policy from traffic")
    for pol in lab.least_privilege(CALLS):
        print(f"  {pol['dest_ns']}:{pol['port']} <- {', '.join(pol['principals'])}")
    print("Checkpoint: the learned policy lets the debug pod in. Why must a person review a learned policy?")


if __name__ == "__main__":
    main()
