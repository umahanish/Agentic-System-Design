// Step 5: the "policy" MCP server, used by the Policy Agent.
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
    "name": "deductible_status",
    "description": "Get how much of this year's deductible the policyholder has met.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "policy_details",
    "description": "Get the policy number, type, coverage limits and renewal date.",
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
    case "deductible_status": {
      const p = user.policy;
      return `Deductible USD ${p.deductible}, of which USD ${p.deductibleMet} is met this policy year.`;
    }
    case "policy_details": {
      const p = user.policy;
      return `${p.type} policy ${p.number}: ${p.coverage}. Renews ${p.renewal}.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "policy", TOOLS, callTool };
