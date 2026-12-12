# 03. Airline: Production Readiness

**Files in this scenario:** [README](README.md) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · [Visual guide](visual-guide.md) · Production readiness (this file) · [Starter code](../implementations/domains/airline/README.md)

Traffic is calm most days and explodes during storms and cancellations, when everyone asks at once. Production readiness here is about **surviving a 20x spike without hurting the reservation system** and paying compensation only by rules.

This page applies the shared [production-readiness guide](../00-reference-architecture/05-production-readiness.md) to airline. The files it points to are real and runnable.

![Sign-in and tokens, animated](../assets/auth-flow.svg)

## 1. Who signs in, and how

| Who | Sign-in | Tokens and scopes |
|---|---|---|
| Travellers with an account | Airline CIAM (OIDC), social login optional, loyalty number as a claim | Access token 10 min; refresh rotates |
| Travellers without an account | Booking reference + surname exchanged for a **short-lived, booking-scoped token** (one booking, 30 min) | Scope `booking:<ref>` only |
| Airport and contact-centre agents | Workforce SSO with MFA; shared airport kiosks use the device authorization grant | Staff roles for overrides |
| Partners (travel agents, codeshares) | Federation or client credentials | Partner scopes |

Every request to the agent carries an OAuth 2.0 access token with audience `agent-api` and scope `agent:chat`.
The gateway and the pod both check it ([how](../00-reference-architecture/05-production-readiness.md#15-what-the-api-must-check-on-every-request)).

## 2. Tool scopes and approvals

When the agent calls a tool for a user it swaps the user's token for a short-lived token for that one tool API
(OAuth token exchange), so the tool's own access rules still apply. Approval levels are the ones in the
[starter code](../implementations/domains/airline/domain.py).

| Tool | Approval level | Scope or token the tool should require |
|---|---|---|
| `get_booking` | L0 | `booking:read` (only the booking in the token) |
| `flight_status` | L0 | public, no user scope needed |
| `get_rebooking_options` | L0 | `booking:read` |
| `hold_seat` | L1 | `inventory:hold` (10-minute hold, L1) |
| `rebook` | L2 | `booking:write`, traveller confirms (L2) |
| `eligible_compensation` | L0 | `compensation:read` (rules engine) |
| `issue_compensation` | L2 | `compensation:issue`; the amount comes from the rules engine, traveller confirms |
| `baggage_status` | L0 | `baggage:read` |

## 3. Rate limits and token budgets

| Limit | Value | Why |
|---|---|---|
| Requests per user | 30 a minute, burst 10 | Travellers refresh often during disruption |
| Daily model tokens per user | 100,000 | Status questions are answered from cache |
| Domain ceiling at the gateway | 700 req/s | About 3x the 1M-a-day peak of 231 req/s; beyond it the **waiting room** queues people fairly |
| Reservation-system calls | Capped by a queue in the tool gateway | Protects the passenger service system during irregular operations |

These values are set in [`deploy/k8s/overlays/airline/kustomization.yaml`](../deploy/k8s/overlays/airline/kustomization.yaml)
(in the pod) and [`deploy/k8s/gateway/traffic-policy.yaml`](../deploy/k8s/gateway/traffic-policy.yaml) (shared, in Redis).

## 4. Guardrails in production

- **Passport, payment and contact details are tokenized.**
- **Compensation amounts come only from the rules engine** (EU261, US DOT and similar); the output check rejects any amount the model typed itself.
- **Disruption mode**: during irregular operations, simple status questions bypass the agent and are answered from the flight-status cache.
- **Fail open for flight status** (public information), **fail closed for rebooking and compensation**.

The fast rules for this domain already run in the [starter code](../implementations/domains/airline/README.md); try them with
`python run.py --domain airline --mock --evals`.

## 5. Deployment

```bash
docker build -f implementations/domains/airline/Dockerfile -t ghcr.io/your-org/agent-airline:0.1.0 implementations
kubectl apply -k deploy/k8s/overlays/airline     # namespace agent-airline, sized for 1M requests a day
```

The airline image has its own [`Dockerfile`](../implementations/domains/airline/Dockerfile): it holds only the shared core and
the airline code, and fixes the domain and its default limits, so it cannot start as another domain. The overlay uses it.

- Precompute rebooking options with the operations optimizer so the agent only reads them during a storm.
- A waiting room (queue) in front of the gateway for disruption days, with honest wait times.
- Keep the passenger name record (PNR) systems behind the tool gateway with their own circuit breakers.

## 6. Sizing for 1M, 2M and 5M requests a day

From `python3 tools/capacity_calculator.py --growth airline`:

| Requests/day | Peak req/s | Chats at once | Agent pods at peak (HPA max) | HPA min | Model tokens/min at peak | LLM cost/day |
|---|---|---|---|---|---|---|
| 1M | 231 | 2,315 | 70 | 4 | 450 M | $25,951 |
| 2M | 463 | 4,630 | 139 | 7 | 900 M | $51,902 |
| 5M | 1,157 | 11,574 | 348 | 18 | 2,250 M | $129,755 |

To move from one row to the next, change `minReplicas` and `maxReplicas` in the overlay (the numbers are in its
header), raise the gateway ceiling, and agree the new model quota with your provider first.

- **At 2M:** The peak doubles while the reservation system does not. Cache flight status and booking reads harder, and agree a higher call budget with the PSS vendor before the season.
- **At 5M:** Run the agent in two regions close to your hubs, and treat disruption days as a separate capacity plan: pre-scale to `maxReplicas` when operations declare an irregular-operations event.

![Growing from 1M to 5M requests a day, animated](../assets/scale-growth.svg)

## 7. Before go-live

- [ ] Compensation rules signed off by legal for each market
- [ ] Load test at storm peak (20x average) with the waiting room on
- [ ] PSS vendor agreement on call limits
- [ ] Accessibility review of the chat and voice channels
- [ ] Red-team run of the scenarios in [security and guardrails](security-guardrails.md)
- [ ] Everything in the shared [go-live checklist](../00-reference-architecture/05-production-readiness.md#10-go-live-checklist)
