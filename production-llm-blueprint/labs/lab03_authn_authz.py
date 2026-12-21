"""Lab 3: authentication and authorization for the bank agent's tools.

    python3 lab03_authn_authz.py
    python3 lab03_authn_authz.py --mine
"""

from _cli import load, parser, table, title
from fixtures import CUSTOMER, NOW, POLICY


def main(argv=None):
    a = parser(__doc__.splitlines()[0]).parse_args(argv)
    lab = load("lab03", a.mine)

    title("Step 1: is the token real and meant for us? (the signature is checked by a library first)")
    tests = [("as issued", CUSTOMER), ("another issuer", dict(CUSTOMER, iss="https://evil.example/")),
             ("expired 2 minutes ago", dict(CUSTOMER, exp=NOW - 120))]
    for label, claims in tests:
        print(f"  {label:<22} -> {lab.token_valid(claims, NOW, CUSTOMER['iss'], 'agent-api')}")

    title("Step 2: may this customer do this, to this account, now?")
    rows = []
    for action, owner, amount, amr in [("read_balance", "cust-17", 0, ["pwd"]), ("read_balance", "cust-99", 0, ["pwd"]),
                                       ("transfer", "cust-17", 200, ["pwd"]), ("transfer", "cust-17", 200, ["pwd", "mfa"]),
                                       ("transfer", "cust-17", 9000, ["pwd", "mfa"]), ("close_account", "cust-17", 0, ["pwd"]),
                                       ("export_all_customers", "cust-17", 0, ["pwd"])]:
        claims = dict(CUSTOMER, amr=amr)
        rows.append({"action": action, "account of": owner, "amount": amount, "signed in with": "+".join(amr),
                     "decision": lab.authorize(claims, action, owner, amount, POLICY)})
    table(rows, ["action", "account of", "amount", "signed in with", "decision"])
    print("Checkpoint: the model proposes a tool call; this code, not the model, decides. Where does it run?")


if __name__ == "__main__":
    main()
