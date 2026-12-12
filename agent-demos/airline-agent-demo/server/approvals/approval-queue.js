// Human-in-the-loop approval and async writes
//
// Some actions (a large delay compensation) should never run synchronously just
// because an LLM decided to call a tool. The agent enqueues a job and tells
// the customer it's pending; a customer care supervisor decides later through
// POST /api/approvals/:id/decision (staff only).
//
// In production this is a real broker (SQS, RabbitMQ, Kafka) and the
// approver works in a case-management UI. The in-memory Map keeps the same
// shape: enqueue -> pending -> resolve -> side effect.

const { randomUUID: uuidv4 } = require("node:crypto");

const queue = new Map(); // approvalId -> job

function enqueue(job) {
  const approvalId = uuidv4();
  const record = {
    approvalId,
    status: "pending", // pending | approved | rejected
    createdAt: new Date().toISOString(),
    ...job
  };
  queue.set(approvalId, record);
  return record;
}

function listPending() {
  return Array.from(queue.values()).filter(j => j.status === "pending");
}

function get(approvalId) {
  return queue.get(approvalId) || null;
}

// resolver(job) runs the side effect once approved, through the same MCP
// server the agent would have used. A job is decided once; a second
// decision returns the job unchanged.
async function decide(approvalId, approve, decidedBy, resolver) {
  const job = queue.get(approvalId);
  if (!job) return null;
  if (job.status !== "pending") return job;

  job.status = approve ? "approved" : "rejected";
  job.decidedAt = new Date().toISOString();
  job.decidedBy = decidedBy;

  if (approve && resolver) {
    job.result = await resolver(job);
  }
  return job;
}

module.exports = { enqueue, listPending, get, decide };
