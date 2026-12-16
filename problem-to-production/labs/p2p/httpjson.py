"""One small HTTP helper over urllib, so the labs need no packages."""

from __future__ import annotations

import json
import urllib.error
import urllib.request


def http_json(url: str, payload: dict | None = None, timeout: float = 30.0, token: str = "") -> tuple[int, dict | str]:
    """GET (or POST JSON when payload is given). Returns (status, parsed JSON or raw text).
    Never raises on an HTTP error status: the status is part of the answer. Raises OSError when
    nothing answers at all (connection refused, timeout)."""
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method="GET" if payload is None else "POST")
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, raw = r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read().decode()
    try:
        return status, json.loads(raw)
    except json.JSONDecodeError:
        return status, raw
