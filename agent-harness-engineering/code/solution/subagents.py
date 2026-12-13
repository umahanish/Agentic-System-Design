"""Lab 6: subagents. A child agent with a fresh context and fewer tools.

The parent calls a tool named Agent (same name as in the Claude Agent SDK). The
harness then runs a whole new agent loop for the child:

  * fresh context: the child sees only its own system prompt and the prompt
    string the parent wrote. It does not see the parent's conversation, so the
    parent must put everything the child needs into that prompt.
  * its own tools: usually fewer than the parent's (a read-only researcher).
  * the same permission gate, hooks, tracer and budget as the parent. A
    subagent is not a way around the rules, and its tokens count.
  * only the child's final text comes back, as the Agent tool's result. Its
    tool calls and file reads stay out of the parent's context. That is the
    main reason to use subagents: they keep the parent's context small.
  * a depth limit, so agents cannot spawn agents forever.
"""

from __future__ import annotations

from dataclasses import dataclass

from tools import Tool


@dataclass
class AgentDefinition:
    description: str              # tells the parent model when to use this subagent
    prompt: str                   # the child's system prompt
    tools: list | None = None     # tool names; None = the parent's tools except Agent
    max_turns: int = 8


class SubagentRunner:
    def __init__(self, agents: dict, max_depth: int = 2, max_result_chars: int = 4000):
        self.agents = agents
        self.max_depth = max_depth
        self.max_result_chars = max_result_chars

    def tool(self) -> Tool:
        listing = "\n".join(f"- {name}: {d.description}" for name, d in sorted(self.agents.items()))
        return Tool(
            "Agent",
            "Hand a self-contained task to a subagent. It starts with a fresh context, so the prompt must "
            "contain everything it needs. Only its final answer comes back.\nAvailable subagents:\n" + listing,
            {"type": "object",
             "properties": {"subagent_type": {"type": "string", "enum": sorted(self.agents)},
                            "description": {"type": "string", "description": "A few words for the logs"},
                            "prompt": {"type": "string", "description": "The full task for the subagent"}},
             "required": ["subagent_type", "description", "prompt"]},
            self.run_subagent,
            read_only=True,  # starting a child is allowed; each of the child's tool calls is still checked
        )

    def run_subagent(self, ctx, subagent_type: str, description: str, prompt: str) -> str:
        """The Agent tool's handler. ctx.extras["harness"] is the parent harness."""
        parent = ctx.extras["harness"]
        # >>> LAB 6: Run the child and return only its final text.
        # | 1. if parent.depth + 1 > self.max_depth: raise RuntimeError("max subagent depth ... reached")
        # | 2. d = self.agents[subagent_type]; names = d.tools, or parent.registry.names() without "Agent"
        # | 3. child = parent.spawn(registry=parent.registry.subset(names), system=d.prompt,
        # |                         max_turns=d.max_turns, name=subagent_type)
        # | 4. run the SubagentStart hook, result = child.run(prompt), run the SubagentStop hook
        # | 5. text = result.text if result.ok else f"[subagent {subagent_type} stopped: {result.subtype}] {result.text}"
        # |    return text cut to self.max_result_chars
        if parent.depth + 1 > self.max_depth:
            raise RuntimeError(f"max subagent depth ({self.max_depth}) reached; do the work yourself")
        d = self.agents[subagent_type]
        names = d.tools if d.tools is not None else [n for n in parent.registry.names() if n != "Agent"]
        child = parent.spawn(registry=parent.registry.subset(names), system=d.prompt,
                             max_turns=d.max_turns, name=subagent_type)
        if parent.hooks:
            parent.hooks.run_event("SubagentStart", {"agent": subagent_type, "description": description})
        result = child.run(prompt)
        if parent.hooks:
            parent.hooks.run_event("SubagentStop", {"agent": subagent_type, "subtype": result.subtype})
        text = result.text if result.ok else f"[subagent {subagent_type} stopped: {result.subtype}] {result.text}"
        return text[: self.max_result_chars]
        # <<< LAB 6
