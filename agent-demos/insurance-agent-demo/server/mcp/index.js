// Step 5: the MCP server registry.
//
// One server per area. The approval queue and the OTP resume path look a
// server up by name, so a decision made later runs through the same server
// the agent would have used.

const registry = {
  policy: require("./policy-mcp-server"),
  claims: require("./claims-mcp-server"),
  service: require("./service-mcp-server")
};

function nameOf(server) {
  return Object.keys(registry).find(key => registry[key] === server) || null;
}

module.exports = { registry, nameOf };
