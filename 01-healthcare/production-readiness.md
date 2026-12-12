# 01. Healthcare: Production Readiness

**Files in this scenario:** [README](README.md) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · [Visual guide](visual-guide.md) · Production readiness (this file) · [Starter code](../implementations/domains/healthcare/README.md)

Patients, clinicians and staff all reach the same agents, and every answer may touch protected health information (PHI). Production readiness here is mostly about **who may see which record** and **never letting the agent make a clinical decision**.

This page applies the shared [production-readiness guide](../00-reference-architecture/05-production-readiness.md) to healthcare. The files it points to are real and runnable.

![Sign-in and tokens, animated](../assets/auth-flow.svg)

## 1. Who signs in, and how

| Who | Sign-in | Tokens and scopes |
|---|---|---|
| Patients (portal, app) | CIAM with OIDC, or the patient portal's existing login; passkeys or MFA | SMART on FHIR app launch when the agent reads the EHR, with patient-level scopes such as `patient/Appointment.read` |
| Clinicians, nurses, front desk | Workforce SSO (Entra ID or Okta) with MFA and conditional access, often launched from the EHR (SMART EHR launch) | Scopes such as `user/Appointment.write`, role from the EHR |
| Payer and prior-authorization systems | Client credentials or mTLS between organisations | Per-partner client, narrow scopes |
| Background jobs (reminders, refill sync) | Workload identity | No user token; job-specific scope |

Every request to the agent carries an OAuth 2.0 access token with audience `agent-api` and scope `agent:chat`.
The gateway and the pod both check it ([how](../00-reference-architecture/05-production-readiness.md#15-what-the-api-must-check-on-every-request)).

## 2. Tool scopes and approvals

When the agent calls a tool for a user it swaps the user's token for a short-lived token for that one tool API
(OAuth token exchange), so the tool's own access rules still apply. Approval levels are the ones in the
[starter code](../implementations/domains/healthcare/domain.py).

| Tool | Approval level | Scope or token the tool should require |
|---|---|---|
| `get_my_appointments` | L0 | `patient/Appointment.read` |
| `check_eligibility` | L0 | `coverage:read` (payer API) |
| `find_slots` | L0 | `slot:read` |
| `book_appointment` | L2 | `patient/Appointment.write`, fresh patient confirmation |
| `get_prep_instructions` | L0 | `content:read` (public content) |
| `request_refill` | L3 | `patient/MedicationRequest.write`; a clinician approves (L3) |

## 3. Rate limits and token budgets

| Limit | Value | Why |
|---|---|---|
| Requests per user | 10 a minute, burst 5 | Patients rarely need more; slows record scraping with a stolen session |
| Daily model tokens per user | 150,000 | Long symptom conversations are capped; the red-flag path never waits on the budget |
| Domain ceiling at the gateway | 150 req/s | About 3x the 1M-a-day peak of 46 req/s |
| Emergency red flags | Never rate limited | The emergency message is served from rules before any limit, model or queue |

These values are set in [`deploy/k8s/overlays/healthcare/kustomization.yaml`](../deploy/k8s/overlays/healthcare/kustomization.yaml)
(in the pod) and [`deploy/k8s/gateway/traffic-policy.yaml`](../deploy/k8s/gateway/traffic-policy.yaml) (shared, in Redis).

## 4. Guardrails in production

- **Red-flag rules run first and fail closed.** Chest pain, stroke signs, self-harm and similar phrases return the emergency message from rules, before any model call, even if the classifier service is down.
- **PHI detection** on input and output (Presidio with medical recognizers, or a cloud DLP with a signed BAA). Names, record numbers and dates of birth are tokenized before logs and before the model where the model does not need them.
- **No diagnosis, no dosing.** An output check (rules plus a small classifier) blocks answers that diagnose or change medication; the agent offers to book a clinician instead.
- **Grounding:** prep instructions and policies must come from approved content; the output check rejects answers without a source.
- **Fail closed** for anything touching records or bookings when a guardrail service is down; FAQ content may fail open with rules still on.

The fast rules for this domain already run in the [starter code](../implementations/domains/healthcare/README.md); try them with
`python run.py --domain healthcare --mock --evals`.

## 5. Deployment

```bash
docker build -f implementations/domains/healthcare/Dockerfile -t ghcr.io/your-org/agent-healthcare:0.1.0 implementations
kubectl apply -k deploy/k8s/overlays/healthcare     # namespace agent-healthcare, sized for 1M requests a day
```

The healthcare image has its own [`Dockerfile`](../implementations/domains/healthcare/Dockerfile): it holds only the shared core and
the healthcare code, and fixes the domain and its default limits, so it cannot start as another domain. The overlay uses it.

- Run in a HIPAA-eligible cloud account and region, with a signed BAA for every service that sees PHI, including the model platform you call Claude through.
- Keep EHR and payer traffic on private networking; the NetworkPolicy egress rule should list only the EHR, payer, identity provider and model endpoints.
- Audit log: who viewed or changed which record, kept for the period your records policy requires (commonly 6 years under HIPAA documentation rules).

## 6. Sizing for 1M, 2M and 5M requests a day

From `python3 tools/capacity_calculator.py --growth healthcare`:

| Requests/day | Peak req/s | Chats at once | Agent pods at peak (HPA max) | HPA min | Model tokens/min at peak | LLM cost/day |
|---|---|---|---|---|---|---|
| 1M | 46 | 694 | 21 | 6 | 143 M | $46,438 |
| 2M | 93 | 1,389 | 42 | 11 | 285 M | $92,876 |
| 5M | 231 | 3,472 | 105 | 27 | 713 M | $232,190 |

To move from one row to the next, change `minReplicas` and `maxReplicas` in the overlay (the numbers are in its
header), raise the gateway ceiling, and agree the new model quota with your provider first.

- **At 2M:** Clinic hours drive the peak (Monday mornings). Pre-scale with a KEDA cron trigger before 8am local time; add read replicas or a FHIR cache for appointment lookups, since EHR APIs often have their own rate limits.
- **At 5M:** Usually means several hospitals or regions: one **cell per health system** (separate namespace, keys and audit store) so data never mixes, and each cell sized from its own traffic.

![Growing from 1M to 5M requests a day, animated](../assets/scale-growth.svg)

## 7. Before go-live

- [ ] HIPAA risk analysis updated for the agent, BAAs signed
- [ ] Clinical safety review of red-flag rules and the no-diagnosis check
- [ ] Access review: patients see only their own records, staff only their patients
- [ ] Red-team run of the scenarios in [security and guardrails](security-guardrails.md)
- [ ] Load test with the clinic peak shape
- [ ] Everything in the shared [go-live checklist](../00-reference-architecture/05-production-readiness.md#10-go-live-checklist)
