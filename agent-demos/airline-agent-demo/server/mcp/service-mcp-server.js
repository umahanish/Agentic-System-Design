// Step 5: the "service" MCP server, used by the Service Agent.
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
    "name": "change_seat",
    "description": "Move the passenger to another free seat on their next flight.",
    "input_schema": {
      "type": "object",
      "properties": {
        "seat": {
          "type": "string"
        }
      },
      "required": [
        "seat"
      ]
    }
  },
  {
    "name": "update_contact_phone",
    "description": "Update the phone number used for flight alerts.",
    "input_schema": {
      "type": "object",
      "properties": {
        "new_phone": {
          "type": "string"
        }
      },
      "required": [
        "new_phone"
      ]
    }
  },
  {
    "name": "send_boarding_pass",
    "description": "Send the boarding pass for the next flight to the email on file.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "request_delay_compensation",
    "description": "Request travel credit (USD) as compensation for a delayed flight.",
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
  if (!user || user.role === "staff") return "No passenger record for this account.";

  switch (name) {
    case "change_seat": {
      user.booking.seat = String(input.seat).toUpperCase();
      return `Seat changed to ${user.booking.seat} on ${user.booking.flight}.`;
    }
    case "update_contact_phone": {
      user.phone = input.new_phone;
      return `Flight alerts will now go to ${input.new_phone}.`;
    }
    case "send_boarding_pass": {
      return `Boarding pass for ${user.booking.flight} (seat ${user.booking.seat}) sent to ${user.email}.`;
    }
    case "request_delay_compensation": {
      return `Travel credit of USD ${input.amount} added to booking ${user.booking.pnr} for the delay on ${user.booking.flight}.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "service", TOOLS, callTool };
