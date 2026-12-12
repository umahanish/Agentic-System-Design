"""Build the two n8n workflow files in beyond-prompt-engineering/02-workflow-automation/n8n/ from readable JavaScript.

Run from the repository root:  python tools/gen_n8n_workflows.py
The JavaScript mirrors bpe/pii.py and bpe/triage.py; the course tests check both give the same answers.
"""
import json, sys, uuid, pathlib

OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent / "beyond-prompt-engineering" / "02-workflow-automation" / "n8n"

REDACT_JS = r"""// Redact personal data before anything else sees the ticket.
// Same rules as bpe/pii.py in the course code.
function luhnOk(num) {
  const d = num.replace(/\D/g, '').split('').map(Number);
  if (d.length < 13 || d.length > 19) return false;
  let sum = 0;
  for (let i = 0; i < d.length; i++) {
    let x = d[d.length - 1 - i];
    if (i % 2 === 1) { x *= 2; if (x > 9) x -= 9; }
    sum += x;
  }
  return sum % 10 === 0;
}
const PATTERNS = [
  ['API_KEY', /\b(?:sk|pk|api|key)[-_][A-Za-z0-9_-]{16,}\b/g],
  ['PASSWORD_HINT', /\bpassword\s*(?:is|:|=)\s*\S+/gi],
  ['EMAIL', /\b[\w.+-]+@[\w-]+\.[\w.-]+\b/g],
  ['CARD', /\b\d(?:[ -]?\d){12,18}\b/g],
  ['EMPLOYEE_ID', /\bE-\d{5}\b/g],
  ['IP_ADDRESS', /\b(?:\d{1,3}\.){3}\d{1,3}\b/g],
  ['PHONE', /(?<!\w)\+?\d{1,3}[ .-]?\(?\d{3}\)?[ .-]?\d{3,4}(?:[ .-]?\d{3,4})?(?!\w)/g],
];
function findPii(text) {
  const found = [];
  for (const [kind, re] of PATTERNS) {
    for (const m of text.matchAll(re)) {
      const start = m.index, end = m.index + m[0].length;
      if (kind === 'CARD' && !luhnOk(m[0])) continue;
      if (kind === 'PHONE' && m[0].replace(/\D/g, '').length < 7) continue;
      if (found.some(f => start < f.end && f.start < end)) continue;
      found.push({ kind, value: m[0].trim(), start, end });
    }
  }
  return found.sort((a, b) => a.start - b.start);
}
function redact(text) {
  const map = {}, counters = {};
  let out = '', last = 0;
  for (const f of findPii(text)) {
    if (!map[f.value]) { counters[f.kind] = (counters[f.kind] || 0) + 1; map[f.value] = `<${f.kind}_${counters[f.kind]}>`; }
    out += text.slice(last, f.start) + map[f.value];
    last = f.end;
  }
  return out + text.slice(last);
}
return $input.all().map(item => {
  const t = item.json.body || item.json;            // the Webhook node puts the POST body in .body
  const raw = `${t.subject}\n${t.body}`;
  const kinds = [...new Set(findPii(raw).map(f => f.kind))].sort();
  return { json: { id: t.id, subject: t.subject, redacted_text: redact(raw), pii_found: kinds } };
});
"""

CLASSIFY_JS = r"""// Rules classifier: the no-API-key baseline. Same rules as bpe/triage.py.
function classify(text) {
  const t = text.toLowerCase();
  const has = words => words.some(w => t.includes(w));
  const many = has(['whole', 'nobody', 'all users', 'entire', 'everyone', 'people affected', 'all remote']);
  if (has(['phishing', 'malware', 'virus', 'suspicious', 'card number', 'data loss', 'leak'])) return { category: 'security', priority: 'P2', reason: 'security keywords' };
  if (t.includes('down') && many) return { category: 'service_outage', priority: 'P1', reason: 'service down for many users' };
  if (t.includes('vpn')) return { category: 'network', priority: many ? 'P2' : 'P3', reason: 'VPN problem' };
  if (has(['locked', 'password', 'sign in', 'mfa'])) return { category: 'identity', priority: 'P3', reason: 'account access' };
  if (has(['laptop', 'battery', 'screen', 'keyboard'])) return { category: 'hardware', priority: 'P4', reason: 'device request' };
  if (has(['install', 'software', 'licence', 'license'])) return { category: 'software', priority: 'P4', reason: 'software request' };
  if (has(['change', 'config', 'deploy', 'approval'])) return { category: 'change', priority: 'P4', reason: 'change question' };
  return { category: 'other', priority: 'P4', reason: 'no rule matched' };
}
return $input.all().map(item => ({ json: { ...item.json, ...classify(item.json.redacted_text) } }));
"""

TEAMS = {"network": "Network team", "identity": "Identity team", "hardware": "End-user computing",
         "software": "Software asset management", "security": "Security Operations Centre",
         "change": "Change advisory board", "service_outage": "Major incident manager", "other": "Service desk"}

ROUTE_JS = r"""// Decide the route and the owning team. The Switch node reads route_index.
const TEAMS = %s;
return $input.all().map(item => {
  const j = item.json;
  const route = j.priority === 'P1' ? 'page_on_call' : (j.category === 'security' ? 'notify_soc' : 'team_queue');
  const route_index = { page_on_call: 0, notify_soc: 1, team_queue: 2 }[route];
  return { json: { ...j, team: TEAMS[j.category] || 'Service desk', route, route_index } };
});
""" % json.dumps(TEAMS)

PAGE_JS = r"""// Stub: in a real workflow this is your paging tool (PagerDuty, Opsgenie, Teams call).
return $input.all().map(item => ({ json: { ...item.json, action: 'Paged on-call engineer and opened a major incident bridge' } }));
"""
SOC_JS = r"""// Stub: in a real workflow this posts to the SOC channel or SIEM.
return $input.all().map(item => ({ json: { ...item.json, action: 'Sent to the Security Operations Centre' } }));
"""
QUEUE_JS = r"""// Stub: in a real workflow this creates or updates the ticket in your ITSM tool (ServiceNow, Jira Service Management).
return $input.all().map(item => ({ json: { ...item.json, action: `Queued for ${item.json.team}` } }));
"""

CLAUDE_BODY = r"""={{ JSON.stringify({
  model: 'claude-opus-5-5',
  max_tokens: 1000,
  output_config: {
    effort: 'low',
    format: { type: 'json_schema', schema: {
      type: 'object',
      properties: {
        category: { type: 'string', enum: ['network','identity','hardware','software','security','change','service_outage','other'] },
        priority: { type: 'string', enum: ['P1','P2','P3','P4'] },
        summary: { type: 'string' },
        reason: { type: 'string' }
      },
      required: ['category','priority','summary','reason'],
      additionalProperties: false
    } }
  },
  system: 'You triage IT service desk tickets for Orbit Systems (a fictional company). Use the incident priority matrix: P1 critical: a business service is down for many users. P2 high: degraded for many users, or any security incident (phishing, malware, data exposure). P3 medium: one user cannot work. P4 low: a question or a request. Security incidents are always category security and at least P2. Personal data has been replaced with tokens like <EMAIL_1>. Return only the JSON object.',
  messages: [ { role: 'user', content: '<ticket>\n' + $json.redacted_text + '\n</ticket>' } ]
}) }}"""

PARSE_JS = r"""// Claude returns content blocks. With structured outputs the text block is valid JSON for our schema.
// Thinking blocks (if any) come first, so look for the text block.
const redacted = $('Redact PII').all();
return $input.all().map((item, i) => {
  const res = item.json;
  if (res.stop_reason === 'refusal') throw new Error('Claude declined to classify this ticket');
  const textBlock = (res.content || []).find(b => b.type === 'text');
  const parsed = JSON.parse(textBlock.text);
  return { json: { ...redacted[i].json, ...parsed, model: res.model } };
});
"""

def node(name, ntype, version, pos, params, **extra):
    n = {"parameters": params, "id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"orbit-it-ticket-triage-{name}")), "name": name,
         "type": ntype, "typeVersion": version, "position": pos}
    n.update(extra)
    return n


def code(name, js, pos):
    return node(name, "n8n-nodes-base.code", 2, pos, {"jsCode": js})


def build(claude: bool):
    webhook = node("Ticket received", "n8n-nodes-base.webhook", 2, [0, 300],
                   {"httpMethod": "POST", "path": "ticket-triage-claude" if claude else "ticket-triage",
                    "responseMode": "responseNode", "options": {}},
                   webhookId=str(uuid.uuid5(uuid.NAMESPACE_URL, f"webhook-{claude}")))
    redact = code("Redact PII", REDACT_JS, [220, 300])
    nodes = [webhook, redact]
    if claude:
        http = node("Classify with Claude", "n8n-nodes-base.httpRequest", 4.2, [440, 300], {
            "method": "POST",
            "url": "https://api.anthropic.com/v1/messages",
            "authentication": "genericCredentialType",
            "genericAuthType": "httpHeaderAuth",
            "sendHeaders": True,
            "headerParameters": {"parameters": [
                {"name": "anthropic-version", "value": "2026-10-21"},
                {"name": "content-type", "value": "application/json"},
            ]},
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": CLAUDE_BODY,
            "options": {},
        })
        parse = code("Parse Claude JSON", PARSE_JS, [660, 300])
        nodes += [http, parse]
        classify_names = ["Classify with Claude", "Parse Claude JSON"]
    else:
        nodes.append(code("Classify with rules", CLASSIFY_JS, [440, 300]))
        classify_names = ["Classify with rules"]
    x = 660 if not claude else 880
    route = code("Decide route", ROUTE_JS, [x, 300])
    switch = node("Route by priority", "n8n-nodes-base.switch", 3.2, [x + 220, 300], {
        "mode": "expression",
        "numberOutputs": 3,
        "output": "={{ $json.route_index }}",
    })
    page = code("Page on-call (stub)", PAGE_JS, [x + 460, 120])
    soc = code("Notify SOC (stub)", SOC_JS, [x + 460, 300])
    queue = code("Queue for team (stub)", QUEUE_JS, [x + 460, 480])
    respond = node("Respond to caller", "n8n-nodes-base.respondToWebhook", 1.1, [x + 700, 300], {"options": {}})
    nodes += [route, switch, page, soc, queue, respond]
    chain = ["Ticket received", "Redact PII"] + classify_names + ["Decide route", "Route by priority"]
    conns = {}
    for a, b in zip(chain, chain[1:]):
        conns[a] = {"main": [[{"node": b, "type": "main", "index": 0}]]}
    conns["Route by priority"] = {"main": [[{"node": n, "type": "main", "index": 0}] for n in
                                           ["Page on-call (stub)", "Notify SOC (stub)", "Queue for team (stub)"]]}
    for n in ["Page on-call (stub)", "Notify SOC (stub)", "Queue for team (stub)"]:
        conns[n] = {"main": [[{"node": "Respond to caller", "type": "main", "index": 0}]]}
    notes = node("About this workflow", "n8n-nodes-base.stickyNote", 1, [0, -40], {
        "content": ("## IT ticket triage\nPOST a ticket JSON (id, subject, body) to the webhook.\n"
                    "1. Redact PII  2. Classify  3. Route  4. Respond.\n"
                    + ("Set a Header Auth credential on 'Classify with Claude': name x-api-key, value your Claude API key."
                       if claude else "No API key needed: the classifier is rules in a Code node.")),
        "height": 200, "width": 520})
    nodes.append(notes)
    return {"name": "IT ticket triage" + (" (Claude)" if claude else " (rules, no API key)"),
            "nodes": nodes, "connections": conns, "active": False,
            "settings": {"executionOrder": "v1"}, "pinData": {}, "tags": []}


OUT.mkdir(parents=True, exist_ok=True)
(OUT / "it-ticket-triage-rules.json").write_text(json.dumps(build(False), indent=2) + "\n")
(OUT / "it-ticket-triage-claude.json").write_text(json.dumps(build(True), indent=2) + "\n")
print("written")
