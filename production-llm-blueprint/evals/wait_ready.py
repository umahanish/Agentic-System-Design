#!/usr/bin/env python3
"""Wait until a model server answers GET /health with 200 (vLLM, the mock model server).

    python3 wait_ready.py http://127.0.0.1:8000 --timeout 600

Exit code 0 when ready, 1 on timeout. Loading weights can take minutes: give it time.
"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request


def ready(base_url: str) -> bool:
    try:
        with urllib.request.urlopen(base_url.rstrip("/") + "/health", timeout=5) as resp:  # noqa: S310
            return resp.status == 200
    except (urllib.error.URLError, OSError):
        return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("base_url")
    ap.add_argument("--timeout", type=float, default=300)
    a = ap.parse_args(argv)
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
