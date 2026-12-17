# Bank 1: Agent architecture, tools, MCP and multi-agent

Scenarios about the shape of an agentic system: when to use an agent at all, how to give it tools, how
agents talk to each other, and how they survive long tasks. Read the [answer framework](../answer-framework.md)
first. Every answer below follows it.

### AR-01: Workflow or agent for refunds?
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A retailer wants "an AI agent" to handle refund requests. Today a person reads the
> email, checks the order, checks the return policy, and approves or rejects. 80% of requests are
> simple (item returned, within 30 days). The head of operations says "let the agent decide everything".
> What do you build?

**What the interviewer is testing:** whether you reach for an agent only when the task needs open-ended
decisions, and whether you keep money decisions in deterministic code.

**Model answer**

1. **Clarify.** Volume per day, refund value range, how often policy changes, who is accountable for a
   wrong refund, and which systems hold orders, returns and payments.
2. **Split the work by how predictable it is.** The 80% simple path has known steps: read the request,
   look up the order, check the return was scanned, check the date, apply the policy. That is a
   **workflow**: fixed steps in code, with a model only where language is involved (extracting the order
   number and reason from a messy email).
3. **Use an agent only for the 20% that is open-ended:** damaged items with photos, partial returns,
   angry customers with several orders. The agent gathers facts with read-only tools and **proposes** a
   decision with its reasons.
4. **The model proposes, code disposes.** A rules engine applies the policy and the refund limit. Above a
   threshold (for example $200) or on any exception, a person approves. The refund tool takes an
   idempotency key so a retry never pays twice.
5. **Measure.** Build an eval set from 300 past cases with the human decision as the label. Gate on
   agreement with humans, wrong-refund rate (the costly error), and time to resolution.
6. **Trade-off to say out loud.** The workflow is cheaper, faster and auditable; the agent handles the
   long tail. Start with the workflow plus a "send to a person" edge, then add the agent where the data
   shows people spend most time.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Splits the traffic and uses the cheapest design that meets the bar for each part | One big agent with every tool "because agents are the future" |
| Keeps the refund decision in a rules engine with limits and approvals | Lets the model call `issue_refund` with any amount |
| Names the costly error (wrong refund) and measures it | Measures only "accuracy" or customer satisfaction |
| Mentions idempotency on the payment tool | Ignores retries and double payment |

**Follow-ups**

- The policy changes every month. How does your design pick that up without a redeploy?
- How would you prove to the CFO that the agent is not more generous than people?
- What happens if the order system is down?

**Go deeper:** [What is an agentic system](../../00-reference-architecture/README.md#1-what-is-an-agentic-system) ·
[From LLM to graph](../../llm-to-graph/lesson.md#6-choose-the-rung-five-questions)

### AR-02: The support agent that never stops
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** Your customer support agent worked well in testing. In production, 3% of conversations
> make 30 to 50 tool calls, take two minutes and cost 20 times the average. Some end with no answer.
> Find the cause and fix it.

**What the interviewer is testing:** debugging an agent from traces, and knowing that a loop needs
budgets and stop rules in the harness, not in the prompt.

**Model answer**

1. **Look at the traces first, not the prompt.** Group the expensive runs by the tool called most and
   by the last tool result. Typical causes: a tool returns an error the model cannot act on and it
   retries forever; a search tool returns nothing and the model rephrases endlessly; two tools give
   contradicting data; or the model cannot tell when it is done.
2. **Fix the tools.** Errors must say what to do next ("order not found; ask the customer for the
   order number"), not a stack trace. Empty search results must say "no results" clearly. Make
   tool descriptions say when *not* to use a tool.
3. **Add harness limits.** A step budget (for example 12 tool calls), a token budget and a wall-clock
   timeout per conversation. When a budget runs out, the harness stops and hands off to a person with
   a summary. Detect repeats: the same tool with the same arguments twice in a row is a loop.
4. **Give the model a way out.** A `handoff_to_human` tool and an instruction to use it when stuck is
   cheaper than 40 calls.
5. **Measure.** Track tool calls per conversation (p50, p95, max), cost per resolved conversation, and
   the share of runs that hit a budget. Add the bad traces to the eval set so the fix stays fixed.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Starts from traces and groups failures by cause | Starts by rewriting the system prompt |
| Puts budgets and loop detection in code | Writes "do not call tools more than 10 times" in the prompt |
| Fixes tool error messages so the model can recover | Raises the max-tokens setting |
| Turns the incident into eval cases | Fixes it once and moves on |

**Follow-ups**

- What should the user see when the budget runs out?
- How do you choose the budget number without hurting the hard but legitimate cases?
- How does prompt caching change the cost of a long loop?

**Go deeper:** [Tracing and budgets](../../agent-harness-engineering/01-concepts.md#tracing-and-budgets) ·
[Budgets and limits in production](../../agent-harness-engineering/03-production-harness-design.md#7-budgets-and-limits)

### AR-03: Seven agents for HR onboarding
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** A team proposes seven agents for employee onboarding: a planner, a documents agent, an
> IT agent, a payroll agent, a policy agent, a buddy agent and a critic agent that reviews the others.
> Their demo works but is slow and costs $0.90 per onboarding question. You are the reviewing architect.

**What the interviewer is testing:** whether you can judge when multi-agent designs pay for themselves,
and push back with numbers rather than taste.

**Model answer**

1. **Ask what each agent adds.** Separate agents help when sub-tasks need **different context** (each
   would overflow one window), **different permissions** (payroll data must not reach the buddy agent),
   or can run **in parallel**. They hurt when they only split a prompt: every hand-off costs a model call,
   latency and a chance to lose information.
2. **Check the traffic.** Most onboarding questions ("when is my first payday?", "how do I get a
   laptop?") need one lookup. A router plus one agent with scoped tools handles them in one or two calls.
3. **Keep what earns its place.** Payroll is a separate agent (or better, a tool behind its own
   authorization) because of data access, not because of reasoning. IT provisioning is a **workflow**
   (fixed steps, approvals). The critic agent is better as an **eval** offline plus deterministic output
   checks online; a second model reviewing every answer doubles cost for little gain.
4. **Propose the design.** Router (small model) → one onboarding agent with read tools → scoped
   sub-agents only for payroll and IT, each with its own identity and least-privilege tools → output
   guardrails. Expect cost and latency to fall by more than half; verify with the same eval set.
5. **Decide with data.** Run both designs on 200 real questions. Compare quality, p95 latency and cost
   per resolved question. Keep the multi-agent path only where it wins.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Names the three good reasons for sub-agents: context, permissions, parallelism | "More agents means more specialised, so better" |
| Moves the critic to evals and code checks | Adds an eighth agent to supervise the critic |
| Treats data access as the real boundary | Lets every agent see every tool |
| Proposes an A/B on the same eval set | Rejects the design on opinion |

**Follow-ups**

- How do sub-agents pass results back without flooding the lead agent's context?
- Which agent's identity is used when the payroll sub-agent calls the payroll API?
- When would you choose a graph framework over a single agent loop?

**Go deeper:** [Planner and sub-agents](../../00-reference-architecture/02-component-lld.md#7-planner-and-sub-agents) ·
[Subagents: a fresh context](../../agent-harness-engineering/01-concepts.md#subagents-a-fresh-context-for-a-side-task)

### AR-04: Sixty internal APIs as agent tools
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A bank has 60 internal REST APIs. The product owner wants the agent to "use all of
> them". The first attempt loaded all 60 as tools; the agent picks the wrong one 25% of the time and
> each call carries 18,000 tokens of tool definitions. Redesign the tool layer.

**What the interviewer is testing:** tool design as an interface for a model, not a copy of the API
catalogue.

**Model answer**

1. **Design tools around user tasks, not endpoints.** "Get account summary" can call four APIs behind
   the scenes. Aim for a small set (often 5 to 15 per agent) with clear, distinct names and
   descriptions that say when to use each one and when not to.
2. **Group by domain and load only what is needed.** Put tools behind MCP servers per domain
   (accounts, cards, payments). A router or the agent's first step picks the domain, and only that
   domain's tools are loaded. Some harnesses also support searching for tools instead of loading all
   definitions.
3. **Make the contract strict.** JSON schemas with enums instead of free text, required fields, units in
   the names (`amount_minor_units`), and errors that tell the model how to recover.
4. **Separate read from write.** Read tools run freely. Write tools go through the tool gateway's policy
   check, use the end user's scoped token, take an idempotency key, and may need approval.
5. **Measure tool choice.** Build a tool-selection eval: 200 requests labelled with the right tool and
   arguments. Track selection accuracy and argument accuracy separately. Cache the tool definitions with
   prompt caching so their cost is paid once per window, not per call.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Wraps endpoints into task-shaped tools | Generates one tool per endpoint from OpenAPI and ships it |
| Loads tools per domain or by search | Keeps all 60 in every call |
| Separates read and write with policy on writes | Treats all tools the same |
| Evaluates tool selection and arguments | Checks only the final answer |

**Follow-ups**

- An API returns 5 MB of JSON. What does the tool return to the model?
- How do you version a tool without breaking prompts and evals?
- Who owns a tool's description: the API team or the agent team?

**Go deeper:** [Tool gateway and MCP servers](../../00-reference-architecture/02-component-lld.md#9-tool-gateway-and-mcp-servers) ·
[Tools that fail softly](../../agent-harness-engineering/03-production-harness-design.md#4-tools-that-fail-softly)

### AR-05: An MCP platform for thirty teams
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** Thirty teams in a large company want to publish MCP servers so any internal agent can
> use their data. Security is worried about "thirty new ways in". Design the platform.

**What the interviewer is testing:** enterprise integration thinking: identity, policy, discovery,
operations, and current knowledge of the protocol.

**Model answer**

1. **One front door.** All agent-to-MCP traffic goes through an **MCP gateway** (the tool gateway). It
   authenticates the calling agent, applies policy per tool, rate-limits, logs every call, and routes to
   the team's server. Teams never expose servers directly.
2. **Identity done properly.** Remote MCP servers use OAuth 2.1 style authorization. The agent gets a
   token for the **end user it acts for**, exchanged down to the scopes this tool needs (token exchange,
   RFC 8693). The MCP specification forbids passing the client's token straight through to upstream
   APIs, so each server gets its own audience-bound token. The 2026-07-28 revision also deprecates
   Dynamic Client Registration in favour of Client ID Metadata Documents and requires clients to
   validate the issuer (`iss`) before redeeming a code.
3. **Make scale and policy easy.** The same revision makes the core protocol stateless and puts the
   method and tool name in HTTP headers (`Mcp-Method`, `Mcp-Name`), so the gateway can route and apply
   policy without parsing bodies, and any replica can serve any request.
4. **A registry with an owner per server.** Each server is registered with an owner, data
   classification, the tools it offers, their risk level (read, write, money, personal data), an SLO and
   a version. Tools from unregistered servers are blocked. New write tools need a security review.
5. **Defend against the model being tricked.** Tool results are untrusted input: scan them for
   injection, never let a tool description or result change permissions, and pin tool descriptions so a
   server cannot silently change them ("rug pull").
6. **Operate it.** Per-server dashboards (latency, errors, calls by agent), contract tests in CI, and a
   kill switch per tool.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Puts a gateway and registry in front of every server | Lets each agent connect to any server URL |
| Uses the end user's downscoped identity, no token passthrough | Uses one service account with admin rights |
| Treats tool output and descriptions as untrusted | Trusts anything an internal server returns |
| Knows what changed in the current MCP revision | Describes MCP as it was in 2024 |

**Follow-ups**

- A team's MCP server is slow and makes every agent slow. What protects the others?
- How do you stop an agent from chaining a read tool and an email tool to leak data?
- What is the difference between MCP and A2A, and would you use both here?

**Go deeper:** [The tool gateway is the policy enforcement point](../../problem-to-production/deep-dives/zero-trust.md#3-the-tool-gateway-is-the-policy-enforcement-point) ·
[Identity and authorization for agents](../../00-reference-architecture/03-security-and-guardrails.md#3-identity-and-authorization-for-agents)

### AR-06: The claims agent that waits three days
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** An insurance claims agent collects documents, asks an adjuster to approve, waits up to
> three days for the answer, then pays and writes to the customer. Pods restart several times a day.
> How do you make sure no claim is lost or paid twice?

**What the interviewer is testing:** durable execution, idempotency and state, the parts most agent
demos skip.

**Model answer**

1. **The agent loop is not the process that waits.** Put the claim in a **durable workflow engine**
   (for example Temporal, AWS Step Functions or a state table with a queue). The workflow holds the
   state: `collecting → awaiting_approval → approved → paid → notified`. The agent runs as short
   steps inside it.
2. **Checkpoint after every step.** Each step's input and output are stored. A restarted pod resumes
   from the last checkpoint instead of re-running the model.
3. **Idempotent side effects.** The payment call carries an idempotency key derived from the claim and
   step (`claim-123:pay:v1`). A retry returns the first result. Emails use the same pattern.
4. **Waiting is an event, not a sleep.** The approval request creates a task for the adjuster; their
   decision is an event that wakes the workflow. Add a timer: after 48 hours, remind; after 72, escalate.
   For tool calls that run long, the current MCP revision has a Tasks extension where the client polls
   for the result instead of holding a connection open.
5. **Recheck before acting.** When the workflow wakes after three days, re-read the policy and claim
   status before paying: facts may have changed.
6. **Test it.** Chaos tests that kill pods at every state, and an eval that replays 100 claims and
   checks each is paid exactly once.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Separates durable state from the agent loop | Keeps the conversation in memory and hopes the pod lives |
| Idempotency keys on every side effect | "We will retry on failure" with no deduplication |
| Re-validates facts after a long wait | Pays on the three-day-old decision without checking |
| Tests by killing pods on purpose | Tests only the happy path |

**Follow-ups**

- How do you change the workflow definition while 5,000 claims are in flight?
- Where do you store the conversation history, and for how long?
- What does the customer see while the claim waits?

**Go deeper:** [Durable workflow engine](../../00-reference-architecture/02-component-lld.md#8-durable-workflow-engine) ·
[Insurance scenario](../../05-insurance/README.md)

### AR-07: Remember me, but safely
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** Users of a travel assistant complain that it forgets their seat preference and home
> airport. The product owner asks for "long-term memory". The privacy officer asks what will be stored.
> Design memory that both accept.

**What the interviewer is testing:** the types of memory, and privacy by design.

**Model answer**

1. **Name the kinds of memory.** *Session memory* (this conversation), *user profile facts* (seat
   preference, home airport), and *knowledge* (policies, via RAG). Only the second is new here.
2. **Store facts, not transcripts.** Extract a small, typed profile: `{seat: aisle, home_airport: LHR}`.
   Each fact has a source, a date and a confidence. Do not store free-text conversation forever.
3. **Ask, show, forget.** Save a fact only when the user stated it or confirmed it. Let users see and
   delete their memory. Expire facts that are not used (for example after 12 months).
4. **Keep sensitive data out.** Do not store health, religion, payment cards or passport numbers in
   memory; the profile schema simply has no field for them. Tokenise personal data in logs.
5. **Use it carefully.** Load the profile into context at the start of a session; apply it as a default
   the user can override ("I've picked an aisle seat as usual; want a window?").
6. **Measure.** Track how often a remembered fact is overridden (a sign it is wrong or stale) and
   whether rebooking takes fewer turns.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Separates session, profile and knowledge memory | "Put every conversation in a vector database" |
| Stores typed facts with source and expiry | Stores transcripts with no retention rule |
| Gives users view and delete | Memory the user cannot see |
| Excludes sensitive categories by schema | Relies on the model to "not remember sensitive things" |

**Follow-ups**

- A remembered fact is wrong and the agent keeps using it. How do you find and fix that?
- How do you handle a shared family account?
- What changes under GDPR's right to erasure?

**Go deeper:** [Memory](../../00-reference-architecture/02-component-lld.md#12-memory) ·
[Context engineering: memory](../../beyond-prompt-engineering/01-context-engineering/README.md#6-memory-what-to-keep-between-turns)

### AR-08: Long sessions get worse
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** An engineering copilot is great for the first 20 turns. After 100 turns it forgets
> earlier decisions, repeats work and costs more per turn. Users keep one session open all day. What is
> happening and what do you do?

**What the interviewer is testing:** context management: growth, compaction, and what belongs in the
window.

**Model answer**

1. **Explain the cause.** Every turn resends the whole history. Tool results (file contents, logs) are
   large. As the window fills, cost per turn rises, latency rises (more prefill), and models attend less
   reliably to details buried in the middle of a long context.
2. **Trim what the model no longer needs.** Replace old tool results with a short note ("read
   `config.yaml`, 400 lines, key settings: ..."). Keep decisions, open tasks and constraints.
3. **Compact deliberately.** When the context passes a threshold (for example 70% of the window),
   summarise the history into a structured state: goal, decisions, files touched, open questions.
   Keep the summary format fixed so nothing important is dropped.
4. **Push side work into sub-agents.** A search across 50 files runs in a sub-agent with its own
   context and returns only the answer.
5. **Keep the stable part cacheable.** System prompt and tool definitions first, unchanged, so prompt
   caching keeps them cheap; append, do not edit, history.
6. **Measure.** Track tokens per turn over the session and a "remembers earlier decision" eval: plant a
   decision at turn 10 and ask about it at turn 120.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Explains cost and attention effects of a long context | "Use a model with a bigger context window" |
| Compacts into a fixed, structured summary | Truncates the oldest messages blindly |
| Uses sub-agents to keep bulky work out of the main context | Puts every file in the main window |
| Tests recall of early decisions | Has no test for long sessions |

**Follow-ups**

- What must never be compacted away?
- How does compaction interact with prompt caching?
- How would you let the user see what the agent still "remembers"?

**Go deeper:** [Context and compaction](../../agent-harness-engineering/01-concepts.md#context-and-compaction) ·
[Compaction choices](../../agent-harness-engineering/03-production-harness-design.md#3-compaction-choices)

### AR-09: Your agent talks to a partner's agent
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** A travel company's agent must book hotels through partners. Two partners now offer
> their own agents instead of APIs. The CTO asks whether to use MCP, A2A, or plain REST, and what can go
> wrong when two companies' agents negotiate.

**What the interviewer is testing:** protocol judgement and cross-company trust.

**Model answer**

1. **Different jobs.** MCP connects an agent to tools and data (my agent calls your tool). A2A
   (Agent2Agent, now a Linux Foundation project with a stable 1.0 specification from April 2026)
   connects agents to agents across organisations: discovery through an agent card, tasks with a
   lifecycle, and messages and artefacts. They are complementary.
2. **Prefer the simplest contract that works.** If a partner offers a stable booking API, call it as a
   tool. Use A2A when the partner's side really is an agent doing multi-step work (checking
   availability across properties, negotiating upgrades) and returns results over time.
3. **Trust nothing that crosses the boundary.** The partner's messages are untrusted input: they can
   carry prompt injection. Validate artefacts against schemas, and never let partner text change your
   agent's instructions or permissions.
4. **Money and commitments stay in code.** The partner agent can propose a price; your side checks it
   against limits and the customer's approval before booking. Bookings use idempotency keys and a
   signed confirmation, not a chat message.
5. **Contract and operations.** Mutual TLS or signed tokens between companies, rate limits, SLAs,
   timeouts with a fallback partner, and full audit logs on both sides.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Explains MCP and A2A as different layers | Treats them as competitors and picks one |
| Chooses a plain API when the partner side is not really an agent | Uses agent-to-agent chat for a simple lookup |
| Treats partner output as untrusted | Lets two models "agree" on a price |
| Keeps commitments in signed, idempotent calls | Treats a chat message as a booking |

**Follow-ups**

- How do you test this integration when the partner's agent changes its model?
- Who is liable if the partner agent confirms a booking that does not exist?
- How would you discover new partner agents safely?

**Go deeper:** [OWASP Agentic Top 10 mapping](../../problem-to-production/deep-dives/zero-trust.md#6-mapping-to-the-owasp-agentic-top-10-2026)

### AR-10: Approvals nobody reads
**Role:** Architect, FDE · **Level:** Senior (6 to 8 years) · **Time:** 10 minutes

> **Scenario:** An operations agent asks a manager to approve every write action. After a month,
> managers approve 99.6% of requests in under three seconds. Last week a manager approved a bulk change
> that deleted 2,000 records. Redesign human in the loop.

**What the interviewer is testing:** approval design that keeps people effective, not just present.

**Model answer**

1. **Name the problem.** Approval fatigue: too many low-risk approvals train people to click yes. A
   human in the loop who does not read is worse than none because it creates false confidence.
2. **Tier the risk.** Use levels: read (no approval), reversible low-impact writes (log and allow
   undo), bulk or irreversible actions (approval), money or safety actions (two-person approval).
   Most requests should not reach a person.
3. **Make the approval readable.** Code, not the model, writes the approval card from the tool
   arguments: what will change, how many records, what can be undone, and a diff or sample. The model's
   own explanation is shown separately and marked as such.
4. **Add friction where it matters.** For bulk deletes, require typing the count, a dry run first, and
   a limit per action (for example 100 records; more needs a change ticket).
5. **Measure the approvers.** Time to decision, approval rate by approver, and seeded test requests
   that should be rejected. Rotate or retrain when the numbers say people are not reading.
6. **Make it recoverable.** Soft delete with a restore window, so a wrong approval is not a disaster.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Recognises approval fatigue and cuts low-risk approvals | Adds more approvals |
| Generates the approval text from arguments in code | Shows the model's summary as the approval text |
| Adds blast-radius limits and dry runs | Relies on the manager to notice |
| Measures whether approvers actually review | Treats "a human approved" as safe |

**Follow-ups**

- How would you test that the approval card cannot be manipulated by prompt injection?
- Which actions should never be automated even with approval?
- How do you tune the tiers after launch?

**Go deeper:** [Human-in-the-loop approval service](../../00-reference-architecture/02-component-lld.md#10-human-in-the-loop-approval-service) ·
[Human-in-the-loop policy matrix](../../00-reference-architecture/03-security-and-guardrails.md#6-human-in-the-loop-policy-matrix)
