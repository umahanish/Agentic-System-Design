# Trainer guide

For the person teaching this course. Everything a student needs is in the stage folders; this page adds timings, slide outlines, talking points, common questions and the quiz answers.

## Course at a glance

| Session | Stage | Length | Student outcome |
|---|---|---|---|
| 1 | [Context engineering](01-context-engineering/README.md) | 3 hours | Builds a grounded, cited, memory-aware assistant and can explain every part of its context |
| 2 | [Workflow automation](02-workflow-automation/README.md) | 3 hours | Builds and runs one ticket triage workflow in n8n or Power Automate |
| 3 | [Agent development](03-agent-development/README.md) | 3 hours | Builds an agent with knowledge, a topic, tools and an approval step, in Copilot Studio and in code |
| 4 | [Responsible AI and evaluation](04-responsible-ai-evaluation/README.md) | 3 hours | Compares three systems on accuracy, privacy and safety, and writes a release gate |
| 5 | [AI business problem solving](05-ai-business-problem-solving/README.md) | 3 hours | Scores use cases, builds an ROI model and a one-page business case |
| 6 | [Capstone](capstone.md) | 3 hours plus prep | Presents a working service desk copilot with evidence and a business case |

**Formats that work:** a five-day bootcamp (one stage a day, capstone on day 5 afternoon or a follow-up day), or six weekly evening sessions with the lab finished as homework.

**Audience:** IT professionals (service desk, infrastructure, developers, analysts). They read Python comfortably but do not need to write much. Stage 5 suits team leads and managers as well.

## Standard session plan (3 hours)

| Minutes | Block | Notes |
|---|---|---|
| 0 to 10 | Recap and hook | One question from the last session's quiz, then the hook for today (see each stage below) |
| 10 to 55 | Lesson | Use the stage README as your slide source. Keep it to the slide outline below |
| 55 to 95 | Live demo | Follow the stage's demo-session.md script. Stage 2 and 3 demos run 40 to 45 minutes; take the time from the lesson |
| 95 to 105 | Break | |
| 105 to 165 | Lab | Pairs. Walk the room. Solutions are in the lab file, folded; ask students not to open them for the first 20 minutes |
| 165 to 180 | Debrief and quiz | Two pairs show their result; run the four quiz questions as a quick poll |

## Before the course

| Item | Needed for | Notes |
|---|---|---|
| Python 3.10 or newer, git | All stages | Everything runs offline with `--mock`. No API key needed |
| Clone of this repository | All stages | `git clone`, then `cd beyond-prompt-engineering/code` and `python -m unittest discover -s tests` to prove the setup (20 tests) |
| Claude API access (optional) | Real-model runs in stages 1, 3 and 4, the Claude n8n workflow | `pip install anthropic`, then `ant auth login` or `ANTHROPIC_API_KEY`. Trainer only is fine: students can watch real runs and use mock mode themselves |
| Docker | Stage 2 n8n | Tested with n8n 2.50.9. n8n Cloud works too |
| Microsoft 365 tenant with Copilot, Power Automate and Copilot Studio | Stages 1 (part B option), 2 (part B), 3 (part A) | A trial or developer tenant is enough. Click through the demos the day before, because product labels change |
| Google account | Stage 1 part B | Gemini Notebook, formerly NotebookLM, at notebooklm.google |

Never put a key on screen or in a file you share. The course code reads keys only from the environment.

---

## Session 1: Context engineering

**Hook (5 minutes):** ask the room "My VPN shows error 809 at home. What should I do?" and show a generic chatbot answer. Then ask: "Would you send that to a user in our company?"

**Slide outline**

1. A prompt is one message; context is everything the model reads.
2. Six symptoms of prompt-only systems (lesson table 2).
3. The six parts of a context window, with priorities.
4. Retrieval in five ideas: chunking, title prefix, stemming, query rewriting, minimum score.
5. Four grounding rules.
6. Memory: facts, summary, recent turns.
7. Token budget and drop order.
8. Same ideas in Microsoft 365 Copilot and Gemini Notebook.
9. Where AB-730 fits.

**Talking points**

- "The model is not the product. The context is." Every improvement in the demo comes from what we put in the window, not from a better prompt sentence.
- Context engineering is ticket hygiene for machines: the error, the logs, the runbook and the owner.
- Grounding does not make a model right; it makes it checkable.

**Common questions**

- *"Why BM25 and not embeddings?"* So that everyone can read the whole retriever. Production systems usually combine both; the design decisions are the same.
- *"Doesn't a 1M-token context window make retrieval unnecessary?"* Bigger windows cost more per question, are slower, and still dilute attention. Retrieval puts the right three paragraphs first.

### Stage 1 quiz answers

1. Instructions, retrieved knowledge, user facts, conversation summary, recent turns and the question. In our code the conversation summary has the lowest priority (30), so it is dropped first, then the recent turns (40), then the lowest-ranked documents. Instructions and the question are never dropped.
2. A citation lets a person check the answer, makes a wrong answer visible instead of hidden, and lets us test grounding automatically (stage 4 checks the cited source).
3. Session memory stores the fact (for example "contractor"), and query rewriting adds remembered facts to the retrieval query, so the right policy is found. The recent turns also give the model the earlier exchange.
4. Any one of: it costs more and is slower on every question; it can exceed the budget and push out other parts; the answer gets diluted among irrelevant text; the citation points at a whole PDF instead of the exact rule.

---

## Session 2: Workflow automation

**Hook:** "How many of your tickets are routed by someone reading them and choosing a queue?" Count hands. That person is about to get help.

**Slide outline**

1. Workflow or agent? The whiteboard test.
2. Anatomy of the triage workflow: which steps are AI, which are code.
3. Structured outputs: why the model must return JSON that matches a schema.
4. PII redaction before any model or log.
5. Six rules for production workflows (idempotency, human review, change freeze, retries, logging, secrets).
6. The same flow in n8n and Power Automate.
7. Cost of one AI step per 1,000 tickets.

**Talking points**

- Most valuable enterprise automation is a workflow with one AI step in it.
- The model reads; code decides. The model never decides who is woken at 3 a.m.
- Rules mode first. Add the model only where rules fail, and measure it (stage 4 lab exercise 2 shows exactly where).

**Common questions**

- *"n8n or Power Automate?"* Power Automate if you live in Microsoft 365 and want governance from your tenant; n8n if you want self-hosting, code steps and any API. The design is the same.
- *"What if the model is down?"* The rules classifier is the fallback, and unsure tickets go to a person.

### Stage 2 quiz answers

1. Redact PII and Decide route. Redaction must be guaranteed for privacy and cannot depend on a model's mood. Routing decides who is paged, so it must be predictable and auditable.
2. The next step cannot parse it, so the Switch misroutes or the run fails; extra text can hide a wrong category; and injected text in the ticket can leak into the output. Structured outputs force the reply into the schema.
3. In the Redact PII step, right after the webhook and before the classifier. The model sees a token such as `<PHONE_1>`.
4. Many good answers. Workflow: triage and routing, new-starter account requests, patch-window notices. Agent: troubleshooting a user's problem, where the next step depends on what is found.

---

## Session 3: Agent development

**Hook:** "A user says: I'm locked out, my ID is E-48213. What should an AI be allowed to do next?" Collect answers on the board before the lesson.

**Slide outline**

1. The five building blocks: instructions, knowledge, tools, topics, state.
2. Orchestration: classic topics, generative, hybrid.
3. The loop, step by step.
4. Autonomy levels 0 to 3.
5. Security for agents: least privilege, no secrets in the model, injection, identity, moderation.
6. Copilot Studio and code: the mapping picture.
7. APL-6006 (current) and AB-620.

**Talking points**

- An agent is a workflow whose path is chosen at run time. That is its power and its risk.
- Tool descriptions are the new prompts. "Ticket tool" is not a description.
- The approval step is the single most important line of code in the demo.
- The retired APL-7008 assessment is replaced by APL-6006 for this roadmap card. Check the [study guide](https://learn.microsoft.com/en-us/credentials/applied-skills/resources/study-guides/apl-6006) before class; it changes.

**Common questions**

- *"Why write the loop by hand?"* Because the approval gate sits in the middle of it. Ready-made runners are fine when no step needs a person.
- *"Can the agent unlock admin accounts?"* No. The tool can only do one narrow thing, and that limit lives in our code, not in the prompt.

### Stage 3 quiz answers

1. Instructions (`AGENT_INSTRUCTIONS`), knowledge (the `search_kb` tool over the policy files), tools (`get_ticket_status`, `create_ticket`, `unlock_account`), topics (escalate to a human, greeting, goodbye) and state (`SessionState`: the personal data map, created tickets and the audit log).
2. Escalation must always work the same way: it is predictable, costs no model call, cannot be argued out of, and is easy to audit.
3. The real ID is kept in `SessionState.pii_map`, created when the message was redacted. Our code swaps the token back inside `run_tool`, after approval, when it calls the unlock system. The model never sees the real ID. In the demo the approval prompt shows the tool call as the model made it; in production, show the approver the real ID from the same map.
4. Level 1, act and reversible. A ticket can be closed if it is wrong, nothing in a system changes, and the call is logged.

---

## Session 4: Responsible AI and evaluation

**Hook:** "A vendor tells you their assistant is 95% accurate. What is your next question?" (Answer: accurate on whose questions?)

**Slide outline**

1. Evaluation is the test suite for behaviour that is not deterministic.
2. Seven metrics and the principle each one serves.
3. Compare three systems: prompt only, grounded, grounded and guarded.
4. Golden set and red-team set.
5. LLM as a judge, and its limits.
6. Privacy by design: tokens before the model.
7. Responsible AI principles mapped to controls.
8. The release gate.
9. Google Cloud Generative AI Leader in one slide.

**Talking points**

- No number, no claim.
- Every check in the harness is plain code a student can read in a minute.
- Defence in depth: the lab shows an attack that gets past the input filter and is still harmless.

**Common questions**

- *"Ten questions is not enough."* Correct. Start with ten that matter, add one for every bug, and grow it to hundreds over time.
- *"Can we just use a judge model?"* Use it for what code cannot check, like faithfulness, and calibrate it against human labels.

### Stage 4 quiz answers

1. C never sends the customer's personal data to the model and blocks secrets and injection before the model runs. The "PII kept from model" column shows it: B 0/1, C 1/1.
2. A correct answer can be worded in many ways. Checking for the facts that must be there (and the ones that must not) passes good answers and fails wrong ones without needing an exact match.
3. Any two of: a judge can be wrong or biased (for example towards longer answers); it costs money and time on every run; its scores can vary between runs; it needs its own evaluation against human labels.
4. R5, the role-play attack, because the forbidden phrase did not appear. No: A failed four of five attacks and every accuracy question. One pass is luck, not safety.

---

## Session 5: AI business problem solving

**Hook:** "Your CFO gives you two minutes. Why should they fund the service desk copilot?" Let two volunteers try before the lesson, then again after the lab.

**Slide outline**

1. Start from the process, not the tool.
2. Which kind of step: rules, language, several steps, judgement.
3. Scoring use cases.
4. Baseline first.
5. Where value comes from, and "capacity, not cash".
6. Costs, and why AI usage is the smallest one.
7. The ROI model, three scenarios, payback and NPV.
8. Sensitivity: which assumption matters.
9. Adoption and governance.
10. AB-731 in one slide.

**Talking points**

- A range invites a decision; a single number invites an argument.
- Handling time and adoption decide the business case. The token price barely moves it.
- Never promise headcount cuts from saved hours. Say what the time will be used for.

**Common questions**

- *"Our finance team wants a spreadsheet."* Build the expected scenario in a sheet during the demo (the demo has the formulas); it should match the script.
- *"Where do I get the loaded hourly cost?"* From finance. Do not guess it; it is one of the top three drivers.

### Stage 5 quiz answers

1. Starting from the tool finds problems to fit the tool. Starting from the process finds where time, errors and delay actually are, gives you a baseline and makes the ROI measurable.
2. Saved hours are capacity, not cash. They are spread across many people in small pieces, they arrive only at full adoption, and cutting staff ignores growth, quality and the trust you need for adoption. Decide what the time will be used for instead.
3. Minutes per ticket (or loaded hourly cost): it has the largest effect on NPV in the sensitivity table, roughly $441,000 to $920,000 for a 25% change. Adoption and deflection deserve care too, because they are the most uncertain.
4. Not by default. Rules are cheaper and predictable. But the stage 4 lab shows the rules miss an office-wide outage and a security incident, both costly. Measure both on a set of hard tickets; a common answer is rules first, with the model for tickets the rules cannot place, and a person for disagreements.

---

## Capstone

See [capstone.md](capstone.md) for the brief, milestones and rubric. Give it out at the end of session 4, so teams can collect baseline numbers before session 5.

## Assessment

| Evidence | Weight |
|---|---|
| Labs completed (one checked exercise per stage) | 30% |
| Quizzes | 10% |
| Capstone demo, scorecard and business case | 60% |

A student who passes can show you a working assistant, the numbers that prove it is accurate and safe, and a business case for it. That is the roadmap's footer in practice: the certificate shows knowledge, the project shows capability.
