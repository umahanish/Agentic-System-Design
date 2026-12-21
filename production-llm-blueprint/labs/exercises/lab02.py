"""Exercise for lab 2 (steps 03 and 13): the plan gate. Read a Terraform plan as data and block the changes that a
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
    raise NotImplementedError("TODO: write kind_of()")


def summary(plan: dict) -> dict:
    """Count resources by kind_of their actions, skipping no-op and read.
    Example: summary({"resource_changes": [{"change": {"actions": ["create"]}}]}) -> {"create": 1}"""
    raise NotImplementedError("TODO: write summary()")


# The prod-only setting rules: (rule name, key in `after`, the value that breaks the rule).
PROD_SETTINGS = (
    ("public-access", "public_network_access_enabled", True),
    ("deletion-protection-off", "deletion_protection", False),
    ("force-destroy", "force_destroy", True),
)


def _values(value):
    """Every leaf value inside nested dicts and lists."""
    raise NotImplementedError("TODO: write _values()")


def violations(plan: dict, environment: str) -> list:
    """Rule names with the resource address, sorted. Rules, for every resource that is not deleted:
      open-to-world:<address>   any value in `after` is 0.0.0.0/0
      missing-tags:<address>    `after` has tags_all (or tags) without an environment and owner tag
    and in prod only:
      protected-delete:<address>  delete or replace of a PROTECTED_TYPES resource
      public-access:<address>     after.public_network_access_enabled is True
      deletion-protection-off:<address>  after.deletion_protection is False
      force-destroy:<address>     after.force_destroy is True"""
    raise NotImplementedError("TODO: write violations()")


def gate(plan: dict, environment: str) -> tuple:
    """("pass", []) when there are no violations, otherwise ("block", violations).
    Example: gate({"resource_changes": []}, "prod") -> ("pass", [])"""
    raise NotImplementedError("TODO: write gate()")
