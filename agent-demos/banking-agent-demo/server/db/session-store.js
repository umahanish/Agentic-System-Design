// Step 8: Session management
//
// Fixes the bug in the README picture: "Was that the one I flagged as suspicious last week?" fails when
// nothing remembered the earlier turn. A session holds:
//   - conversationHistory: the user and assistant turns, and the recent ones
//     are given to the Coordinator so follow-ups make sense
//   - sharedState: facts sub-agents leave for each other (for example which
//     agent answered last)
//   - pendingAuth: an in-flight step-up (OTP) challenge, if any
//
// Sessions are keyed by user AND session id, so one customer can never load
// another's session. In-memory Map for the demo; swap for Redis in
// production (the four functions below are the whole interface).

const MAX_SESSIONS = 10000;
const MAX_TURNS_KEPT = 40;

const sessions = new Map();

function getOrCreateSession(sessionId, userId) {
  const key = `${userId}:${sessionId}`;
  if (!sessions.has(key)) {
    if (sessions.size >= MAX_SESSIONS) {
      sessions.delete(sessions.keys().next().value); // drop the oldest
    }
    sessions.set(key, {
      sessionId,
      userId,
      conversationHistory: [], // [{ role, content }]
      sharedState: {},
      pendingAuth: null,
      createdAt: new Date().toISOString()
    });
  }
  return sessions.get(key);
}

function saveTurn(session, role, content) {
  session.conversationHistory.push({ role, content: String(content) });
  if (session.conversationHistory.length > MAX_TURNS_KEPT) {
    session.conversationHistory.splice(0, session.conversationHistory.length - MAX_TURNS_KEPT);
  }
}

// The last few turns, starting with a user turn, ready to hand to the LLM.
function recentHistory(session, maxTurns = 6) {
  const turns = session.conversationHistory.slice(-maxTurns);
  while (turns.length && turns[0].role !== "user") turns.shift();
  return turns;
}

function resetSessions() {
  sessions.clear();
}

module.exports = { getOrCreateSession, saveTurn, recentHistory, resetSessions };
