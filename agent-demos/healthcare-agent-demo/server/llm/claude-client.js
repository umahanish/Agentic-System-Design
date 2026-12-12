// The "third-party LLM" in Step 9-10's hybrid strategy, called through the
// official Anthropic SDK. Every call is metered by the cost tracker and
// written to the trace (Steps 12 and 13).
//
// Two modes:
//   - claude: ANTHROPIC_API_KEY is set (or AGENT_MOCK=false). Real model calls.
//   - mock:   no key (or AGENT_MOCK=true). A small rule-based stand-in
//             (mock-llm.js) returns the same response shape, so the whole
//             demo, the tests and the evals run offline and free.

const { mockMessage } = require("./mock-llm");

const MODEL = process.env.ANTHROPIC_MODEL || "claude-sonnet-5-5";
const API_KEY = process.env.ANTHROPIC_API_KEY;
const EFFORT = process.env.ANTHROPIC_EFFORT || "low"; // chat-style turns do well at low effort
const FALLBACKS = process.env.ANTHROPIC_FALLBACKS || "default"; // "off" to disable

const MODE =
  process.env.AGENT_MOCK === "true" ? "mock" :
  process.env.AGENT_MOCK === "false" ? "claude" :
  API_KEY ? "claude" : "mock";

let client = null;
function getClient() {
  if (!client) {
    const sdk = require("@anthropic-ai/sdk");
    const Anthropic = sdk.default || sdk;
    client = new Anthropic({ apiKey: API_KEY, maxRetries: 2 }); // retries 429 and 5xx with backoff
  }
  return client;
}

async function callClaude({ system, messages, tools, maxTokens = 1024 }) {
  if (MODE === "mock") return mockMessage({ system, messages, tools });
  if (!API_KEY) {
    throw new Error("AGENT_MOCK=false but ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key.");
  }

  const request = {
    model: MODEL,
    max_tokens: maxTokens,
    system,
    messages,
    output_config: { effort: EFFORT }
  };
  if (tools && tools.length) request.tools = tools;

  let response;
  if (FALLBACKS !== "off") {
    // If the model declines a request, the API re-runs it on a fallback
    // model inside the same call instead of returning an empty answer.
    response = await getClient().beta.messages.create({
      ...request,
      betas: ["server-side-fallback-2026-07-01"],
      fallbacks: FALLBACKS
    });
  } else {
    response = await getClient().messages.create(request);
  }

  if (response.stop_reason === "refusal") {
    return {
      ...response,
      content: [{ type: "text", text: "I'm not able to help with that request here. A member of our team can help instead." }]
    };
  }
  return response;
}

module.exports = { callClaude, MODEL, MODE };
