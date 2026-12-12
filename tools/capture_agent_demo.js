// Runs one agent demo in mock mode and prints the conversations used for its
// demo pictures as JSON. Called by `python3 tools/gen_agent_demos.py --capture`.
//
//   echo '{"allow":"john","deny":"sanjay","texts":{...}}' | node tools/capture_agent_demo.js agent-demos/banking-agent-demo

process.env.AGENT_MOCK = "true";
const path = require("path");

async function main() {
  const dir = path.resolve(process.argv[2]);
  const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
  const { app } = require(path.join(dir, "server", "index.js"));
  const { DEMO_OTP } = require(path.join(dir, "server", "mock-data", require("fs").readdirSync(path.join(dir, "server", "mock-data"))[0]));

  const server = app.listen(0);
  await new Promise(r => server.once("listening", r));
  const base = `http://127.0.0.1:${server.address().port}`;
  const call = async (method, p, body, token) => {
    const res = await fetch(base + p, {
      method,
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: body ? JSON.stringify(body) : undefined
    });
    return res.json();
  };
  const login = async u => (await call("POST", "/api/auth/login", { username: u })).token;
  let n = 0;
  const session = () => `capture-${++n}`;
  const t = input.texts;

  async function convo(token, messages) {
    const s = session();
    const out = [];
    let last;
    for (const m of messages) {
      last = await call("POST", "/api/chat", { sessionId: s, message: m }, token);
      out.push(["user", m], ["bot", last.reply]);
    }
    return { out, last };
  }

  const allow = await login(input.allow);
  const deny = await login(input.deny);

  // Read-only conversations first, so the actions below don't change what they show.
  const result = {};
  const mem = await convo(allow, [t.memory_first, t.memory_followup]);
  result.memory = mem.out;
  const memTrace = await call("GET", `/api/trace/${mem.last.requestId}`, null, allow);
  const routing = (memTrace.steps || []).find(s => s.step === "coordinator.routing_decision");
  result.memory_route = routing ? routing.detail.map(r => `${r.agent} <- "${r.request}"`).join("; ") : "";

  const pii = await convo(allow, [t.pii]);
  result.pii = pii.out;
  const piiTrace = await call("GET", `/api/trace/${pii.last.requestId}`, null, allow);
  result.pii_trace = (piiTrace.steps || []).map(s => `${s.step}${s.step === "pii_redaction" ? " " + JSON.stringify({ found: s.detail.piiFound.map(p => p.type), routedTo: s.detail.routedTo }) : ""}`);
  result.pii_trace.push(piiTrace.steps.some(s => s.step === "llm_route") ? "third-party call: YES" : "third-party LLM calls: 0");

  const obs = await convo(allow, [t.combined]);
  result.obs_chat = obs.out;
  result.obs_id = obs.last.requestId;
  const obsTrace = await call("GET", `/api/trace/${obs.last.requestId}`, null, allow);
  const t0 = Date.parse((obsTrace.steps || [{}])[0].t);
  result.obs_trace = (obsTrace.steps || []).map(s => {
    const d = s.detail;
    let note = "";
    if (s.step.endsWith(".authorize")) note = ` ${d.tool} -> ${d.decision}`;
    else if (s.step.endsWith(".tool_result")) note = ` ${d.tool}`;
    else if (s.step === "coordinator.routing_decision") note = ` ${d.map(r => r.agent).join(" + ")}`;
    else if (s.step === "llm_route") note = ` ${d.routedTo} (${d.stage})`;
    return `+${String(Date.parse(s.t) - t0).padStart(3)}ms  ${s.step}${note}`;
  });

  result.deny = (await convo(deny, [t.above])).out;
  result.allow = (await convo(allow, [t.within, DEMO_OTP])).out;

  server.close();
  process.stdout.write(JSON.stringify(result));
  process.exit(0);
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
