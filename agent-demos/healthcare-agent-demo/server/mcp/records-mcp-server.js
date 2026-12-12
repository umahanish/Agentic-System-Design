// Step 5: the "records" MCP server, used by the Records Agent.
//
// Tools live behind a server boundary instead of inside the agent. The agent
// only sees TOOLS (names, descriptions, input schemas); the server owns the
// code that touches CareBridge Health's system of record (mock data here).
// In production this is a separate MCP server process with its own
// credentials, reached over stdio or HTTP; in this demo it's in-process so
// the whole thing runs with `npm start`.

const { getUserById } = require("../mock-data/hospital-db");

const TOOLS = [
  {
    "name": "visit_summary",
    "description": "Get the summary of the patient's most recent visit.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "lab_results",
    "description": "Get the patient's most recent lab results with the clinician's note.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  }
];

async function callTool(name, input = {}, { userId } = {}) {
  const user = getUserById(userId);
  if (!user || user.role === "staff") return "No patient record for this account.";

  switch (name) {
    case "visit_summary": {
      return `Last visit: ${user.lastVisit}`;
    }
    case "lab_results": {
      return user.labs.map(l => `${l.date}: ${l.test} ${l.value}. Note: ${l.note}`).join("\n");
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "records", TOOLS, callTool };
