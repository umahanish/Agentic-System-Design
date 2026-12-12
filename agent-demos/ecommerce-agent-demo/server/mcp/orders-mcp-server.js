// Step 5: the "orders" MCP server, used by the Orders Agent.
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
    "name": "track_shipment",
    "description": "Get carrier and tracking details for the customer's latest order.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "order_status",
    "description": "Get the status of the customer's recent orders, with any seller note.",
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
    case "track_shipment": {
      const o = user.orders[0];
      return `${o.id} ships with ${o.carrier}, tracking ${o.tracking}, expected ${o.eta}.`;
    }
    case "order_status": {
      return user.orders.map(o => `${o.id} ${o.item}: ${o.status}${o.sellerNote ? `. Seller note: ${o.sellerNote}` : ""}`).join("\n");
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "orders", TOOLS, callTool };
