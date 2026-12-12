// Step 5: the "wallet" MCP server, used by the Wallet Agent.
//
// Tools live behind a server boundary instead of inside the agent. The agent
// only sees TOOLS (names, descriptions, input schemas); the server owns the
// code that touches ShopSphere's system of record (mock data here).
// In production this is a separate MCP server process with its own
// credentials, reached over stdio or HTTP; in this demo it's in-process so
// the whole thing runs with `npm start`.

const { getUserById } = require("../mock-data/store-db");

const TOOLS = [
  {
    "name": "rewards_points",
    "description": "Get the customer's rewards points.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "wallet_balance",
    "description": "Get the customer's wallet (store credit) balance.",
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
    case "rewards_points": {
      return `You have ${user.rewards} rewards points.`;
    }
    case "wallet_balance": {
      return `Wallet balance: USD ${user.wallet.toFixed(2)}.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "wallet", TOOLS, callTool };
