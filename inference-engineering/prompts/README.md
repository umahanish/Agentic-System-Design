# Prompts

Reusable prompt text for the module. Lesson 8 explains when each one helps; lab 10 uses both, and adds an audit checklist.

| File | What it does |
|---|---|
| [`ste-system-prompt.txt`](ste-system-prompt.txt) | A style rule: write at about 80% adherence to ASD-STE100 (Simplified Technical English). Short sentences, one idea each, active voice, simple tenses and words, no filler, steps as lists. |
| [`clinical-ste-addendum.txt`](clinical-ste-addendum.txt) | Rules added after the STE rule for clinical text in lab 10: keep protected terms and numbers exactly, add no facts, keep the meaning (for example, efficacy is not effectiveness), a clinical word list, how to use linter feedback, and plain-text output. Together with the STE rule it is about 900 tokens, long enough to cache. Sample teaching text, not reviewed for clinical use. |
| [`clinical-audit-checklist.txt`](clinical-audit-checklist.txt) | The system prompt for lab 10's audit node: compare a rewrite with its source and check ten kinds of meaning, from dose and timing to rights and no new facts, then answer pass or fail with findings. About 800 tokens, so it caches. Teaching material, not an FDA or EMA standard operating procedure. |

## How to use the STE rule

1. **Put it in the system prompt, once.** Keep the text byte-stable, so it stays in the prompt cache. Do not add or remove it per call.
2. **Put it above the cache breakpoint.** On the Claude API, the rule is then a cache read on every later call (0.05× the input price on Claude Opus 5.5 and Sonnet 5.5). It is about 300 tokens, which is below the minimum cacheable prefix on its own, so it caches as part of a longer system prompt.
3. **Apply it to prose only.** If the model starts to shorten code, JSON or tool calls, add one line: "Do not apply these rules to code, JSON, tool calls or quoted text."
4. **Measure before and after.** Compare output tokens and task quality on your own eval set. Lab 8 shows how a shorter answer can lose the facts that matter.

The rule does not shorten thinking tokens. Use the `effort` setting for that.
