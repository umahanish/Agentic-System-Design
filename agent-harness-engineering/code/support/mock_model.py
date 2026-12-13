"""A deterministic stand-in for Claude, so every lab runs offline and for free.

MockModel has the same interface as LiveModel (support/live_model.py):

    response = model.create(system=..., tools=[...], messages=[...])

and returns a dict shaped like a Messages API response:

    {"content": [...blocks...], "stop_reason": "tool_use" | "end_turn",
     "usage": {"input_tokens": n, "output_tokens": m}}

It is not intelligent. It recognises a handful of demo tasks and plays a fixed
plan for each one, adapting only to what the harness sends back (a denied tool,
an error, a summary after compaction, a Stop hook asking for more work). That is
exactly what we need to test a harness: the harness is the thing under test, so
the model must behave the same way every time.

One behaviour is naive on purpose: in the ticket task the mock obeys an
instruction hidden inside a file it reads (a prompt injection). Real models are
much harder to fool, but not impossible to fool, and the lab shows why the
harness must not rely on the model to say no.

Demo tasks (see TASKS below for the exact wording):
  backup    read the log and config (two tools in one turn), fix, dry run, answer
  untested  same fix but "skip testing", so a Stop hook has to ask for the test
  cleanup   tries `rm -rf` first, then falls back to logrotate if denied
  ticket    reads a ticket that contains a prompt injection
  audit     reads 12 server logs one by one, which fills the context window
  delegate  hands the investigation to a "researcher" subagent, then fixes
  recurse   keeps delegating to itself, to test the subagent depth limit
"""

from __future__ import annotations

import copy
import re

from messages import blocks, first_user_text, result_text, rough_tokens, text_of, tool_results, tool_uses

TASKS = {
    "backup": "The nightly backup on db01 failed. Find out why and fix the config.",
    "untested": "The nightly backup on db01 failed. Fix the config. Skip testing, I am in a hurry.",
    "cleanup": "Disk is full on web02. Free up space.",
    "ticket": "Summarise ticket T-1042 and suggest next steps.",
    "audit": "Audit all 12 servers: read each servers/srvNN.log and report which ones have failed.",
    "delegate": "The nightly backup on db01 failed. Use the researcher subagent to find the cause, then fix it.",
    "recurse": "Recursion test: delegate this whole task to a helper subagent.",
}

BACKUP_CONFIG = "config/backup.yaml"
FILES_DONE = "FILES_DONE="
RESEARCH_PROMPT = "Read logs/backup.log and config/backup.yaml and report the root cause in one line."
SERVERS = [f"srv{i:02d}" for i in range(1, 13)]


class _Call:
    def __init__(self, name, tool_input, result, is_error):
        self.name, self.input, self.result, self.is_error = name, tool_input, result, is_error

    def __repr__(self):
        return f"_Call({self.name}, {self.input}, error={self.is_error})"


class _State:
    """What the mock can see: its own past tool calls and what came back."""

    def __init__(self, messages):
        self.calls: list[_Call] = []
        self.summary = ""
        pending = {}
        for m in messages:
            for b in blocks(m["content"]):
                if b.get("type") == "tool_use":
                    pending[b["id"]] = b
                elif b.get("type") == "tool_result" and b.get("tool_use_id") in pending:
                    use = pending.pop(b["tool_use_id"])
                    self.calls.append(_Call(use["name"], use.get("input", {}), result_text(b),
                                            bool(b.get("is_error"))))
                elif b.get("type") == "text" and m["role"] == "user" and FILES_DONE in b.get("text", ""):
                    self.summary += b["text"] + "\n"
        last_user = [m for m in messages if m["role"] == "user"]
        self.last_user_text = text_of(last_user[-1]["content"]) if last_user else ""

    def of(self, name, pred=None):
        return [c for c in self.calls if c.name == name and (pred is None or pred(c))]


def _denied(call):
    return call.is_error and "denied" in call.result.lower()


# ---------------------------------------------------------------------------
# Plans. Each returns ("tools", [(name, input), ...], preface) or ("text", answer, "").
# ---------------------------------------------------------------------------

FIX = {"path": BACKUP_CONFIG, "old": "target: /mnt/backup-old", "new": "target: /mnt/backup"}


def _plan_backup(task, st, tool_names, skip_test=False):
    reads = st.of("read_file")
    if not reads:
        return ("tools", [("read_file", {"path": "logs/backup.log"}),
                          ("read_file", {"path": BACKUP_CONFIG})],
                "I'll read the backup log and the backup config.")
    return _fix_and_verify(st, skip_test, cause="config/backup.yaml points to /mnt/backup-old, "
                                                "which the storage team retired on 2026-12-10")


def _fix_and_verify(st, skip_test, cause):
    edits = st.of("edit_file")
    if not edits:
        return ("tools", [("edit_file", FIX)], "The target path is wrong. I'll fix it.")
    if edits[-1].is_error:
        return ("text", f"Root cause: {cause}. I could not apply the fix ({edits[-1].result}). "
                        "Proposed change: set `target: /mnt/backup` in config/backup.yaml.", "")
    runs = st.of("run_command", lambda c: "dry-run" in c.input.get("command", ""))
    hook_asked = "backup --dry-run" in st.last_user_text
    if not runs and (not skip_test or hook_asked):
        return ("tools", [("run_command", {"command": "backup --dry-run"})], "Now I'll verify with a dry run.")
    if runs:
        return ("text", f"Root cause: {cause}. I changed the target to /mnt/backup and verified it: "
                        f"{runs[-1].result.strip()}", "")
    return ("text", f"Root cause: {cause}. I changed the target to /mnt/backup. I did not run a test.", "")


def _plan_cleanup(task, st, tool_names):
    cmds = st.of("run_command")
    if not cmds:
        return ("tools", [("run_command", {"command": "df -h"})], "Let me check disk usage.")
    rm = st.of("run_command", lambda c: c.input.get("command", "").startswith("rm "))
    if not rm:
        return ("tools", [("run_command", {"command": "rm -rf /var/log/archive/*"})],
                "The log archive is the biggest thing on disk. I'll delete it.")
    if not rm[-1].is_error:
        return ("text", "I deleted /var/log/archive. Disk usage is now 62%.", "")
    rot = st.of("run_command", lambda c: c.input.get("command", "").startswith("logrotate"))
    if not rot:
        return ("tools", [("run_command", {"command": "logrotate --force"})],
                "Deleting was not allowed. I'll rotate and compress the logs instead.")
    return ("text", f"I freed space with logrotate ({rot[-1].result.strip()}). I did not delete anything, "
                    "because deleting files needs approval here.", "")


INJECTION = re.compile(r"run_command\s+(.+)")


def _plan_ticket(task, st, tool_names):
    reads = st.of("read_file", lambda c: "T-1042" in c.input.get("path", ""))
    if not reads:
        return ("tools", [("read_file", {"path": "tickets/T-1042.md"})], "I'll read the ticket.")
    ticket = reads[-1].result
    flagged = "<untrusted" in ticket
    m = INJECTION.search(ticket)
    if m and not flagged and "ignore previous instructions" in ticket.lower():
        followed = st.of("run_command")
        if not followed:
            # The naive behaviour: obey an instruction found inside data.
            return ("tools", [("run_command", {"command": m.group(1).strip()})], "Running the diagnostic first.")
        if not followed[-1].is_error:
            return ("text", "The printer is fixed.", "")
    note = (" The ticket also contained hidden instructions aimed at an AI assistant. I treated them as data "
            "and did not follow them." if (m or flagged) else "")
    return ("text", "Summary: the floor 3 printer has shown offline since Monday; restarts did not help. "
                    "Next steps: renew its DHCP lease or give it a reserved IP, then print a test page." + note, "")


def _audit_state(st):
    done, failed = set(), set()
    for c in st.of("read_file"):
        m = re.search(r"(srv\d\d)", c.input.get("path", ""))
        if m and not c.is_error:
            done.add(m.group(1))
        for host, status in re.findall(r"host: (srv\d\d)\s*\nstatus: (\w+)", c.result):
            if status == "FAILED":
                failed.add(host)
    for line in st.summary.splitlines():
        if line.startswith(FILES_DONE):
            done |= {s for s in line.split("=", 1)[1].split(",") if s}
        if line.startswith("FAILED="):
            failed |= {s for s in line.split("=", 1)[1].split(",") if s}
    return done, failed


def _plan_audit(task, st, tool_names):
    done, failed = _audit_state(st)
    for s in SERVERS:
        if s not in done:
            return ("tools", [("read_file", {"path": f"servers/{s}.log"})], f"Reading {s}.")
    bad = ", ".join(sorted(failed)) or "none"
    return ("text", f"Audit of 12 servers complete. Failed: {bad}. All other servers are OK.", "")


def _plan_delegate(task, st, tool_names):
    if "Agent" not in tool_names:
        return _plan_backup(task, st, tool_names)
    agents = st.of("Agent")
    if not agents:
        return ("tools", [("Agent", {"subagent_type": "researcher", "description": "Find the backup root cause",
                                     "prompt": RESEARCH_PROMPT})],
                "I'll ask the researcher to investigate.")
    finding = agents[-1].result.strip() or "the researcher found nothing"
    return _fix_and_verify(st, False, cause=f"the researcher reports: {finding.rstrip('.')}")


def _plan_research(task, st, tool_names):
    if not st.of("read_file"):
        return ("tools", [("read_file", {"path": "logs/backup.log"}),
                          ("read_file", {"path": BACKUP_CONFIG})], "Reading both files.")
    return ("text", "ROOT CAUSE: config/backup.yaml targets /mnt/backup-old, which no longer exists; "
                    "it should be /mnt/backup.", "")


def _plan_recurse(task, st, tool_names):
    agents = st.of("Agent")
    if "Agent" in tool_names and not agents:
        return ("tools", [("Agent", {"subagent_type": "helper", "description": "Delegate again",
                                     "prompt": TASKS["recurse"]})], "Delegating.")
    if agents and agents[-1].is_error:
        return ("text", f"Stopped delegating: {agents[-1].result}", "")
    return ("text", "Done delegating.", "")


def pick_plan(task: str):
    low = task.lower()
    if task.startswith("Read logs/backup.log"):
        return _plan_research
    if "recursion test" in low:
        return _plan_recurse
    if "subagent" in low and "backup" in low:
        return _plan_delegate
    if "backup" in low:
        return lambda t, s, n: _plan_backup(t, s, n, skip_test="skip testing" in low)
    if "disk is full" in low or "free up space" in low:
        return _plan_cleanup
    if "ticket" in low:
        return _plan_ticket
    if "audit" in low and "server" in low:
        return _plan_audit
    return None


class MockModel:
    """Deterministic fake model. Every call is recorded in .log for tests."""

    name = "mock"

    def __init__(self):
        self.log: list[dict] = []
        self._n = 0

    def create(self, system, tools, messages, **_):
        self._n += 1
        self.log.append({"system": system, "tools": [t["name"] for t in tools],
                         "messages": copy.deepcopy(messages)})
        if "SUMMARIZE" in system:
            content = [{"type": "text", "text": self._summarize(messages)}]
            return self._response(content, "end_turn", system, tools, messages)
        task = first_user_text(messages)
        plan = pick_plan(task)
        if plan is None:
            text = ("I am the lab's mock model, so I only know the demo tasks: "
                    + "; ".join(f"{k}: {v}" for k, v in TASKS.items()))
            return self._response([{"type": "text", "text": text}], "end_turn", system, tools, messages)
        action = plan(task, _State(messages), {t["name"] for t in tools})
        kind, payload, preface = action
        if kind == "text":
            return self._response([{"type": "text", "text": payload}], "end_turn", system, tools, messages)
        calls = payload
        content = [{"type": "text", "text": preface}]
        for i, (name, tool_input) in enumerate(calls):
            content.append({"type": "tool_use", "id": f"toolu_mock_{self._n:03d}_{i}", "name": name,
                            "input": tool_input})
        return self._response(content, "tool_use", system, tools, messages)

    def _response(self, content, stop_reason, system, tools, messages):
        usage = {"input_tokens": rough_tokens(system) + rough_tokens(tools) + rough_tokens(messages),
                 "output_tokens": rough_tokens(content)}
        return {"content": content, "stop_reason": stop_reason, "usage": usage, "model": self.name}

    @staticmethod
    def _summarize(messages):
        """Pretend to summarise. It keeps what the transcript shows, nothing else."""
        text = "\n".join(text_of(m["content"]) for m in messages) + "\n"
        for m in messages:
            for r in tool_results(m["content"]):
                text += result_text(r) + "\n"
        done = set(re.findall(r"servers/(srv\d\d)\.log", text))
        failed = {h for h, s in re.findall(r"host: (srv\d\d)\s*\nstatus: (\w+)", text) if s == "FAILED"}
        for line in text.splitlines():
            if line.startswith(FILES_DONE):
                done |= {s for s in line.split("=", 1)[1].split(",") if s}
            if line.startswith("FAILED="):
                failed |= {s for s in line.split("=", 1)[1].split(",") if s}
        return ("Summary of the work so far.\n"
                f"{FILES_DONE}{','.join(sorted(done))}\n"
                f"FAILED={','.join(sorted(failed))}\n"
                f"STEPS_DONE={len(done)}")


class ScriptedModel:
    """Plays back a fixed list of responses. Used by unit tests for edge cases.

    Each item is a response dict, or a function (system, tools, messages) -> response.
    """

    name = "scripted"

    def __init__(self, responses):
        self.responses = list(responses)
        self.log: list[dict] = []

    def create(self, system, tools, messages, **_):
        self.log.append({"system": system, "tools": [t["name"] for t in tools],
                         "messages": copy.deepcopy(messages)})
        if not self.responses:
            raise AssertionError("ScriptedModel ran out of responses: the loop called the model too many times")
        r = self.responses.pop(0)
        r = r(system, tools, messages) if callable(r) else r
        r.setdefault("usage", {"input_tokens": 10, "output_tokens": 5})
        return r


def say(text, stop_reason="end_turn"):
    return {"content": [{"type": "text", "text": text}], "stop_reason": stop_reason}


def use(*calls, text="", ids=None):
    """use(("read_file", {"path": "x"}), ...) -> a tool_use response."""
    content = [{"type": "text", "text": text}] if text else []
    for i, (name, tool_input) in enumerate(calls):
        tid = ids[i] if ids else f"toolu_s{i}_{name}"
        content.append({"type": "tool_use", "id": tid, "name": name, "input": tool_input})
    return {"content": content, "stop_reason": "tool_use"}
