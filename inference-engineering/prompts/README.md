# Prompts

Reusable prompt text for the module. Lesson 8 explains when each one helps.

| File | What it does |
|---|---|
| [`ste-system-prompt.txt`](ste-system-prompt.txt) | A style rule: write at about 80% adherence to ASD-STE100 (Simplified Technical English). Short sentences, one idea each, active voice, simple tenses and words, no filler, steps as lists. |

## How to use the STE rule

1. **Put it in the system prompt, once.** Keep the text byte-stable, so it stays in the prompt cache. Do not add or remove it per call.
2. **Put it above the cache breakpoint.** On the Claude API, the rule is then a cache read on every later call (0.05× the input price on Claude Opus 5.5 and Sonnet 5.5). It is about 300 tokens, which is below the minimum cacheable prefix on its own, so it caches as part of a longer system prompt.
3. **Apply it to prose only.** If the model starts to shorten code, JSON or tool calls, add one line: "Do not apply these rules to code, JSON, tool calls or quoted text."
4. **Measure before and after.** Compare output tokens and task quality on your own eval set. Lab 8 shows how a shorter answer can lose the facts that matter.

The rule does not shorten thinking tokens. Use the `effort` setting for that.
