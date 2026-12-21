"""Lab 7: the model registry: content ids, versions, one-step promotion and rollback.

    python3 lab07_model_registry.py
    python3 lab07_model_registry.py --mine
"""

from _cli import load, parser, title
from fixtures import BUNDLE_V1, BUNDLE_V2


def main(argv=None):
    a = parser(__doc__.splitlines()[0]).parse_args(argv)
    lab = load("lab07", a.mine)
    title("Step 1: the bundle is the model")
    for name, bundle in (("v1", BUNDLE_V1), ("v2", BUNDLE_V2)):
        print(f"  {name}: id {lab.content_id(bundle)}  {bundle}")
    kind = lab.change_kind(BUNDLE_V1, BUNDLE_V2)
    print(f"  change: {kind} -> version {lab.next_version('1.4.2', kind)} (was 1.4.2)")

    title("Step 2: promotion, one stage at a time")
    for args in [("dev", "staging", "promote", 0), ("dev", "prod", "promote", 2),
                 ("staging", "prod", "block", 2), ("staging", "prod", "promote", 1), ("staging", "prod", "promote", 2)]:
        print(f"  {args[0]:>7} -> {args[1]:<7} gate={args[2]:<7} approvals={args[3]}: {lab.can_promote(*args)}")

    title("Step 3: what do we roll back to?")
    history = [("1.3.0", "prod"), ("1.4.2", "staging"), ("1.4.2", "prod"), ("1.5.0", "staging")]
    print("  history:", history)
    print("  if 1.4.2 misbehaves in prod, roll back to:", lab.rollback_target(history, "prod"))


if __name__ == "__main__":
    main()
