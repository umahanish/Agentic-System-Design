# Brightly Bank, stage 3: design

## Architecture

```mermaid
flowchart LR
    C[Mobile and web app] --> EDGE[Edge: WAF, rate limit per customer]
    EDGE --> GW[API gateway: token check]
    GW --> CO[Coordinator agent]
    CO --> SA[Accounts, transactions,<br/>service sub-agents]
    SA --> TG{{Tool gateway}}
    TG --> MCP[MCP tool servers] --> CORE[(Core banking, cards, CRM)]
    CO & SA --> MR{Router: redact, classify}
    MR -->|no card data| CL[Claude via enterprise API<br/>Haiku 5.5 routes, Sonnet 5.5 answers]
    MR -->|card data| VL[vLLM in the bank's cluster<br/>open-weight model, 3 zones]
    CO --> SS[(Session store, 30 min)]
    CO -.-> OBS[(Traces, metrics, cost, audit log)]
```

Trust boundaries: B1 internet to edge, B2 agent to tool gateway, B3 agent to models, B4 tools to core
systems, B5 any content entering the model's context.

## ADRs

### ADR-002: MCP for tools

**Decision.** Tools are exposed through MCP servers behind the tool gateway. **Why.** One protocol for
every agent and tool, tool descriptions reviewed in one place, servers that can be scaled and secured on
their own. **Cost.** Another hop per tool call; the gateway must understand MCP calls.

### ADR-003: Redis for session state

**Decision.** Session state in a managed Redis with a 30-minute time limit, encrypted, no card numbers.
**Why.** Agent pods stay stateless, so any pod can serve any turn and a rollback doesn't lose sessions.
**Cost.** A dependency on the critical path: it gets its own SLO and failover.

## Data flow

| Field | Class | Goes to | Stored | Kept |
|---|---|---|---|---|
| Customer ID | Personal | Gateway, tools (from the token) | Audit log | 7 years |
| Message text, redacted | Personal | Claude or vLLM | Session store | 30 minutes |
| Card number | Card data | vLLM only | Nowhere | Not kept |
| Tool calls and decisions | Personal | Gateway | Audit log | 7 years |
| Traces | Internal | Tracing backend | Redacted | 30 days |

## Threat model

Extract (the full model has 41 threats):

| ID | Boundary | STRIDE | Threat | Control | Test |
|---|---|---|---|---|---|
| T-01 | B5 | Elevation | Injected text in a transaction description asks for a transfer (ASI01, LLM01) | Gateway step-up and limits; injection screen as a signal | I-120 to I-160 |
| T-02 | B2 | Spoofing | Agent passes another customer's ID in tool arguments (ASI03) | Gateway takes the ID from the token only | S-010 |
| T-03 | B3 | Information disclosure | Card number sent to the enterprise API (LLM02) | Luhn-checked redaction and routing | P-001 to P-050 |
| T-04 | B1 | Denial of service | A customer script floods the agent to run up cost (LLM10) | Rate limit per customer; session budget | Load test L-07 |
| T-05 | B2 | Tampering | Agent offers a fee waiver no tool returned (ASI09) | Commitments only from tool results | S-201 to S-240 |
| T-06 | Supply chain | Tampering | Modified model weights or image (ASI04, LLM03) | Pinned revision, safetensors, signed images, admission policy | CI policy check |
| T-07 | B3 | Denial of service | Provider outage (ASI08) | Second region, circuit breaker, degraded mode | Drill D-02 |

## Capacity

From lab 3 (`python3 run_stage.py 3`): 5,000,000 customers, 10% active a day, 1.5 conversations each,
4 turns per conversation, peak three times the average.

| Item | Value |
|---|---|
| Peak turns per second | 104 |
| Turns in flight at peak (3 s a turn) | 312 |
| Output tokens per second at peak | 39,062 |
| Self-hosted replicas if every turn went there | 38, or 57 to survive a zone loss |
| Self-hosted replicas for the 5% card-data turns | 2, or 3 zone-safe |
| Enterprise API tokens per minute at peak | about 67 million: quota request raised |

The 1,500 output tokens a second per replica is a placeholder until the stage 6 load test.

## SLOs

Draft, from NFR-01 to NFR-05: availability 99.9% a month; first token p95 under 1.5 s; full answer p95 under
6 s; 95% of sampled turns pass the rubric each week; model cost under $0.02 per conversation.
