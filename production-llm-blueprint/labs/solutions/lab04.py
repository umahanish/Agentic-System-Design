"""Lab 4 (step 08): zero trust between services. No call is trusted because of where it comes from.
Each call must carry a verified workload identity (mutual TLS), and a policy must allow that identity
to reach that service and port. Anything not allowed is denied."""


def principal(spiffe_id: str):
    """The Istio principal for a SPIFFE id, or None when the id is not of the form
    spiffe://<trust domain>/ns/<namespace>/sa/<service account>.
    Example: principal("spiffe://cluster.local/ns/agent-banking/sa/agent")
             -> "cluster.local/ns/agent-banking/sa/agent" """
    prefix = "spiffe://"
    if not spiffe_id or not spiffe_id.startswith(prefix):
        return None
    parts = spiffe_id[len(prefix):].split("/")
    if len(parts) != 5 or parts[1] != "ns" or parts[3] != "sa" or not all(parts):
        return None
    return spiffe_id[len(prefix):]


def allowed(call: dict, policies: list) -> bool:
    """True only if the call used mTLS, its source has a valid identity, and some policy for the
    call's dest_ns and port lists that principal. call: {"source", "mtls", "dest_ns", "port"}.
    policies: [{"dest_ns", "port", "principals": [...]}].
    Example: allowed({"source": None, "mtls": False, "dest_ns": "x", "port": 1}, []) -> False"""
    who = principal(call.get("source") or "")
    if not call.get("mtls") or who is None:
        return False
    return any(p["dest_ns"] == call["dest_ns"] and p["port"] == call["port"] and who in p["principals"]
               for p in policies)


def audit(calls: list, policies: list) -> tuple:
    """(number allowed, indexes of the denied calls) for a list of observed calls.
    Example: audit([], []) -> (0, [])"""
    denied = [i for i, call in enumerate(calls) if not allowed(call, policies)]
    return (len(calls) - len(denied), denied)


def least_privilege(calls: list) -> list:
    """Learn then lock: write the smallest policies that allow exactly the observed calls that had mTLS
    and a valid identity. One policy per (dest_ns, port), principals sorted, policies sorted by
    dest_ns then port.
    Example: least_privilege([{"source": "spiffe://cluster.local/ns/a/sa/b", "mtls": True,
             "dest_ns": "m", "port": 8000}]) -> [{"dest_ns": "m", "port": 8000,
             "principals": ["cluster.local/ns/a/sa/b"]}]"""
    seen = {}
    for call in calls:
        who = principal(call.get("source") or "")
        if call.get("mtls") and who:
            seen.setdefault((call["dest_ns"], call["port"]), set()).add(who)
    return [{"dest_ns": ns, "port": port, "principals": sorted(who)} for (ns, port), who in sorted(seen.items())]
