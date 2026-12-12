# Capstone: a service desk copilot you can defend

**Teams:** 2 to 4 people. **Time:** about 6 hours of team work plus a 3-hour presentation session. **Tracks:** code (the course Python), low-code (Copilot Studio and Power Automate) or mixed.

![The five stages](assets/roadmap.svg)

## The brief

Orbit Systems (a fictional company) wants an IT service desk copilot. Leadership will fund it only if you show three things: **it works, it is safe, and it pays.** Build it using all five stages of the roadmap, and present it as if to the AI review board.

Pick one service area to own. Suggestions: VPN and remote access, accounts and passwords, laptops and hardware, software requests, or a real area from your own workplace (use only public or made-up documents, never internal ones).

## Milestones

| Stage | You deliver | Evidence |
|---|---|---|
| 1. Context engineering | At least three new policy documents for your area in `code/data/kb/` (or as Copilot Studio knowledge), answered with citations | Five questions answered correctly with the right source; one out-of-scope question answered with "I don't know" |
| 2. Workflow automation | A triage workflow that recognizes your area, routes it to your team and drafts a reply for simple tickets | The workflow running in n8n, Power Automate or `stage2_workflow.py`, with five sample tickets of your own |
| 3. Agent development | One new tool for your area (for example: check licence availability, order a replacement charger, look up VPN status), with a clear description and a decision on whether it needs approval | A transcript or recording of the agent using the tool, and the audit log |
| 4. Responsible AI and evaluation | Golden questions and red-team cases for your area, added to the shared sets | A scorecard for system C showing accuracy, privacy and red-team results, and a release gate that runs |
| 5. Business problem solving | Your area's inputs in a copy of `roi_inputs.json`, and a one-page business case | Three scenarios, a sensitivity table, and the [template](05-ai-business-problem-solving/business-case-template.md) filled in |

## Suggested schedule

| When | Work |
|---|---|
| After session 1 | Choose the area, write the documents, test retrieval (`stage1_context.py --mock --ask ...`) |
| After session 2 | Add your category to the classifier rules and the workflow; write sample tickets |
| After session 3 | Build and test the new tool, decide its autonomy level |
| After session 4 | Add golden and red-team cases, fix what fails, write the release gate |
| After session 5 | Collect or estimate baseline numbers, write the business case, rehearse |

## The presentation (10 minutes per team)

1. **The problem (1 minute):** the process, the volume and the pain, in numbers.
2. **Live demo (4 minutes):** a policy question with a citation, a ticket being triaged, the agent using your tool, and one attack being stopped.
3. **The evidence (2 minutes):** your scorecard and what you fixed because of it.
4. **The case (2 minutes):** three scenarios, the assumption that matters most, and the decision you ask for.
5. **Questions (1 minute):** the review board (the trainer and another team) asks one question each.

## Rubric

| Criterion | Excellent (4) | Good (3) | Needs work (1 to 2) |
|---|---|---|---|
| Grounding | Every answer cites the right source; out-of-scope questions get "I don't know" | Most answers cited; one miss | Answers from model memory |
| Workflow design | AI only where language is the problem; routing and redaction in code; unsure tickets go to a person | Mostly right split | Model decides routing or sees raw personal data |
| Agent safety | Narrow tool, clear description, approval where the action matters, audit log shown | Tool works, approval reasoning thin | Broad tool, no approval or no log |
| Evidence | Golden and red-team cases for their area, scorecard shown, release gate runs and fails when it should | Scorecard shown | Claims without numbers |
| Business case | Baseline sourced, three scenarios, sensitivity explained, "capacity, not cash" handled honestly | Numbers present, sources thin | Single number or headcount-cut story |
| Communication | Clear story in 10 minutes, answers the board's question with evidence | Clear, a little long | Hard to follow |

A score of 18 or more out of 24 passes. A team that scores 4 on evidence and business case has shown the roadmap's footer: *Certificate = Knowledge, Project = Capability.*

## Hints

- Run `python -m unittest discover -s tests` after every change. If you change expected counts (for example more golden questions), update the tests with them.
- Keep every new tool narrow. "Unlock any account" fails the safety row; "unlock a standard user account after approval" passes it.
- Copilot Studio teams: export screenshots of the instructions, knowledge, topics and tool settings, and use the [APL-6006 checklist](03-agent-development/cert-prep.md#skills-checklist) to check your build.
- If your numbers come from estimates, say so on the slide. An honest estimate beats a precise guess.
