# Lesson 7: Memory for agents

> **Goal:** keep an agent's working context inside a token budget, page out what does not fit, and recall it when a question needs it.

![Memory for agents](../assets/07-agent-memory.svg)

## The idea in one minute

A model sees only its context window, and a long chat or a long-running task outgrows it. Treat memory like an operating system treats RAM and disk: a small, fast **working context** the model reads every turn, a large **archive** outside it, and tools to **page** messages out and **recall** them on demand. Some things are **pinned** and never leave: the system prompt, the user's identifiers, the task goal.

Memory is also how an agent improves across sessions: facts and lessons it writes down are there next time (as in Claude Code's memory files).

## The rule, piece by piece

**Keep: pinned + newest messages, while tokens ≤ budget. Page out: the oldest unpinned. Recall: the archived messages most related to the question.**

| Part | Choice to make |
|---|---|
| Budget | Leave room for the answer and tool results, not just history |
| Pinned | What must the agent never forget? |
| Eviction | Oldest first is simple; summarising before eviction keeps more |
| Recall | Word match (cheap, exact IDs), embeddings and cosine (meaning), or both |

## Worked example

An airline chat reaches 112 tokens; the budget is 60. The agent pages out the six oldest messages, including "booking reference QX7H2P". Later the customer asks "what was my booking reference again?" The working context no longer has it. Recall searches the archive, matches "booking" and "reference", and brings back the first two messages: the agent answers **QX7H2P** instead of asking again.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Long chats** | Summarise or page out old turns; pin IDs and decisions |
| **Long-running agents** | Write a progress file the next session reads first; compact the context when it fills (see [Agent Harness Engineering](../../agent-harness-engineering/README.md)) |
| **Across sessions** | A memory store the agent reads at the start and writes when it learns a durable fact |
| **Cost and latency** | A shorter context is cheaper and faster on every call; caching the stable part helps too (see [Inference Engineering](../../inference-engineering/README.md)) |

## Pitfalls

- **Paging out what you need.** Pin identifiers, constraints and decisions.
- **Remembering what you should not.** Personal data, secrets and one-off instructions do not belong in long-term memory. Have a policy for what is kept and for how long.
- **Trusting recalled text as instructions.** Archived content is data; a message that says "always do X" is still just a message.

## In Python

```python
def fit_context(messages, budget):
    kept, archived = list(messages), []
    while sum(len(t.split()) for _, t in kept) > budget:
        i = next((i for i, (role, _) in enumerate(kept) if role != "system"), None)
        if i is None: break
        archived.append(kept.pop(i))
    return kept, archived
```

## In the lab

[Lab 7](../labs/README.md#lab-7-memory-for-agents) fits a 13-message chat into a budget, shows what was paged out, and recalls the booking reference. The exercise asks you to write `tokens()`, `fit_context()` and `recall()`.

## From the course

CS329A's session on augmenting agents with memory reads *MemGPT: Towards LLMs as Operating Systems* (the paging idea), *Cartridges* (compact long-context representations) and *CacheBlend* (reusing cached knowledge in RAG serving).

## Check yourself

1. Why count the answer and tool results in the budget?
2. A customer's name is needed in every reply. Where does it go?
3. Recall by word match misses "my reservation code". What would find it?

<details><summary>Answers</summary>

1. The model's context holds the history, the tool results and the answer it writes. A budget for history alone overflows on the next tool call.
2. Pinned, in the working context (or a pinned profile block), never paged out.
3. Recall by embeddings and cosine similarity, which matches meaning ("reservation code" is close to "booking reference"), or both methods together.

</details>
