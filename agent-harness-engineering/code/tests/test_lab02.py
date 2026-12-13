"""Lab 2: tools."""

from pathlib import Path

from helpers import check, commands_run, workspace
from tools import Tool, ToolRegistry, default_registry, safe_path


def test_definitions_sorted():
    """definitions() lists name, description and input_schema, sorted by name"""
    with workspace() as ws:
        defs = default_registry(ws).definitions()
        names = [d["name"] for d in defs]
        check(names == sorted(names), "sort the definitions by name so the request prefix never changes")
        check(all(set(d) == {"name", "description", "input_schema"} for d in defs),
              "send only name, description and input_schema; the handler never goes to the model")


def test_unknown_tool():
    """An unknown tool name comes back as an error result, not an exception"""
    with workspace() as ws:
        r = default_registry(ws).execute("delete_everything", {})
        check(r.is_error and "Unknown tool" in r.content, "return ToolResult('Unknown tool: ...', is_error=True)")
        check("read_file" in r.content, "list the available tools so the model can recover")


def test_validation():
    """Missing or mistyped fields are reported to the model"""
    with workspace() as ws:
        reg = default_registry(ws)
        r = reg.execute("read_file", {})
        check(r.is_error and "path" in r.content, "a missing required field must give an is_error result naming it")
        r = reg.execute("read_file", {"path": 42})
        check(r.is_error and "string" in r.content, "a field of the wrong type must give an is_error result")
        check(reg.validate(reg.get("read_file"), "not a dict") is not None, "input that is not a dict is invalid")


def test_handler_errors_become_results():
    """A crashing handler gives an is_error result and the harness keeps going"""
    def boom(ctx, **kw):
        raise ValueError("disk on fire")

    with workspace() as ws:
        reg = ToolRegistry(ws).register(Tool("boom", "x", {"type": "object", "properties": {}}, boom))
        r = reg.execute("boom", {})
        check(r.is_error and "disk on fire" in r.content, "catch exceptions from the handler and return them as is_error")


def test_output_limit_and_spill():
    """Long output is cut, and the full text is saved where the model can read it"""
    with workspace() as ws:
        reg = default_registry(ws, max_output_chars=500)
        r = reg.execute("read_file", {"path": "servers/srv01.log"})
        check(not r.is_error, "reading an existing file should work")
        check(len(r.content) < 800, "cut the output to about max_output_chars (plus a short note)")
        check(r.content.startswith("host: srv01"), "keep the start of the output")
        check(".harness/spill/" in r.content, "the note must name the spill file")
        spill = ws / r.content.split("saved to ")[1].rstrip("]").strip()
        check(spill.exists() and len(spill.read_text()) > 3000, "save the FULL output to the spill file")


def test_path_jail():
    """Paths outside the workspace are refused"""
    with workspace() as ws:
        for bad in ["../outside.txt", "/etc/passwd", "logs/../../x"]:
            try:
                safe_path(ws, bad)
            except PermissionError:
                continue
            raise AssertionError(f"FIX: safe_path must raise PermissionError for {bad!r}")
        check(safe_path(ws, "logs/backup.log") == (ws / "logs/backup.log").resolve(), "paths inside are fine")
        (ws / "link").symlink_to("/etc")
        r = default_registry(ws).execute("read_file", {"path": "link/hostname"})
        check(r.is_error, "a symlink that leads outside the workspace must be refused too (use realpath)")


def test_builtin_tools():
    """edit_file and run_command behave, and commands are logged"""
    with workspace() as ws:
        reg = default_registry(ws)
        r = reg.execute("edit_file", {"path": "config/backup.yaml", "old": "target: /mnt/backup-old",
                                      "new": "target: /mnt/backup"})
        check(not r.is_error, f"edit_file should succeed, got {r.content}")
        check("target: /mnt/backup\n" in (ws / "config/backup.yaml").read_text(), "edit_file should change the file")
        r = reg.execute("run_command", {"command": "backup --dry-run"})
        check("DRY RUN OK" in r.content, "the dry run should pass after the fix")
        check(commands_run(ws) == ["backup --dry-run"], "run_command logs every command it runs")


def test_end_to_end_unsafe():
    """The backup task works end to end (needs Lab 1). Permissions come in Lab 3."""
    from build import build_harness
    from mock_model import TASKS, MockModel

    with workspace() as ws:
        h = build_harness(MockModel(), ws, policy="unsafe", hooks=False, subagents=False)
        r = h.run(TASKS["backup"])
        check(r.subtype == "success", f"expected success, got {r.subtype}: {r.text}")
        check("target: /mnt/backup\n" in Path(ws, "config/backup.yaml").read_text(), "the config should be fixed")
