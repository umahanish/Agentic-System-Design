// Step 5: the "trips" MCP server, used by the Trip Agent.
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
    "name": "booking_details",
    "description": "Get the passenger's booking: reference, flight, route, departure time and seat.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  },
  {
    "name": "flight_status",
    "description": "Get the live status of the passenger's next flight.",
    "input_schema": {
      "type": "object",
      "properties": {}
    }
  }
];

async function callTool(name, input = {}, { userId } = {}) {
  const user = getUserById(userId);
  if (!user || user.role === "staff") return "No passenger record for this account.";

  switch (name) {
    case "booking_details": {
      const b = user.booking;
      return `Booking ${b.pnr}: ${b.flight} ${b.route}, departs ${b.departs}, seat ${b.seat}.`;
    }
    case "flight_status": {
      return `${user.booking.flight} ${user.booking.route}: ${user.booking.status}.`;
    }
    default:
      return `Unknown tool: ${name}`;
  }
}

module.exports = { name: "trips", TOOLS, callTool };
