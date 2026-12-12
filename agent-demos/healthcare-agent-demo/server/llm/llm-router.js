// Step 9-10: Hybrid LLM strategy
//
// Route each call on whether the text carries PII:
//   - Clean text -> "third-party" LLM (Claude), where the real language
//     understanding happens.
//   - Text with PII (a Social Security number or medical record number) -> "self-hosted" model. In production
//     that's a model CareBridge Health runs on its own infrastructure, so the data
//     never crosses the network boundary. In the demo it's a small
//     deterministic function, so no second model is needed.

const { callClaude } = require("./claude-client");
const { detectAndRedact } = require("../security/pii-redaction");

async function selfHostedLLM({ userText }) {
  const { piiFound } = detectAndRedact(userText);
  const kinds = [...new Set(piiFound.map(p => p.type))];
  if (kinds.length) {
    return {
      text: `Thanks. I've kept those identity details inside CareBridge Health's own systems and haven't sent them anywhere else. For your safety, please don't type ID numbers in chat; our records team will verify you another way.`,
      provider: "self-hosted",
      usage: null
    };
  }
  return {
    text: "I handled that locally without sending sensitive details outside. Could you tell me a bit more about what you need?",
    provider: "self-hosted",
    usage: null
  };
}

async function routedLLMCall({ system, messages, tools, maxTokens, rawUserText, tracer }) {
  const { redactedText, piiFound } = detectAndRedact(rawUserText || "");

  if (piiFound.length > 0) {
    tracer?.log("pii_redaction", { piiFound, routedTo: "self-hosted", stage: "sub-agent" });
    const result = await selfHostedLLM({ userText: rawUserText });
    return { provider: "self-hosted", textOnly: true, text: result.text, usage: null, redactedText };
  }

  tracer?.log("llm_route", { routedTo: "third-party", stage: "sub-agent" });
  const data = await callClaude({ system, messages, tools, maxTokens });
  return { provider: "third-party", textOnly: false, data, usage: data.usage, redactedText };
}

module.exports = { routedLLMCall, selfHostedLLM };
