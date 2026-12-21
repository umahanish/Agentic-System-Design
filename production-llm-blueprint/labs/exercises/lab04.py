"""Exercise for lab 4 (step 08): zero trust between services. No call is trusted because of where it comes from.
Each call must carry a verified workload identity (mutual TLS), and a policy must allow that identity
to reach that service and port. Anything not allowed is denied."""


def principal(spiffe_id: str):
    """The Istio principal for a SPIFFE id, or None when the id is not of the form
    spiffe://<trust domain>/ns/<namespace>/sa/<service account>.
    Example: principal("spiffe://cluster.local/ns/agent-banking/sa/agent")
             -> "cluster.local/ns/agent-banking/sa/agent" """
    raise NotImplementedError("TODO: write principal()")


def allowed(call: dict, policies: list) -> bool:
    """True only if the call used mTLS, its source has a valid identity, and some policy for the
    call's dest_ns and port lists that principal. call: {"source", "mtls", "dest_ns", "port"}.
    policies: [{"dest_ns", "port", "principals": [...]}].
    Example: allowed({"source": None, "mtls": False, "dest_ns": "x", "port": 1}, []) -> False"""
    raise NotImplementedError("TODO: write allowed()")


def audit(calls: list, policies: list) -> tuple:
    """(number allowed, indexes of the denied calls) for a list of observed calls.
    Example: audit([], []) -> (0, [])"""
    raise NotImplementedError("TODO: write audit()")


def least_privilege(calls: list) -> list:
    """Learn then lock: write the smallest policies that allow exactly the observed calls that had mTLS
    and a valid identity. One policy per (dest_ns, port), principals sorted, policies sorted by
    dest_ns then port.
    Example: least_privilege([{"source": "spiffe://cluster.local/ns/a/sa/b", "mtls": True,
             "dest_ns": "m", "port": 8000}]) -> [{"dest_ns": "m", "port": 8000,
             "principals": ["cluster.local/ns/a/sa/b"]}]"""
    raise NotImplementedError("TODO: write least_privilege()")
