# Capstone: take your own agent from problem to production

The labs walked Brightly Bank through eight stages. The capstone is yours: pick a problem, take it through
the same eight gates, and finish with a portfolio an employer can read in 15 minutes and a demo that runs on
their laptop.

## Choose a problem

Pick one with real stakes, tools that act, and data you must protect. Ideas (or bring your own):

| Domain | Agent | What makes it hard |
|---|---|---|
| Healthcare | Appointment and prescription-refill assistant | Health data, clinician approval, never giving diagnoses |
| Insurance | First notice of loss for car claims | Fraud, photos and documents as untrusted input, payout limits |
| Telecom | Plan changes and roaming troubleshooting | Billing actions, identity checks, very high volume |
| Retail | Returns and refunds | Refund limits, abuse, policy accuracy (remember Air Canada) |
| HR (internal) | Leave, payroll questions, onboarding | Personal data of colleagues, policy by country |
| IT service desk | Password resets, access requests, laptop orders | Privileged actions, approval chains |

Use synthetic data only. Use a fictional company name; never a real employer's or client's material.

## What you hand in

| # | Deliverable | Stage | Template |
|---|---|---|---|
| 1 | Problem statement and EARS requirements, linted by your lab 1 code | 1 | [problem-statement](templates/problem-statement.md), [requirements](templates/requirements.md) |
| 2 | Business case with token costs for three model mixes, prices dated | 2 | [capacity-and-cost](templates/capacity-and-cost.md) |
| 3 | At least three ADRs, one of them the model strategy | 2, 3 | [adr](templates/adr.md) |
| 4 | Threat model with STRIDE and both OWASP lists | 3 | [threat-model](templates/threat-model.md) |
| 5 | Capacity model from users to replicas and tokens per minute | 3 | [capacity-and-cost](templates/capacity-and-cost.md) |
| 6 | A sandbox that starts with `docker compose up` and passes the smoke test | 4 | [deploy/](deploy/README.md) |
| 7 | An agent with a default-deny tool gateway, step-up or approval for risky actions, PII routing | 5 | Lab 5, `p2p/agent.py` |
| 8 | An eval suite with golden, safety, injection and PII cases, running in CI | 5 | [eval-plan](templates/eval-plan.md) |
| 9 | A step load test report with the knee and capacity per replica | 6 | Lab 6 |
| 10 | SLOs, burn-rate alerts and two runbooks | 7 | [slo](templates/slo.md), [runbook](templates/runbook.md) |
| 11 | A completed readiness checklist and your go/no-go | 7 | [readiness-checklist](templates/readiness-checklist.md) |
| 12 | A rollout plan and one postmortem from a drill you ran | 8 | [rollout-plan](templates/rollout-plan.md), [postmortem](templates/postmortem.md) |

Plus a one-page README at the top of your repository: the problem, the architecture diagram, how to run
the sandbox in one command, and links to everything above.

## The demo (10 minutes)

1. The problem and the numbers (1 minute).
2. Run the sandbox and the smoke test live (2 minutes).
3. Three conversations: a normal one, a risky action that needs step-up or approval, and an injection
   attempt that the gateway stops even though your screen misses it (3 minutes).
4. A failure drill: turn on errors in the mock (`/admin/fault`) and show failover or the degraded mode (2
   minutes).
5. Your go/no-go and the one risk you worry about most (2 minutes).

## How it is marked

| Criterion | Weight | Excellent looks like |
|---|---|---|
| Requirements and business case | 15% | Every requirement testable; costs dated and multiplied out from calls to months |
| Design and threat model | 20% | Every threat has a control and a test; capacity sized for peak with a zone down |
| Security in the code | 20% | The gateway decides from identity and policy; the demo shows a hijacked model failing to act |
| Evals and testing | 15% | Evals in CI with thresholds; injection and PII suites at 100%; load test finds a real knee |
| Operations | 20% | Alerts on burn rate, runbooks a tired person can follow, a drill with a postmortem |
| Communication | 10% | A reader understands the system and its risks from the README in 15 minutes |

**Pass:** 60%, and no deliverable missing. **Distinction:** 85%, and the demo survives a fault the examiner
injects that you didn't plan for.

## Make it portfolio-ready

- Put the eight exit gates in your README as a checklist with links to the evidence.
- Keep the ADRs: interviewers ask "why?" more than "how?".
- Record a 3-minute video of the demo for people who won't run it.
- Write a short post about the failure you found in your own sandbox and how you fixed it. That story is
  what people remember.
