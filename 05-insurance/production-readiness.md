# 05. Insurance: Production Readiness

**Files in this scenario:** [README](README.md) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · [Visual guide](visual-guide.md) · Production readiness (this file) · [Starter code](../implementations/domains/insurance/README.md)

Claims intake is long, emotional and spiky after storms, and decisions about coverage and payment must stay with licensed people. Production readiness here is about **catastrophe surges, document uploads and keeping decisions with humans**.

This page applies the shared [production-readiness guide](../00-reference-architecture/05-production-readiness.md) to insurance. The files it points to are real and runnable.

![Sign-in and tokens, animated](../assets/auth-flow.svg)

## 1. Who signs in, and how

| Who | Sign-in | Tokens and scopes |
|---|---|---|
| Policyholders | Insurer CIAM with OIDC; first notice of loss (FNOL) without an account uses policy number + verification code for a short, claim-scoped token | Scope `claims:create` for one policy |
| Adjusters, underwriters, claims staff | Workforce SSO (Entra ID or Okta, SAML or OIDC) with MFA | Authority limits as claims |
| Brokers and repair shops | Federation from their identity provider, or partner client credentials | Partner scopes |
| Vision and fraud services | Workload identity | Service scopes |

Every request to the agent carries an OAuth 2.0 access token with audience `agent-api` and scope `agent:chat`.
The gateway and the pod both check it ([how](../00-reference-architecture/05-production-readiness.md#15-what-the-api-must-check-on-every-request)).

## 2. Tool scopes and approvals

When the agent calls a tool for a user it swaps the user's token for a short-lived token for that one tool API
(OAuth token exchange), so the tool's own access rules still apply. Approval levels are the ones in the
[starter code](../implementations/domains/insurance/domain.py).

| Tool | Approval level | Scope or token the tool should require |
|---|---|---|
| `get_policy` | L0 | `policy:read` |
| `create_claim` | L1 | `claims:create` (L1) |
| `claim_status` | L0 | `claims:read` |
| `estimate_damage` | L0 | `claims:read` (async vision workers) |
| `dispatch_tow` | L2 | `assistance:dispatch`, policyholder confirms (L2) |
| `request_adjuster_review` | L1 | `claims:write` (L1) |
| `approve_payment` | L4 | **Not available to the agent.** A licensed adjuster approves (L4) |

## 3. Rate limits and token budgets

| Limit | Value | Why |
|---|---|---|
| Requests per user | 15 a minute, burst 5 | Long guided conversations, few requests |
| Daily model tokens per user | 200,000 | FNOL conversations are long and include documents |
| Domain ceiling at the gateway | 500 req/s | About 3x the 1M-a-day peak of 174 req/s; above it, catastrophe admission queues new claims |
| Uploads | Size and count per claim, scanned before use | Photos and PDFs are the biggest attack surface |

These values are set in [`deploy/k8s/overlays/insurance/kustomization.yaml`](../deploy/k8s/overlays/insurance/kustomization.yaml)
(in the pod) and [`deploy/k8s/gateway/traffic-policy.yaml`](../deploy/k8s/gateway/traffic-policy.yaml) (shared, in Redis).

## 4. Guardrails in production

- **Upload scanning** (malware, file type, size) before any model or vision worker sees a file; licence plates and IDs masked where not needed.
- **Safety first**: 'is anyone hurt' phrases route to emergency guidance before intake continues.
- **No coverage decisions or payment promises** in output; the check rejects them and offers an adjuster review.
- **Fairness checks** on triage and fraud scores (no protected attributes, monitored outcomes).
- **Fail closed** for anything that changes a claim; intake questions may continue with rules only, and the claim is flagged for review.

The fast rules for this domain already run in the [starter code](../implementations/domains/insurance/README.md); try them with
`python run.py --domain insurance --mock --evals`.

## 5. Deployment

```bash
docker build -f implementations/domains/insurance/Dockerfile -t ghcr.io/your-org/agent-insurance:0.1.0 implementations
kubectl apply -k deploy/k8s/overlays/insurance     # namespace agent-insurance, sized for 1M requests a day
```

The insurance image has its own [`Dockerfile`](../implementations/domains/insurance/Dockerfile): it holds only the shared core and
the insurance code, and fixes the domain and its default limits, so it cannot start as another domain. The overlay uses it.

- Run vision and document workers as a separate, queue-driven Deployment (KEDA on queue length), so photo processing never slows chats.
- Catastrophe (CAT) mode: an admission queue in front of intake and pre-scaling when a storm is forecast.
- Claims files and audit logs in write-once storage for the retention your regulator sets.

## 6. Sizing for 1M, 2M and 5M requests a day

From `python3 tools/capacity_calculator.py --growth insurance`:

| Requests/day | Peak req/s | Chats at once | Agent pods at peak (HPA max) | HPA min | Model tokens/min at peak | LLM cost/day |
|---|---|---|---|---|---|---|
| 1M | 174 | 3,472 | 105 | 7 | 566 M | $64,676 |
| 2M | 347 | 6,944 | 209 | 14 | 1,133 M | $129,352 |
| 5M | 868 | 17,361 | 521 | 35 | 2,832 M | $323,380 |

To move from one row to the next, change `minReplicas` and `maxReplicas` in the overlay (the numbers are in its
header), raise the gateway ceiling, and agree the new model quota with your provider first.

- **At 2M:** Insurance has the most chats open at once (long conversations), so pods grow fastest. Shorten conversations: prefill from the policy, ask only missing questions, and move document reading to async workers.
- **At 5M:** Cells per line of business or region, a separate scaled pool for vision workers, and a CAT playbook that pre-scales to `maxReplicas` before landfall.

![Growing from 1M to 5M requests a day, animated](../assets/scale-growth.svg)

## 7. Before go-live

- [ ] Claims-handling rules reviewed by compliance in each state or country
- [ ] Adjuster authority limits enforced in the claims system, not the agent
- [ ] Fairness and explainability review (for example under the EU AI Act for high-risk uses, or state regulator guidance)
- [ ] CAT surge load test
- [ ] Red-team run of the scenarios in [security and guardrails](security-guardrails.md)
- [ ] Everything in the shared [go-live checklist](../00-reference-architecture/05-production-readiness.md#10-go-live-checklist)
