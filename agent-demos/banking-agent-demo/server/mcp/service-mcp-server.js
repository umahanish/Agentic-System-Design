// Step 5: the "service" MCP server, used by the Service Agent.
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
    "name": "change_of_address",
    "description": "Update the customer's mailing address on file.",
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
    "name": "cheque_book_request",
    "description": "Request a new cheque book be mailed to the customer's registered address.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "kyc_update",
    "description": "Start a KYC (Know Your Customer) document update request.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "increase_credit_limit",
    "description": "Request an increase to the customer's credit card limit.",
    "input_schema": {
      "type": "object",
      "properties": {
        "new_limit": {
          "type": "number"
        }
      },
      "required": [
        "new_limit"
      ]
    }
  }
];

async function callTool(name, input = {}, { userId } = {}) {
  const user = getUserById(userId);
  if (!user || user.role === "staff") return "No customer record for this account.";

  switch (name) {
    case "change_of_address": {
      user.address = input.new_address;
      return `Mailing details updated on file to: ${input.new_address}`;
    }
    case "cheque_book_request": {
      return `New cheque book requested, to be delivered to: ${user.address}. Arrives in 5-7 business days.`;
    }
    case "kyc_update": {
      return "KYC update started. A secure document-upload link has been sent to the registered mobile number.";
    }
    case "increase_credit_limit": {
      const previousLimit = user.account.creditLimit;
      user.account.creditLimit = input.new_limit;
      return `Credit limit updated from ${user.account.currency} ${previousLimit} to ${user.account.currency} ${input.new_limit}.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "service", TOOLS, callTool };
