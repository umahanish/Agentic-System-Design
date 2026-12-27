"""agent.py: the harness. It chooses the model, builds the prompt and runs the agent loop.

Folder layout (one job per file or folder, the same layout as Claude Managed Agents):

    agent.py          this file: the harness and the model choice
    instructions.md   the system prompt
    skills/           playbooks, loaded only when a message needs one
    sandbox/          a separate folder and process for running code
    middleware/       code that runs before and after the model and each tool
    tools/mcp.py      tools from a remote MCP server
    channels/         where people reach the agent: the terminal and a web API
    schedules/        jobs that run on a timer
    memory.py         what the agent keeps between conversations

Try it in a terminal (from this folder):
    MODEL_PROVIDER=fake python -m channels.cli      # no model needed
    python -m channels.cli                          # uses the local Ollama model from lab 1
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from memory import Memory
from middleware import Middleware, default_stack
from sandbox.runner import run_python
from tools.mcp import MCPTools

HERE = Path(__file__).resolve().parent
MAX_STEPS = int(os.getenv("MAX_STEPS", "4"))  # model calls in one turn, at most
HISTORY_TURNS = 10  # earlier messages the model sees from this conversation


# --------------------------------------------------------------------------------------------
# 1. The model. Pick one with MODEL_PROVIDER. Every model returns the same small dictionary:
#    {"content": "text", "tool_calls": [{"id": "...", "name": "...", "arguments": {...}}]}
# --------------------------------------------------------------------------------------------


def _get_json(url: str, timeout: float = 5) -> dict:
    with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310 - URL comes from settings
        return json.loads(resp.read().decode("utf-8"))


class OpenAICompatibleModel:
    """Any server with the OpenAI chat API: Ollama on your laptop, or vLLM in the cloud."""

    def __init__(self, base_url: str, model: str, api_key: str = ""):
        self.base_url = base_url.rstrip("/")
        self.name = model
        self.api_key = api_key

    def chat(self, messages: list[dict], tools: list[dict]) -> dict:
        body = {"model": self.name, "messages": messages, "stream": False}
        if tools:
            body["tools"] = tools
        req = urllib.request.Request(
            self.base_url + "/v1/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json",
                     **({"Authorization": f"Bearer {self.api_key}"} if self.api_key else {})},
        )
        with urllib.request.urlopen(req, timeout=float(os.getenv("MODEL_TIMEOUT", "180"))) as resp:  # noqa: S310
            data = json.loads(resp.read().decode("utf-8"))
        msg = data["choices"][0]["message"]
        calls = []
        for call in msg.get("tool_calls") or []:
            args = call["function"].get("arguments") or "{}"
            try:
                args = json.loads(args) if isinstance(args, str) else dict(args)
            except json.JSONDecodeError:
                args = {}
            calls.append({"id": call.get("id") or call["function"]["name"], "name": call["function"]["name"],
                          "arguments": args})
        return {"content": msg.get("content") or "", "tool_calls": calls}

    def ping(self) -> tuple[bool, str]:
        try:
            names = [m["id"] for m in _get_json(self.base_url + "/v1/models").get("data", [])]
        except (OSError, ValueError) as err:
            return False, f"cannot reach {self.base_url}: {err}"
        if any(n == self.name or n.split(":")[0] == self.name for n in names):
            return True, f"{self.name} is loaded at {self.base_url}"
        return False, f"{self.base_url} answers, but has no model called {self.name} (it has: {names})"


class FakeModel:
    """Answers without any model, so tests and slow laptops can run every lab. Not clever on purpose."""

    name = "fake"

    def chat(self, messages: list[dict], tools: list[dict]) -> dict:
        last = messages[-1]
        if last["role"] == "tool":
            return {"content": f"The tool returned: {last['content'][:300]}", "tool_calls": []}
        text = last["content"]
        code = re.search(r"```(?:python)?\n(.*?)```", text, re.S)
        if code and any(t["function"]["name"] == "run_python" for t in tools):
            return {"content": "", "tool_calls": [{"id": "fake-1", "name": "run_python",
                                                   "arguments": {"code": code.group(1)}}]}
        return {"content": f"(fake model) You asked: {text[:200]}", "tool_calls": []}

    def ping(self) -> tuple[bool, str]:
        url = os.getenv("MODEL_URL", "")
        if not url:
            return True, "fake model: answers without a download"
        try:  # still check that the model server is reachable, so the network path is tested
            version = _get_json(url.rstrip("/") + "/api/version").get("version", "?")
        except (OSError, ValueError) as err:
            return False, f"fake model, but cannot reach the model server {url}: {err}"
        return True, f"fake model answers; model server at {url} is reachable (Ollama {version})"


def choose_model():
    """MODEL_PROVIDER: ollama (default, lab 1), openai (vLLM or any OpenAI-compatible server), fake."""
    provider = os.getenv("MODEL_PROVIDER", "ollama").lower()
    if provider == "fake":
        return FakeModel()
    if provider in ("ollama", "openai"):
        return OpenAICompatibleModel(
            base_url=os.getenv("MODEL_URL", "http://localhost:11434"),
            model=os.getenv("MODEL_NAME", "coding-helper"),
            api_key=os.getenv("MODEL_API_KEY", ""),
        )
    raise ValueError(f"MODEL_PROVIDER={provider!r}: use ollama, openai or fake")


# --------------------------------------------------------------------------------------------
# 2. Skills: playbooks in skills/*.md. A skill is added to the prompt only when a message
#    mentions one of its triggers, so the prompt stays short.
# --------------------------------------------------------------------------------------------


@dataclass
class Skill:
    name: str
    description: str
    triggers: list[str]
    body: str


def load_skills(folder: Path = HERE / "skills") -> list[Skill]:
    skills = []
    for path in sorted(folder.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        head, _, body = text.partition("\n---\n")
        meta = dict(line.split(":", 1) for line in head.strip("-\n").splitlines() if ":" in line)
        meta = {k.strip(): v.strip() for k, v in meta.items()}
        skills.append(Skill(meta.get("name", path.stem), meta.get("description", ""),
                            [t.strip().lower() for t in meta.get("triggers", "").split(",") if t.strip()],
                            body.strip()))
    return skills


def pick_skills(skills: list[Skill], message: str) -> list[Skill]:
    lowered = message.lower()
    return [s for s in skills if any(t in lowered for t in s.triggers)]


# --------------------------------------------------------------------------------------------
# 3. The agent loop.
# --------------------------------------------------------------------------------------------

BUILT_IN_TOOLS = [
    {"type": "function", "function": {
        "name": "run_python",
        "description": "Run a short Python program in the sandbox and get its output. Use it to check code.",
        "parameters": {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]}}},
    {"type": "function", "function": {
        "name": "save_note",
        "description": "Save a short note to remember in later conversations.",
        "parameters": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}},
]


@dataclass
class Agent:
    model: object = field(default_factory=choose_model)
    memory: Memory = field(default_factory=Memory)
    mcp: MCPTools = field(default_factory=MCPTools)
    middleware: list[Middleware] = field(default_factory=default_stack)
    instructions: str = field(default_factory=lambda: (HERE / "instructions.md").read_text(encoding="utf-8"))
    skills: list[Skill] = field(default_factory=load_skills)

    def tool_specs(self) -> list[dict]:
        return BUILT_IN_TOOLS + self.mcp.specs()

    def call_tool(self, name: str, arguments: dict, session_id: str) -> str:
        for mw in self.middleware:
            mw.before_tool(name, arguments)
        if name == "run_python":
            result = json.dumps(run_python(str(arguments.get("code", ""))))
        elif name == "save_note":
            self.memory.add_note(session_id, str(arguments.get("text", ""))[:500])
            result = "saved"
        elif self.mcp.has(name):
            result = self.mcp.call(name, arguments)
        else:
            result = f"unknown tool {name}"
        for mw in self.middleware:
            result = mw.after_tool(name, result)
        return result

    def commands(self, session_id: str, text: str) -> str | None:
        """Slash commands skip the model, so you can test each part on its own."""
        if text == "/tools":
            return ", ".join(t["function"]["name"] for t in self.tool_specs())
        if text == "/notes":
            return "\n".join(self.memory.notes(session_id)) or "no notes yet"
        if text.startswith("/run "):
            return json.dumps(run_python(text[5:]))
        if text.startswith("/tool "):
            name, _, raw = text[6:].partition(" ")
            try:
                args = json.loads(raw) if raw.strip() else {}
            except json.JSONDecodeError:
                return 'arguments must be JSON, for example: /tool word_count {"text": "hello world"}'
            return self.call_tool(name, args, session_id)
        return None

    def system_prompt(self, session_id: str, skills: list[Skill]) -> str:
        parts = [self.instructions.strip()]
        notes = self.memory.notes(session_id)
        if notes:
            parts.append("Notes you saved earlier:\n" + "\n".join(f"- {n}" for n in notes[-5:]))
        for skill in skills:
            parts.append(f"Skill: {skill.name}\n{skill.body}")
        return "\n\n".join(parts)

    def run(self, session_id: str, user_text: str) -> dict:
        for mw in self.middleware:
            user_text = mw.before_turn(session_id, user_text)
        answer = self.commands(session_id, user_text.strip())
        used_skills: list[Skill] = []
        tools_used: list[str] = []
        if answer is None:
            used_skills = pick_skills(self.skills, user_text)
            messages = [{"role": "system", "content": self.system_prompt(session_id, used_skills)}]
            messages += self.memory.history(session_id, HISTORY_TURNS)
            messages.append({"role": "user", "content": user_text})
            tools = self.tool_specs()
            answer = "I stopped after too many steps. Try a simpler question."
            for _ in range(MAX_STEPS):
                reply = self.model.chat(messages, tools)
                if not reply["tool_calls"]:
                    answer = reply["content"].strip() or "(the model gave an empty answer)"
                    break
                messages.append({"role": "assistant", "content": reply["content"], "tool_calls": [
                    {"id": c["id"], "type": "function",
                     "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
                    for c in reply["tool_calls"]]})
                for call in reply["tool_calls"]:
                    tools_used.append(call["name"])
                    result = self.call_tool(call["name"], call["arguments"], session_id)
                    messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
        for mw in self.middleware:
            answer = mw.after_turn(session_id, answer)
        self.memory.add_message(session_id, "user", user_text)
        self.memory.add_message(session_id, "assistant", answer)
        return {"reply": answer, "skills": [s.name for s in used_skills], "tools": tools_used,
                "model": self.model.name}

    def check_dependencies(self) -> dict:
        """What /health/deps returns: can the agent reach each part it needs?"""
        results = {}
        for name, check in (("database", self.memory.ping), ("model", self.model.ping), ("mcp", self.mcp.ping)):
            try:
                ok, detail = check()
            except Exception as err:  # noqa: BLE001 - report any failure as a failed check
                ok, detail = False, f"{type(err).__name__}: {err}"
            results[name] = {"ok": ok, "detail": detail}
        return results


def _main() -> None:  # python agent.py "your question"
    import sys
    print(Agent().run("terminal", " ".join(sys.argv[1:]) or "Say hello in one sentence.")["reply"])


if __name__ == "__main__":
    _main()

