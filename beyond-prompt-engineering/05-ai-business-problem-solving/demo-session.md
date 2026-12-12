# Stage 5 live demo: from pilot to business case (30 minutes)

**Goal for the room:** students watch a vague idea ("use AI on the service desk") become a scored use case, a three-scenario ROI and a one-page business case, and see which assumptions actually decide the answer.

**Before class (5 minutes)**

- `cd beyond-prompt-engineering/code`
- `python stage5_roi.py` (instant, no API key, no model calls).
- Have [`data/roi_inputs.json`](../code/data/roi_inputs.json) and the [business case template](business-case-template.md) open in tabs.

## Script

| Minute | Do | Say |
|---|---|---|
| 0 to 4 | Show the use-case scoring table in the [lesson](README.md#3-pick-the-right-first-use-case). Ask the room to score one more idea of their own. | "We do not start with a tool. We start with the process that hurts most, and we score ideas before we build any of them." |
| 4 to 8 | Open `data/roi_inputs.json` and read the baseline lines aloud | "6,000 tickets, 18 minutes each, $45 an hour. Every number here should come from a system or from finance, not from a vendor slide." |
| 8 to 12 | `python stage5_roi.py` | "Three scenarios, not one number. Expected case: payback in month 6, three-year NPV about $680,000. Conservative still pays back in a year." |
| 12 to 16 | Point at the sensitivity table | "Which line matters least? The model's price. Which matter most? Handling time, hourly cost and volume. That tells us where to spend our measurement effort." |
| 16 to 19 | `python stage5_roi.py --set deflection_rate=0.10` | "What if people do not trust self-service? Payback moves to month 8. Still worth it, and now we know why stage 4's evidence matters: trust drives deflection." |
| 19 to 23 | `python stage5_roi.py --set loaded_hourly_cost=22.5` | "Here we assume only half the saved time turns into real money. Expected payback moves to month 11, and the conservative case barely breaks even in three years. This is the honest version to show a CFO." |
| 23 to 26 | `python stage5_roi.py --scenario expected --months` | "Month by month. Adoption ramps from 17% to 100% over six months. Cumulative cash turns positive in month 6." |
| 26 to 30 | `python stage5_roi.py --markdown business-case-numbers.md`, then paste it into the [template](business-case-template.md) | "The numbers section is done. The rest of the page is the problem, the risks with the stage 4 evidence, and what you need from the sponsor." |

## Optional: the same model in a spreadsheet

Many sponsors trust a spreadsheet more than a script. Build the expected scenario live in Excel or Google Sheets with one row per month: adoption `=MIN(1, month/6)`, hours saved, benefit, AI cost, fixed cost, net, cumulative. Your sheet should show payback in month 6. If it does not, compare one month at a time with `--months`.

## Optional: ask Copilot or Claude to challenge the case

Paste the business case into Microsoft 365 Copilot or Claude and ask: "Act as a sceptical CFO. List the five weakest assumptions in this business case and what evidence would convince you." Discuss which objections the stage 4 scorecard already answers.

## Discussion prompts

1. Which number in our inputs would you least trust if a vendor gave it to you?
2. Who in your organization would turn saved hours into real value, and how?
3. If the pilot hits only the conservative case, would you still continue? What would you change first?
