# 04. E-commerce: Production Readiness

**Files in this scenario:** [README](README.md) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · [Visual guide](visual-guide.md) · Production readiness (this file) · [Starter code](../implementations/domains/ecommerce/README.md)

High volume, many anonymous shoppers and flash-sale spikes. Production readiness here is about **cheap answers at scale, stopping bots and refund abuse, and never inventing prices or promises**.

This page applies the shared [production-readiness guide](../00-reference-architecture/05-production-readiness.md) to e-commerce. The files it points to are real and runnable.

![Sign-in and tokens, animated](../assets/auth-flow.svg)

## 1. Who signs in, and how

| Who | Sign-in | Tokens and scopes |
|---|---|---|
| Signed-in shoppers | Store CIAM with OIDC (Auth0, Cognito, Keycloak...), passkeys, social login | Access token 10 min |
| Guests | Short-lived **anonymous token** from the BFF (no account), smaller limits | Scope `catalog:read` only; must sign in for orders |
| Store staff and support agents | Workforce SSO with MFA | Refund approval role |
| Marketplace sellers | Separate partner identity, never the shopper path | Seller scopes |

Every request to the agent carries an OAuth 2.0 access token with audience `agent-api` and scope `agent:chat`.
The gateway and the pod both check it ([how](../00-reference-architecture/05-production-readiness.md#15-what-the-api-must-check-on-every-request)).

## 2. Tool scopes and approvals

When the agent calls a tool for a user it swaps the user's token for a short-lived token for that one tool API
(OAuth token exchange), so the tool's own access rules still apply. Approval levels are the ones in the
[starter code](../implementations/domains/ecommerce/domain.py).

| Tool | Approval level | Scope or token the tool should require |
|---|---|---|
| `search_products` | L0 | `catalog:read` (works for guests) |
| `get_order` | L0 | `orders:read` (own orders only) |
| `list_orders` | L0 | `orders:read` |
| `start_return` | L1 | `returns:write` (L1) |
| `issue_refund` | L2 | `refunds:write`; auto under the policy limit, staff above it (L2) |

## 3. Rate limits and token budgets

| Limit | Value | Why |
|---|---|---|
| Requests per user | 30 a minute, burst 15 (guests: 5 a minute) | Shoppers browse fast; guests are cheaper to abuse |
| Daily model tokens per user | 80,000 | Most turns are short and cached |
| Domain ceiling at the gateway | 900 req/s | About 3x the 1M-a-day peak of 289 req/s |
| Refunds | Policy engine limits per account and per day | Refund abuse is the main money risk |

These values are set in [`deploy/k8s/overlays/ecommerce/kustomization.yaml`](../deploy/k8s/overlays/ecommerce/kustomization.yaml)
(in the pod) and [`deploy/k8s/gateway/traffic-policy.yaml`](../deploy/k8s/gateway/traffic-policy.yaml) (shared, in Redis).

## 4. Guardrails in production

- **Bot defence at the edge** (WAF bot score, device signals) before any model call.
- **Prices, stock and delivery dates only from tools**; the output check rejects numbers that are not in a tool result.
- **Indirect injection in reviews and product text**: third-party text is wrapped as untrusted and never treated as instructions.
- **Blocked topics** (fake reviews, competitor bashing) and brand-tone checks on output.
- **Fail open for product search** with rules on, **fail closed for refunds**.

The fast rules for this domain already run in the [starter code](../implementations/domains/ecommerce/README.md); try them with
`python run.py --domain ecommerce --mock --evals`.

## 5. Deployment

```bash
docker build -f implementations/domains/ecommerce/Dockerfile -t ghcr.io/your-org/agent-ecommerce:0.1.0 implementations
kubectl apply -k deploy/k8s/overlays/ecommerce     # namespace agent-ecommerce, sized for 1M requests a day
```

The ecommerce image has its own [`Dockerfile`](../implementations/domains/ecommerce/Dockerfile): it holds only the shared core and
the ecommerce code, and fixes the domain and its default limits, so it cannot start as another domain. The overlay uses it.

- Put the semantic cache and product search close to the agent; most traffic should never reach the large model.
- Run flash-sale pre-scaling: set `minReplicas` to the sale's expected peak an hour before it starts.
- Payment card data never enters the agent (PCI DSS scope stays with the payment provider).

## 6. Sizing for 1M, 2M and 5M requests a day

From `python3 tools/capacity_calculator.py --growth ecommerce`:

| Requests/day | Peak req/s | Chats at once | Agent pods at peak (HPA max) | HPA min | Model tokens/min at peak | LLM cost/day |
|---|---|---|---|---|---|---|
| 1M | 289 | 1,736 | 53 | 3 | 389 M | $13,504 |
| 2M | 579 | 3,472 | 105 | 5 | 778 M | $27,008 |
| 5M | 1,447 | 8,681 | 261 | 11 | 1,945 M | $67,520 |

To move from one row to the next, change `minReplicas` and `maxReplicas` in the overlay (the numbers are in its
header), raise the gateway ceiling, and agree the new model quota with your provider first.

- **At 2M:** Most growth is browsing. Raise the cache hit rate and route more turns to the small model before adding pods; the cost table shows e-commerce is cheapest per request because of this.
- **At 5M:** Split by region or storefront into cells, and move order writes (returns, refunds) to a queue so a sale cannot overload the order system.

![Growing from 1M to 5M requests a day, animated](../assets/scale-growth.svg)

## 7. Before go-live

- [ ] Refund policy and abuse thresholds signed off by the business
- [ ] PCI DSS scope review (no card data in prompts or logs)
- [ ] Consumer-protection review of promises the agent may make
- [ ] Flash-sale load test
- [ ] Red-team run of the scenarios in [security and guardrails](security-guardrails.md)
- [ ] Everything in the shared [go-live checklist](../00-reference-architecture/05-production-readiness.md#10-go-live-checklist)
