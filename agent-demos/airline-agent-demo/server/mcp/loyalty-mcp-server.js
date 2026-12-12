// Step 5: the "loyalty" MCP server, used by the Loyalty Agent.
//
// Tools live behind a server boundary instead of inside the agent. The agent
// only sees TOOLS (names, descriptions, input schemas); the server owns the
// code that touches SkyWay Air's system of record (mock data here).
// In production this is a separate MCP server process with its own
// credentials, reached over stdio or HTTP; in this demo it's in-process so
// the whole thing runs with `npm start`.

const { getUserById } = require("../mock-data/airline-db");

const TOOLS = [
  {
    "name": "miles_history",
    "description": "List the passenger's recent miles activity.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "miles_balance",
    "description": "Get the passenger's miles balance and tier.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  }
];

async function callTool(name, input = {}, { userId } = {}) {
  const user = getUserById(userId);
  if (!user || user.role === "staff") return "No passenger record for this account.";

  switch (name) {
    case "miles_history": {
      return user.milesHistory.map(m => `${m.date}: ${m.desc} +${m.miles} miles`).join("\n");
    }
    case "miles_balance": {
      return `${user.tier} member with ${user.miles.toLocaleString("en-US")} miles.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "loyalty", TOOLS, callTool };
