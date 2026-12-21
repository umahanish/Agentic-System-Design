"""Small input checks shared by the blueprint's command-line tools.

The tools run in pipelines and on laptops with arguments that a person or a pipeline typed. These checks
keep them to the files and addresses they are meant for: a file inside the current folder, this module or
the system's temporary folder,
a Kubernetes version that looks like one, and a model server on this machine (reach a cluster service
with `kubectl port-forward`, as the step pages show).
"""

from __future__ import annotations

import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

MODULE = Path(__file__).resolve().parents[1]
LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")


def roots() -> tuple[Path, ...]:
    """The folders the tools may read and write: the current folder, this module and the temporary folder."""
    return Path.cwd().resolve(), MODULE, Path(tempfile.gettempdir()).resolve()


def local_file(name: str, suffixes: tuple[str, ...], must_exist: bool = True) -> Path:
    """Resolve `name` to a file with one of `suffixes` inside one of roots(), or raise ValueError."""
    path = Path(name).resolve()
    if path.suffix.lower() not in suffixes:
        raise ValueError(f"{name!r} must end in one of {', '.join(suffixes)}")
    if not any(path.is_relative_to(r) for r in roots()):
        raise ValueError(f"{name!r} must be inside the current folder, {MODULE} or the temporary folder")
    if must_exist and not path.is_file():
        raise ValueError(f"{name!r} is not a file")
    return path


def local_dir(name: str) -> Path:
    """Resolve `name` to a folder inside one of roots(), or raise ValueError."""
    path = Path(name).resolve()
    if not any(path.is_relative_to(r) for r in roots()) or not path.is_dir():
        raise ValueError(f"{name!r} must be a folder inside the current folder, {MODULE} or the temporary folder")
    return path


def kube_version(value: str) -> str:
    """Return a clean MAJOR.MINOR.PATCH Kubernetes version, or raise ValueError."""
    m = re.fullmatch(r"v?(\d{1,2})\.(\d{1,3})\.(\d{1,3})", value.strip())
    if not m:
        raise ValueError(f"{value!r} is not a Kubernetes version like 1.35.0")
    return ".".join(str(int(part)) for part in m.groups())


def loopback_url(value: str) -> str:
    """Return http(s)://<loopback host>:<port> for a model server on this machine, or raise ValueError."""
    parts = urlsplit(value)
    scheme = next((s for s in ("http", "https") if s == parts.scheme), None)
    host = next((h for h in LOOPBACK_HOSTS if h == parts.hostname), None)
    if scheme is None or host is None:
        raise ValueError(f"{value!r} must be http(s) on {', '.join(LOOPBACK_HOSTS)}; use kubectl port-forward")
    port = int(parts.port or (443 if scheme == "https" else 80))
    return f"{scheme}://{'[::1]' if host == '::1' else host}:{port}"
