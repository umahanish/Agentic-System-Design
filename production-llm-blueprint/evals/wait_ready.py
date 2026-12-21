#!/usr/bin/env python3
"""Wait until a model server answers GET /health with 200 (vLLM, the mock model server).

    python3 wait_ready.py http://127.0.0.1:8000 --timeout 600

Exit code 0 when ready, 1 on timeout. Loading weights can take minutes: give it time. Only servers on this
machine are accepted: reach one in the cluster with `kubectl port-forward` first.
"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from _safe import loopback_url  # noqa: E402


def ready(base_url: str) -> bool:
    """True when GET <base_url>/health answers 200. base_url comes from loopback_url()."""
    try:
        with urllib.request.urlopen(f"{loopback_url(base_url)}/health", timeout=5) as resp:  # noqa: S310
            return resp.status == 200
    except OSError:  # URLError, timeouts and refused connections are all OSError
        return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("base_url")
    ap.add_argument("--timeout", type=float, default=300)
    a = ap.parse_args(argv)
    try:
        loopback_url(a.base_url)
    except ValueError as err:
        ap.error(str(err))
    deadline = time.monotonic() + a.timeout
    while time.monotonic() < deadline:
        if ready(a.base_url):
            print("ready:", a.base_url)
            return 0
        time.sleep(3)
    print(f"not ready after {a.timeout:.0f} s: {a.base_url}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
