# Bank 10: Whiteboard design cases

These are full 45-minute system design rounds. Each one is worked through with the six steps from the
[answer framework](../answer-framework.md): clarify, quantify, sketch, go deep, break it, and measure.
A trainer can run one as the main round of a mock interview; a student should practise drawing the
picture in under five minutes and talking through it without notes.

### WB-01: A customer service agent for a retail bank
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 45 minutes

> **Scenario:** A retail bank with 6 million customers wants an AI agent in its app and on its website.
> It should answer questions, explain transactions, freeze a lost card, dispute a card payment and
> book a call with an adviser. Design it.

**What the interviewer is testing:** an end-to-end design with real identity, safe actions,
regulation, numbers and failure handling.

**Model answer**

1. **Clarify (5 minutes).** Which channels (app chat first, website signed out for general questions
   only)? Which actions in version 1 (freeze card, dispute, book a call; no payments or transfers)?
   Languages? Regulators and data residency? Existing systems (core banking, card platform, CRM)? Hours
   of human support for hand-over?
2. **Quantify (3 minutes).** Assume 6% of customers use it monthly, 3 conversations each, 8 turns per
   conversation: 6M x 0.06 x 3 x 8 = about 8.6M turns a month, about 290,000 a day, roughly 3.3 per
   second on average and 20 to 30 at peak. Around 3,000 input and 300 output tokens per turn with
   caching of the fixed prefix. Target: first token under 1.5 seconds, 99.9% availability for the
   chat, and every action audited.
3. **Sketch (5 minutes).**

   ```mermaid
   flowchart LR
     App[Mobile app] --> GW[API gateway and sign-in]
     GW --> IG[Input checks]
     IG --> ORC[Agent orchestrator]
     ORC --> MG[Model gateway]
     ORC --> TG[Tool gateway]
     TG --> CARD[Card platform]
     TG --> DSP[Disputes workflow]
     TG --> CAL[Adviser calendar]
     ORC --> RAG[Policy and FAQ search]
     ORC --> HITL[Hand-over to a person]
     ORC --> OG[Output checks]
     ORC --> OBS[Traces, audit, evals]
   ```

4. **Go deep on the hard parts (20 minutes).**
   - **Identity:** the customer signs in to the app; the agent acts with a token for that customer,
     scoped to the tool and exchanged per call (token exchange), never a shared service account. Freeze
     and dispute need a fresh step-up check in the app.
   - **Actions:** tools are narrow (`freeze_card(card_id)`), validated in code (the card belongs to the
     customer), idempotent, and logged. A dispute runs as a durable workflow because it takes days.
     Payments and transfers are out of scope until the risk team agrees.
   - **Knowledge:** fees and policies from a versioned, approved content store; answers cite the policy
     page; numbers like fees come from structured data, not generated text.
   - **Guardrails:** prompt injection checks on any text from outside (transaction descriptions can
     contain text), PII redaction in logs, refusal for investment advice, and a hand-over path whenever
     the customer is vulnerable, angry or asks for a person.
   - **Models:** a small fast model for routing and simple FAQ, a stronger model for multi-step cases;
     prompt caching for the fixed prefix; a second provider or region for failover.
5. **Break it (7 minutes).** Card platform down: the agent says so and offers the phone line, with a
   circuit breaker. Model provider slow: fall back and shorten answers. Wrong fee quoted: answers come
   from structured data and evals cover every fee. Injection in a transaction memo: content is marked
   as untrusted data and tools are limited to the signed-in customer anyway. Spike after an outage of
   the bank: admission control and queueing with a clear message.
6. **Measure (5 minutes).** Containment rate with satisfaction (not containment alone), correct action
   rate from audit samples, hand-over quality, cost per resolved conversation, and complaint rate.
   Offline evals gate every change; canary releases for prompts and models.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Limits version 1 actions and says why | Lets the agent move money from day one |
| Acts with the customer's identity, scoped per tool | Uses one powerful service account |
| Puts numbers on load, latency and cost | No numbers |
| Covers failures, hand-over and regulation | Only the happy path |

**Follow-ups**

- The business now wants transfers between the customer's own accounts. What changes?
- How do you prove to an auditor what the agent did for one customer last March?
- How would you cut the model cost per conversation by half?

**Go deeper:** [Banking agent demo](../../agent-demos/banking-agent-demo/README.md) ·
[Reference architecture](../../00-reference-architecture/README.md#4-building-blocks-in-the-order-a-request-meets-them)

### WB-02: An enterprise knowledge assistant for 50,000 employees
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 45 minutes

> **Scenario:** A global manufacturer wants one assistant that answers employees' questions from
> SharePoint, Confluence, the HR policy site and the IT ticket history, in English, German and Arabic.
> Each employee must only see what they are allowed to see. Design it.

**What the interviewer is testing:** RAG at enterprise scale with permissions, freshness, languages
and evaluation.

**Model answer**

1. **Clarify.** How many documents (say 4 million)? How often do they change? Are permissions in the
   source systems reliable? Which languages per region? Is there an existing search? Is answering about
   people (for example "who knows X") in scope?
2. **Quantify.** 50,000 employees, 20% daily users, 5 questions each: 50,000 questions a day, about 2
   per second at peak hours. Index: 4 million documents, around 40 million chunks; with 1,024-dimension
   embeddings in 4 bytes, about 160 GB of vectors before compression.
3. **Sketch.**

   ```mermaid
   flowchart LR
     SRC[SharePoint, Confluence, HR site, tickets] --> CON[Connectors with change events]
     CON --> PIPE[Parse, clean, chunk, embed]
     PIPE --> IDX[Hybrid index with permissions]
     User --> SSO[Sign-in] --> API[Assistant API]
     API --> RET[Retrieve with user's groups]
     RET --> IDX
     RET --> RR[Re-rank]
     RR --> GEN[Answer with citations]
     GEN --> User
   ```

4. **Go deep.**
   - **Permissions:** store the allowed groups with every chunk; filter at query time with the user's
     groups from the identity provider; sync permission changes as fast as content changes. Never filter
     after generation.
   - **Freshness:** change events or frequent incremental crawls; deletions and permission changes are
     synced, not only additions; show the document date in answers.
   - **Retrieval quality:** hybrid search (keywords plus vectors), a re-ranker, metadata filters (region,
     document type), and query rewriting for short questions.
   - **Languages:** a multilingual embedding model so a German question can find an English policy;
     answer in the user's language and cite the original document.
   - **Answers:** only from retrieved text, with citations; say "I could not find this" when retrieval
     is weak, and suggest who owns the topic.
5. **Break it.** A connector silently stops: per-source freshness alerts. Someone's access is removed:
   permission sync lag is an SLO. A confidential document is wrongly shared in the source: the assistant
   inherits the mistake, so offer owners a report of widely shared sensitive documents. Model provider
   down: fall back to search results without a generated answer.
6. **Measure.** Retrieval recall on a labelled set per language, answer faithfulness, "no answer" rate,
   citation click-through, thumbs up or down by department, and permission test cases in CI that must
   always pass.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Filters by permission at retrieval time | Filters the answer afterwards, or not at all |
| Syncs deletions and permission changes | Indexes once and forgets |
| Handles cross-language retrieval explicitly | Assumes English everywhere |
| Has permission tests and per-language evals | Measures only overall thumbs up |

**Follow-ups**

- How would you estimate the cost of embedding and storing the index?
- A director asks for answers from email too. What changes?
- How do you handle documents that are mostly tables and drawings?

**Go deeper:** [RG-03: the HR bot that shows everyone's salary band](02-rag-and-knowledge.md#rg-03-the-hr-bot-that-shows-everyones-salary-band) ·
[RG-06: Arabic and English](02-rag-and-knowledge.md#rg-06-arabic-and-english-in-the-same-knowledge-base)

### WB-03: Multi-agent claims processing with people in the loop
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 45 minutes

> **Scenario:** An insurer receives 40,000 motor claims a month by email and portal, with photos, PDFs
> and police reports. They want agents to read the claim, check the policy, estimate damage, flag fraud
> and prepare a decision for a claims handler. Payments above a threshold always need a person. Design
> it.

**What the interviewer is testing:** when multiple agents help, durable workflows, people in the loop,
and fairness and audit for decisions about money.

**Model answer**

1. **Clarify.** Which decisions can ever be automatic (small glass claims?) and which never? What is the
   threshold? Current handling time and backlog? Systems: policy admin, payments, fraud scoring? Which
   regulator, and must customers get an explanation?
2. **Quantify.** 40,000 a month is about 2,000 a working day, roughly 4 a minute; not a throughput
   problem. The cost is in documents: on average 12 pages and 6 photos per claim. Latency target is
   minutes, not seconds; the real metric is days to decision.
3. **Sketch.**

   ```mermaid
   flowchart TD
     IN[Email and portal intake] --> WF[Durable claim workflow]
     WF --> EX[Extraction agent: forms, reports, photos]
     WF --> POL[Policy check: code plus model]
     WF --> DMG[Damage estimate agent]
     WF --> FR[Fraud signals: existing model plus rules]
     EX --> PACK[Decision pack]
     POL --> PACK
     DMG --> PACK
     FR --> PACK
     PACK --> H[Claims handler reviews and decides]
     H --> PAY[Payment system]
   ```

4. **Go deep.**
   - **Why several agents:** the tasks need different inputs, tools and evals; each can be tested and
     improved alone. A durable workflow, not a chatty group of agents, controls the order, retries and
     waiting for documents.
   - **Deterministic where possible:** coverage rules, limits and deductibles are code reading the policy
     system; the model extracts facts and drafts explanations.
   - **People in the loop:** the handler sees a decision pack with evidence links for every statement,
     confidence, and what the agents could not verify. The handler's decision and edits are recorded and
     become evaluation data.
   - **Fraud:** keep the existing fraud model; agents add signals such as inconsistent dates across
     documents. A fraud flag routes to the special team; the agent never accuses the customer.
   - **Fairness and explanation:** monitor outcomes by segment; customer letters are generated from the
     handler's decision and reasons, checked by templates.
   - **Security:** documents are untrusted input; extraction output is data validated against a schema,
     never instructions.
5. **Break it.** Missing documents: the workflow waits and sends reminders. A photo model is wrong on
   a new car model: low confidence routes to a person, and errors feed a weekly review. Handlers start
   approving packs without reading: track review time and insert known-answer test cases.
6. **Measure.** Days to decision, handler time per claim, extraction accuracy per field, share of packs
   accepted without edits, leakage (overpayment) found in audits, and complaint and appeal rates.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Uses a durable workflow to control agents | Lets agents chat freely to reach a decision |
| Keeps coverage rules in code | Asks the model whether the claim is covered |
| Gives handlers evidence and uncertainty | Gives a yes or no with no reasons |
| Watches for rubber-stamping and bias | Assumes the human check works |

**Follow-ups**

- The business wants small glass claims fully automatic. What would you need to see first?
- How do you evaluate the damage estimate agent?
- How does the EU AI Act affect this design if they operate in Europe?

**Go deeper:** [Insurance agent demo](../../agent-demos/insurance-agent-demo/README.md) ·
[AR-10: approvals nobody reads](01-agent-architecture.md#ar-10-approvals-nobody-reads)

### WB-04: Your first eight weeks deploying at a hospital group
**Role:** FDE · **Level:** Senior (6 to 8 years) · **Time:** 45 minutes

> **Scenario:** You are the lead forward deployed engineer at a hospital group with 12 hospitals. The
> contract is to deploy an assistant that drafts discharge summaries from the patient record for doctors
> to review. Walk me through your eight weeks: people, technology, risks and how you will know it
> worked.

**What the interviewer is testing:** an FDE's whole job: discovery, integration, clinical safety,
security, adoption and measurable results.

**Model answer**

1. **Clarify.** Which electronic health record system and how do we access it (FHIR API, a reporting
   database)? Who is the clinical sponsor? Which wards first? Data residency and approved model hosting?
   What does a good discharge summary look like here (a template exists)?
2. **Quantify.** Say 400 discharges a day across the group, 20 minutes of doctor time each today: about
   130 doctor hours a day. A pilot ward with 15 discharges a day. Target: halve writing time with no
   increase in errors found by pharmacist or GP review.
3. **Sketch.**

   ```mermaid
   flowchart LR
     EHR[Health record via FHIR] --> CTX[Gather notes, results, medicines]
     CTX --> DR[Draft summary model in approved hosting]
     DR --> CHK[Checks: medicines match record, no missing sections]
     CHK --> DOC[Doctor reviews and signs in the record]
     DOC --> FB[Edits captured for evaluation]
   ```

4. **Go deep: the eight weeks.**
   - **Week 1:** meet the clinical sponsor, two doctors, a pharmacist, IT security and the records team.
     Shadow a discharge. Get the template, sample summaries and access requests started.
   - **Week 2:** design review with security and the clinical safety officer: data flow, hosting,
     access, logging, and a hazard log. Agree the eval set: 100 past discharges with good summaries.
   - **Weeks 3 and 4:** build the integration and the drafting flow. Deterministic checks: every
     medicine in the summary matches the record; allergies are always included; missing data is shown,
     never guessed. Doctors review drafts offline and score them.
   - **Week 5:** pilot on one ward with five doctors; the draft appears in the record as a draft that
     the doctor must edit and sign.
   - **Week 6:** measure time and errors, fix the top issues, train more users.
   - **Week 7:** second ward; operations: dashboards, runbooks, support path, and the hospital's own
     engineers pairing with you.
   - **Week 8:** results to the board, the decision on roll-out, and the hand-over plan.
5. **Break it.** The record API is slow or down: the doctor writes as before; nothing blocks
   discharge. A wrong medicine: the check blocks the draft and the case becomes an eval. Doctors stop
   reading drafts: track edit rates and audit samples. Security blocks hosting: have the self-hosted
   option ready.
6. **Measure.** Writing time per summary, error rate found by pharmacist review compared with the
   baseline, doctor satisfaction, share of drafts signed with minor edits, and adoption by ward.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Starts with people, the template and approvals | Starts with prompt engineering |
| Treats clinical safety as a design input with a hazard log | Adds a disclaimer |
| Uses deterministic checks for medicines and allergies | Trusts the model's draft |
| Measures time and errors against a baseline | Measures only doctor satisfaction |

**Follow-ups**

- A senior doctor wants the summary sent to the GP automatically. What do you say?
- Is this a medical device in your jurisdiction, and how would you find out?
- What would you hand over to the hospital's own team?

**Go deeper:** [Healthcare agent demo](../../agent-demos/healthcare-agent-demo/README.md) ·
[Healthcare security and guardrails](../../01-healthcare/security-guardrails.md)
