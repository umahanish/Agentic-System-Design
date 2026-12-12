// Step 13: "A bill that tripled"
//
// Two failure modes this guards against:
//  1. Cost creep: every LLM call (coordinator, each sub-agent, synthesis)
//     costs money. A silent per-turn regression, multiplied by a million
//     requests a day, becomes a real line on the bill.
//  2. Runaway loops: a confused agent can call the same tool over and over.
//     LLM calls are capped per user turn, not just per session.

// Rough $ per 1K tokens for the default model. Replace with the price list
// of the model you deploy.
const PRICE_PER_1K_INPUT_TOKENS_USD = Number(process.env.PRICE_PER_1K_INPUT_USD || 0.002);
const PRICE_PER_1K_OUTPUT_TOKENS_USD = Number(process.env.PRICE_PER_1K_OUTPUT_USD || 0.01);

function estimateTokens(text) {
  // About 4 characters per token: a cost signal, not billing truth. The
  // API's usage.input_tokens / output_tokens are used when present.
  return Math.ceil((text || "").length / 4);
}

class CostTracker {
  constructor(budgetCents, maxLlmCallsPerTurn) {
    this.budgetCents = budgetCents;
    this.maxLlmCallsPerTurn = maxLlmCallsPerTurn;
    this.sessionCosts = new Map(); // sessionId -> cents spent (lifetime)
  }

  getSpendCents(sessionId) {
    return this.sessionCosts.get(sessionId) || 0;
  }

  // Call before starting a new turn.
  checkBudget(sessionId) {
    const spent = this.getSpendCents(sessionId);
    if (spent >= this.budgetCents) {
      return { ok: false, reason: `Session budget of ${this.budgetCents}c used up (spent ${spent.toFixed(2)}c).` };
    }
    return { ok: true };
  }

  // Loop protection: pass the number of LLM calls made so far this turn.
  checkLoopLimit(callsSoFarThisTurn) {
    if (callsSoFarThisTurn >= this.maxLlmCallsPerTurn) {
      return { ok: false, reason: `Hit the limit of ${this.maxLlmCallsPerTurn} LLM calls for one turn, stopping to avoid a runaway loop.` };
    }
    return { ok: true };
  }

  recordUsage(sessionId, { inputText, outputText, usage }) {
    let inputTokens, outputTokens;
    if (usage && typeof usage.input_tokens === "number") {
      inputTokens = usage.input_tokens;
      outputTokens = usage.output_tokens;
    } else {
      inputTokens = estimateTokens(inputText);
      outputTokens = estimateTokens(outputText);
    }
    const costUsd =
      (inputTokens / 1000) * PRICE_PER_1K_INPUT_TOKENS_USD +
      (outputTokens / 1000) * PRICE_PER_1K_OUTPUT_TOKENS_USD;
    const costCents = costUsd * 100;
    this.sessionCosts.set(sessionId, this.getSpendCents(sessionId) + costCents);
    return { inputTokens, outputTokens, costCents };
  }
}

module.exports = { CostTracker, estimateTokens };
