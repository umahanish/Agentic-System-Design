# Stage 1: Context Engineering

> **Roadmap card:** Tool: Gemini Notebook (formerly NotebookLM). Start with: Microsoft AB-730.
> **Session length:** 3 hours. **Files:** this lesson, [demo session](demo-session.md), [lab](lab.md), [cert prep](cert-prep.md), [visual guide](visual-guide.md), code in [`../code/stage1_context.py`](../code/stage1_context.py).

![Context assembly: the model only knows what you put in the window](../assets/context-assembly.svg)

## 1. The idea in one sentence

A prompt is one message. **Context** is everything the model sees when it answers: instructions, the user's question, retrieved documents, memory of earlier turns, tool results and examples. Context engineering is the job of choosing, ordering and trimming all of that so the model has exactly what it needs, and nothing that misleads it.

IT professionals already know this pattern. A good incident ticket is not "server broken". It is the error, the logs, what changed, the runbook and the owner. Context engineering is writing that ticket for the model, automatically, every time.

## 2. Why prompt engineering stops being enough

| Symptom in production | Prompt-only cause | Context fix |
|---|---|---|
| Plausible but wrong policy answers ("contractors get 6 months") | The model only has general knowledge | Retrieve the company policy and tell the model to answer only from it |
| No way to check an answer | Nothing to cite | Put source names in the context and require citations like `[vpn-access.md]` |
| Confident answers to questions nobody documented | No permission to say "I don't know" | An explicit "I don't know" rule plus a test that checks it |
| Follow-up questions lose the thread ("and how long does *my* access last?") | No memory | Session memory: remembered facts plus recent turns |
| Costs and latency creep up | Everything is pasted in "just in case" | A token budget that drops low-priority sections first |
| Personal data in prompts and logs | Raw user text sent as-is | Redact before the model (stage 4 goes deeper) |

## 3. The six parts of a context window

Think of the context window as a fixed-size desk. Every part competes for space.

| Part | What it holds | Priority in our demo | Rule of thumb |
|---|---|---|---|
| Instructions (system prompt) | Role, rules, output format, refusal and "I don't know" rules | Never dropped | Short, specific, stable (stable text can be cached and costs less) |
| Retrieved knowledge | The few passages that answer this question, with source names | High, best match first | Retrieve 3 to 5 chunks, not whole documents |
| User facts (memory) | Durable facts: role, site, device | High | Store facts, not transcripts |
| Conversation summary | What happened earlier, in a few lines | Medium | Summarize old turns instead of keeping them |
| Recent turns | The last few messages, word for word | Medium | Keep the last 2 to 4 turns |
| The question | What the user asked now | Never dropped | Put it last, clearly marked |

Our code tags each part with a priority and drops the lowest ones when the budget is exceeded. Run `python stage1_context.py --mock --demo --show-context --budget 250` and watch the report under each round: the lowest-ranked documents and the recent-turns history are dropped, while the instructions, the remembered facts and the question stay.

## 4. Retrieval: getting the right knowledge in

The demo uses **BM25**, the keyword ranking used by most search engines, over six fictional IT policies in [`code/data/kb/`](../code/data/kb/). It is small enough to read in ten minutes ([`bpe/kb.py`](../code/bpe/kb.py)) and good enough to show every idea:

1. **Chunking.** One chunk per bullet or table row. Small chunks mean the model gets the exact rule, not a whole page.
2. **Title prefix.** Each chunk is indexed with its document title, so "VPN" in the title helps a bullet that never says "VPN".
3. **Light stemming.** "contractors" matches "contractor", "locked" matches "locks".
4. **Query rewriting.** Remembered facts are added to the search query. "How long does my access last?" plus the fact "contractor" finds the 90-day rule.
5. **A minimum score.** Weak matches are thrown away, so an unrelated question retrieves nothing and the model says "I don't know".

Production systems usually add **embeddings** (semantic search) and combine them with BM25 (hybrid search), then **re-rank** the top results. The context-engineering decisions stay the same: what to retrieve, how much, in what order, and how to label it.

## 5. Grounding rules that actually work

The instructions in [`bpe/context.py`](../code/bpe/context.py) are four lines:

```text
1. Answer only from the documents in <documents>. If they do not contain the answer, say "I don't know" and suggest contacting the service desk.
2. Cite the source file after each fact, like [vpn-access.md].
3. Never ask for, repeat or store passwords, card numbers or other secrets.
4. Keep answers under 80 words, in plain language, with steps when the user must act.
```

Each rule is **testable**. Stage 4 turns every rule into an automatic check. That is the difference between a nice prompt and an engineered system.

Structure matters too: documents go inside `<document source="...">` tags, the question inside `<question>` tags. Clear boundaries make it harder for text inside a document to pass itself off as an instruction (indirect prompt injection).

## 6. Memory: what to keep between turns

| Memory type | Example | Where it lives in the demo |
|---|---|---|
| Facts | role = contractor, location = remote | `SessionMemory.facts`, extracted by simple rules |
| Recent turns | the last 4 messages | `SessionMemory.recent()` |
| Summary | "Earlier: asked about VPN error 809" | `SessionMemory.summary()` |

Rules for students: keep facts small and explicit, let the user see and correct them, never store secrets, and expire what is no longer true.

## 7. Where Gemini Notebook fits

**Gemini Notebook** (Google renamed NotebookLM in July 2026; the address notebooklm.google still works) is context engineering with a user interface. You choose the sources, it answers only from them and shows citations you can click. It is the fastest way to let non-developers *feel* grounding before they see code.

In class: load the same six policy files into a notebook, ask the same questions as the Python demo, and compare. Then ask the cafeteria question and see how a source-grounded tool behaves. The [demo session](demo-session.md) has the click-by-click steps.

## 8. Where Microsoft 365 Copilot (AB-730) fits

AB-730 (AI Business Professional) tests the same habits inside Microsoft 365 Copilot: choose the right resources to reference in a prompt, check citations, use memory and instructions, organize work in Notebooks, and recognize inaccuracies, prompt injection and over-reliance. See the [cert prep page](cert-prep.md) for the official outline mapped to this lesson.

## 9. Key terms

| Term | Meaning |
|---|---|
| Context window | Everything the model reads for one answer, measured in tokens |
| Grounding | Making the answer depend on supplied sources instead of general knowledge |
| RAG | Retrieval-augmented generation: search first, then answer from what was found |
| Chunk | A small piece of a document stored for retrieval |
| Token budget | The maximum context size you allow, for cost and quality |
| Hallucination | A fluent answer that is not supported by any source |
| Indirect prompt injection | Instructions hidden inside a document or web page the model reads |

## 10. Check your understanding

1. Name the six parts of a context window and the one you would drop first under a tight budget.
2. Why does "cite the source" make an answer safer even if the model is already accurate?
3. A user asks a follow-up that only makes sense with an earlier fact. Which two mechanisms in the demo make it work?
4. Give one reason a 200-page PDF pasted into the prompt is worse than five retrieved chunks.

Answers are in the [trainer guide](../trainer-guide.md#stage-1-quiz-answers).
