// SecureLife Insurance agentic demo: the API server.
//
// Every request walks the same path the README draws step by step:
//   Step 14 edge layer -> Step 6 authenticate -> Step 8 session -> Step 13 budget
//   -> Step 4 coordinator -> Step 3 sub-agents -> Step 7 authorize -> Step 5 MCP
//   with Step 12 tracing every branch.
//
// Run `npm start` with no API key and it uses the built-in mock LLM, so the
// whole flow works offline in a classroom. Add ANTHROPIC_API_KEY to .env to
// use Claude.

require("dotenv").config();
const express = require("express");
const cors = require("cors");
const { randomUUID: uuidv4 } = require("node:crypto");
const path = require("path");

const { chatRateLimiter, requestHygiene, securityHeaders } = require("./security/edge-layer");
const { authenticate, requireRole, issueToken } = require("./auth/authenticate");
const { checkAuthorization } = require("./auth/authorize");
const { getUser, DEMO_OTP } = require("./mock-data/insurer-db");
const { getOrCreateSession, saveTurn, recentHistory } = require("./db/session-store");
const { CostTracker } = require("./cost/cost-tracker");
const { startTrace, getTrace, listTraces } = require("./observability/tracer");
const coordinator = require("./agents/coordinator-agent");
const approvalQueue = require("./approvals/approval-queue");
const mcpRegistry = require("./mcp/index");
const { guardToolResult } = require("./security/prompt-injection-guard");
const { MODE, MODEL } = require("./llm/claude-client");

const PORT = process.env.PORT || 3000;
const SESSION_BUDGET_CENTS = Number(process.env.SESSION_BUDGET_CENTS || 50);
const MAX_LLM_CALLS_PER_TURN = Number(process.env.MAX_LLM_CALLS_PER_TURN || 8);

const costTracker = new CostTracker(SESSION_BUDGET_CENTS, MAX_LLM_CALLS_PER_TURN);

const app = express();
app.disable("x-powered-by");
app.use(cors());
app.use(securityHeaders);
app.use(express.json({ limit: "16kb" }));
app.use(express.static(path.join(__dirname, "..", "public")));

// Liveness for Docker and Kubernetes. No auth, no LLM call.
app.get("/healthz", (req, res) => res.json({ ok: true, mode: MODE, model: MODE === "claude" ? MODEL : "mock" }));

// ---------------------------------------------------------------------------
// Step 6: Authentication (the insurer's identity provider stand-in)
// ---------------------------------------------------------------------------
app.post("/api/auth/login", (req, res) => {
  const { username } = req.body || {};
  const user = getUser(String(username || "").toLowerCase());
  if (!user) {
    return res.status(401).json({ error: "Unknown demo user. Try emma, raj or ana." });
  }
  const token = issueToken({ userId: user.userId, username: user.username, role: user.role });
  res.json({ token, user: { name: user.name, username: user.username, role: user.role } });
});

// ---------------------------------------------------------------------------
// Chat: Edge layer -> Auth -> Session -> Coordinator -> Sub-agents
// ---------------------------------------------------------------------------
app.post("/api/chat", chatRateLimiter, requestHygiene, authenticate, async (req, res) => {
  const { sessionId, message } = req.body || {};
  if (!sessionId || !message || typeof message !== "string") {
    return res.status(400).json({ error: "sessionId and message are required." });
  }

  const requestId = uuidv4();
  const tracer = startTrace(requestId, { userId: req.user.userId, sessionId });
  const session = getOrCreateSession(sessionId, req.user.userId);

  // Step 13: refuse to even start a turn if the session budget is spent.
  const budgetCheck = costTracker.checkBudget(sessionId);
  if (!budgetCheck.ok) {
    tracer.log("budget.exceeded", budgetCheck.reason);
    tracer.finish({ outcome: "budget_exceeded" });
    return res.status(429).json({ error: budgetCheck.reason, requestId });
  }

  const history = recentHistory(session); // earlier turns, before this message
  saveTurn(session, "user", message);
  const callBudget = { count: 0 };

  try {
    // -----------------------------------------------------------------
    // Resuming a step-up (OTP) challenge from the previous turn
    // -----------------------------------------------------------------
    if (session.pendingAuth) {
      const pending = session.pendingAuth;
      const otpAttempt = message.trim();

      if (otpAttempt !== DEMO_OTP) {
        pending.attempts = (pending.attempts || 0) + 1;
        tracer.log("step_up.otp_failed", { attempts: pending.attempts });
        if (pending.attempts >= 3) {
          session.pendingAuth = null; // lock the challenge after 3 wrong codes
          tracer.finish({ outcome: "otp_locked" });
          const reply = "That code didn't match three times, so I've cancelled this request for your safety. You can start again whenever you're ready.";
          saveTurn(session, "assistant", reply);
          return res.json({ reply, requestId });
        }
        tracer.finish({ outcome: "otp_failed" });
        const reply = "That code doesn't match. Please check it and type it again.";
        saveTurn(session, "assistant", reply);
        return res.json({ reply, requestId });
      }

      tracer.log("step_up.otp_verified", { tool: pending.toolName });
      session.pendingAuth = null;

      // Authorize again now that step-up passed: the amount may still need
      // a human (approval_required), exactly like the first time round.
      const authAfterOtp = checkAuthorization({
        userId: req.user.userId,
        toolName: pending.toolName,
        input: pending.input,
        stepUpVerified: true
      });
      tracer.log("step_up.reauthorize", authAfterOtp);

      let reply;
      if (authAfterOtp.decision === "approval_required") {
        const job = approvalQueue.enqueue({
          userId: req.user.userId,
          sessionId,
          toolName: pending.toolName,
          input: pending.input,
          agentName: pending.agentName,
          mcpServerName: pending.mcpServerName,
          reason: authAfterOtp.reason
        });
        tracer.log("approval.enqueued", { approvalId: job.approvalId });
        reply = `Thanks, you're verified. This request is above your self-service limit, so I've sent it to a claims adjuster for approval (reference ${job.approvalId}). You'll hear back once it's decided.`;
      } else if (authAfterOtp.decision === "deny") {
        reply = authAfterOtp.reason;
      } else {
        const mcpServer = mcpRegistry.registry[pending.mcpServerName];
        const rawResult = await mcpServer.callTool(pending.toolName, pending.input, { userId: req.user.userId });
        const result = guardToolResult(rawResult, { toolName: pending.toolName, tracer, agentName: pending.agentName });
        tracer.log("step_up.tool_executed", { tool: pending.toolName, result });
        reply = `All set. ${result}`;
      }

      saveTurn(session, "assistant", reply);
      tracer.finish({ outcome: "step_up_resolved" });
      return res.json({ reply, requestId, costSoFarCents: costTracker.getSpendCents(sessionId) });
    }

    // -----------------------------------------------------------------
    // Normal turn: the Coordinator routes to one or more sub-agents
    // -----------------------------------------------------------------
    const { reply, pendingAuth } = await coordinator.handleTurn({
      userText: message,
      userId: req.user.userId,
      stepUpVerified: false,
      costTracker,
      sessionId,
      tracer,
      callBudget,
      conversationHistory: history,
      sharedState: session.sharedState
    });

    if (pendingAuth) session.pendingAuth = pendingAuth;

    saveTurn(session, "assistant", reply);
    tracer.finish({ outcome: pendingAuth ? "step_up_requested" : "answered", llmCalls: callBudget.count });
    res.json({ reply, requestId, costSoFarCents: costTracker.getSpendCents(sessionId), llmCallsThisTurn: callBudget.count });
  } catch (err) {
    tracer.log("error", { message: err.message });
    tracer.finish({ outcome: "error" });
    console.error(err);
    res.status(500).json({ error: "Something went wrong on our side. The trace has the details.", requestId });
  }
});

// ---------------------------------------------------------------------------
// Human-in-the-loop approvals. Only staff may decide; customers may see
// their own pending requests.
// ---------------------------------------------------------------------------
app.get("/api/approvals", authenticate, (req, res) => {
  const pending = approvalQueue.listPending();
  const visible = req.user.role === "staff" ? pending : pending.filter(j => j.userId === req.user.userId);
  res.json({ pending: visible });
});

app.post("/api/approvals/:id/decision", authenticate, requireRole("staff"), async (req, res) => {
  const { approve } = req.body || {};
  const job = await approvalQueue.decide(req.params.id, !!approve, req.user.userId, async job => {
    const mcpServer = mcpRegistry.registry[job.mcpServerName];
    return mcpServer.callTool(job.toolName, job.input, { userId: job.userId });
  });
  if (!job) return res.status(404).json({ error: "Approval not found." });
  res.json({ job });
});

// ---------------------------------------------------------------------------
// Observability and cost (Steps 12 and 13). A customer sees only their own
// traces; staff see everyone's.
// ---------------------------------------------------------------------------
function canSee(req, trace) {
  return req.user.role === "staff" || (trace.meta && trace.meta.userId === req.user.userId);
}

app.get("/api/trace/:requestId", authenticate, (req, res) => {
  const trace = getTrace(req.params.requestId);
  if (!trace || !canSee(req, trace)) return res.status(404).json({ error: "Trace not found." });
  res.json(trace);
});

app.get("/api/traces", authenticate, (req, res) => {
  res.json({ traces: listTraces(30).filter(t => canSee(req, t)) });
});

app.get("/api/cost/:sessionId", authenticate, (req, res) => {
  res.json({ sessionId: req.params.sessionId, spentCents: costTracker.getSpendCents(req.params.sessionId), budgetCents: SESSION_BUDGET_CENTS });
});

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`SecureLife Insurance agentic demo running at http://localhost:${PORT} (LLM mode: ${MODE})`);
    if (MODE === "mock") {
      console.log("No ANTHROPIC_API_KEY set, so the built-in mock LLM is answering. Add a key to .env to use Claude.");
    }
  });
}

module.exports = { app, costTracker };
