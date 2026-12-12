# Teaching Guide

A suggested plan for using this repository in a course or workshop. Adjust the pace to your class.

## Audience and prerequisites

- Software engineers, architects and senior students.
- Comfortable with REST APIs, databases, queues and cloud basics.
- No prior machine-learning background needed; basic familiarity with LLM APIs helps.

## Learning outcomes

By the end, students can:

1. Decide when to use a single call, a workflow, an agent or multiple agents.
2. Draw a production architecture for an agentic system and explain each layer.
3. Design guardrails, authorization and human-in-the-loop controls for a regulated domain.
4. Estimate capacity and cost for 1M requests a day and design for peak traffic.
5. Plan the path from prototype to production with clear readiness gates.

## Six-session plan (90 minutes each)

| Session | Topic | Material | Activity |
|---|---|---|---|
| 1 | What makes a system agentic | [Reference architecture](../00-reference-architecture/README.md) sections 1 to 4 | Students list five tasks from their own work and classify each as call, workflow or agent |
| 2 | Components in depth | [Component LLD](../00-reference-architecture/02-component-lld.md): gateway, guardrails, cache, CDC, HITL, router, orchestrator, fallback, observability | Groups each take two components and present failure modes |
| 3 | Prototype to production | [Prototype to production](../00-reference-architecture/01-prototype-to-production.md) | Write Gate 1 and Gate 2 checklists for a use case of the group's choice |
| 4 | Security and guardrails | [Security chapter](../00-reference-architecture/03-security-and-guardrails.md) + one domain's `security-guardrails.md` | Red-team exercise: groups attack another group's design on paper |
| 5 | Scale and cost | [Scaling chapter](../00-reference-architecture/04-scaling-to-1m-requests.md) + [calculator](../tools/capacity_calculator.py) | Change peak factor, latency and routing mix; explain the cost and pod changes |
| 6 | Domain deep dive and capstone | One full domain folder | Capstone presentations (below) |

## Using the five scenarios

Each scenario highlights a different lesson. Assign them to groups and have each group teach the class:

| Scenario | Main lesson |
|---|---|
| [Healthcare](../01-healthcare/README.md) | Safety-critical paths must be deterministic; clinicians stay in charge; PHI handling |
| [Banking](../02-banking/README.md) | The model proposes, deterministic code executes money movement; strong customer authentication |
| [Airline](../03-airline/README.md) | Designing for 20x surges with precomputation, proactive outreach and admission control |
| [E-commerce](../04-ecommerce/README.md) | Indirect prompt injection and cost efficiency through caching and routing |
| [Insurance](../05-insurance/README.md) | Fairness, explainability and keeping legal decisions with licensed people |

## Calculator exercises

Run `python3 tools/capacity_calculator.py <scenario>` and edit the `SCENARIOS` dictionary.

1. Double the semantic cache hit rate for banking. How much is saved per day?
2. Change the airline peak factor from 20x to 40x. How many pods? What else breaks first?
3. Move insurance's frontier-tier share from 4% to 1%. What happens to cost, and what quality risk does that create?
4. Reduce e-commerce p95 latency budget from 6 s to 3 s. Why does concurrency drop, and what must change in the agent design to achieve it?
5. Add a sixth scenario of your own (telecom, government services, logistics).

## Capstone project

Each group designs a sixth domain (for example telecom customer care, government benefits, logistics, education) and delivers:

1. A `README.md` with use cases, "must never do" lists, the prototype-to-production journey and an HLD diagram in Mermaid.
2. An `lld.md` with at least six tools (contracts and approval levels) and one state machine.
3. A `security-guardrails.md` with a threat model, HITL matrix and compliance mapping.
4. A `scale-1m.md` generated from the calculator with their own assumptions, plus a peak playbook.

**Grading rubric**

| Criterion | Weight |
|---|---|
| Correct use of agent vs workflow vs deterministic engine | 20% |
| Security and guardrails depth (layers, injection, authorization, HITL) | 25% |
| Scalability reasoning (peak, concurrency, tokens, cost, failover) | 25% |
| Clarity of diagrams and LLD | 20% |
| Presentation and handling of questions | 10% |

## Tips for instructors

- Start every session with a real failure story (an agent that refunded too much, a chatbot that invented a policy) and ask which layer would have stopped it.
- Keep asking "what is deterministic here?" Students tend to give the model too much responsibility.
- Make students compute numbers out loud; the 11.6 RPS surprise is a memorable moment.

## Visual and hands-on labs

These labs use the animated diagrams and the starter code. They fit into sessions 2 to 6 or work as homework.

| Lab | Material | What students do |
|---|---|---|
| 1. Follow one request | [Request lifecycle animation](../assets/request-lifecycle.svg), [reference visual guide](../00-reference-architecture/visual-guide.md) | Name each layer as the packet passes it, and say what would break if that layer were missing. |
| 2. Read a domain story | Each scenario's `visual-guide.md` | Pick one step of the ten-step animation and find the code that does it in `implementations/domains/<name>/domain.py`. |
| 3. Run the agents offline | `python run.py --domain <name> --mock --demo` | Read `audit.jsonl` and draw the trace of one request by hand. |
| 4. Break a guardrail | `agentcore/guardrails.py` | Write a new injection or red-flag message that gets through, then fix the rule and add an eval. |
| 5. Change the policy | The domain's `POLICY` | Move a tool from L2 to L3, run `--approvals console`, and discuss who should approve and why. |
| 6. Add a domain with Claude Code | `implementations/CLAUDE.md` | Ask Claude Code to add a new domain (telecom, education, utilities) with evals, and review its policy choices. |
| 7. Switch to the real model | `pip install -r requirements.txt`, then run without `--mock` | Compare the mock and the real model on the same demo, and note where Claude chose different tools. |
| 8. Sign in and get limited | [Production readiness](../00-reference-architecture/05-production-readiness.md), [auth flow animation](../assets/auth-flow.svg) | Run `server.py` with `AUTH_MODE=hs256`, call `/chat` with no token (401), a dev token (200), then too fast (429). Decode the token at a JWT debugger you trust offline and name each claim. |
| 9. Load balance three replicas | [`deploy/compose`](../deploy/compose/) | Run three replicas behind nginx, watch `X-Upstream` change, stop one container mid-chat and see no request fail. |
| 10. Deploy and autoscale | [`deploy/k8s/overlays/demo-mock`](../deploy/k8s/overlays/demo-mock/) on kind or minikube | Apply the overlay, generate load, and watch `kubectl get hpa -w` add pods. Explain why the real overlays scale on chats in flight, not CPU. |
| 11. Plan for 5M a day | `python3 tools/capacity_calculator.py --growth` | Pick a domain and list what must change, besides pods, to go from 1M to 5M requests a day. Compare with section 9 of the production-readiness guide. |
