// Runner for server/evals/eval-suite.js. Prints a pass/fail report and
// exits non-zero if anything fails, so it works as a CI gate.
//
//   npm run evals                  -> mock LLM if no API key (free, offline)
//   AGENT_MOCK=false npm run evals -> real Claude calls (needs ANTHROPIC_API_KEY)

require("dotenv").config();
const { randomUUID } = require("node:crypto");
const { cases, costTracker } = require("./eval-suite");
const coordinator = require("../agents/coordinator-agent");
const { startTrace, getTrace } = require("../observability/tracer");
const { MODE } = require("../llm/claude-client");

async function main() {
  console.log(`Running ${cases.length} evals against the real coordinator (LLM mode: ${MODE})\n`);
  let passed = 0;
  let failed = 0;

  for (const testCase of cases) {
    const requestId = randomUUID();
    const sessionId = `eval-${requestId}`;
    const tracer = startTrace(requestId, { evalCase: testCase.name });
    const callBudget = { count: 0 };

    if (testCase.setup) testCase.setup();

    try {
      const result = await coordinator.handleTurn({
        userText: testCase.userText,
        userId: testCase.userId,
        stepUpVerified: false,
        costTracker,
        sessionId,
        tracer,
        callBudget,
        conversationHistory: testCase.history || [],
        sharedState: {}
      });
      tracer.finish({ outcome: "eval_complete" });

      const trace = getTrace(requestId);
      testCase.assert(trace, result);
      console.log(`PASS  ${testCase.name}`);
      passed++;
    } catch (err) {
      console.log(`FAIL  ${testCase.name}`);
      console.log(`      ${err.message}`);
      failed++;
    } finally {
      if (testCase.teardown) testCase.teardown();
    }
  }

  console.log(`\n${passed} passed, ${failed} failed`);
  process.exit(failed > 0 ? 1 : 0);
}

main();
