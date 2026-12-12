# Stage 2: Workflow Automation

> **Roadmap card:** Tools: Power Automate / n8n. Next step: build one workflow.
> **Session length:** 3 hours. **Files:** this lesson, [demo session](demo-session.md), [lab](lab.md), [milestone and proof](cert-prep.md), [visual guide](visual-guide.md), workflows in [`n8n/`](n8n/), code in [`../code/stage2_workflow.py`](../code/stage2_workflow.py).

![The ticket triage workflow](../assets/ticket-workflow.svg)

## 1. The idea in one sentence

A workflow is a **fixed sequence of steps that you design**, triggered by an event, where AI does one or two jobs it is good at (read messy text, classify, summarize, draft) and ordinary, predictable steps do everything else.

Stage 1 made one answer good. Stage 2 makes the answer *happen by itself*, at the right time, for every ticket, with a log.

## 2. Workflow or agent?

This is the most important design decision in the course, so make students argue it.

| Question | If yes, lean to a workflow | If yes, lean to an agent (stage 3) |
|---|---|---|
| Can you draw the steps on a whiteboard before it runs? | ✔ | |
| Must it do the same thing every time for audit? | ✔ | |
| Does the path depend on a conversation or on what it finds along the way? | | ✔ |
| Is a wrong step expensive or hard to undo? | ✔ (keep AI out of the decision) | Only with approval gates |
| Is volume high and latency or cost tight? | ✔ | |

Most valuable enterprise automation is a workflow with one AI step. Agents come later, for the cases a workflow cannot draw in advance.

## 3. Anatomy of the demo workflow

```text
Webhook (new ticket) -> Redact PII -> Classify -> Decide route -> Switch -> Page on-call | Notify SOC | Queue for team -> Respond
```

| Step | Type | Why it is built this way |
|---|---|---|
| Trigger: webhook | Event | Any ITSM tool, form or mailbox can POST a ticket. In Power Automate this is a trigger such as "When a new email arrives" or a manual trigger. |
| Redact PII | Deterministic code | Phone numbers, emails, employee IDs and card numbers are replaced with tokens like `<PHONE_1>` before any AI or log sees them. |
| Classify | **AI step** (or rules) | Reading free text is what models are good at. The output is forced into a JSON schema: category, priority, summary, reason. |
| Decide route | Deterministic code | Business rules decide who gets paged. P1 pages on-call. Security goes to the SOC. Everything else is queued. The model never decides who is woken at 3 a.m. |
| Switch | Branch | One output per route, easy to read in the editor. |
| Actions | Stubs to replace | Swap in PagerDuty, Teams, ServiceNow or Jira Service Management. |
| Respond | Return result | The caller gets the triage result and an audit trail. |

There are two versions of the same workflow:

- [`it-ticket-triage-rules.json`](n8n/it-ticket-triage-rules.json): keyword rules, no API key. This is the baseline and the class default.
- [`it-ticket-triage-claude.json`](n8n/it-ticket-triage-claude.json): Claude classifies the ticket through the Messages API with **structured outputs** (`output_config.format` with a JSON schema), so the reply always parses.

The Python file [`bpe/triage.py`](../code/bpe/triage.py) does the same steps, and the course tests run the n8n JavaScript and the Python side by side to prove they agree on all eight sample tickets.

## 4. Six rules for production workflows

1. **Structured output from every AI step.** Ask for JSON that matches a schema, then validate it. Free text between two automated steps is a bug waiting to happen.
2. **Deterministic decisions stay in code.** Let the model classify; let rules decide the consequence.
3. **Redact before you send.** Personal data should not reach a model, a log or a third-party connector unless that is the point of the step.
4. **Human review for anything that leaves the building.** The demo drafts a self-service reply for P4 tickets and marks `needs_human_review: true`.
5. **Plan for failure.** Retries with backoff for the API call, a dead-letter path for tickets that fail, and alerts when the failure rate rises. n8n has per-node retry settings and error workflows; Power Automate has retry policies and "Configure run after".
6. **Idempotency.** The same ticket posted twice must not page on-call twice. Use the ticket ID as a key.

## 5. Business rules the model must not forget

The knowledge base has a change freeze from December 15 to January 5. Ticket T-1008 asks for a database change on December 18. The workflow adds a note for the change team, from code, every time. Do not rely on a model to remember calendar rules; put them in a deterministic step or in the context (stage 1).

## 6. n8n and Power Automate side by side

| Topic | n8n | Power Automate |
|---|---|---|
| Hosting | Cloud or self-hosted (Docker is the supported way to self-host) | Microsoft cloud, inside your Microsoft 365 or Power Platform tenant |
| Trigger in this demo | Webhook node | Manual trigger, email arrival, form submission, or HTTP request (premium) |
| AI step | HTTP Request to the Claude API, or n8n's AI Agent and model nodes | The "Run a prompt" action (AI Builder prompt) or a custom connector |
| Code | Code node (JavaScript or Python) | Expressions; Azure Functions or custom connectors for real code |
| Branching | Switch and If nodes | Condition and Switch actions |
| Errors | Node retry settings, error workflow | Retry policy, "Configure run after", scopes |
| Good fit | Developer teams, self-hosting, any API | Microsoft 365-heavy organizations, citizen developers, governance in the Power Platform admin center |

Teach both: IT professionals will meet Power Automate in Microsoft shops and n8n in engineering teams.

## 7. What the AI step costs

Estimate it before you build: the Claude workflow sends roughly 400 input tokens (instructions, schema and a short ticket) and gets back up to about 200 output tokens (the JSON plus any thinking at low effort). At Claude Opus 5.5 list prices ($4 per million input tokens and $20 per million output tokens, December 2026) that is under half a cent per ticket, or about $5 per 1,000 tickets. Then measure: every API response reports `usage.input_tokens` and `usage.output_tokens`, so log them and replace the estimate with real numbers. Check current pricing before you quote it. Stage 5 turns numbers like these into a business case.

## 8. Key terms

| Term | Meaning |
|---|---|
| Trigger | The event that starts a run: webhook, schedule, new email, new row |
| Action | One step that does something: call an API, post a message, update a record |
| Structured output | Model output forced to match a JSON schema |
| Idempotency | Running the same input twice has the same effect as running it once |
| Dead-letter queue | Where failed items go so they are not lost |
| Human in the loop | A person approves an AI result before it takes effect |

## 9. Check your understanding

1. Which two steps in the demo workflow are deterministic on purpose, and why?
2. What can go wrong if the AI step returns free text instead of JSON?
3. A ticket mentions a phone number. Where in the workflow is it removed, and what does the model see instead?
4. Give one task you would automate as a workflow and one you would leave for an agent.

Answers are in the [trainer guide](../trainer-guide.md#stage-2-quiz-answers).
