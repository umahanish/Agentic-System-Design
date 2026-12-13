"""Shared helpers for the lab checks."""

from __future__ import annotations

from contextlib import contextmanager

from workspace import cleanup, commands_run, fresh_workspace  # noqa: F401


def check(condition, fix: str):
    """assert with a message that tells the student what to change."""
    if not condition:
        raise AssertionError("FIX: " + fix)


@contextmanager
def workspace():
    ws = fresh_workspace()
    try:
        yield ws
    finally:
        cleanup(ws)


def fake_executor(log=None, content="ok", is_error=False):
    """An execute_tool for Lab 1: records each block and returns a fixed result."""
    log = [] if log is None else log

    def execute(block):
        log.append(block)
        return {"type": "tool_result", "tool_use_id": block["id"], "content": f"{content} {block['name']}",
                "is_error": is_error}

    execute.log = log
    return execute
