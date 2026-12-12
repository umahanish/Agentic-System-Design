// Step 5: the "service" MCP server, used by the Service Agent.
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
    "name": "update_beneficiary",
    "description": "Change the named beneficiary on the policy.",
    "input_schema": {
      "type": "object",
      "properties": {
        "beneficiary_name": {
          "type": "string"
        }
      },
      "required": [
        "beneficiary_name"
      ]
    }
  },
  {
    "name": "request_id_card",
    "description": "Post a new insurance ID card to the address on file.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "file_claim",
    "description": "File a new claim for an amount (USD) under the policy.",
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
  }
];

async function callTool(name, input = {}, { userId } = {}) {
  const user = getUserById(userId);
  if (!user || user.role === "staff") return "No policyholder record for this account.";

  switch (name) {
    case "update_beneficiary": {
      user.beneficiary = input.beneficiary_name;
      return `Beneficiary updated to ${input.beneficiary_name}. A confirmation letter will follow.`;
    }
    case "request_id_card": {
      return `A new ID card for policy ${user.policy.number} will be posted to ${user.address} within 7 days.`;
    }
    case "file_claim": {
      const id = `CLM-${60000 + user.claims.length + 1}`;
      user.claims.unshift({ id, status: "Filed, fast-track payment", amount: input.amount, note: "Filed through the assistant." });
      return `Claim ${id} filed for USD ${input.amount}. Fast-track payment within 3 business days.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "service", TOOLS, callTool };
