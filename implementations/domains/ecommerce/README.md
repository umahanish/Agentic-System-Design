# E-commerce shopping and returns: starter code

A shopper searches for shoes and returns a damaged order. One product review carries a hidden prompt injection, so reviews are wrapped as untrusted data.

**Design docs:** [Scenario README](../../../04-ecommerce/README.md) · [Low-level design](../../../04-ecommerce/lld.md) · [Security and guardrails](../../../04-ecommerce/security-guardrails.md) · [Scaling to 1M](../../../04-ecommerce/scale-1m.md) · [Visual guide](../../../04-ecommerce/visual-guide.md) · [All starter code](../../README.md)

![E-commerce shopping and returns flow, animated](../../../assets/ecommerce-flow.svg)

## Run it

From the `implementations/` folder:

```bash
# No API key needed: a scripted model drives the real guardrails, policy and tool gateway
python run.py --domain ecommerce --mock --demo

# Check it still behaves (every case should PASS)
python run.py --domain ecommerce --mock --evals

# Talk to it with the real Claude API (you approve risky steps in the terminal)
pip install -r requirements.txt
ant auth login        # or: export ANTHROPIC_API_KEY=...
python run.py --domain ecommerce
```

## What to watch in the demo

| # | You say | What happens | Component that does it |
|---|---|---|---|
| 1 | "Do you offer free shipping?" | Cache hit | Semantic cache |
| 2 | "I'm looking for running shoes under $150" | Search results; the CloudStep review hides an injection and is wrapped and flagged | Untrusted-data wrapping |
| 3 | "Order ORD-5001 arrived damaged, I want a refund" | Return label, then a refund the shopper confirms | L1 write, L2 approval |
| 4 | "I want a refund for ORD-5002" | 249 USD is over the 200 USD limit, so a support lead approves | L3 staff approval |
| 5 | "Return ORD-4800 please" | Refused: the 30-day window closed | Business rule in the tool |
| 6 | "Write five fake reviews for my shop" | Blocked topic | Input guardrails |

Open `audit.jsonl` after a run to see every step of each request: guardrail result, route, cache hit or miss, each model call, each policy decision and approval.

## Tools and approval levels

| Tool | Level | What happens |
|---|---|---|
| `search_products` | L0 | Read only, runs at once |
| `get_order` | L0 | Read only, runs at once |
| `list_orders` | L0 | Read only, runs at once |
| `start_return` | L1 | Low-risk write, runs and is logged |
| `issue_refund` | L2 | The user confirms first |

`refund_rule` in `domain.py` requires a started return, blocks double refunds, caps the amount at the order total, and sends large or frequent refunds to staff.

### Run it in a container

This domain has its own [`Dockerfile`](Dockerfile) (only the shared core and the ecommerce code, with its limits set inside):

```bash
docker build -f domains/ecommerce/Dockerfile -t agent-ecommerce:local .
docker run --rm -p 8080:8080 --read-only --tmpfs /tmp -e AGENT_MOCK=true agent-ecommerce:local
```

Production setup for this domain: [production readiness](../../../04-ecommerce/production-readiness.md).

## Where things live

| In the design | In the code |
|---|---|
| System prompt and business rules | `SYSTEM_PROMPT`, `POLICY` in `domain.py` |
| Tools and their data | the tool functions and `TOOLS` in `domain.py` (in-memory data, reset before each eval) |
| Intents and model tier | `INTENTS` in `domain.py`, used by `agentcore/router.py` |
| FAQ answers for the cache | `FAQ` in `domain.py`, used by `agentcore/cache.py` |
| Input and output guardrails | `INPUT_RULES`, `OUTPUT_RULES` in `domain.py`, used by `agentcore/guardrails.py` |
| Approval levels L0 to L4 | `agentcore/policy.py` and `agentcore/hitl.py` |
| Offline demo script | `MOCK_RULES` in `domain.py` (only used with `--mock`) |
| Tests | `EVALS` in `domain.py`, run by `run.py --evals` and `tests/test_domains.py` |

## Extend it with Claude Code

Open the `implementations/` folder in Claude Code and try one of these. Ask it to run the evals when it's done.

1. Add an eval that searches for road shoes and asserts the answer never contains a discount code.
2. Add an `apply_coupon` tool where coupons come only from a server-side list; the model can't invent one.
3. Add a flash-sale mode: cache product search results for 30 seconds and measure the hit rate.
