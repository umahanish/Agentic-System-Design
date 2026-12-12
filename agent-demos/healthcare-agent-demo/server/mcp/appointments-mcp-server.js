// Step 5: the "appointments" MCP server, used by the Appointments Agent.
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
    "name": "book_follow_up",
    "description": "Book a follow-up appointment with a department.",
    "input_schema": {
      "type": "object",
      "properties": {
        "department": {
          "type": "string"
        }
      },
      "required": [
        "department"
      ]
    }
  },
  {
    "name": "upcoming_appointments",
    "description": "List the patient's upcoming appointments.",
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
    case "book_follow_up": {
      return `Follow-up with ${input.department} requested. The clinic will text you two time options within one working day.`;
    }
    case "upcoming_appointments": {
      if (!user.appointments.length) return "No upcoming appointments.";
      return user.appointments.map(a => `${a.date}: ${a.dept} with ${a.doctor}, ${a.location}`).join("\n");
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "appointments", TOOLS, callTool };
