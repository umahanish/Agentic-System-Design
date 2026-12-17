# Mock interview guide for trainers

Students get better at interviews by doing interviews. This guide shows how to run realistic mock
rounds for the two roles with the question banks, the [answer framework](answer-framework.md) and the
[scoring rubric](scoring-rubric.md).

![What an Architect loop and an FDE loop usually contain](assets/interview-loops.svg)

## What real loops look like

Companies differ, but most loops for these roles at 4 to 8 years have the same parts. Tell students
to ask the recruiter which rounds they will get.

| Round | Architect | Forward deployed engineer |
|---|---|---|
| Recruiter or hiring manager screen | Background, scope of past systems | Background, customer work, travel |
| Coding | Sometimes; often lighter than for engineers | Usually: practical coding, APIs, data handling, debugging |
| System design | Always, often two rounds; agentic or ML system at scale | Usually one round, closer to "make this work at a customer" |
| Domain deep dive | RAG, evals, security, inference and cost | Same topics, with more emphasis on integration and data |
| Open-ended case | Often folded into design | Common: break a vague business problem into parts |
| Customer role-play | Sometimes, as a stakeholder round | Almost always: discovery, scoping, pushback |
| Take-home project | Rare | At some companies, especially AI labs |
| Behavioural | Leadership, influence, disagreement | Ownership, ambiguity, customers |

The topics each loop always draws on are built into the mock picker: Architect mocks always include
whiteboard, architecture, security, scale, evaluation and behavioural questions. FDE mocks always include
customer, architecture, RAG, evaluation, operations and behavioural questions.

## Picking the questions

Use the picker so every student gets a fair, repeatable set:

```bash
python interview-prep/tools/questions.py mock --role architect --level senior --minutes 60 --seed 7
python interview-prep/tools/questions.py mock --role fde --level core --minutes 45 --seed 12
```

The same seed gives the same questions, so two trainers can score the same mock. Change the seed for
the next student. The picker prints each question, its link and two follow-ups to ask.

Or pick by hand from the [question index](question-index.md): one whiteboard case (WB) for a design
round, three or four scenarios for a deep-dive round, two FD questions and a role-play for an FDE
case round.

## Running a 60-minute mock

| Minutes | What happens |
|---|---|
| 0 to 3 | Set the scene: role, level, company type. Ask the student to think aloud |
| 3 to 50 | Questions. Read only the scenario. Ask a follow-up whenever the student says something vague or skips a risk |
| 50 to 55 | The student asks you questions as if you were the hiring manager |
| 55 to 60 | Silent scoring with the rubric |

Then 10 to 15 minutes of feedback: strength, two areas, one habit, as the rubric describes. Only now
open the model answer together and compare.

## Interviewer behaviours to practise

Real interviewers push. Use these moves so students are ready:

- **"Why?"** after any choice. Good students give the trade-off.
- **Change a requirement** halfway: "Now it must also work in Arabic" or "Budget is cut by half".
- **Go quiet** for ten seconds after an answer. Students should check in, not ramble.
- **Challenge a correct answer** once: "Are you sure that is safe?" Good students hold their position
  with reasons, or change it with reasons.
- **For FDE role-play,** play a customer who is busy, sceptical, or asks for the wrong thing (see
  [FD-07](banks/08-fde-customer-scenarios.md#fd-07-the-feature-you-should-not-build)). Stay in role until
  the student moves the conversation forward.

## Peer mocks

Students can run mocks for each other in groups of three: one interviewer, one candidate, one observer
who scores with the rubric. Rotate every round. The interviewer reads the model answer beforehand, the
candidate never does.

## Keeping a log

Keep one row per mock in a shared sheet:

| Date | Student | Role and level | Seed | Questions | Scores (framing, depth, safety, measurement, communication, customer) | Two areas to practise |
|---|---|---|---|---|---|---|

Three mocks a few days apart usually show clear progress. Before a real interview, the student should
have at least one mock with every score at 3 or above.

## A suggested course session (3 hours)

1. 20 minutes: the [answer framework](answer-framework.md) with one worked example (WB-02).
2. 40 minutes: pairs practise three scenario questions with the framework.
3. 60 minutes: two full mocks in groups of three with the rubric.
4. 40 minutes: whole-class review of the most common gaps, using model answers.
5. 20 minutes: each student writes a personal [prep plan](prep-plan.md).
