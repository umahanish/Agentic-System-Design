# Beyond Prompt Engineering

A five-stage course for IT professionals who already write good prompts and want to build AI that works inside a real organization: grounded in company knowledge, wired into processes, acting safely as an agent, proven with evidence, and justified with a business case.

![The five stages](assets/roadmap.svg)

> **Certificate = Knowledge. Project = Capability.** Every stage has a cert prep page *and* a working project, and the [capstone](capstone.md) joins them into one service desk copilot.

## The five stages

| # | Stage | Tool on the roadmap | Credential on the roadmap | You build |
|---|---|---|---|---|
| 1 | [Context engineering](01-context-engineering/README.md) | Gemini Notebook (formerly NotebookLM) | Microsoft AB-730 | A grounded, cited assistant with memory and a token budget |
| 2 | [Workflow automation](02-workflow-automation/README.md) | Power Automate, n8n | Build one workflow | A ticket triage workflow, importable into n8n, also built in Power Automate |
| 3 | [Agent development](03-agent-development/README.md) | Copilot Studio | Microsoft Applied Skills: [APL-6006](03-agent-development/cert-prep.md) | A helpdesk agent with knowledge, tools, a topic and human approval, in Copilot Studio and in code |
| 4 | [Responsible AI and evaluation](04-responsible-ai-evaluation/README.md) | Compare outputs, check accuracy and privacy | Google Cloud Generative AI Leader | A scorecard that compares three systems, red-team tests and a release gate |
| 5 | [AI business problem solving](05-ai-business-problem-solving/README.md) | Process improvement and ROI | Microsoft AB-731 | Use-case scoring, an ROI model with scenarios and a one-page business case |

Every credential was checked on the vendor's site on December 12, 2026. One change from the roadmap picture: the Copilot Studio Applied Skill APL-7008 has been retired, and **APL-6006** is the current one. Details and sources: [certifications.md](certifications.md).

## What is in each stage folder

| File | Use it for |
|---|---|
| `README.md` | The lesson: ideas, tables, key terms and four quiz questions |
| `demo-session.md` | A minute-by-minute live demo script with what to say |
| `lab.md` | Hands-on exercises with folded solutions, all checked against the code |
| `cert-prep.md` | The official skills outline mapped to the course, a self-check and practice questions |
| `visual-guide.md` | Animated pictures and Mermaid diagrams for slides |

Plus, for the whole course: the [trainer guide](trainer-guide.md) (timings, slide outlines, talking points, quiz answers), the [capstone](capstone.md) brief and rubric, and the [stage 5 business case template](05-ai-business-problem-solving/business-case-template.md).

## Run it in two minutes

No API key, no cost, no installs beyond Python 3.10 or newer:

```bash
cd beyond-prompt-engineering/code
python stage1_context.py --mock --demo
python stage2_workflow.py --mock
python stage3_agent.py --mock --demo
python stage4_eval.py --mock
python stage5_roi.py
python -m unittest discover -s tests
```

With a Claude API key or `ant auth login`, drop `--mock` to use the real model. See the [code README](code/README.md).

## One scenario through the whole course

Every stage works on the same fictional company, **Orbit Systems**, and its IT service desk: six policy documents, eight sample tickets, a helpdesk agent and a cost model. Students see one system grow from a better answer (stage 1) to a funded project (stage 5), instead of five unrelated toys.

```mermaid
flowchart LR
    S1[Stage 1: Answers from policy<br/>with citations] --> S2[2. Tickets triaged<br/>by a workflow]
    S2 --> S3[Stage 3: Agent that acts<br/>with approval]
    S3 --> S4[Stage 4: Evidence: accurate,<br/>private, safe]
    S4 --> S5[Stage 5: Business case<br/>and adoption plan]
    S5 --> C([Capstone: present it<br/>to the review board])
```

## Learn it with pictures

Every picture is an animated SVG. Open it on GitHub, in a browser or in a slide deck.

| | |
|---|---|
| ![How the context is assembled](assets/context-assembly.svg) | ![Prompt only versus context engineered](assets/prompt-vs-context.svg) |
| ![The ticket triage workflow](assets/ticket-workflow.svg) | ![Workflow versus agent](assets/workflow-vs-agent.svg) |
| ![The helpdesk agent loop](assets/agent-loop-approval.svg) | ![Copilot Studio and code](assets/studio-to-code.svg) |
| ![Three systems, one scorecard](assets/eval-scorecard.svg) | ![Defence in depth](assets/guardrail-stack.svg) |
| ![Payback curve](assets/roi-payback.svg) | ![Where the monthly value comes from](assets/value-waterfall.svg) |

Regenerate them with `python3 tools/gen_course_visuals.py` from the repository root. The two ROI pictures are computed from `code/data/roi_inputs.json`, so students can put in their own numbers and get their own charts.

## How it connects to the rest of this repository

This course is the on-ramp. The rest of the repository goes deeper on the same ideas at production scale: the [reference architecture](../00-reference-architecture/README.md) (guardrails, routing, human in the loop), the [starter code](../implementations/README.md) for five industries, and [scaling to a million requests a day](../00-reference-architecture/04-scaling-to-1m-requests.md). Students who finish the capstone are ready for those.

## A note on the products

Copilot Studio, Power Automate, Gemini Notebook and n8n change their screens often. The demo scripts name the concepts first and the button labels second; click through each demo the day before you teach it. The course code does not depend on any of them.
