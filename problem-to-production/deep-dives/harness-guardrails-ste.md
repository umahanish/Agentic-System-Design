# Deep dive: harness engineering, guardrails and STE-style prompts

> Used in stages 3, 5 and 7. The model is one part of an agent. The **harness** is the rest: the loop, the
> tools, the limits, the state and the checks. Most production failures are harness failures, and most
> fixes are harness fixes. For the full course, see [Agent Harness Engineering](../../agent-harness-engineering/README.md).

## 1. What the harness owns

| Part | Questions it answers | Brightly Bank |
|---|---|---|
| Loop | When does a turn end? What if the model never stops calling tools? | At most 8 model calls a turn (`MAX_LLM_CALLS_PER_TURN` in the demo) |
| Tools | Which tools exist for this agent, with which descriptions and schemas? | Each sub-agent sees only its own tools |
| Context | What goes into each call: history, retrieved data, tool results? How is it trimmed? | Last turns plus a summary; tool results sized down |
| State | What survives between turns and sessions, and where? | Session store with a time limit; no card numbers stored |
| Limits | Tokens, cost, time, retries | A session budget (`SESSION_BUDGET_CENTS`), timeouts on every call |
| Errors | What happens on a tool error, a model error, bad output? | Retry 429 and 5xx with backoff; validate output; degrade |
| Observability | Can you replay what happened and why? | A trace per turn, redacted |
| Human hand-off | When and how does a person take over? | Approval queue; "talk to a person" always works |

## 2. Guardrails in layers

No single check is enough. Put a check at each layer, and make the **last** layer the strongest, because
it is the one an attacker reaches only after getting past the others.

```mermaid
flowchart LR
    IN["Input<br/>size limits, injection signs,<br/>PII detection"] --> CTX["Context<br/>mark untrusted content,<br/>least data"]
    CTX --> MODEL[Model]
    MODEL --> OUT["Output<br/>schema validation,<br/>policy and tone checks"]
    OUT --> ACT["Action<br/>tool gateway: identity,<br/>scope, limits, step-up"]
    ACT --> RUN["Runtime<br/>budgets, rate limits,<br/>anomaly alerts, kill switch"]
```

| Layer | Strong at | Weak at |
|---|---|---|
| Input screens (patterns, classifiers) | Cheap signals, obvious attacks, logging | Anything new or paraphrased |
| Marking untrusted content | Helping the model tell data from instructions | Guarantees: the model can still be persuaded |
| Output checks | Format, banned content, leaked identifiers | Subtle wrong answers |
| Tool gateway | Hard limits that no prompt can change | Only covers actions, not words |
| Runtime limits | Stopping loops, cost runaways, floods | Single bad answers |

Every guardrail has a test in the eval suite: a case it must catch and a case it must let through. A
guardrail that blocks good customers is a defect too.

## 3. Writing prompts in a controlled style (STE)

ASD-STE100 Simplified Technical English is a controlled language from aerospace maintenance manuals.
Issue 9 is the current issue, free from the [ASD-STE100 site](https://www.asd-ste100.org/). We use its ideas
(not a certified application of the standard) for two things:

1. **System prompts and tool descriptions** that people can review like code: one instruction per
   sentence, active voice, one word for one meaning. A reviewer can find the rule that caused a behaviour.
2. **Answers to customers** that are short, clear and easy to translate. Shorter answers are also cheaper
   and faster (see [tokenomics](tokenomics-and-inference.md)).

The repo's style rule, [`ste-system-prompt.txt`](../../inference-engineering/prompts/ste-system-prompt.txt),
asks for about 80% adherence: procedural sentences of 20 words or fewer, descriptive sentences of 25 or
fewer, one idea per sentence, active voice, simple tenses, consistent words, no filler, lists for steps.

Before and after, for a tool description:

> **Before:** This tool can be utilised in order to facilitate the initiation of a funds transfer, which
> should only be done if it has been confirmed that the customer actually intends to proceed.
>
> **After:** Use this tool to start a transfer. Use it only after the customer confirms the amount and the
> payee. The tool does not send money. The customer confirms with a one-time code.

The second version is shorter, has one idea per sentence, and states the safety rule in a way you can
test. Note the last two sentences: they describe what the **gateway** enforces. The prompt explains the
control; it is not the control.

Runbooks (stage 7) use the same style for the same reason: the reader is tired and in a hurry.

## 4. Prompts are code

- Prompts and tool descriptions live in the repository, have versions, and go through review.
- Each prompt version is part of the release version (stage 8) and runs through the eval gate.
- Keep the stable part (instructions, tool list) first and the changing part (the user's message, the
  date) last, so prompt caching works.
- Never put a secret, a limit or a permission only in a prompt.

## 5. Mapping to the OWASP lists

| Risk | Harness or guardrail control |
|---|---|
| LLM01 Prompt Injection / ASI01 Agent Goal Hijack | Layers above; the gateway as the last layer |
| LLM02 Sensitive Information Disclosure | PII detection, redaction before logs, routing card data to the self-hosted model |
| LLM05 Improper Output Handling | Schema validation; never run model output as code or SQL |
| LLM06 Excessive Agency / ASI02 Tool Misuse | Narrow tools, scopes, limits, approval |
| LLM10 Unbounded Consumption | Calls per turn, session budgets, rate limits per customer |
| ASI06 Memory and Context Poisoning | Treat stored memory and retrieved documents as untrusted; validate before saving |
| ASI09 Human-Agent Trust Exploitation | Clear "you are talking to an AI", confirmations that show the real amount and payee |

## Check yourself

1. Rewrite this instruction in STE style: "It is important that the assistant should never be providing
   any information regarding account balances unless the user has been successfully authenticated."
2. Why is the tool gateway the strongest guardrail layer?
3. Which harness limit would have stopped the stage 2 retry-loop drill?
