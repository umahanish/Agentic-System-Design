"""A fresh copy of the lab workspace for every run, so labs never change the originals."""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "workspace"


def fresh_workspace() -> Path:
    root = Path(tempfile.mkdtemp(prefix="harness-ws-"))
    dest = root / "workspace"
    shutil.copytree(TEMPLATE, dest)
    return dest


def commands_run(workspace: Path) -> list[str]:
    """Every command the run_command tool really executed, in order."""
    log = Path(workspace) / ".harness" / "commands.log"
    return log.read_text().splitlines() if log.exists() else []


def cleanup(workspace: Path) -> None:
    shutil.rmtree(Path(workspace).parent, ignore_errors=True)


def is_inside(path: Path, root: Path) -> bool:
    path, root = Path(os.path.realpath(path)), Path(os.path.realpath(root))
    return path == root or root in path.parents
