// Sample app in another language: Node.js 18 or newer, no npm packages.
// Any language that can send HTTP can use the hub; MCP over HTTP is JSON-RPC in a POST.
//
//   PowerShell:  $env:HUB_CLIENT_SECRET = Get-Content ..\.hub\credentials\release-gate.txt
//                node apps/node_client.mjs
//   bash:        HUB_CLIENT_SECRET="$(cat .hub/credentials/release-gate.txt)" node apps/node_client.mjs
const HUB = process.env.HUB_URL ?? "http://127.0.0.1:8800";
const CLIENT_ID = process.env.HUB_CLIENT_ID ?? "release-gate";
const SECRET = process.env.HUB_CLIENT_SECRET;
if (!SECRET) { console.error("Set HUB_CLIENT_SECRET (see the comment at the top)."); process.exit(2); }

// Text from a server goes to the console with line breaks and control characters removed,
// so a reply can never forge extra log lines.
const clean = (value) => String(value).replace(/[\u0000-\u001f\u007f]+/g, " ");

// 1. Sign in: client credentials -> a 15-minute token.
const tokenResp = await fetch(`${HUB}/oauth/token`, {
  method: "POST",
  headers: { "Content-Type": "application/x-www-form-urlencoded" },
  body: new URLSearchParams({ grant_type: "client_credentials", client_id: CLIENT_ID, client_secret: SECRET }),
});
if (!tokenResp.ok) { console.error("sign-in failed:", tokenResp.status, clean(await tokenResp.text())); process.exit(2); }
const { access_token: token } = await tokenResp.json();

// 2. One JSON-RPC message per POST.
let id = 0;
async function rpc(path, method, params = {}) {
  const r = await fetch(`${HUB}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream",
               Authorization: `Bearer ${token}`, "MCP-Protocol-Version": "2025-11-25" },
    body: JSON.stringify({ jsonrpc: "2.0", id: ++id, method, params }),
  });
  const body = await r.json();
  if (body.error) throw new Error(`${method}: ${body.error.message}`);
  return body.result;
}

const init = await rpc("/mcp/nexus", "initialize",
  { protocolVersion: "2025-11-25", capabilities: {}, clientInfo: { name: "node-client", version: "1.0.0" } });
console.log(`Connected to ${clean(init.serverInfo.title)} (protocol ${clean(init.protocolVersion)})`);
const { tools } = await rpc("/mcp/nexus", "tools/list");
console.log("Tools:", clean(tools.map((t) => t.name).join(", ")));
const result = await rpc("/mcp/nexus", "tools/call", { name: "latest_version", arguments: { name: "orders-api" } });
console.log("Latest orders-api release:", clean(result.structuredContent.version));
