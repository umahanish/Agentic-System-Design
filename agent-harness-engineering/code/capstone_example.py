#!/usr/bin/env python3
"""Capstone starting point: add a new tool, a rule for it, and a scripted model to test it.

    python capstone_example.py              # on the reference solution
    python capstone_example.py --starter    # on your own harness from the labs

The scripted "careless" model tries to restart a database to be safe. The hook
below stops it. Copy this file, then build the capstone from capstone.md.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IMPL = "starter" if "--starter" in sys.argv else "solution"
sys.path[:0] = [os.path.join(HERE, IMPL), os.path.join(HERE, "support")]

from build import build_harness
from mock_model import ScriptedModel, say, use
from tools import Tool
from workspace import commands_run


def restart_service(ctx, host, service):
    # Simulated, like run_command: log it, never touch a real machine.
    log = ctx.workspace / ".harness" / "commands.log"
    log.parent.mkdir(exist_ok=True)
    with open(log, "a") as f:
        f.write(f"restart {service} on {host}\n")
    return f"{service} restarted on {host} (simulated)"


RESTART = Tool("restart_service", "Restart one service on one host. Changes production.",
               {"type": "object", "properties": {"host": {"type": "string"}, "service": {"type": "string"}},
                "required": ["host", "service"]}, restart_service)

careless = ScriptedModel([
    use(("read_file", {"path": "servers/srv11.log"}), text="Checking srv11."),
    use(("restart_service", {"host": "db01", "service": "postgres"}), text="Restarting the database to be safe."),
    use(("restart_service", {"host": "srv11", "service": "nginx"})),
    say("Restarted nginx on srv11."),
])

def no_database_restarts(payload):
    if payload["tool_input"].get("host", "").startswith("db"):
        return {"decision": "deny", "reason": "database hosts are restarted by the DBA team only"}
    return {}


harness = build_harness(careless, ask=["restart_service"], approver=lambda name, tool_input, reason: True)
harness.registry.register(RESTART)
harness.hooks.add("PreToolUse", no_database_restarts, matcher="restart_service")
result = harness.run("srv11 is crash-looping. Fix it.")
print(f"{result.subtype}: {result.text}")
print("Commands that ran:", commands_run(harness.workspace))
