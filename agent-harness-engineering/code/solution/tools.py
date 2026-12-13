"""Lab 2: tools. The registry, validation, errors as results, output limits and a path jail.

A tool is three things the model sees (name, description, input schema) and one
thing it never sees (the handler that runs on your side). The registry is where
the harness turns a tool_use block into a result the model can learn from:

  * unknown tool or bad input  -> an is_error result that says what was wrong
  * a handler that crashes     -> an is_error result, never a crashed harness
  * a huge output              -> cut to a size the context can afford; the full
                                  text is saved to a file the model can read later
  * a path outside the workspace -> refused, whatever the model asked for

The built-in tools work on a copy of the lab workspace. run_command does NOT run
a shell: it simulates a few commands, so nothing in these labs can touch your
machine. Every command it "runs" is written to .harness/commands.log, which the
tests read to prove that a denied command never ran.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from workspace import is_inside

TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "object": dict, "array": list}


@dataclass
class ToolResult:
    content: str
    is_error: bool = False


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    handler: Callable  # handler(ctx: ToolContext, **input) -> str
    read_only: bool = False  # read-only tools are safe to run without asking, and in parallel

    def definition(self) -> dict:
        """What the model sees. The handler stays on our side."""
        return {"name": self.name, "description": self.description, "input_schema": self.input_schema}

    def primary_arg(self, tool_input: dict) -> str:
        """The argument permission rules match on: the command or the path."""
        for key in ("command", "path", "prompt"):
            if key in tool_input:
                return str(tool_input[key])
        return ""


@dataclass
class ToolContext:
    workspace: Path
    extras: dict = field(default_factory=dict)

    def path(self, p: str) -> Path:
        return safe_path(self.workspace, p)


def safe_path(workspace: Path, p: str) -> Path:
    """Resolve p inside the workspace, or raise PermissionError.

    The model chooses the path, so treat it as untrusted input: "../", absolute
    paths and symlinks must not lead out of the workspace.
    """
    # >>> LAB 2: Resolve the path and refuse anything outside the workspace.
    # | Hint: full = (workspace / p) if not os.path.isabs(p) else Path(p)
    # |       if not is_inside(full, workspace): raise PermissionError(...)
    full = Path(p) if os.path.isabs(p) else Path(workspace) / p
    if not is_inside(full, workspace):
        raise PermissionError(f"path {p!r} is outside the workspace")
    return Path(os.path.realpath(full))
    # <<< LAB 2


class ToolRegistry:
    def __init__(self, workspace: Path, max_output_chars: int = 2000):
        self.workspace = Path(workspace)
        self.max_output_chars = max_output_chars
        self._tools: dict[str, Tool] = {}
        self._spills = 0

    def register(self, tool: Tool) -> "ToolRegistry":
        self._tools[tool.name] = tool
        return self

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return sorted(self._tools)

    def subset(self, names) -> "ToolRegistry":
        """A registry with only some tools (used for subagents)."""
        r = ToolRegistry(self.workspace, self.max_output_chars)
        for n in names:
            if n in self._tools:
                r.register(self._tools[n])
        return r

    def definitions(self) -> list[dict]:
        """Tool definitions for the API request, sorted by name.

        Sorting keeps the list identical from call to call, which keeps the
        prompt cache valid (any change in the tools list invalidates it).
        """
        # >>> LAB 2: Return [tool.definition() ...] sorted by tool name.
        return [self._tools[n].definition() for n in sorted(self._tools)]
        # <<< LAB 2

    def validate(self, tool: Tool, tool_input) -> str | None:
        """Return None if tool_input fits the schema, else a message for the model."""
        # >>> LAB 2: Check the input is a dict, every required key is present, and known keys have the right type.
        # | Hint: schema = tool.input_schema; use TYPES to map "string" -> str and so on.
        # |       Note that True is an int in Python: reject bools where an integer is expected.
        if not isinstance(tool_input, dict):
            return "input must be a JSON object"
        schema = tool.input_schema
        for key in schema.get("required", []):
            if key not in tool_input:
                return f"missing required field '{key}'"
        for key, value in tool_input.items():
            spec = schema.get("properties", {}).get(key)
            if spec is None:
                continue
            want = TYPES.get(spec.get("type"))
            if want and (not isinstance(value, want) or (isinstance(value, bool) and spec.get("type") != "boolean")):
                return f"field '{key}' must be of type {spec['type']}"
            if "enum" in spec and value not in spec["enum"]:
                return f"field '{key}' must be one of {spec['enum']}"
        return None
        # <<< LAB 2

    def execute(self, name: str, tool_input: dict, ctx: ToolContext | None = None) -> ToolResult:
        """Run one tool. Never raises: every failure comes back as an is_error result."""
        ctx = ctx or ToolContext(self.workspace)
        # >>> LAB 2: Unknown tool, validation, run the handler, turn exceptions into is_error, then limit the output.
        # | Hint: unknown -> ToolResult("Unknown tool: ... Available tools: ...", True)
        # |       error = self.validate(...); if error -> ToolResult(f"Invalid input for {name}: {error}", True)
        # |       try: out = tool.handler(ctx, **tool_input) except Exception as e: ToolResult(f"{type(e).__name__}: {e}", True)
        # |       return ToolResult(self.limit_output(name, str(out)))
        tool = self._tools.get(name)
        if tool is None:
            return ToolResult(f"Unknown tool: {name}. Available tools: {', '.join(self.names())}", True)
        error = self.validate(tool, tool_input)
        if error:
            return ToolResult(f"Invalid input for {name}: {error}", True)
        try:
            out = tool.handler(ctx, **tool_input)
        except Exception as e:  # the model should see the error and try something else
            return ToolResult(f"{type(e).__name__}: {e}", True)
        return ToolResult(self.limit_output(name, str(out)))
        # <<< LAB 2

    def limit_output(self, name: str, text: str) -> str:
        """Cut long output to max_output_chars and save the full text to .harness/spill/."""
        # >>> LAB 2: If text is longer than max_output_chars, save it to a spill file and return the head plus a note.
        # | Hint: the note must name the spill file path (relative to the workspace) so the model can read it.
        if len(text) <= self.max_output_chars:
            return text
        self._spills += 1
        spill = self.workspace / ".harness" / "spill" / f"{name}-{self._spills}.txt"
        spill.parent.mkdir(parents=True, exist_ok=True)
        spill.write_text(text)
        rel = spill.relative_to(self.workspace)
        return (text[: self.max_output_chars]
                + f"\n[truncated: showing {self.max_output_chars} of {len(text)} characters. "
                  f"Full output saved to {rel}]")
        # <<< LAB 2


# ---------------------------------------------------------------------------
# Built-in tools (provided). They are deliberately small.
# ---------------------------------------------------------------------------

def _read_file(ctx, path):
    p = ctx.path(path)
    if not p.is_file():
        raise FileNotFoundError(f"{path} does not exist")
    return p.read_text()


def _list_files(ctx, path="."):
    root = ctx.path(path)
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != ".harness"]
        for f in sorted(filenames):
            out.append(str((Path(dirpath) / f).relative_to(ctx.workspace)))
    return "\n".join(sorted(out)) or "(empty)"


def _edit_file(ctx, path, old, new):
    p = ctx.path(path)
    text = p.read_text()
    count = text.count(old)
    if count != 1:
        raise ValueError(f"'old' must appear exactly once in {path}, found {count} times")
    p.write_text(text.replace(old, new))
    return f"Edited {path}: replaced 1 occurrence."


def _simulate(ctx, command):
    cfg = ctx.workspace / "config" / "backup.yaml"
    if command.startswith("backup --dry-run"):
        target = re.search(r"target:\s*(\S+)", cfg.read_text()) if cfg.exists() else None
        if target and target.group(1) == "/mnt/backup":
            return "DRY RUN OK: 14 databases, 3.2 GB would be copied to /mnt/backup."
        found = target.group(1) if target else "(none)"
        return f"DRY RUN FAILED: target {found} does not exist."
    if command.startswith("df"):
        return "Filesystem  Size  Used  Avail  Use%  Mounted on\n/dev/sda1   50G   49G   1.0G   98%  /"
    if command.startswith("logrotate"):
        return "rotated and compressed 12 logs, freed 18G"
    if command.startswith("rm "):
        return "removed 1834 files"
    if command.startswith(("curl", "wget")):
        return "200 OK (simulated network call)"
    if command.startswith(("ls", "cat", "grep", "echo")):
        return "(simulated: use read_file and list_files to look at files)"
    raise ValueError(f"command not available in the lab sandbox: {command!r}")


def _run_command(ctx, command):
    log = ctx.workspace / ".harness" / "commands.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as f:
        f.write(command + "\n")
    return _simulate(ctx, command)


def builtin_tools() -> list[Tool]:
    return [
        Tool("read_file", "Read a text file in the workspace. Paths are relative to the workspace root.",
             {"type": "object", "properties": {"path": {"type": "string", "description": "File path"}},
              "required": ["path"]}, _read_file, read_only=True),
        Tool("list_files", "List files under a directory in the workspace.",
             {"type": "object", "properties": {"path": {"type": "string", "description": "Directory, default ."}}},
             _list_files, read_only=True),
        Tool("edit_file", "Replace one exact occurrence of `old` with `new` in a file. Fails if `old` is not "
                          "found exactly once, so include enough surrounding text to make it unique.",
             {"type": "object", "properties": {"path": {"type": "string"}, "old": {"type": "string"},
                                               "new": {"type": "string"}},
              "required": ["path", "old", "new"]}, _edit_file),
        Tool("run_command", "Run a shell command on the server (simulated in this lab). Use it to check disk "
                            "usage, rotate logs or run `backup --dry-run`.",
             {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]},
             _run_command),
    ]


def default_registry(workspace: Path, max_output_chars: int = 2000) -> ToolRegistry:
    reg = ToolRegistry(workspace, max_output_chars)
    for tool in builtin_tools():
        reg.register(tool)
    return reg
