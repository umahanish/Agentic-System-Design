// Step 5: the "accounts" MCP server, used by the Accounts Agent.
//
// Tools live behind a server boundary instead of inside the agent. The agent
// only sees TOOLS (names, descriptions, input schemas); the server owns the
// code that touches Brightly Bank's system of record (mock data here).
// In production this is a separate MCP server process with its own
// credentials, reached over stdio or HTTP; in this demo it's in-process so
// the whole thing runs with `npm start`.

const { getUserById } = require("../mock-data/bank-db");

const TOOLS = [
  {
    "name": "balance_enquiry",
    "description": "Get the logged-in customer's current account balance.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  }
];

async function callTool(name, input = {}, { userId } = {}) {
  const user = getUserById(userId);
  if (!user || user.role === "staff") return "No customer record for this account.";

  switch (name) {
    case "balance_enquiry": {
      return `Account ${user.account.accountNumber}: balance is ${user.account.currency} ${user.account.balance.toFixed(2)}.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "accounts", TOOLS, callTool };
