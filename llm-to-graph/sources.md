# Sources

Checked on **December 15, 2026** unless a row says otherwise.

| Fact | Where it came from |
|---|---|
| Karpathy's Stanford talk: CS25 V2 guest lecture "Introduction to Transformers", given January 10, 2023 | [CS25 recordings page](https://web.stanford.edu/class/cs25/recordings) and the [Stanford Online video](https://www.youtube.com/watch?v=XfpMkf4rD6E) |
| What the talk says: GPTs as a general-purpose computer running natural-language programs, "Software 3.0", context as working memory with a scratchpad, attention as message passing on directed graphs, "delete all the RNN, just keep attention" | A transcript of a re-upload of the same lecture, read against the Stanford Online video's chapter list. Quotes are short and may differ from the audio by a word |
| The five-step ladder (10% LLM, 30% Prompt, 50% Agent, 70% Loop, 100% Graph) and "Delete everything, keep Graph" | Posts on X and re-edited YouTube compilations of Karpathy's talks, shared by the repository owner. No primary source was found. Some posts describe the source as a 2026 Stanford lecture or a 2-hour session; no such recording was found |
| "The simplest solution possible", "agentic systems often trade latency and cost for better task performance", workflows as "predefined code paths", agents that "dynamically direct their own processes" | Anthropic, [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents), December 19, 2024 |
| Claude Sonnet 5.5 prices used by the lab ($2 input, $10 output per million tokens) | Same as `inference-engineering/labs/infer/costs.py`, checked against the [Claude pricing page](https://platform.claude.com/docs/en/about-claude/pricing) on **December 14, 2026**. A unit test keeps the two in step |
| `StateGraph`, nodes, edges and conditional edges | [LangGraph documentation](https://langchain-ai.github.io/langgraph/), as used in Inference Engineering lab 10 |

## What is modelled, not measured

Every number in the lesson and the pictures comes from the lab in `labs/ladder/`, not from a real model:

- **Error rates** are assumptions, listed in `ERR` at the top of `labs/ladder/stages.py`. They were chosen to
  show each rung's typical failure (no data at rung 1 and 2, wandering and skipped approvals at rung 3, a
  checker that misses some errors at rung 4, missing edges at rung 5).
- **Latency** uses a fixed call overhead, prefill and decode speed per token, and a tool time, set in
  `labs/ladder/model.py`.
- **Tokens** are estimates per prompt part (instructions, examples, documents, tool schemas, growth per
  agent step), set in `labs/ladder/stages.py`.
- **Human minutes** assume 6 minutes per hand-off or approval.

Change any of them and rerun the lab to see which conclusions hold. Before choosing a design for a real
system, run each candidate on a sample of your own tasks and measure.

## The tickets and accounts

The 15 tickets, six accounts and six knowledge-base articles in `labs/ladder/world.py` are made up for this
lesson. They describe no real organization or person.
