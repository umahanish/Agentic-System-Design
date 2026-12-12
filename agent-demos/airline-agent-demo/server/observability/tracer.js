// Step 12: "Where did my system go wrong?"
//
// "Request in, response out, HTTP 200" tells you nothing when a customer
// disputes an answer. Every request gets a structured trace: each routing
// decision, authorization check, tool call, PII redaction and injection
// block, so support can rebuild exactly what the agent saw and did.
//
// Production swap: send these steps as OpenTelemetry spans (trace_id =
// requestId) to Tempo, Datadog, X-Ray or Langfuse. Here the last 500 traces
// stay in memory and GET /api/trace/:requestId returns one.

const MAX_TRACES = 500;
const traces = new Map(); // requestId -> trace

function startTrace(requestId, meta) {
  const trace = {
    requestId,
    startedAt: new Date().toISOString(),
    meta,
    steps: []
  };
  if (traces.size >= MAX_TRACES) traces.delete(traces.keys().next().value);
  traces.set(requestId, trace);
  return {
    log(step, detail) {
      trace.steps.push({ t: new Date().toISOString(), step, detail });
      if (process.env.TRACE_TO_CONSOLE === "true") console.log(`[trace ${requestId.slice(0, 8)}] ${step}`, JSON.stringify(detail));
    },
    finish(summary) {
      trace.finishedAt = new Date().toISOString();
      trace.summary = summary;
    }
  };
}

function getTrace(requestId) {
  return traces.get(requestId) || null;
}

function listTraces(limit = 20) {
  return Array.from(traces.values())
    .sort((a, b) => (a.startedAt < b.startedAt ? 1 : -1))
    .slice(0, limit)
    .map(t => ({ requestId: t.requestId, startedAt: t.startedAt, meta: t.meta, summary: t.summary }));
}

module.exports = { startTrace, getTrace, listTraces };
