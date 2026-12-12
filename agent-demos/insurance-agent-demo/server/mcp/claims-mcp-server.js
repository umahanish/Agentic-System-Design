// Step 5: the "claims" MCP server, used by the Claims Agent.
//
// Tools live behind a server boundary instead of inside the agent. The agent
// only sees TOOLS (names, descriptions, input schemas); the server owns the
// code that touches SecureLife Insurance's system of record (mock data here).
// In production this is a separate MCP server process with its own
// credentials, reached over stdio or HTTP; in this demo it's in-process so
// the whole thing runs with `npm start`.

const { getUserById } = require("../mock-data/insurer-db");

const TOOLS = [
  {
    "name": "claim_history",
    "description": "List the policyholder's claims with the adjuster's notes.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "claim_status",
    "description": "Get the status of the policyholder's latest claim.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  }
];

async function callTool(name, input = {}, { userId } = {}) {
  const user = getUserById(userId);
  if (!user || user.role === "staff") return "No policyholder record for this account.";

  switch (name) {
    case "claim_history": {
      return user.claims.map(c => `${c.id}: USD ${c.amount}, ${c.status}. Note: ${c.note}`).join("\n");
    }
    case "claim_status": {
      const c = user.claims[0];
      return `${c.id}: ${c.status}.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "claims", TOOLS, callTool };
