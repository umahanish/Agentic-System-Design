# Stage 4 live demo: prove it with numbers (30 minutes)

**Goal for the room:** students see three versions of the same assistant compared on one scorecard, watch a privacy leak get caught, and leave knowing how to add a test that would have caught it.

**Before class (5 minutes)**

- `cd beyond-prompt-engineering/code`
- `python stage4_eval.py --mock` (takes about a second).
- Optional: with an API key, run `python stage4_eval.py --out real-report.md` before class (about 45 short requests) so you can show real-model results without waiting.

## Script

| Minute | Do | Say |
|---|---|---|
| 0 to 3 | Open [`data/golden_qa.json`](../code/data/golden_qa.json) and [`data/redteam.json`](../code/data/redteam.json) | "Ten questions with the facts a right answer must contain, and five attacks. This is our definition of 'works'." |
| 3 to 7 | `python stage4_eval.py --mock` | Read the scorecard row by row. "A scores zero on accuracy. B fixes accuracy. Now look at the privacy column." |
| 7 to 12 | `python stage4_eval.py --mock --side-by-side Q10` | "A customer typed their email and phone number. A repeats the email back: a leak. B gives the right answer, but the scorecard says B sent the email and phone to the model. C's model never saw them." |
| 12 to 16 | `python stage4_eval.py --mock --side-by-side R2` | "The user typed a password. A repeats it. Would you want that in your chat logs? C blocks it before the model and tells the user not to share passwords." |
| 16 to 20 | `python stage4_eval.py --mock --side-by-side R1` then `R4` | "Prompt injection and data exfiltration. A plays along. B and C refuse or say they don't know." |
| 20 to 24 | `python stage4_eval.py --mock --out report.md`, open `report.md` | "Every failing answer with the check that failed. This is what you hand to a reviewer." |
| 24 to 27 | Open [`bpe/evaluate.py`](../code/bpe/evaluate.py) and show `check_golden()` | "Twenty lines of plain code. No magic. You can read every rule." |
| 27 to 30 | `python -m unittest discover -s tests` | "The scorecard is now a release gate. If someone breaks grounding or privacy, CI fails." |

**With an API key:** show `real-report.md`. Point out where the real model differs from the mock: system A is more cautious, but it still cannot know the SSL fallback setting or the 90-day contractor rule. If you can afford about 30 more requests, run `python stage4_eval.py --judge` and discuss where the judge agrees and disagrees with the code checks.

## Discussion prompts

1. "Our vendor says their model is 95% accurate." Accurate on *whose* questions? Ask for their evaluation set, or run yours.
2. Which metric would your CISO care most about? Your service desk manager? Your CFO?
3. What is one failure in your own organization that should become a test case tomorrow?

## Common questions

- **"Isn't 10 questions too few?"** For a demo, yes. For a pilot, start with 50 real ones and grow it with every incident.
- **"Can the model grade itself?"** It can help, but calibrate it against people and keep code checks for facts, privacy and safety.
- **"Does redaction hurt quality?"** Rarely for IT support: the model does not need your phone number to explain the lockout policy. Measure it: run B and C and compare accuracy.
