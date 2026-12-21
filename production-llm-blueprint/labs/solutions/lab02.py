"""Lab 2 (steps 03 and 13): the plan gate. Read a Terraform plan as data and block the changes that a
reviewer could miss in a long diff: deleting what must never go, opening things to the internet,
and switching safety settings off in production."""

PROTECTED_TYPES = {
    "aws_s3_bucket", "aws_kms_key", "aws_eks_cluster",
    "azurerm_key_vault", "azurerm_storage_account", "azurerm_kubernetes_cluster",
    "google_kms_crypto_key", "google_storage_bucket", "google_container_cluster",
}
REQUIRED_TAGS = ("environment", "owner")
OPEN = "0.0.0.0/0"


def kind_of(actions: list) -> str:
    """One word for a resource's planned actions: create, update, delete, replace or no-op.
    Example: kind_of(["delete", "create"]) -> "replace" """
    if set(actions) == {"delete", "create"}:
        return "replace"
    return actions[0] if len(actions) == 1 else "+".join(actions)


def summary(plan: dict) -> dict:
    """Count resources by kind_of their actions, skipping no-op and read.
    Example: summary({"resource_changes": [{"change": {"actions": ["create"]}}]}) -> {"create": 1}"""
    counts = {}
    for rc in plan.get("resource_changes", []):
        kind = kind_of(rc["change"]["actions"])
        if kind not in ("no-op", "read"):
            counts[kind] = counts.get(kind, 0) + 1
    return counts


# The prod-only setting rules: (rule name, key in `after`, the value that breaks the rule).
PROD_SETTINGS = (
    ("public-access", "public_network_access_enabled", True),
    ("deletion-protection-off", "deletion_protection", False),
    ("force-destroy", "force_destroy", True),
)


def _values(value):
    """Every leaf value inside nested dicts and lists."""
    if isinstance(value, dict):
        for v in value.values():
            yield from _values(v)
    elif isinstance(value, list):
        for v in value:
            yield from _values(v)
    else:
        yield value


def violations(plan: dict, environment: str) -> list:
    """Rule names with the resource address, sorted. Rules, for every resource that is not deleted:
      open-to-world:<address>   any value in `after` is 0.0.0.0/0
      missing-tags:<address>    `after` has tags_all (or tags) without an environment and owner tag
    and in prod only:
      protected-delete:<address>  delete or replace of a PROTECTED_TYPES resource
      public-access:<address>     after.public_network_access_enabled is True
      deletion-protection-off:<address>  after.deletion_protection is False
      force-destroy:<address>     after.force_destroy is True"""
    prod = environment == "prod"
    found = []
    for rc in plan.get("resource_changes", []):
        addr, kind = rc["address"], kind_of(rc["change"]["actions"])
        after = rc["change"].get("after") or {}
        if prod and kind in ("delete", "replace") and rc["type"] in PROTECTED_TYPES:
            found.append(f"protected-delete:{addr}")
        if kind == "delete":
            continue
        if OPEN in {v for v in _values(after) if isinstance(v, str)}:
            found.append(f"open-to-world:{addr}")
        tags = after.get("tags_all", after.get("tags"))
        if isinstance(tags, dict) and not all(t in tags for t in REQUIRED_TAGS):
            found.append(f"missing-tags:{addr}")
        if prod:
            found += [f"{rule}:{addr}" for rule, key, bad in PROD_SETTINGS if after.get(key) is bad]
    return sorted(found)


def gate(plan: dict, environment: str) -> tuple:
    """("pass", []) when there are no violations, otherwise ("block", violations).
    Example: gate({"resource_changes": []}, "prod") -> ("pass", [])"""
    found = violations(plan, environment)
    return ("block" if found else "pass", found)
