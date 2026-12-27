"""sandbox/runner.py: run a short Python program away from the agent's own code and data.

What keeps it apart:
  * a fresh temporary folder under sandbox/workspace/ for each run, deleted afterwards
  * a separate process started with `python -I` (ignores your environment and user packages)
  * an empty environment: no DATABASE_URL, no keys
  * a time limit, and on Linux and macOS limits on memory, CPU time and file size

This is a teaching sandbox, not a security boundary for strangers' code. In the container (lab 3) it
also runs as a non-root user with a read-only file system; in production you would run code in its
own short-lived container or a gVisor or Firecracker sandbox (blueprint step 08).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WORKSPACE = Path(os.getenv("SANDBOX_DIR", Path(__file__).resolve().parent / "workspace"))
MAX_OUTPUT = 4000


def _limits() -> None:  # runs in the child process just before Python starts (POSIX only)
    import resource

    cpu = int(os.getenv("SANDBOX_CPU_SECONDS", "5"))
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1_000_000, 1_000_000))  # files up to 1 MB
    if sys.platform != "darwin":  # macOS does not support an address-space limit
        resource.setrlimit(resource.RLIMIT_AS, (512_000_000, 512_000_000))


def run_python(code: str, timeout: float | None = None) -> dict:
    timeout = timeout or float(os.getenv("SANDBOX_TIMEOUT", "10"))
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="run-", dir=WORKSPACE))
    try:
        (folder / "main.py").write_text(code, encoding="utf-8")
        env = {"PATH": os.environ.get("PATH", ""), "HOME": str(folder), "PYTHONIOENCODING": "utf-8",
               "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")}  # Windows needs SYSTEMROOT to start Python
        try:
            # A fixed command: this Python, ignoring the environment, running main.py in the temp folder.
            proc = subprocess.run(  # noqa: S603
                [sys.executable, "-I", "main.py"], cwd=folder, env=env, capture_output=True, text=True,
                timeout=timeout, preexec_fn=_limits if os.name == "posix" else None, check=False)
        except subprocess.TimeoutExpired:
            return {"exit_code": None, "stdout": "", "stderr": f"stopped after {timeout:g} seconds",
                    "timed_out": True}
        return {"exit_code": proc.returncode, "stdout": proc.stdout[:MAX_OUTPUT],
                "stderr": proc.stderr[-MAX_OUTPUT:], "timed_out": False}
    finally:
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    print(run_python("print(sum(range(10)))"))
