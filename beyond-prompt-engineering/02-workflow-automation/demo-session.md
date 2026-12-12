# Stage 2 live demo: one ticket, three ways (40 minutes)

**Goal for the room:** students see the same triage workflow run as Python, as an n8n workflow they can import, and as a Power Automate cloud flow, and can point to the AI step and the deterministic steps in each.

**Before class (20 minutes)**

- Run `python stage2_workflow.py --mock` in `beyond-prompt-engineering/code` once.
- Start n8n. The supported way to self-host is Docker:

  ```bash
  docker volume create n8n_data
  docker run -it --rm --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
  ```

  Open http://localhost:5678 and create the owner account. (n8n Cloud works too.)
- For Power Automate: a work account with Power Automate and access to AI Builder prompts. The "Run a prompt" action is not available in every region and is subject to throttling and AI Builder capacity, so test it in your tenant the day before.
- Optional: a Claude API key, only for the Claude version of the n8n workflow. Store it in an n8n credential, never in the workflow.

## Part A: Python, so everyone sees the logic (8 minutes)

| Minute | Do | Say |
|---|---|---|
| 0 to 3 | `python stage2_workflow.py --mock` | "Eight real-looking tickets. Watch the routes: the London outage pages on-call, both security tickets go to the SOC, the rest are queued." |
| 3 to 5 | Point at the PII column | "A phone number, an employee ID and a card number were found and replaced with tokens before classification. The classifier never saw them." |
| 5 to 8 | Point at T-1005, T-1006 and T-1008 | "P4 tickets get a draft self-service reply that waits for a person. T-1008 gets the change-freeze note from code. Is the T-1005 draft actually right? Keep that question for the lab." |

## Part B: import and run in n8n (17 minutes)

1. In n8n, create a new workflow, open the workflow menu (the three dots) and choose **Import from File**. Pick `02-workflow-automation/n8n/it-ticket-triage-rules.json`. (You can also copy the file's contents and paste them onto the canvas.)
2. Walk the canvas left to right. Open **Redact PII** and **Classify with rules** and show that they are short, readable JavaScript.
3. Open **Ticket received** (the Webhook node). Click **Listen for test event**, then from a terminal send one ticket:

   ```bash
   curl -X POST http://localhost:5678/webhook-test/ticket-triage \
     -H "Content-Type: application/json" \
     -d '{"id":"T-1004","subject":"Suspicious email","body":"I clicked a link in a phishing email asking for my password."}'
   ```

   Show the execution: each node lights up and you can click it to see its input and output.
4. Publish the workflow (older n8n versions: switch it to Active). Now send all eight tickets from the course code:

   ```bash
   python stage2_workflow.py --send http://localhost:5678/webhook/ticket-triage
   ```

   Open **Executions** and show eight runs, each with its route.
5. If you have a key: import `it-ticket-triage-claude.json`. Open **Classify with Claude**, create a credential of type **Header Auth** with name `x-api-key` and your key as the value, and point out the request body: model, `output_config.format` with the JSON schema, and the ticket text that is already redacted. Send T-1004 again and compare the `reason` field with the rules version.

**Say:** "The Claude version changes one node. Everything that decides consequences is the same code. That is why we can swap models, or fall back to rules when the API is down."

## Part C: the same flow in Power Automate (15 minutes)

Microsoft renames buttons from time to time. If a label differs, look for the nearest match.

1. Go to Power Automate and choose **Create**, then **Instant cloud flow**, and pick **Manually trigger a flow**. Add two text inputs: *Ticket subject* and *Ticket body*.
2. Add an action, search for **Run a prompt** (AI Builder; it was called "Create text with GPT using a prompt" before May 2025) and choose **New custom prompt**.
3. Write the prompt and insert the two inputs as dynamic content:

   ```text
   You triage IT service desk tickets for Orbit Systems.
   P1: a business service is down for many users. P2: degraded for many users, or any security incident.
   P3: one user cannot work. P4: a question or a request. Security is always at least P2.
   Reply with JSON only: {"category": "...", "priority": "P1|P2|P3|P4", "summary": "...", "reason": "..."}
   Ticket subject: [Ticket subject]
   Ticket body: [Ticket body]
   ```

   Test it inside the prompt editor with the T-1004 text, then save.
4. Add **Parse JSON** on the prompt's text output, using a schema generated from a sample reply.
5. Add a **Switch** on `priority`: P1 posts to a Teams channel ("Post message in a chat or channel"), and a **Condition** on `category = security` sends an email to the SOC mailbox. Everything else adds a row to a SharePoint list or your ITSM connector.
6. Run it with T-1002 (outage) and T-1004 (phishing) and show the run history.

**Discuss:** Power Automate has no built-in regex step for redaction. Options are an Azure Function, a custom connector or a dedicated PII service before the prompt step. Until one is in place, use only the fictional sample tickets in class.

## Common questions

- **"Why not let the model decide the route too?"** Because the route has consequences (paging people, alerting security). Rules are cheaper, auditable and never creative.
- **"What if the API is down?"** Retry with backoff, then fall back to the rules classifier. That is why we built both.
- **"n8n or Power Automate?"** Whichever your organization governs and supports. The design is the same.
