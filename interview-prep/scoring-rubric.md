# Scoring rubric for trainers and mock interviewers

Score every answer on the same five dimensions so that students can compare rounds and see progress.
Each dimension is scored 1 to 4. Write one sentence of evidence for every score: "asked about actions and
regulation before designing" is evidence; "good" is not.

![Five dimensions scored 1 to 4](assets/scoring-rubric.svg)

## The five dimensions

| Dimension | 1: Not yet | 2: Developing | 3: Hire at Core (4 to 6 years) | 4: Hire at Senior (6 to 8 years) |
|---|---|---|---|---|
| **Problem framing** | Starts building at once | Asks generic questions | Asks questions that change the design, states assumptions | Finds the real business goal and the hidden constraint |
| **Technical depth** | Names tools, cannot explain them | Explains the main parts | Designs the hard parts correctly with numbers | Compares alternatives and knows where each one breaks |
| **Safety and risk** | Not mentioned | Mentions guardrails in general | Puts limits in code, covers injection, identity and failures | Designs for misuse, audit and regulation from the start |
| **Measurement** | None | "We will monitor it" | Offline evals, online metrics and SLOs | Ties metrics to business value and release gates |
| **Communication** | Hard to follow | Clear but one-way | Structured, checks in, handles follow-ups calmly | Leads the conversation, adapts to the audience |

For **FDE** rounds, add a sixth dimension:

| Dimension | 1: Not yet | 2: Developing | 3: Hire at Core | 4: Hire at Senior |
|---|---|---|---|---|
| **Customer handling** | Agrees to everything or argues | Polite but passive | Finds the need behind the request, says no with options | Builds trust under pressure and moves the decision forward |

## Turning scores into a decision

| Average across dimensions | Recommendation |
|---|---|
| 3.5 or higher, no score below 3 | Strong hire at Senior |
| 3.0 or higher, no score below 2 | Hire at Core; Senior if framing and safety are 4 |
| 2.5 to 2.9 | Not yet: give two focused areas to practise |
| Below 2.5 | Not yet: return to the modules before the next mock |

A score of **1 on safety and risk** is a "not yet" at any average for roles where the agent takes actions.
Interviewers at companies that ship agents treat this as a red flag.

## Writing feedback the student can use

1. **One strength with evidence:** "You turned 1 million requests a day into 69 a second at peak without
   being asked."
2. **Two things to practise, each linked to a question:** "Practise identity for agents: try
   [SG-02](banks/04-security-and-guardrails.md) and [AR-05](banks/01-agent-architecture.md) next."
3. **One habit to change in the next round:** "Ask your three clarifying questions before drawing."

Keep scores in the [mock interview log](mock-interview-guide.md#keeping-a-log) so progress is visible
over several weeks.
