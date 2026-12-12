// Step 5: the "transactions" MCP server, used by the Transaction Agent.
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
    "name": "transaction_details",
    "description": "Get the customer's recent transaction history.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "statement_request",
    "description": "Request an account statement be generated and emailed to the customer.",
    "input_schema": {
      "type": "object",
      "properties": {
        "period": {
          "type": "string",
          "description": "e.g. 'last month', 'last 3 months'"
        }
      }
    }
  }
];

async function callTool(name, input = {}, { userId } = {}) {
  const user = getUserById(userId);
  if (!user || user.role === "staff") return "No customer record for this account.";

  switch (name) {
    case "transaction_details": {
      if (!user.transactions.length) return "No recent transactions found.";
      return user.transactions.map(t => `${t.date}: ${t.desc} ${t.amount > 0 ? "+" : ""}${t.amount}`).join("\n");
    }
    case "statement_request": {
      return `Statement request submitted for ${input.period || "the requested period"}. It will be emailed within 24 hours.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "transactions", TOOLS, callTool };
