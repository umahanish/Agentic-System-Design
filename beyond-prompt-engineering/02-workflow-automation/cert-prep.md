# Stage 2 milestone and proof of skill

The roadmap gives this stage a project, not a certificate: **build one workflow**. That matches the roadmap's footer, *Certificate = Knowledge, Project = Capability*. This page is the checklist that turns the lab into portfolio evidence a hiring manager or your own manager can verify.

## The milestone

A working workflow that takes a real-world input, uses AI for one well-defined step, and makes a deterministic decision with a logged result. The ticket triage workflow from this stage qualifies once you have changed it to fit your own environment.

## Acceptance checklist

| # | Criterion | How to show it |
|---|---|---|
| 1 | Starts from a real trigger (webhook, mailbox, form, schedule) | Screenshot of the trigger configuration |
| 2 | Personal data is removed before the AI step | Execution log showing redacted text |
| 3 | The AI step returns structured output that is validated | The schema, plus a failed-parse test case |
| 4 | Consequences are decided by rules, not by the model | The routing node or condition |
| 5 | Errors are handled: retries, a failure path and an alert | Node retry settings or "Configure run after", plus a forced failure run |
| 6 | Repeats are safe (idempotency) | Two identical inputs, one effect |
| 7 | A person reviews anything that goes to a customer or user | The approval step or the `needs_human_review` flag |
| 8 | No secrets in the workflow file | API key in a credential store, workflow JSON checked into Git |
| 9 | It was tested with at least 8 inputs, including edge cases | A table of inputs, expected and actual routes |
| 10 | You can state the cost per run and the time saved | One paragraph using the stage 5 calculator |

## What to put in your portfolio

1. A one-page README: the problem, the before and after, the diagram, and the checklist above with evidence links.
2. The exported workflow (n8n JSON or a Power Automate solution export) with credentials removed.
3. A two-minute screen recording of a real run.
4. The test table from criterion 9.

## Related learning (optional)

If your organization wants a certificate alongside the project:

- **Microsoft:** the skills in AB-730's "Drive business outcomes by using agents" domain include plans and scheduled tasks; see [stage 1 cert prep](../01-context-engineering/cert-prep.md). Microsoft Learn also has free Power Automate learning paths; search Microsoft Learn for "Power Automate".
- **n8n:** n8n's documentation and courses at docs.n8n.io cover workflows, error handling and AI nodes.

These are suggestions, not part of the roadmap. The project is the proof.
