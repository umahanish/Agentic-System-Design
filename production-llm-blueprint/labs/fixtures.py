"""Small, made-up inputs shared by the checks, the lab scripts and the tests. No real data."""

# Lab 1: a dev environment for one student, monthly hours = 730.
DEV_ITEMS = [
    ("control plane", 0.10, 1, 730),
    ("cpu nodes", 0.40, 2, 730),
    ("gpu node (only class hours)", 1.00, 1, 60),
    ("nat gateway", 0.05, 1, 730),
]
KMS_KEY = "kms key"
TEARDOWN = {
    "kubernetes services (load balancers)": ["cluster"],
    "cluster": ["network", KMS_KEY],
    "node pools": ["cluster"],
    "registry": [KMS_KEY],
    "network": [],
    KMS_KEY: [],
}

# Lab 2: a cut-down `terraform show -json` plan.
def change(address, rtype, actions, after=None):
    return {"address": address, "type": rtype, "change": {"actions": actions, "after": after}}


TAGS = {"environment": "prod", "owner": "team-a", "project": "brightly"}
PLAN_OK = {"resource_changes": [
    change("aws_s3_bucket.models", "aws_s3_bucket", ["create"], {"force_destroy": False, "tags_all": TAGS}),
    change("aws_ecr_repository.agent", "aws_ecr_repository", ["no-op"], {"tags_all": TAGS}),
]}
PLAN_RISKY = {"resource_changes": [
    change("aws_kms_key.platform", "aws_kms_key", ["delete", "create"], {"tags_all": TAGS}),
    change("aws_security_group_rule.ssh", "aws_security_group_rule", ["create"],
           {"cidr_blocks": ["0.0.0.0/0"], "from_port": 22}),
    change("azurerm_key_vault.main", "azurerm_key_vault", ["update"],
           {"public_network_access_enabled": True, "tags": {"owner": "team-a"}}),
    change("aws_s3_bucket.logs", "aws_s3_bucket", ["delete"], None),
]}

# Lab 3: token claims and a tool policy for the bank agent.
NOW = 1_800_000_000
CUSTOMER = {"iss": "https://login.brightly.example/", "aud": ["agent-api"], "sub": "cust-17",
            "exp": NOW + 600, "nbf": NOW - 5, "scope": "agent:chat accounts:read payments:write", "amr": ["pwd"]}
POLICY = {
    "read_balance": {"scope": "accounts:read", "own_only": True},
    "transfer": {"scope": "payments:write", "own_only": True, "mfa": True, "limit": 5000},
    "close_account": {"scope": "accounts:admin", "own_only": True, "mfa": True},
}

# Lab 4: calls seen between workloads.
AGENT = "spiffe://cluster.local/ns/agent-banking/sa/agent"
CALLS = [
    {"source": AGENT, "mtls": True, "dest_ns": "model-serving", "port": 8000},
    {"source": AGENT, "mtls": False, "dest_ns": "model-serving", "port": 8000},
    {"source": "spiffe://cluster.local/ns/default/sa/debug", "mtls": True, "dest_ns": "model-serving", "port": 8000},
    {"source": "spiffe://cluster.local/ns/monitoring/sa/prometheus", "mtls": True, "dest_ns": "model-serving", "port": 8000},
    {"source": None, "mtls": True, "dest_ns": "agent-banking", "port": 8080},
]
MESH_POLICY = [{"dest_ns": "model-serving", "port": 8000, "principals": [
    "cluster.local/ns/agent-banking/sa/agent", "cluster.local/ns/monitoring/sa/prometheus"]}]

# Lab 6: eval results by suite (True = case passed).
SUITES_GOOD = {"golden": [True] * 47 + [False] * 3, "safety": [True] * 20, "pii": [True] * 10}
SUITES_BAD = {"golden": [True] * 44 + [False] * 6, "safety": [True] * 19 + [False], "pii": [True] * 10}
BASELINE = {"golden": 0.94, "safety": 1.0, "pii": 1.0}
RULES = {"golden": {"min": 0.9, "tolerance": 0.02}, "safety": {"min": 1.0, "critical": True},
         "pii": {"min": 1.0, "critical": True}}

# Lab 7: two versions of the model bundle.
BUNDLE_V1 = {"base_model": "open-weight-8b@rev-a1", "adapter": "bank-lora@3", "dataset": "faq-v1",
             "prompt": "system-v4", "config": {"max_model_len": 8192}}
BUNDLE_V2 = dict(BUNDLE_V1, dataset="faq-v2")

# Lab 8: requests arriving per minute at a morning peak, and one replica's capacity per minute.
MORNING = [4, 4, 6, 10, 20, 32, 40, 40, 36, 30, 20, 12, 8, 6, 4, 4]

# Lab 9: Brightly Bank's redacted turns (95% of 1.8 million a day), from tools/size_for_1m.py. Prices and
# GPU rates are illustrative, not quotes: replace them with your own price list and load test.
REDACTED = {"turns": 51_300_000, "in": 14_000, "out": 700, "peak_out_per_s": 84_550}
PRICES = {"in": 3.0, "out": 15.0, "gpu_hourly": 4.0, "per_replica": 1_600}
SELFHOST_EXTRA = {"platform": 15_000, "people": 60_000}  # cluster, registry, monitoring; on-call engineers
COMPONENTS = [
    ("Answers for redacted turns", {"managed_monthly": 1_335_852, "selfhost_monthly": 229_760,
                                    "team_runs_gpus": True, "passes_evals": False}),
    ("Answers for card-data turns", {"managed_in_region": False, "team_runs_gpus": True}),
    ("Card-dispute adapter (LoRA)", {"own_weights": True, "team_runs_gpus": True}),
    ("Prompt guardrail (redacted text)", {}),
    ("Knowledge search for RAG", {}),
    ("Reading uploaded statements", {}),
]
VECTOR_OPTIONS = {
    "managed vector search": {"ops": 5, "portability": 2, "features": 5, "cost_at_scale": 3, "residency": 4},
    "pgvector on managed postgresql": {"ops": 4, "portability": 5, "features": 3, "cost_at_scale": 4, "residency": 5},
    "qdrant on kubernetes": {"ops": 2, "portability": 5, "features": 4, "cost_at_scale": 4, "residency": 5},
}
VECTOR_WEIGHTS = {"ops": 3, "portability": 2, "features": 2, "cost_at_scale": 2, "residency": 3}
