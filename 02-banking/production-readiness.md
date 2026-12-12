# 02. Banking: Production Readiness

**Files in this scenario:** [README](README.md) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · [Visual guide](visual-guide.md) · Production readiness (this file) · [Starter code](../implementations/domains/banking/README.md)

The agent helps customers and staff, but money moves only through the bank's payment engine after strong customer authentication. Production readiness here is about **sender-constrained tokens, strong authentication for every payment and fraud-aware limits**.

This page applies the shared [production-readiness guide](../00-reference-architecture/05-production-readiness.md) to banking. The files it points to are real and runnable.

![Sign-in and tokens, animated](../assets/auth-flow.svg)

## 1. Who signs in, and how

| Who | Sign-in | Tokens and scopes |
|---|---|---|
| Retail and business customers | The bank's CIAM with OIDC under the **FAPI 2.0** security profile: pushed authorization requests (PAR), PKCE, and DPoP or mTLS bound tokens | Short access tokens (5 to 10 min); payment needs a fresh SCA approval (passkey or app push) |
| Branch and call-centre staff | Workforce SSO (Entra ID or Okta) with phishing-resistant MFA and device checks | Roles from the IAM system; four-eyes for high-value actions |
| Open-banking partners | FAPI 2.0 with mTLS and registered clients | Consent-bound scopes |
| Fraud and core-banking services | Workload identity, mTLS inside the cluster | Service-specific scopes |

Every request to the agent carries an OAuth 2.0 access token with audience `agent-api` and scope `agent:chat`.
The gateway and the pod both check it ([how](../00-reference-architecture/05-production-readiness.md#15-what-the-api-must-check-on-every-request)).

## 2. Tool scopes and approvals

When the agent calls a tool for a user it swaps the user's token for a short-lived token for that one tool API
(OAuth token exchange), so the tool's own access rules still apply. Approval levels are the ones in the
[starter code](../implementations/domains/banking/domain.py).

| Tool | Approval level | Scope or token the tool should require |
|---|---|---|
| `get_accounts` | L0 | `accounts:read` |
| `list_transactions` | L0 | `transactions:read` |
| `freeze_card` | L2 | `cards:write`, customer confirms (L2) |
| `create_payment` | L2 | `payments:initiate`; the payment engine then asks for **SCA**, the agent never approves |
| `open_dispute` | L1 | `disputes:write` |

## 3. Rate limits and token budgets

| Limit | Value | Why |
|---|---|---|
| Requests per user | 10 a minute, burst 5 | Slows account takeover and scripted transfers |
| Daily model tokens per user | 100,000 | Servicing chats are short |
| Domain ceiling at the gateway | 200 req/s | About 3x the 1M-a-day peak of 69 req/s |
| Payments per user | Set by the payment engine (count and amount per day), not by the agent | Limits on money stay in the system of record |

These values are set in [`deploy/k8s/overlays/banking/kustomization.yaml`](../deploy/k8s/overlays/banking/kustomization.yaml)
(in the pod) and [`deploy/k8s/gateway/traffic-policy.yaml`](../deploy/k8s/gateway/traffic-policy.yaml) (shared, in Redis).

## 4. Guardrails in production

- **Account numbers and card numbers are tokenized** before the model sees them; output shows only the last 4 digits.
- **Scam and coercion check**: first payments to new payees, urgent language and 'the bank told me to move my money' patterns add a warning and slow the flow.
- **Injection checks on transaction text**: merchant names and payment references are third-party text and are wrapped as untrusted.
- **No financial advice** beyond product facts; the output check blocks it.
- **Fail closed** on everything except read-only FAQs. If the fraud score or guardrail service is down, payments are refused politely.

The fast rules for this domain already run in the [starter code](../implementations/domains/banking/README.md); try them with
`python run.py --domain banking --mock --evals`.

## 5. Deployment

```bash
docker build -f implementations/domains/banking/Dockerfile -t ghcr.io/your-org/agent-banking:0.1.0 implementations
kubectl apply -k deploy/k8s/overlays/banking     # namespace agent-banking, sized for 1M requests a day
```

The banking image has its own [`Dockerfile`](../implementations/domains/banking/Dockerfile): it holds only the shared core and
the banking code, and fixes the domain and its default limits, so it cannot start as another domain. The overlay uses it.

- Run in the bank's regulated cloud landing zone; model traffic over private endpoints (for example Claude on Amazon Bedrock with PrivateLink, or Google Vertex AI with Private Service Connect) where policy requires it.
- Keys for token signing and mTLS in an HSM or cloud KMS.
- Audit log retained to your regulator's rules in write-once storage, with both the customer id and the agent id on every event.

## 6. Sizing for 1M, 2M and 5M requests a day

From `python3 tools/capacity_calculator.py --growth banking`:

| Requests/day | Peak req/s | Chats at once | Agent pods at peak (HPA max) | HPA min | Model tokens/min at peak | LLM cost/day |
|---|---|---|---|---|---|---|
| 1M | 69 | 556 | 17 | 3 | 99 M | $22,160 |
| 2M | 139 | 1,111 | 34 | 6 | 198 M | $44,320 |
| 5M | 347 | 2,778 | 84 | 14 | 495 M | $110,800 |

To move from one row to the next, change `minReplicas` and `maxReplicas` in the overlay (the numbers are in its
header), raise the gateway ceiling, and agree the new model quota with your provider first.

- **At 2M:** Payday and month-end peaks: pre-scale with a cron trigger, and agree the core-banking API's own limits, which usually break before the agent does.
- **At 5M:** Active-active in two regions to meet operational-resilience rules (for example DORA in the EU), with payments idempotent across regions and a tested exit plan for each critical provider, including the model platform.

![Growing from 1M to 5M requests a day, animated](../assets/scale-growth.svg)

## 7. Before go-live

- [ ] Model risk management sign-off for the agent and its guardrails
- [ ] PSD2 SCA (or your local equivalent) verified on every payment path
- [ ] Third-party risk review of the model provider and gateway
- [ ] Fraud team review of the scam-warning rules
- [ ] Red-team run of the scenarios in [security and guardrails](security-guardrails.md)
- [ ] Everything in the shared [go-live checklist](../00-reference-architecture/05-production-readiness.md#10-go-live-checklist)
