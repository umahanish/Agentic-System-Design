# Stage 3: Agent Development

> **Roadmap card:** Tool: Copilot Studio. Credential: Microsoft Applied Skills.
> **Session length:** 3 hours. **Files:** this lesson, [demo session](demo-session.md), [lab](lab.md), [cert prep](cert-prep.md) (the current Copilot Studio Applied Skill is APL-6006; the older APL-7008 is retired), [visual guide](visual-guide.md), code in [`../code/stage3_agent.py`](../code/stage3_agent.py).

![The agent loop with a human approval gate](../assets/agent-loop-approval.svg)

## 1. The idea in one sentence

An agent is a model in a loop: it reads the conversation, **decides which tool to use next**, sees the result, and repeats until it can answer. The workflow in stage 2 followed your steps; an agent chooses its own steps, inside limits you set.

## 2. The five building blocks

Every agent platform, from Copilot Studio to the Claude API, has the same parts. Learn them once.

| Block | What it is | In Copilot Studio | In our code ([`bpe/agent.py`](../code/bpe/agent.py)) |
|---|---|---|---|
| Instructions | Who the agent is, what it may do, how to answer | Agent name, description and instructions | `AGENT_INSTRUCTIONS` |
| Knowledge | What it can look up | Knowledge sources: files, public websites, SharePoint, Dataverse | `search_kb` tool over `data/kb/` |
| Tools (actions) | What it can do | Tools: Power Automate flows, connectors, prompts, REST APIs | `get_ticket_status`, `create_ticket`, `unlock_account` |
| Topics | Fixed conversations for things that must always go the same way | Topics with trigger phrases and nodes (message, question, condition) | `TOPICS`, matched before the model runs |
| State | What it remembers in this conversation | Variables and entities | `SessionState` |

## 3. How the agent decides: orchestration

| Style | How it picks the next step | Strength | Risk |
|---|---|---|---|
| Classic topics | Trigger phrases match the user's words, then a fixed dialog runs | Predictable, auditable | Brittle with unexpected wording |
| Generative orchestration | The model reads tool and topic descriptions and chooses | Handles varied requests, chains several tools | Needs good descriptions, guardrails and testing |
| Hybrid (what we build) | Fixed topics for escalation and greetings; the model orchestrates the rest | Best of both | You must decide which is which |

The quality of generative orchestration depends on **tool descriptions**. "Look up an existing service desk ticket by its ID, like T-1002" is a good description. "Ticket tool" is not.

## 4. The loop, step by step

This is the manual tool-use loop in `HelpdeskAgent.ask()`, using the Claude Messages API:

1. Check topics: "talk to a human" is answered by a fixed topic, with no model call.
2. Check content: an input that tries to override instructions is blocked.
3. Replace personal data with tokens (`E-48213` becomes `<EMPLOYEE_ID_1>`).
4. Send the conversation and the tool list to the model.
5. If the model asks for a tool (`stop_reason == "tool_use"`), run it in **our** code. If the tool needs approval, ask a person first.
6. Send the result back as a `tool_result` and go to step 4.
7. When the model answers with text, return it.

Every tool call is logged in `state.audit`. Tools are defined with `strict: true`, so the model's inputs always match the schema.

We wrote the loop ourselves instead of using a ready-made runner because we need step 5's approval gate in the middle. Copilot Studio gives you the same control with tool settings that ask the user to confirm before an action runs.

## 5. Autonomy needs limits

| Level | The agent may | Example | Control |
|---|---|---|---|
| 0. Answer | Only read and answer | Policy questions | Grounding rules (stage 1) |
| 1. Act, reversible | Take safe actions on its own | Look up a ticket, raise a ticket | Logging |
| 2. Act with approval | Propose an action a person confirms | Unlock an account | Approval gate |
| 3. Act alone, high impact | Change systems without a person | Delete users, change firewall rules | Usually: do not build this |

Our `unlock_account` tool is level 2. Run the demo with `--approve no` and the agent explains that the unlock was declined and offers a ticket instead.

## 6. Security for agents

1. **Least privilege.** Give the agent tools that do one narrow thing. `unlock_account` cannot reset a password or touch admin accounts.
2. **The model never holds secrets.** Personal data is tokenized; the tool turns the token back into the real ID *inside our code*, after approval.
3. **Assume prompt injection.** Text from users, documents, emails and web pages can carry instructions. The input filter catches obvious attempts; the approval gate catches the rest. Stage 4 tests both.
4. **Identity.** In production the agent acts with the user's identity or a scoped service identity, and every action is audited.
5. **Content moderation.** Copilot Studio has moderation settings for generative answers; in code, you filter inputs and outputs.

## 7. Copilot Studio and code: when to use which

| Choose Copilot Studio when | Choose code (Claude API) when |
|---|---|
| Users live in Teams and Microsoft 365 | The agent runs inside your own product or pipeline |
| Makers, not developers, will own it | You need full control of the loop, tests and deployment |
| Knowledge is in SharePoint, Dataverse or websites | You need custom retrieval, evaluation or model choice |
| You want Power Platform governance and DLP policies | You need to run it in CI and evaluate every change |

Most organizations use both. The skills transfer: instructions, knowledge, tools, topics, approvals and testing.

## 8. Key terms

| Term | Meaning |
|---|---|
| Agent | A model in a loop that chooses tools to reach a goal |
| Tool (action) | A function the agent can call, with a name, description and input schema |
| Orchestration | How the next step is chosen: by trigger phrases, by the model, or both |
| Topic | A fixed, authored conversation path |
| Trigger phrase | Example words that start a topic |
| Entity | A typed value extracted from the user's words (a date, an office, an ID) |
| Human in the loop | A person approves an action before it runs |

## 9. Check your understanding

1. Name the five building blocks of an agent and one example of each from the demo.
2. Why does "talk to a human" use a fixed topic instead of the model?
3. The model asks to unlock `<EMPLOYEE_ID_1>`. Where does the real ID come from, and who sees it?
4. Which autonomy level is "raise a ticket", and why is it safe without approval?

Answers are in the [trainer guide](../trainer-guide.md#stage-3-quiz-answers).
