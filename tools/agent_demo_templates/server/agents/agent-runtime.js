// The engine every domain sub-agent runs on. This is where Steps 5 to 13
// meet on a single tool call:
//
//   LLM wants to call a tool
//     -> Step 7  authorize.checkAuthorization()   (policy, before execution)
//     -> if step-up needed        -> pause, ask for an OTP
//     -> if human approval needed -> enqueue, tell the user it's pending
//     -> else                     -> Step 5  MCP server runs the tool
//     -> Step 12 tracer logs every branch
//     -> Step 13 cost tracker meters every LLM call and caps the loop
//
// A "sub-agent" is just: { name, systemPrompt, mcpServer }.

const { routedLLMCall } = require("../llm/llm-router");
const { checkAuthorization } = require("../auth/authorize");
const approvalQueue = require("../approvals/approval-queue");
const { nameOf } = require("../mcp/index");
const { guardToolResult } = require("../security/prompt-injection-guard");

const MAX_AGENT_TURNS = 4;

async function runSubAgent({
  agentName,
  systemPrompt,
  mcpServer,
  userText,
  userId,
  stepUpVerified,
  costTracker,
  sessionId,
  tracer,
  callBudget, // { count } shared by every agent in this turn, for loop protection
  sharedState
}) {
  const messages = [{ role: "user", content: userText }];
  tracer.log(`${agentName}.start`, { userText });

  for (let turn = 0; turn < MAX_AGENT_TURNS; turn++) {
    const loopCheck = costTracker.checkLoopLimit(callBudget.count);
    if (!loopCheck.ok) {
      tracer.log(`${agentName}.aborted`, loopCheck.reason);
      return { text: "I had to stop to avoid overusing resources. Please try rephrasing your request.", pendingAuth: null };
    }

    callBudget.count += 1;
    const llmResult = await routedLLMCall({
      system: systemPrompt,
      messages,
      tools: mcpServer.TOOLS,
      maxTokens: 500,
      rawUserText: turn === 0 ? userText : "", // tool results are our own data; only the request is PII-checked
      tracer
    });

    if (llmResult.provider === "self-hosted") {
      // Hybrid strategy short-circuit: PII was present, so the third-party
      // LLM was never called for this content.
      costTracker.recordUsage(sessionId, { inputText: userText, outputText: llmResult.text });
      tracer.log(`${agentName}.self_hosted_reply`, llmResult.text);
      return { text: llmResult.text, pendingAuth: null };
    }

    const data = llmResult.data;
    costTracker.recordUsage(sessionId, {
      inputText: JSON.stringify(messages),
      outputText: JSON.stringify(data.content),
      usage: data.usage
    });

    const toolUseBlocks = (data.content || []).filter(b => b.type === "tool_use");

    if (toolUseBlocks.length === 0) {
      const textBlock = (data.content || []).find(b => b.type === "text");
      const finalText = textBlock ? textBlock.text : "I wasn't able to put an answer together.";
      tracer.log(`${agentName}.final_reply`, finalText);
      if (sharedState) sharedState.lastAgent = agentName;
      return { text: finalText, pendingAuth: null };
    }

    messages.push({ role: "assistant", content: data.content });
    const toolResults = [];

    for (const block of toolUseBlocks) {
      const auth = checkAuthorization({
        userId,
        toolName: block.name,
        input: block.input || {},
        stepUpVerified
      });
      tracer.log(`${agentName}.authorize`, { tool: block.name, input: block.input, decision: auth.decision, reason: auth.reason });

      if (auth.decision === "deny") {
        toolResults.push({ type: "tool_result", tool_use_id: block.id, content: auth.reason });
        continue;
      }

      if (auth.decision === "step_up_required") {
        // DEMO_SKIP_STEP_UP=true in .env skips the OTP round trip and treats
        // every step-up as verified. The authorization check above still ran,
        // and the approval rule below still applies.
        if (process.env.DEMO_SKIP_STEP_UP === "true") {
          tracer.log(`${agentName}.step_up_bypassed_demo_mode`, block.name);
          const again = checkAuthorization({ userId, toolName: block.name, input: block.input || {}, stepUpVerified: true });
          if (again.decision === "approval_required") {
            const job = approvalQueue.enqueue({ userId, sessionId, toolName: block.name, input: block.input, agentName, mcpServerName: nameOf(mcpServer), reason: again.reason });
            tracer.log(`${agentName}.approval_enqueued`, { approvalId: job.approvalId, reason: again.reason });
            toolResults.push({ type: "tool_result", tool_use_id: block.id, content: `Submitted for manual approval (reference ${job.approvalId}) because it is above the self-service limit.` });
            continue;
          }
          const rawResult = await mcpServer.callTool(block.name, block.input || {}, { userId });
          const result = guardToolResult(rawResult, { toolName: block.name, tracer, agentName });
          tracer.log(`${agentName}.tool_result`, { tool: block.name, result });
          toolResults.push({ type: "tool_result", tool_use_id: block.id, content: result });
          continue;
        }

        // Pause the whole turn. The API server asks for the OTP and resumes
        // this exact tool call once it's verified.
        tracer.log(`${agentName}.step_up_required`, block.name);
        return {
          text: null,
          pendingAuth: { agentName, mcpServerName: nameOf(mcpServer), toolName: block.name, input: block.input || {}, userText }
        };
      }

      if (auth.decision === "approval_required") {
        const job = approvalQueue.enqueue({
          userId,
          sessionId,
          toolName: block.name,
          input: block.input,
          agentName,
          mcpServerName: nameOf(mcpServer),
          reason: auth.reason
        });
        tracer.log(`${agentName}.approval_enqueued`, { approvalId: job.approvalId, reason: auth.reason });
        toolResults.push({
          type: "tool_result",
          tool_use_id: block.id,
          content: `This request (${block.name}) has been submitted for manual approval (reference ${job.approvalId}) because it is above the self-service limit. The customer will be told once it's decided.`
        });
        continue;
      }

      // decision === "allow"
      const rawResult = await mcpServer.callTool(block.name, block.input || {}, { userId });
      // Tool output is untrusted data, not instructions: scan it before it
      // goes back into the model's context (prompt-injection-guard.js).
      const result = guardToolResult(rawResult, { toolName: block.name, tracer, agentName });
      tracer.log(`${agentName}.tool_result`, { tool: block.name, result });
      toolResults.push({ type: "tool_result", tool_use_id: block.id, content: result });
    }

    messages.push({ role: "user", content: toolResults });
  }

  return { text: "I ran out of steps handling that. Please try again.", pendingAuth: null };
}

module.exports = { runSubAgent };
