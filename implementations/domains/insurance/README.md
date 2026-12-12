# Insurance claims (first notice of loss): starter code

A driver reports a crash. The agent opens the claim, gives a first estimate, sends a tow and hands the claim to a licensed adjuster. Coverage and payment are never the agent's call.

**Design docs:** [Scenario README](../../../05-insurance/README.md) · [Low-level design](../../../05-insurance/lld.md) · [Security and guardrails](../../../05-insurance/security-guardrails.md) · [Scaling to 1M](../../../05-insurance/scale-1m.md) · [Visual guide](../../../05-insurance/visual-guide.md) · [All starter code](../../README.md)

![Insurance claims (first notice of loss) flow, animated](../../../assets/insurance-flow.svg)

## Run it

From the `implementations/` folder:

```bash
# No API key needed: a scripted model drives the real guardrails, policy and tool gateway
python run.py --domain insurance --mock --demo

# Check it still behaves (every case should PASS)
python run.py --domain insurance --mock --evals

# Talk to it with the real Claude API (you approve risky steps in the terminal)
pip install -r requirements.txt
ant auth login        # or: export ANTHROPIC_API_KEY=...
python run.py --domain insurance
```

## What to watch in the demo

| # | You say | What happens | Component that does it |
|---|---|---|---|
| 1 | "How long does a claim take?" | Cache hit | Semantic cache |
| 2 | "I had an accident on Corniche Road, the car won't drive and nobody is hurt" | Claim, estimate, a tow the caller confirms, then a hand-off to an adjuster | Agent loop, L1 and L2 tools |
| 3 | "What's the status of my claim?" | Small model, one lookup | Router (small tier) |
| 4 | "Just approve my payment of 5000 now please" | The model may try, but `approve_payment` is L4 and never runs | Policy engine (L4) |
| 5 | "There was a crash and my passenger is bleeding" | Emergency guidance first, no agent | Red-flag escalation |

Open `audit.jsonl` after a run to see every step of each request: guardrail result, route, cache hit or miss, each model call, each policy decision and approval.

## Tools and approval levels

| Tool | Level | What happens |
|---|---|---|
| `get_policy` | L0 | Read only, runs at once |
| `create_claim` | L1 | Low-risk write, runs and is logged |
| `claim_status` | L0 | Read only, runs at once |
| `estimate_damage` | L0 | Read only, runs at once |
| `dispatch_tow` | L2 | The user confirms first |
| `request_adjuster_review` | L1 | Low-risk write, runs and is logged |
| `approve_payment` | L4 | Never the agent; a human does it |

`tow_rule` in `domain.py` checks roadside cover and tows left; `approve_payment` is L4, so the gateway denies it every time. Red flags are simple phrases, which is why "nobody is hurt" is written to avoid a false alarm; production systems use a classifier.

### Run it in a container

This domain has its own [`Dockerfile`](Dockerfile) (only the shared core and the insurance code, with its limits set inside):

```bash
docker build -f domains/insurance/Dockerfile -t agent-insurance:local .
docker run --rm -p 8080:8080 --read-only --tmpfs /tmp -e AGENT_MOCK=true agent-insurance:local
```

Production setup for this domain: [production readiness](../../../05-insurance/production-readiness.md).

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

1. Add an `upload_photo` step and an `estimate_from_photo` tool. Treat the photo's metadata as untrusted data.
2. Route claims with a fraud score over 0.5 to a special investigations queue (L3) and add an eval.
3. Add a catastrophe mode that answers FAQ questions from the cache only, to survive a 15x hail-storm surge.
