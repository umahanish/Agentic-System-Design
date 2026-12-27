"""Unit tests for the coding agent. Offline: no model, no Docker, no network.

Run from app/:   python -m unittest discover -s tests -v
"""

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

import _paths  # noqa: F401 - sets sys.path

os.environ["MODEL_PROVIDER"] = "fake"
os.environ.pop("MODEL_URL", None)
os.environ.pop("MCP_URL", None)

import agent as agent_mod  # noqa: E402
from memory import Memory  # noqa: E402
from middleware.limits import LimitReached, Limits  # noqa: E402
from middleware.redact import redact  # noqa: E402
from sandbox.runner import run_python  # noqa: E402
from tools.mcp import MCPTools  # noqa: E402


def new_agent(tmp: str) -> agent_mod.Agent:
    return agent_mod.Agent(model=agent_mod.FakeModel(), memory=Memory(f"sqlite:///{tmp}/m.db"), mcp=MCPTools(""))


class LayoutTest(unittest.TestCase):
    def test_folder_follows_the_managed_agents_layout(self):
        root = Path(_paths.APP) / "coding-agent"
        for name in ("agent.py", "instructions.md", "skills", "sandbox", "middleware", "tools/mcp.py",
                     "channels", "schedules", "memory.py"):
            self.assertTrue((root / name).exists(), f"coding-agent/{name} is missing")


class AgentTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.agent = new_agent(self.tmp)

    def test_plain_question_is_answered_and_saved(self):
        out = self.agent.run("s1", "What is a list?")
        self.assertIn("What is a list?", out["reply"])
        self.assertEqual([m["role"] for m in self.agent.memory.history("s1")], ["user", "assistant"])

    def test_skill_is_loaded_only_when_needed(self):
        self.assertEqual(self.agent.run("s1", "Please explain this loop")["skills"], ["explain-code"])
        self.assertEqual(self.agent.run("s1", "Hello")["skills"], [])

    def test_model_tool_call_runs_in_the_sandbox(self):
        out = self.agent.run("s1", "Check this:\n```python\nprint(6 * 7)\n```")
        self.assertEqual(out["tools"], ["run_python"])
        self.assertIn('\\"stdout\\": \\"42', json.dumps(out["reply"]))

    def test_slash_commands_skip_the_model(self):
        self.assertIn("run_python", self.agent.run("s1", "/tools")["reply"])
        self.assertEqual(json.loads(self.agent.run("s1", "/run print(2 ** 5)")["reply"])["stdout"], "32\n")
        self.agent.run("s1", '/tool save_note {"text": "likes short answers"}')
        self.assertIn("likes short answers", self.agent.run("s1", "/notes")["reply"])
        self.assertIn("arguments must be JSON", self.agent.run("s1", "/tool save_note {bad")["reply"])

    def test_saved_notes_reach_the_prompt(self):
        self.agent.memory.add_note("s1", "prefers Python")
        self.assertIn("prefers Python", self.agent.system_prompt("s1", []))

    def test_secrets_never_reach_memory(self):
        self.agent.run("s1", "my card is 4111 1111 1111 1111 and mail a.b@example.com")
        saved = self.agent.memory.history("s1")[0]["content"]
        self.assertNotIn("4111", saved)
        self.assertNotIn("example.com", saved)

    def test_dependencies_report(self):
        deps = self.agent.check_dependencies()
        self.assertEqual(set(deps), {"database", "model", "mcp"})
        self.assertTrue(all(d["ok"] for d in deps.values()))

    def test_unreachable_mcp_server_is_reported_not_fatal(self):
        self.agent.mcp = MCPTools("http://127.0.0.1:9/mcp")
        self.assertEqual(self.agent.tool_specs(), agent_mod.BUILT_IN_TOOLS)
        self.assertFalse(self.agent.check_dependencies()["mcp"]["ok"])

    def test_choose_model(self):
        os.environ["MODEL_PROVIDER"] = "ollama"
        try:
            model = agent_mod.choose_model()
            self.assertIsInstance(model, agent_mod.OpenAICompatibleModel)
            self.assertEqual(model.name, "coding-helper")
            os.environ["MODEL_PROVIDER"] = "nope"
            with self.assertRaises(ValueError):
                agent_mod.choose_model()
        finally:
            os.environ["MODEL_PROVIDER"] = "fake"


class PartsTest(unittest.TestCase):
    def test_sandbox_output_error_and_timeout(self):
        self.assertEqual(run_python("print('hi')")["stdout"], "hi\n")
        self.assertIn("ZeroDivisionError", run_python("1/0")["stderr"])
        self.assertTrue(run_python("while True: pass", timeout=1)["timed_out"])

    def test_sandbox_sees_no_secrets(self):
        os.environ["DATABASE_URL_TEST_SECRET"] = "s3cret"
        try:
            out = run_python("import os; print(os.environ.get('DATABASE_URL_TEST_SECRET'))")
        finally:
            del os.environ["DATABASE_URL_TEST_SECRET"]
        self.assertEqual(out["stdout"], "None\n")

    def test_redact(self):
        self.assertEqual(redact("key sk-ant-abcdefghijk123 here"), "key [api key] here")

    def test_limits(self):
        limits = Limits(max_chars=10, max_tool_calls=1)
        with self.assertRaises(LimitReached):
            limits.before_turn("s", "x" * 11)
        limits.before_turn("s", "ok")
        limits.before_tool("a", {})
        with self.assertRaises(LimitReached):
            limits.before_tool("b", {})

    def test_memory_counts(self):
        memory = Memory(f"sqlite:///{tempfile.mkdtemp()}/m.db")
        memory.add_message("a", "user", "1")
        memory.add_message("b", "user", "2")
        self.assertEqual(memory.counts_since(24), (2, 2))


class WebChannelTest(unittest.TestCase):
    """Start the real web API on a free port and call it like the UI does."""

    @classmethod
    def setUpClass(cls):
        from http.server import ThreadingHTTPServer

        from channels import web

        web.AGENT = new_agent(tempfile.mkdtemp())
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def call(self, path, body=None):
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode() if body else None,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read())

    def test_health_chat_history(self):
        self.assertEqual(self.call("/health"), (200, {"status": "ok"}))
        status, deps = self.call("/health/deps")
        self.assertEqual(status, 200, deps)
        status, out = self.call("/chat", {"session_id": "w1", "message": "hello"})
        self.assertEqual(status, 200)
        self.assertIn("hello", out["reply"])
        status, hist = self.call("/history?session_id=w1")
        self.assertEqual(len(hist["messages"]), 2)

    def test_bad_requests(self):
        self.assertEqual(self.call("/chat", {"nope": 1})[0], 400)
        self.assertEqual(self.call("/missing")[0], 404)
        self.assertEqual(self.call("/chat", {"message": "x" * 5000})[0], 400)  # over MAX_MESSAGE_CHARS


if __name__ == "__main__":
    unittest.main()
