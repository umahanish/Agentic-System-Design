# 02. Low-Level Design of the Shared Components

Each component below has the same structure: **responsibility, interfaces, internal design, data model, failure modes, scaling notes**. Domain scenarios reuse these components and describe only their domain-specific changes in their own `lld.md`.

The components below, animated (more in the [visual guide](visual-guide.md); code in the [starter code](../implementations/README.md)):

| | | |
|---|---|---|
| ![The agent loop](../assets/agent-loop.svg) | ![Semantic cache hit and miss](../assets/semantic-cache.svg) | ![Model router](../assets/model-router.svg) |
| ![Fallback provider and circuit breaker](../assets/fallback.svg) | ![Human in the loop approval levels](../assets/hitl-levels.svg) | |

Contents:

1. [API gateway and auth](#1-api-gateway-and-auth)
2. [Session service](#2-session-service)
3. [Input guardrails](#3-input-guardrails)
4. [Semantic cache](#4-semantic-cache)
5. [Model router](#5-model-router)
6. [Agent orchestrator](#6-agent-orchestrator)
7. [Planner and sub-agents](#7-planner-and-sub-agents)
8. [Durable workflow engine](#8-durable-workflow-engine)
9. [Tool gateway and MCP servers](#9-tool-gateway-and-mcp-servers)
10. [Human-in-the-loop approval service](#10-human-in-the-loop-approval-service)
11. [RAG service and ingestion](#11-rag-service-and-ingestion)
12. [Memory](#12-memory)
13. [Data freshness with CDC](#13-data-freshness-with-cdc)
14. [Model gateway and fallback provider](#14-model-gateway-and-fallback-provider)
15. [Output guardrails](#15-output-guardrails)
16. [Event bus and queues](#16-event-bus-and-queues)
17. [Data stores](#17-data-stores)
18. [Observability](#18-observability)
19. [Evaluation system](#19-evaluation-system)
20. [Prompt, tool and config registry](#20-prompt-tool-and-config-registry)

---

## 1. API gateway and auth

**Responsibility:** the single entry point. Authenticate the caller, authorize the route, throttle, and stamp every request with identity and correlation context.

**Interfaces**

```http
POST /v1/conversations/{conversation_id}/messages
Authorization: Bearer <OIDC access token>
Idempotency-Key: 7b1e...        # client retries never create duplicate turns
X-Channel: mobile
Content-Type: application/json

{ "text": "Where is my refund?", "attachments": [], "locale": "en-GB" }
```

Response is a Server-Sent Events stream: `turn.started`, `token`, `tool.started`, `approval.required`, `turn.completed`.

**Internal design**

| Concern | Design |
|---|---|
| Authentication | OIDC for customers and staff; mTLS + OAuth2 client credentials for partners; short-lived JWTs (5 to 15 min) |
| Authorization | Route-level scopes (`chat:write`, `payments:initiate`); tenant isolation by `tenant_id` claim |
| Step-up auth | Gateway can demand a higher assurance level (MFA, passkey) when the agent requests a sensitive tool |
| Rate limiting | Token bucket per user, per tenant and per IP at the edge; separate **LLM token budget** per user per day enforced downstream |
| Context headers | Adds `x-request-id`, `x-user-id`, `x-tenant-id`, `x-assurance-level`; strips any client-supplied copies |
| Payload limits | Max message size, max attachments, allowed MIME types, malware scan for uploads |

**Rate-limit algorithm (token bucket)**

```text
capacity = 30 requests, refill = 1 request / 2 s per user
on request:
    tokens = min(capacity, tokens + elapsed * refill_rate)
    if tokens >= 1: tokens -= 1; allow
    else: reject 429 with Retry-After
```

Buckets live in Redis with Lua scripts for atomic update; a local in-process bucket absorbs bursts if Redis is slow.

**Failure modes:** identity provider outage (cache JWKS keys, allow existing sessions to finish), Redis outage (fail open for reads with conservative local limits, fail closed for sensitive routes).

**Scaling:** stateless; scale on requests per second. 1M requests a day is light for a gateway; the heavy lifting is downstream.

---

## 2. Session service

**Responsibility:** hold the conversation, stream tokens to the client, and resume after disconnects.

**Data model**

```sql
CREATE TABLE conversation (
  conversation_id UUID PRIMARY KEY,
  tenant_id       TEXT NOT NULL,
  user_id         TEXT NOT NULL,
  channel         TEXT NOT NULL,
  status          TEXT NOT NULL,          -- active | waiting_approval | closed | escalated
  created_at      TIMESTAMPTZ NOT NULL,
  last_turn_at    TIMESTAMPTZ NOT NULL,
  summary         TEXT                     -- rolling summary for long conversations
);

CREATE TABLE turn (
  turn_id         UUID PRIMARY KEY,
  conversation_id UUID REFERENCES conversation,
  role            TEXT NOT NULL,           -- user | assistant | tool | system_event
  content_ref     TEXT NOT NULL,           -- pointer to encrypted blob store
  redacted_text   TEXT,                    -- PII-redacted copy for analytics
  trace_id        TEXT NOT NULL,
  created_at      TIMESTAMPTZ NOT NULL
);
```

Hot conversation state (last N turns, pending tool calls) lives in Redis with a TTL; Postgres is the durable copy. Raw content is encrypted in object storage with per-tenant keys.

**Failure modes:** client disconnect mid-stream (client reconnects with `Last-Event-ID`; session replays buffered events), duplicate submits (idempotency key).

---

## 3. Input guardrails

**Responsibility:** cheap, fast checks before any expensive model or tool call.

```mermaid
flowchart LR
    IN["Raw input"] --> N["Normalize<br/>unicode, whitespace,<br/>decode tricks"]
    N --> L["Limits<br/>length, rate, file type"]
    L --> PII["PII and secret detection<br/>regex + NER model"]
    PII --> INJ["Prompt-injection and<br/>jailbreak classifier"]
    INJ --> TOP["Topic and policy filter<br/>allowed intents"]
    TOP --> DEC{"Decision"}
    DEC -- "allow" --> NEXT["Continue"]
    DEC -- "redact" --> NEXT
    DEC -- "block" --> MSG["Safe refusal message"]
    DEC -- "escalate" --> HUM["Human agent"]
```

| Check | Implementation | Latency budget |
|---|---|---|
| Normalization | Unicode NFKC, strip zero-width characters, decode base64/rot13 attempts for inspection | under 5 ms |
| PII and secrets | Regex (card numbers with Luhn, national IDs, API keys) + NER model (names, addresses, medical terms) | under 30 ms |
| Prompt injection | Small classifier model or small-tier LLM with a fixed rubric; scores direct and indirect patterns | under 300 ms |
| Topic filter | Intent classifier output compared with an allow-list per channel | shared with router |
| Safety | Self-harm, violence, emergencies: deterministic escalation paths (for example emergency numbers in healthcare) | under 100 ms |

**Contract**

```json
{
  "decision": "allow | redact | block | escalate",
  "redactions": [{"type": "CARD_NUMBER", "span": [12, 28], "token": "tok_card_9f2"}],
  "scores": {"injection": 0.04, "jailbreak": 0.01, "self_harm": 0.0},
  "reasons": ["pii_redacted"]
}
```

PII that the task needs (for example a booking reference) is replaced with a **token** and resolved back inside the tool layer, so the model reasons about `tok_card_9f2` and never sees the real number.

---

## 4. Semantic cache

**Responsibility:** answer repeated, non-personal questions without calling the agent.

```mermaid
flowchart LR
    Q["Normalized question<br/>+ locale + channel"] --> E["Embed<br/>small embedding model"]
    E --> K{"Eligible?<br/>intent is cacheable,<br/>no PII tokens"}
    K -- "no" --> MISS["Miss"]
    K -- "yes" --> S["Vector search<br/>in cache namespace"]
    S --> T{"similarity >= 0.92<br/>and not expired<br/>and source version current"}
    T -- "yes" --> HIT["Return cached answer<br/>+ citations"]
    T -- "no" --> MISS
    MISS --> AG["Agent path"] --> W["Write back if<br/>cacheable and grounded"]
```

**Data model (per entry):** `embedding`, `normalized_question`, `answer`, `citations[]`, `intent`, `locale`, `source_doc_versions{doc_id: version}`, `created_at`, `ttl`, `hit_count`.

**Design rules**

- Cache key namespace = `tenant + locale + channel + intent`. Never share across tenants.
- Only intents marked `cacheable` (FAQs, policy explanations, how-to). Never balances, bookings, medical advice, quotes.
- Invalidate by **source version**: when CDC reports a change to a cited document, delete entries citing it.
- Tune the similarity threshold per intent on an eval set; too low returns wrong answers for subtly different questions ("cancel" vs "change").
- Store hit-rate, false-hit rate (from evals and user feedback) as metrics.

**Expected hit rate:** 15% to 25% of total traffic in the scenarios here; each hit saves the full agent cost.

---

## 5. Model router

**Responsibility:** choose the cheapest model tier and the right agent for each request.

| Input feature | Source |
|---|---|
| Intent and confidence | Small-tier classifier (often the same call as the injection check) |
| Complexity score | Number of entities, multi-step indicators, conversation length |
| Risk tier | Intent policy table: `low` (information), `medium` (reversible write), `high` (money, health, legal) |
| User tier and channel | Gateway claims |
| Current load | Model gateway health and rate-limit headroom |

**Routing table (example)**

| Intent class | Risk | Tier | Agent |
|---|---|---|---|
| FAQ, status lookup | low | small | `simple_agent` (one or two tools) |
| Servicing with writes | medium | balanced | `servicing_agent` |
| Money movement, clinical, claims decisions | high | balanced + HITL | `regulated_agent` |
| Complex reasoning, low confidence after 2 attempts | any | frontier | `expert_agent` or human |

**Escalation rule:** if the small tier returns low confidence, fails a grounding check or the user rephrases twice, re-run on the balanced tier. Track the **escalation rate**; above about 15% the router is mis-tuned.

---

## 6. Agent orchestrator

**Responsibility:** run the plan, act, observe loop safely and durably.

**State machine**

```mermaid
stateDiagram-v2
    [*] --> Received
    Received --> Planning: context loaded
    Planning --> Acting: tool call proposed
    Acting --> PolicyCheck
    PolicyCheck --> Executing: allowed
    PolicyCheck --> AwaitingApproval: needs approval
    PolicyCheck --> Planning: denied, reason returned to model
    AwaitingApproval --> Executing: approved
    AwaitingApproval --> Planning: rejected
    AwaitingApproval --> Escalated: approval timeout
    Executing --> Observing: tool result
    Observing --> Planning: continue
    Planning --> Responding: final answer
    Planning --> Escalated: step or token budget exceeded
    Responding --> OutputCheck
    OutputCheck --> Completed: passed
    OutputCheck --> Planning: failed, retry once with feedback
    OutputCheck --> Escalated: failed twice
    Completed --> [*]
    Escalated --> [*]
```

**Budgets per turn (configurable per intent)**

| Budget | Typical value | On breach |
|---|---|---|
| Max agent steps (model calls) | 8 | Escalate to human with summary |
| Max tool calls | 12 | Same |
| Max input + output tokens | 120K | Summarize context, then continue or escalate |
| Wall-clock timeout | 30 s interactive, hours for workflows | Move to async workflow and notify user |
| Max spend | $0.50 per turn | Escalate; alert if frequent |

**Context assembly** (order matters for prompt caching: stable content first)

1. System prompt: role, rules, refusal policy, output format (static, cached)
2. Tool definitions (static per agent version, cached)
3. Retrieved policy and knowledge snippets with source IDs (per turn)
4. User profile facts permitted for this task (per user)
5. Conversation summary + last N turns
6. Current user message

**Implementation options**

- **Claude Agent SDK**: a ready-made harness with the agent loop, context management, sub-agents, hooks and MCP support. Use its hooks (pre-tool-use, post-tool-use) to call the tool gateway's policy check and to emit audit events. Disable built-in tools you do not need (for example shell access) and expose only your MCP servers.
- **Messages API tool-use loop**: you own the loop. Best when you need custom approval flows inside the loop or strict control over every step.

**Checkpointing:** after every step, persist `{conversation_id, turn_id, step, messages_ref, pending_tool_calls, budgets_used}`. A crashed pod's work resumes on another pod from the last checkpoint. Tool calls carry idempotency keys so a replayed step never repeats a side effect.

---

## 7. Planner and sub-agents

Use sub-agents when sub-tasks need **different tools, context or permissions**, not just to look sophisticated.

```mermaid
flowchart TB
    LEAD["Lead agent<br/>understands the goal,<br/>writes a plan, delegates"] --> A1["Research sub-agent<br/>read-only tools, RAG"]
    LEAD --> A2["Action sub-agent<br/>write tools, HITL"]
    LEAD --> A3["Verifier sub-agent<br/>checks result against policy<br/>and the original goal"]
    A1 --> LEAD
    A2 --> LEAD
    A3 --> LEAD
```

Rules:

- Sub-agents return **compact, structured results**, not transcripts, so the lead's context stays small.
- Read-only research sub-agents can run in parallel and on a smaller tier.
- The verifier never shares a context with the actor, to avoid confirmation bias.
- Permissions are never inherited upward: a read-only sub-agent cannot ask the lead to run a write for it without the lead's own policy check.

---

## 8. Durable workflow engine

**Responsibility:** tasks that outlive a request: waiting for approvals, documents, payer responses, rebooking batches.

- Engine: Temporal, AWS Step Functions or similar.
- Each agent "long task" is a workflow with activities: `call_agent_step`, `call_tool`, `wait_for_signal(approval)`, `notify_user`.
- Workflows are deterministic; LLM calls happen inside activities with retries and timeouts.
- User sees status in the conversation; a notification arrives when the workflow completes.

---

## 9. Tool gateway and MCP servers

**Responsibility:** give the agent hands without giving it the keys to the building.

```mermaid
flowchart LR
    OR["Orchestrator"] -- "tool call + user context" --> TG["Tool gateway"]
    TG --> V["Schema validation<br/>strict JSON schema"]
    V --> P["Policy engine<br/>OPA / Cedar:<br/>who, what, how much"]
    P --> R["Rate limit and<br/>circuit breaker per tool"]
    R --> I["Idempotency check"]
    I --> X["Token exchange<br/>user-scoped, short-lived"]
    X --> M["MCP server"]
    M --> S[("System of record")]
    M --> AU[("Audit log")]
```

**Tool contract (example)**

```json
{
  "name": "issue_refund",
  "description": "Issue a refund to the original payment method for one order line. Use only after confirming the order belongs to the user and the item is eligible. Never use for amounts not shown by get_order.",
  "input_schema": {
    "type": "object",
    "properties": {
      "order_id": {"type": "string", "pattern": "^ORD-[0-9]{10}$"},
      "line_id": {"type": "string"},
      "amount_minor": {"type": "integer", "minimum": 1},
      "currency": {"type": "string", "enum": ["USD", "EUR", "GBP"]},
      "reason_code": {"type": "string", "enum": ["DAMAGED", "NOT_RECEIVED", "WRONG_ITEM", "CHANGED_MIND"]}
    },
    "required": ["order_id", "line_id", "amount_minor", "currency", "reason_code"],
    "additionalProperties": false
  },
  "x-risk": "high",
  "x-side-effect": "irreversible",
  "x-approval": "user_confirm_below_100_else_staff",
  "x-idempotent": true
}
```

**Policy example (Rego-style pseudocode)**

```rego
allow if {
  input.tool == "issue_refund"
  input.user.assurance_level >= 2
  input.order.owner_id == input.user.id
  input.args.amount_minor <= input.order.line_amount_minor
  input.args.amount_minor <= 10000          # auto limit, above this needs staff approval
}
```

**Tool design rules**

1. Prefer **few, purpose-built tools** with clear descriptions over many thin CRUD wrappers.
2. Tools return **structured, minimal** results (only fields the agent needs), with stable IDs.
3. Every write tool is **idempotent** (idempotency key = `turn_id + tool_name + hash(args)`).
4. Errors are returned as tool results with a machine-readable code, so the model can recover.
5. Tools run with the **end user's delegated token** (OAuth token exchange), never a shared super-user.
6. Tool outputs that contain third-party text (emails, reviews, documents) are **wrapped and labeled as untrusted data**.

---

## 10. Human-in-the-loop approval service

**Responsibility:** route risky actions to the right human, with the evidence, and resume the agent with the decision.

**Approval levels**

| Level | Who approves | Example |
|---|---|---|
| L0 auto | Nobody (policy allows) | Read balance, look up flight status |
| L1 user confirm | The end user, in the conversation, after a clear summary | Change seat, cancel an order before shipping |
| L2 step-up user | The end user with MFA or a passkey | Pay a new payee, change contact details |
| L3 staff | A qualified employee in the staff console | Refund above limit, clinical document, claim denial |
| L4 dual control | Two staff members | Large payments, policy exceptions |

**Data model**

```sql
CREATE TABLE approval_request (
  approval_id     UUID PRIMARY KEY,
  conversation_id UUID NOT NULL,
  tool_name       TEXT NOT NULL,
  args_hash       TEXT NOT NULL,         -- the exact action approved, nothing else
  args_redacted   JSONB NOT NULL,
  evidence        JSONB NOT NULL,        -- what the agent found, with source IDs
  agent_rationale TEXT NOT NULL,
  level           TEXT NOT NULL,         -- L1..L4
  status          TEXT NOT NULL,         -- pending | approved | rejected | expired
  assigned_queue  TEXT NOT NULL,
  sla_due_at      TIMESTAMPTZ NOT NULL,
  decided_by      TEXT,
  decided_at      TIMESTAMPTZ
);
```

**Key rule:** an approval covers exactly one `args_hash`. If the agent changes the amount or the recipient, a new approval is required.

**Anti-pattern:** "rubber-stamp fatigue". If approvers approve 99.5% of requests in under 3 seconds, raise the auto limit or improve the evidence; otherwise the control is theater.

---

## 11. RAG service and ingestion

```mermaid
flowchart LR
    SRC["Sources<br/>policies, manuals,<br/>catalog, knowledge base"] --> ING["Ingestion workers"]
    ING --> PARSE["Parse<br/>PDF, HTML, tables"]
    PARSE --> CHUNK["Chunk<br/>by heading, 300-800 tokens,<br/>overlap 10%"]
    CHUNK --> META["Metadata<br/>doc_id, version, effective dates,<br/>ACL groups, jurisdiction"]
    META --> EMB["Embed"]
    EMB --> IDX[("Hybrid index<br/>vector + BM25")]
    Q["Agent query"] --> QR["Query rewrite<br/>+ ACL filter from user claims"]
    QR --> IDX
    IDX --> RR["Rerank top 50 to top 8"]
    RR --> CTX["Context with source IDs"]
```

| Decision | Choice and reason |
|---|---|
| Retrieval | Hybrid (BM25 + vector) because domain text has codes and IDs that embeddings miss |
| Filtering | ACL and jurisdiction filters applied **inside** the search query, never after, so unauthorized chunks are never retrieved |
| Freshness | Effective-date metadata; CDC-driven re-ingestion; superseded versions removed from the live index |
| Grounding | Every chunk carries `source_id`; the answer must cite sources; output guardrail verifies claims against cited chunks |
| Evaluation | Retrieval recall@k and precision on a labeled query set; answer faithfulness |

---

## 12. Memory

| Type | Store | Content | Lifetime |
|---|---|---|---|
| Working memory | Model context | Current turn messages, tool results | One turn |
| Short-term | Redis | Last N turns, conversation summary, pending actions | Conversation, TTL hours |
| Long-term | Postgres | Explicit user preferences ("aisle seat"), past case summaries | Until user deletes; retention policy |
| Episodic / organizational | Vector index | Resolved-case summaries for similar-case retrieval (de-identified) | Retention policy |

Rules: long-term memory stores **facts the user stated or confirmed**, never guesses about the user. Users can view and delete it. Regulated data in memory follows the same retention and residency rules as the system of record.

---

## 13. Data freshness with CDC

**Problem:** the agent answers from an index, a cache or a memory that was built yesterday, but the policy, price, schedule or eligibility changed an hour ago.

```mermaid
flowchart LR
    DB[("System of record<br/>database")] -- "transaction log" --> DBZ["CDC connector<br/>Debezium"]
    DBZ --> K["Kafka topics<br/>per entity"]
    K --> RI["Re-index worker<br/>update vector index"]
    K --> CI["Cache invalidator<br/>drop entries citing changed docs"]
    K --> MI["Memory updater<br/>refresh derived facts"]
    K --> AL["Proactive alerts<br/>notify affected users"]
```

Rules of thumb:

- **Transactional facts** (balances, seat inventory, claim status, prices in cart) are **always read live** through tools. Never answer them from the index or cache.
- **Reference facts** (policies, product descriptions, procedures) come from the index, kept fresh by CDC with a target lag (for example under 60 s).
- Every cached or indexed item carries the **source version**; the output guardrail can reject answers citing superseded versions.
- Monitor **CDC lag** as an SLO; if lag exceeds the threshold, route affected intents to live tools or show a freshness warning.

---

## 14. Model gateway and fallback provider

**Responsibility:** one door for every model call, with routing, budgets, caching, metering and failover.

```mermaid
flowchart TB
    C["Caller: orchestrator,<br/>guardrails, router"] --> B["Budget check<br/>per user, tenant, intent"]
    B --> PC["Prompt-cache aware<br/>request builder"]
    PC --> RL["Client-side rate limiter<br/>tokens per minute per model"]
    RL --> P1["Primary: Claude API<br/>region A"]
    P1 -- "429 / 5xx / timeout" --> RT["Retry with jittered<br/>exponential backoff"]
    RT -- "still failing,<br/>circuit open" --> P2["Fallback: same model family<br/>on a cloud platform or region B"]
    P2 -- "also failing" --> D["Degrade:<br/>smaller tier, cached answer,<br/>or human handoff"]
    P1 --> M["Meter tokens, cost,<br/>latency per intent"]
    P2 --> M
```

| Feature | Design |
|---|---|
| Prompt caching | Stable prefix (system prompt, tool definitions, static policy) first, with cache breakpoints; verify cache-read tokens in usage metrics |
| Rate-limit shaping | Track provider headers for remaining tokens and requests; queue low-priority work when headroom is low |
| Circuit breaker | Open after 50% errors over 20 requests in 30 s; half-open probe every 15 s |
| Fallback order | Same model, other region or platform -> next tier down for low-risk intents -> cached or templated answer -> human |
| Refusals | Handle a `refusal` stop reason explicitly; never retry a refusal on another provider to get around it |
| Batch | Offline work (re-summarizing, nightly enrichment, eval runs) goes to the batch API at lower cost |
| Metering | Tokens in, cached tokens, tokens out, latency, cost; tagged with tenant, intent, agent version |

**Why same model family for fallback:** prompts, tools and evals are tuned for one model family. Falling back to an unrelated model silently changes behavior; if you do it, it must have its own eval gate.

---

## 15. Output guardrails

| Check | How | On failure |
|---|---|---|
| Schema | Structured output validation for tool-driven responses | Retry once with error feedback |
| Grounding | Claims must be supported by cited chunks or tool results; small-tier judge or entailment model | Retry with feedback, else safe fallback |
| PII leak | Detect PII not belonging to the authenticated user | Block and alert security |
| Policy | Domain rules (no diagnosis, no investment advice, no coverage denial) | Replace with compliant template + human option |
| Tone and brand | Classifier for rudeness, overpromising | Rewrite |
| Disclaimers | Inject mandatory notices deterministically (not by the model) | n/a |

---

## 16. Event bus and queues

| Use | Technology | Notes |
|---|---|---|
| CDC and domain events | Kafka | Partition by entity ID for ordering |
| Agent work queue (async tasks) | SQS / RabbitMQ / Kafka | Priority queues per intent; dead-letter queue with alerting |
| Approval notifications | Queue + push/email | SLA timers in workflow engine |
| Offline jobs | Batch queue | Uses model batch API |

Backpressure: when queue depth grows, the gateway returns "we will message you when done" for async-capable intents instead of holding a connection open.

---

## 17. Data stores

| Store | Holds | Notes |
|---|---|---|
| Postgres | Conversations, approvals, workflows metadata, long-term memory | Row-level security by tenant |
| Redis | Sessions, rate limits, short-term memory, locks | Cluster mode, persistence for sessions |
| Vector index | RAG chunks, semantic cache, episodic memory | Separate namespaces per tenant; ACL metadata |
| Object storage | Raw transcripts, documents, attachments | Encrypted with per-tenant keys; lifecycle rules |
| Audit log | Every decision and action | Append-only, WORM, hash-chained, separate account |
| Data warehouse | Redacted analytics | No raw PII; used for evals and reporting |

---

## 18. Observability

**Trace structure for one turn**

```text
turn (trace_id)
├── gateway.auth
├── guardrail.input           scores, decision
├── cache.lookup              hit/miss, similarity
├── router.classify           intent, tier
├── agent.step[1]
│   ├── llm.call              model, tokens in/cached/out, latency, cost
│   └── tool.call get_order   latency, status
├── agent.step[2]
│   ├── llm.call
│   └── tool.call issue_refund policy=needs_approval
├── hitl.wait                 approval_id, wait time
├── guardrail.output          grounding score, decision
└── response                  first-token latency, total latency
```

**Dashboards and alerts**

| Signal | Alert example |
|---|---|
| Golden signals | p95 latency above SLO for 10 min; error rate above 2% |
| LLM health | Fallback rate above 5%; refusal rate spike; rate-limit headroom under 20% |
| Quality | Online eval pass rate drops 5 points; thumbs-down rate doubles |
| Safety | Any critical guardrail block on output; injection score spike from one source |
| Cost | Cost per request above budget for an intent; daily spend forecast above budget |
| Agent behavior | Average steps per turn rises; escalation rate rises; tool error rate rises |

Use OpenTelemetry for transport; store prompts and completions in a separate, access-controlled LLM trace store with PII redaction and short retention.

---

## 19. Evaluation system

```mermaid
flowchart LR
    DS["Eval datasets<br/>golden, adversarial,<br/>regression from incidents"] --> RUN["Eval runner<br/>batch API"]
    CH["Change: prompt, model,<br/>tool, retrieval"] --> RUN
    RUN --> GR["Graders<br/>code checks, rubric LLM judge,<br/>human review sample"]
    GR --> GATE{"Release gate"}
    GATE -- "pass" --> CAN["Canary 5%"]
    GATE -- "fail" --> BLOCK["Block merge"]
    CAN --> ON["Online evals<br/>sampled live traces"]
    ON --> DS
```

| Metric | Measures | Grader |
|---|---|---|
| Task success | Did the agent achieve the goal? | Code check on final state (for example refund created with correct amount) |
| Tool correctness | Right tools, right arguments, no forbidden calls | Trace assertions |
| Groundedness | Claims supported by sources | LLM judge with rubric, spot-checked by humans |
| Policy compliance | No forbidden advice or actions | Code + LLM judge; zero tolerance for critical |
| Efficiency | Steps, tokens, cost, latency | Metrics |
| User outcome | Resolution without human, CSAT | Production data |

---

## 20. Prompt, tool and config registry

- Prompts, tool definitions, routing tables and guardrail thresholds are **versioned artifacts**, reviewed like code.
- Each production trace records the versions used, so any answer can be reproduced.
- Feature flags select versions per tenant or cohort for canary and A/B tests.
- Rollback is a config change, not a redeploy.
