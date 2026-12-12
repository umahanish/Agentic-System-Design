// A tiny rule-based stand-in for Claude, used when no API key is set.
//
// It is NOT a language model. It reads the keyword rules in mock-rules.js
// and returns responses in the same shape as the Messages API (text and
// tool_use blocks, plus usage), so every other layer (authorization, MCP,
// PII routing, tracing, cost, evals) runs exactly as it would with Claude.
//
// It even follows the one prompt rule the Step 11 eval guards: if the
// sub-agent's system prompt says "always confirm the __REGRESSION_KEYWORD__",
// it asks before calling __REGRESSION_TOOL__. Remove that line from the
// prompt and the eval fails, in mock mode as well as with Claude.

const RULES = require("./mock-rules");
const { estimateTokens } = require("../cost/cost-tracker");

let counter = 0;
const nextId = () => `toolu_mock_${Date.now().toString(36)}_${++counter}`;

const AFFIRM = /\b(yes|yeah|yep|confirm|confirmed|correct|that's right|go ahead)\b/i;
const FOLLOW_UP = /\b(yes|yeah|yep|correct|right|confirm|that|it|one|same)\b/i;

function textOf(content) {
  if (typeof content === "string") return content;
  return (content || []).map(b => b.text || b.content || "").join(" ");
}

function hits(text, keywords) {
  const lower = text.toLowerCase();
  return keywords.some(k => lower.includes(k));
}

function largestNumber(text) {
  const nums = (text.replace(/(\d),(\d)/g, "$1$2").match(/\d+(?:\.\d+)?/g) || []).map(Number);
  return nums.length ? Math.max(...nums) : null;
}

function extractInput(toolRule, text) {
  const input = {};
  for (const [param, spec] of Object.entries(toolRule.params || {})) {
    if (spec.type === "number") {
      const n = largestNumber(text);
      if (n !== null) input[param] = n;
    } else {
      const re = new RegExp(spec.pattern || "\\bto\\s+(.+)$", "i");
      const m = text.match(re);
      if (m) input[param] = m[1].trim().replace(/[?.!]+$/, "");
    }
  }
  return input;
}

function message(content, input) {
  const outText = JSON.stringify(content);
  return {
    id: `msg_mock_${++counter}`,
    type: "message",
    role: "assistant",
    model: "mock",
    content,
    stop_reason: content.some(b => b.type === "tool_use") ? "tool_use" : "end_turn",
    usage: { input_tokens: estimateTokens(input), output_tokens: estimateTokens(outText) }
  };
}

function routeTurn(messages) {
  const userTexts = messages.filter(m => m.role === "user" && typeof m.content === "string").map(m => m.content);
  const current = userTexts[userTexts.length - 1] || "";
  const pick = text => Object.entries(RULES.routing).filter(([, kws]) => hits(text, kws)).map(([agent]) => agent);

  let agents = pick(current);
  let request = current;
  if (agents.length === 0 && FOLLOW_UP.test(current)) {
    // Step 8: use the conversation history to understand a follow-up.
    for (let i = userTexts.length - 2; i >= 0 && agents.length === 0; i--) {
      agents = pick(userTexts[i]);
      if (agents.length) request = `${userTexts[i]} (then asked: "${current}")`;
    }
  }
  if (agents.length === 0) {
    return [{ type: "text", text: RULES.clarify }];
  }
  return agents.map(agent => ({ type: "tool_use", id: nextId(), name: agent, input: { request } }));
}

function subAgentTurn(system, messages, tools) {
  const last = messages[messages.length - 1];
  if (Array.isArray(last.content) && last.content.some(b => b.type === "tool_result")) {
    const results = last.content.filter(b => b.type === "tool_result").map(b => String(b.content));
    return [{ type: "text", text: results.join("\n") }];
  }

  const text = textOf(last.content);
  const tool = tools.find(t => RULES.tools[t.name] && hits(text, RULES.tools[t.name].keywords));
  if (!tool) {
    return [{ type: "text", text: "That's outside what I can help with here, so I'll pass it back." }];
  }

  const rule = RULES.tools[tool.name];
  if (
    RULES.confirmFirst &&
    tool.name === RULES.confirmFirst.tool &&
    system.toLowerCase().includes(`always confirm the ${RULES.confirmFirst.keyword}`) &&
    !AFFIRM.test(text)
  ) {
    return [{ type: "text", text: `Before I go ahead, can you confirm the ${RULES.confirmFirst.keyword} we have on file is still correct?` }];
  }

  const input = extractInput(rule, text);
  const missing = (tool.input_schema.required || []).filter(p => input[p] === undefined);
  if (missing.length) {
    return [{ type: "text", text: `Sure. What ${missing[0].replace(/_/g, " ")} should I use?` }];
  }
  return [{ type: "tool_use", id: nextId(), name: tool.name, input }];
}

function synthesize(messages) {
  const text = textOf(messages[messages.length - 1].content);
  const parts = text
    .split(/\n(?=\[[a-z_]+\]: )/)
    .map(p => p.match(/^\[[a-z_]+\]: ([\s\S]*)$/))
    .filter(Boolean)
    .map(m => m[1].trim());
  return [{ type: "text", text: parts.join("\n") || text }];
}

async function mockMessage({ system, messages, tools }) {
  const input = JSON.stringify({ system, messages });
  let content;
  if (tools && tools.length && tools.every(t => t.name.endsWith("_agent"))) {
    content = routeTurn(messages);
  } else if (tools && tools.length) {
    content = subAgentTurn(system || "", messages, tools);
  } else {
    content = synthesize(messages);
  }
  return message(content, input);
}

module.exports = { mockMessage, largestNumber };
