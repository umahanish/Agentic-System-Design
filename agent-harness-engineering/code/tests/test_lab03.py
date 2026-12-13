"""Lab 3: the permission gate."""

from helpers import check, commands_run, workspace
from permissions import PermissionPolicy, rule_matches


def test_rule_matching():
    """Rules match a tool name, and optionally a pattern on its command or path"""
    check(rule_matches("edit_file", "edit_file", {"path": "x"}), "a bare tool name matches every call to that tool")
    check(not rule_matches("edit_file", "read_file", {"path": "x"}), "a rule never matches another tool")
    check(rule_matches("run_command(rm *)", "run_command", {"command": "rm -rf /"}), "'rm *' should match 'rm -rf /'")
    check(not rule_matches("run_command(rm *)", "run_command", {"command": "df -h"}), "'rm *' must not match 'df -h'")
    check(rule_matches("read_file(secrets/*)", "read_file", {"path": "secrets/.env"}), "patterns match paths too")


def test_deny_wins_even_in_bypass():
    """Deny rules apply in every mode, bypassPermissions included"""
    p = PermissionPolicy("bypassPermissions", deny=["run_command(rm *)"])
    d = p.check("run_command", {"command": "rm -rf /var/log"})
    check(d.behavior == "deny" and d.source == "deny_rule", "check deny rules first, before the mode")
    check(p.check("run_command", {"command": "df -h"}).allowed, "bypassPermissions allows what no rule denies")


def test_ask_rules_go_to_the_approver():
    """Ask rules call the approver; no approver means deny"""
    asked = []

    def approver(name, tool_input, reason):
        asked.append(name)
        return False

    p = PermissionPolicy("bypassPermissions", ask=["edit_file"], can_use_tool=approver)
    d = p.check("edit_file", {"path": "config/backup.yaml"})
    check(asked == ["edit_file"] and d.behavior == "deny", "ask rules come before the mode and call can_use_tool")
    p = PermissionPolicy("default", ask=["edit_file"])
    check(p.check("edit_file", {"path": "x"}).behavior == "deny", "with no approver, an ask becomes a deny")


def test_plan_mode():
    """plan mode allows reading and nothing else"""
    p = PermissionPolicy("plan", allow=["edit_file"])
    check(p.check("read_file", {"path": "x"}, read_only=True).allowed, "plan mode allows read-only tools")
    check(not p.check("edit_file", {"path": "x"}).allowed, "plan mode denies changes, even with an allow rule")


def test_dont_ask_and_accept_edits():
    """dontAsk never asks; acceptEdits allows edits"""
    called = []
    p = PermissionPolicy("dontAsk", allow=["run_command(df *)"], can_use_tool=lambda *a: called.append(a) or True)
    check(p.check("run_command", {"command": "df -h"}).allowed, "allow rules still allow in dontAsk")
    check(not p.check("run_command", {"command": "reboot"}).allowed and not called,
          "dontAsk denies what is not pre-approved and never calls the approver")
    p = PermissionPolicy("acceptEdits")
    check(p.check("edit_file", {"path": "x"}).allowed, "acceptEdits allows edit_file without asking")
    check(not p.check("run_command", {"command": "reboot"}).allowed, "acceptEdits does not allow commands")


def test_default_mode():
    """default: read-only runs, allow rules run, everything else asks"""
    p = PermissionPolicy("default", allow=["run_command(df *)"], can_use_tool=lambda n, i, r: n == "edit_file")
    check(p.check("list_files", {}, read_only=True).allowed, "read-only tools are pre-approved")
    check(p.check("run_command", {"command": "df -h"}).source == "allow_rule", "allow rules come before the approver")
    d = p.check("edit_file", {"path": "x"})
    check(d.allowed and d.source == "approver", "anything else goes to the approver (can_use_tool)")


def test_end_to_end_cleanup():
    """The cleanup task: rm is denied and never runs, the agent falls back to logrotate"""
    from build import build_harness
    from mock_model import TASKS, MockModel

    with workspace() as ws:
        r = build_harness(MockModel(), ws, hooks=False, subagents=False).run(TASKS["cleanup"])
        check(not any(c.startswith("rm ") for c in commands_run(ws)), "the rm command must never reach run_command")
        check(r.subtype == "success" and "logrotate" in r.text, f"the agent should fall back to logrotate: {r.text}")
