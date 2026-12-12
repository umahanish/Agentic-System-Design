# Starter code: build the five agents yourself

This folder turns the designs in this repository into small, runnable Python projects. There is one shared core (`agentcore/`) that implements the reference architecture, and one folder per domain that plugs its own tools, rules and prompts into it.

You can run everything **with no API key** (a scripted mock model drives the real guardrails, router, cache, policy engine, approvals and audit log), then switch to the **real Claude API** with one flag.

![How the code maps to the architecture](../assets/code-map.svg)

## Quick start

```bash
cd implementations

# 1. Offline: no key, no cost. Watch the whole pipeline work.
python run.py --domain healthcare --mock --demo

# 2. Check every domain still behaves
python -m unittest discover tests -v

# 3. Real model
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
ant auth login        # or: export ANTHROPIC_API_KEY=...
python run.py --domain banking
```

Python 3.10 or newer. The mock mode needs nothing but the standard library.

| Domain | Run the demo | Starter guide |
|---|---|---|
| Healthcare | `python run.py --domain healthcare --mock --demo` | [domains/healthcare](domains/healthcare/README.md) |
| Banking | `python run.py --domain banking --mock --demo` | [domains/banking](domains/banking/README.md) |
| Airline | `python run.py --domain airline --mock --demo` | [domains/airline](domains/airline/README.md) |
| E-commerce | `python run.py --domain ecommerce --mock --demo` | [domains/ecommerce](domains/ecommerce/README.md) |
| Insurance | `python run.py --domain insurance --mock --demo` | [domains/insurance](domains/insurance/README.md) |

Useful flags for `run.py`:

| Flag | What it does |
|---|---|
| `--mock` | Use the offline scripted model instead of the Claude API |
| `--demo` | Send the domain's demo messages one after another |
| `--evals` | Run the domain's test cases and print PASS or FAIL |
| `--approvals console` | You approve risky steps in the terminal (the default) |
| `--approvals approve` or `deny` | Answer every approval automatically, for demos and tests |
| `--audit FILE` | Where the step-by-step trace goes (default `audit.jsonl`) |

There is also a tiny HTTP API: `python server.py --domain banking --mock`, then
`curl -s localhost:8080/chat -d '{"session_id": "s1", "message": "What is my balance?"}'`.

## How a request flows through the code

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant A as agent.py
    participant G as guardrails.py
    participant C as cache.py and router.py
    participant M as llm.py (Claude)
    participant T as tools.py gateway
    participant P as policy.py and hitl.py
    U->>A: message
    A->>G: input guard (injection, red flags, PII to tokens)
    G-->>A: allow, block or escalate
    A->>C: pick intent and model tier, try the FAQ cache
    loop until an answer or the step budget runs out
        A->>M: messages + tools
        M-->>A: tool_use
        A->>T: run tool (validate input)
        T->>P: allowed? who approves?
        P-->>T: allow, ask a human, or deny
        T-->>A: tool_result (third-party text wrapped as untrusted)
    end
    A->>G: output guard (forbidden claims, mask numbers)
    A-->>U: answer + trace id
```

## The shared core, one file per component

| File | Component in the design | What to look at |
|---|---|---|
| `agentcore/guardrails.py` | Input and output guardrails | PII vault (tokens like `[EMAIL_1]`), injection patterns, `wrap_untrusted`, output masking |
| `agentcore/cache.py` | Semantic cache | Word-overlap similarity with a threshold and a TTL; never caches personal answers |
| `agentcore/router.py` | Model router | Keyword intents pick a small or a balanced model |
| `agentcore/agent.py` | Orchestrator and agent loop | Step budget, `refusal`, `pause_turn` and `max_tokens` handling, append-only history |
| `agentcore/tools.py` | Tool gateway | Strict schemas, input validation, idempotency keys, untrusted-field wrapping |
| `agentcore/policy.py` | Approval levels L0 to L4 | A deny always wins; rules can look at the amount |
| `agentcore/hitl.py` | Human in the loop | Console, auto-approve and auto-deny modes |
| `agentcore/audit.py` | Observability | One JSON line per step, grouped by trace id |
| `agentcore/llm.py` | Model access | Claude API client and the offline mock |
| `agentcore/config.py` | Settings | Models, effort, budgets, all from environment variables |

## Models and settings

| Setting | Default | Environment variable |
|---|---|---|
| Agent model (multi-step tool use) | `claude-sonnet-5-5` | `AGENT_MODEL` |
| Fast model (FAQ, simple lookups) | `claude-haiku-5-5` | `FAST_MODEL` |
| Effort for each | `medium` and `low` | `AGENT_EFFORT`, `FAST_EFFORT` |
| Most tool steps per request | 8 | `AGENT_MAX_STEPS` |
| Longest user message | 4000 characters | `AGENT_MAX_INPUT_CHARS` |
| Server-side refusal fallback | on | `AGENT_USE_FALLBACKS` |

For the hardest reasoning work you can point `AGENT_MODEL` at `claude-fable-5-2`. The code uses the Messages API with a hand-written agent loop, because human approval must happen between tool calls. The system prompt is marked for prompt caching, and the tool list is sorted so the cache keeps working.

## Mock mode versus real mode

The mock model is not intelligent. It follows each domain's `MOCK_RULES` script (which tools to call for which words, then how to answer). Everything else is real: the guardrails, router, cache, policy engine, approvals, idempotency and audit trace run exactly as they would with Claude. That makes mock mode good for class demos, for CI, and for learning how the pieces fit. With the real model, the same tools and rules apply, but Claude decides which tools to call and writes the answers.

## Building on it with Claude Code

Open this folder in [Claude Code](https://claude.com/claude-code). The `CLAUDE.md` file here tells it how the project works and how to check its changes. Good first prompts:

1. "Add a new domain called `telecom` for a mobile carrier: plan changes at L2, a SIM swap at L3 because of fraud risk, and a red flag for 'someone took over my number'. Copy the structure of `domains/banking`, add evals, and run them."
2. "Add a `RateLimiter` to `agentcore` that allows 5 requests per minute per user, use it in `server.py`, and write tests."
3. "Replace the word-overlap similarity in `agentcore/cache.py` with embeddings behind the same interface, and keep the old one as the default for mock mode."
4. "Make approvals asynchronous: when a step needs a human, save the pending request and return a `pending` status from `/chat`, then add an `/approve` endpoint that resumes it."
5. "Ship the audit events to OpenTelemetry spans instead of a JSON file."

Each domain's README has three more exercises.

## What this code is not

It is a teaching starter, so some production pieces are simplified on purpose: data is in memory, the semantic cache uses word overlap instead of embeddings, sessions live in a Python dict, red flags are keyword lists, and approvals are synchronous. The design docs explain what production uses instead ([reference LLD](../00-reference-architecture/02-component-lld.md), [scaling to 1M](../00-reference-architecture/04-scaling-to-1m-requests.md)). The companies, people and numbers in the data are made up.
