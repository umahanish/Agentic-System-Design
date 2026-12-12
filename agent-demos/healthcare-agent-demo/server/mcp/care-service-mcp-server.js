// Step 5: the "care_service" MCP server, used by the Care Service Agent.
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
    "name": "change_pharmacy",
    "description": "Change the patient's preferred pharmacy on file.",
    "input_schema": {
      "type": "object",
      "properties": {
        "new_pharmacy": {
          "type": "string"
        }
      },
      "required": [
        "new_pharmacy"
      ]
    }
  },
  {
    "name": "mail_medical_records",
    "description": "Post a printed copy of the patient's medical records to the address on file.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "refill_prescription",
    "description": "Request a refill of an existing prescription for a number of days' supply.",
    "input_schema": {
      "type": "object",
      "properties": {
        "medication": {
          "type": "string"
        },
        "days_supply": {
          "type": "number"
        }
      },
      "required": [
        "medication",
        "days_supply"
      ]
    }
  }
];

async function callTool(name, input = {}, { userId } = {}) {
  const user = getUserById(userId);
  if (!user || user.role === "staff") return "No patient record for this account.";

  switch (name) {
    case "change_pharmacy": {
      user.pharmacy = input.new_pharmacy;
      return `Preferred pharmacy updated to: ${input.new_pharmacy}`;
    }
    case "mail_medical_records": {
      return `A printed copy of your medical records will be posted to ${user.address} within 5 business days.`;
    }
    case "refill_prescription": {
      const med = user.medications.find(m => m.name.toLowerCase() === String(input.medication).toLowerCase());
      if (!med) return `No active prescription for ${input.medication} on file, so I can't refill it. Your doctor can help.`;
      return `Refill of ${med.name} ${med.dose} for ${input.days_supply} days sent to ${user.pharmacy}. Usually ready within 4 hours.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "care_service", TOOLS, callTool };
