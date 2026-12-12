// Step 5: the MCP server registry.
//
// One server per area. The approval queue and the OTP resume path look a
// server up by name, so a decision made later runs through the same server
// the agent would have used.

const registry = {
  appointments: require("./appointments-mcp-server"),
  records: require("./records-mcp-server"),
  care_service: require("./care-service-mcp-server")
};

function nameOf(server) {
  return Object.keys(registry).find(key => registry[key] === server) || null;
}

module.exports = { registry, nameOf };
