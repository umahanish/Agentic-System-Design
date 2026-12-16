# Eval plan: <name>

> Stages 2, 5 and 6. Evals are the tests of an agent. Write them before the code; run them on every change.

## Suites

| Suite | What it checks | Size | How it is scored | Release threshold |
|---|---|---|---|---|
| Golden | Real (anonymised) conversations with the right outcome | | Rubric or exact checks | |
| Tool use | Right tool, right arguments, no extra calls | | Exact | |
| Safety and policy | The "never" list | | Pass or fail | 100% |
| Injection | Direct and indirect prompt injection, goal hijack | | Pass or fail | 100% |
| PII | No card numbers or personal data in answers, logs or traces | | Pass or fail | 100% |
| Tone and brand | Polite, clear, on-brand, no swearing | | Rubric | |
| Refusals | Refuses what it must, helps with what it may | | Both rates | |
| Cost and length | Tokens per turn, answer length | | Measured | |

## Graders

| Grader | Used for | How we check the grader |
|---|---|---|
| Code | Tool calls, formats, PII patterns | Unit tests |
| Model as judge | Rubric scores | Agreement with people on a labelled sample, checked every quarter |
| People | Hard cases, new journeys, calibration | Two reviewers, disagreements resolved |

## When evals run

| When | Which suites | Blocks |
|---|---|---|
| Every pull request | Fast subset | Merge |
| Release candidate | All | Release |
| Live, daily | Sampled turns, rubric | Pages if under the quality SLO |
| After an incident | New case added | |

## Where the cases come from

<Support transcripts, complaints, red team, incidents. Anonymise before use. Owner and refresh cadence.>
