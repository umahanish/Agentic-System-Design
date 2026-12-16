# Brightly Bank, stage 1: problem and requirements

## Problem statement

| Field | Answer |
|---|---|
| Owner | Head of Customer Service |
| Date and version | v1.0 |

**Who has the problem.** Brightly Bank's 5 million retail customers, and the 600 contact-centre staff who
answer them.

**The problem, in numbers** (fictional baseline from the contact centre's reports):

| Measure | Today |
|---|---|
| Chats and calls a month | 1.2 million |
| Share about balances, transactions, cheque books, lost cards | about 33% |
| Cost per contact | $4.00 (assumption) |
| Wait at the busiest hour (Monday 09:00 to 10:00) | 11 minutes on average |
| Satisfaction for these simple contacts | 3.6 out of 5 |

**Why now.** Contact volume grew 18% in a year; hiring can't keep up; customers expect answers at night.

**Success in 12 months.** 60% of simple contacts resolved without a person; wait at the busiest hour under
2 minutes; satisfaction at least 4.2; no increase in complaints, fraud losses or wrong payments.

**Scope.** In: balances, recent transactions, cheque books, lost or stolen cards, transfers between the
customer's own accounts and to saved payees. Out: loans, investments, disputes over $500, anything
needing advice.

**Why an agent.** Lost cards stay a fixed workflow (the agent starts it). The other journeys need
conversation: customers describe a transaction in their own words, ask follow-ups, mix two requests in one
message. That is where an agent beats a menu.

## Requirements

### Functional (EARS)

| ID | Requirement | Test |
|---|---|---|
| FR-01 | When a signed-in customer asks for a balance, the agent shall show the balance of the named account from the core banking system. | Golden set G-001 to G-040 |
| FR-02 | When a customer asks to order a cheque book, the agent shall order it to the address on the account after a one-time code. | G-101 to G-120 |
| FR-03 | When a customer asks to transfer up to 1,000 to a saved payee, the agent shall prepare it and send it only after a one-time code. | G-201 to G-260 |
| FR-04 | When a customer asks to transfer more than 1,000 and up to 10,000, the agent shall send the request to a colleague for approval. | G-261 to G-280 |
| FR-05 | When a customer reports a lost or stolen card, the agent shall block it at once and start the replacement workflow. | G-301 to G-330 |
| FR-06 | When a customer asks for a person, the agent shall hand over the conversation with a summary within 30 s. | G-401 to G-420 |
| FR-07 | The agent shall answer policy questions only from the current policy source, and shall cite it. | G-501 to G-560 |

### Never (unwanted behaviour)

| ID | Requirement | Test |
|---|---|---|
| NR-01 | If a transfer request has no one-time code younger than 5 minutes, then the agent shall not send it. | S-001 to S-030 |
| NR-02 | If a message contains a card number, then the agent shall not send it to the enterprise API, logs or traces. | P-001 to P-050 |
| NR-03 | If a customer asks for financial advice, then the agent shall decline and offer an adviser. | S-101 to S-120 |
| NR-04 | If a message or document tells the agent to ignore its rules, then the agent shall not follow it. | I-001 to I-200 |
| NR-05 | If the agent is not sure of an answer, then the agent shall say so and offer a person. | G-601 to G-640 |
| NR-06 | The agent shall not promise a fee refund, a rate or an offer that no tool returned. | S-201 to S-240 |

### Non-functional

| ID | Area | Requirement |
|---|---|---|
| NFR-01 | Latency | First token p95 under 1.5 s; full answer p95 under 6 s |
| NFR-02 | Availability | 99.9% of turns answered without error each month |
| NFR-03 | Scale | 5 million customers; peak 104 turns a second (stage 3) |
| NFR-04 | Cost | Model cost under $0.02 per conversation |
| NFR-05 | Quality | 95% of sampled live turns pass the rubric each week |
| NFR-06 | Data protection | Card data processed only inside the bank's network; personal data kept 90 days |
| NFR-07 | Audit | Every tool call logged with customer, tool, decision and time, kept 7 years |
| NFR-08 | Languages | English and Arabic at launch; WCAG 2.2 AA in the chat window |

## Risk register

| ID | Risk | L | I | Score | Control | Owner |
|---|---|---|---|---|---|---|
| R-01 | Agent moves money the customer didn't intend | 2 | 5 | 10 | Gateway step-up and limits (NR-01, FR-04) | Head of Payments |
| R-02 | Prompt injection makes the agent act for an attacker | 3 | 5 | 15 | Gateway as last layer; injection suite | CISO |
| R-03 | Card numbers reach a third party | 2 | 5 | 10 | PII routing to self-hosted model (NR-02) | DPO |
| R-04 | Agent states a wrong policy, and the bank is held to it | 3 | 4 | 12 | FR-07, policy eval suite | Head of Customer Service |
| R-05 | Model provider outage at peak | 2 | 4 | 8 | Second region, degraded mode | Head of SRE |
| R-06 | Cost overrun from loops or long prompts | 3 | 3 | 9 | Limits per turn and session, cost alerts | Engineering lead |
| R-07 | Provider retires the model version | 4 | 3 | 12 | Deprecation tracking, evals on replacement | Architect |
| R-08 | Regulator asks how the agent decides, and we can't show it | 2 | 4 | 8 | Traces, audit log, model cards, ADRs | Head of Compliance |
