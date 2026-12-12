// Step 5: the "returns" MCP server, used by the Returns Agent.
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
    "name": "change_delivery_address",
    "description": "Change where future deliveries go.",
    "input_schema": {
      "type": "object",
      "properties": {
        "new_address": {
          "type": "string"
        }
      },
      "required": [
        "new_address"
      ]
    }
  },
  {
    "name": "issue_refund",
    "description": "Refund an amount (USD) to the customer's original payment method.",
    "input_schema": {
      "type": "object",
      "properties": {
        "amount": {
          "type": "number"
        }
      },
      "required": [
        "amount"
      ]
    }
  },
  {
    "name": "schedule_return_pickup",
    "description": "Book a courier pickup for a return, from the address on file.",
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
    case "change_delivery_address": {
      user.address = input.new_address;
      return `Deliveries will now go to: ${input.new_address}`;
    }
    case "issue_refund": {
      return `Refund of USD ${input.amount} issued to the original payment method. It shows in 3-5 business days.`;
    }
    case "schedule_return_pickup": {
      return `Return pickup booked for ${user.orders[0].id} on 2026-12-15 between 09:00 and 13:00 at ${user.address}.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "returns", TOOLS, callTool };
