# Trainer guide

For a trainer teaching IT professionals who build with LLMs. No API keys, no installs: the lab runs on any
laptop with Python 3.10 or newer, in about a tenth of a second.

## Before the session

1. Run the pre-flight from the repository root: `python3 llm-to-graph/run_all_checks.py`. Every line should
   say `PASS`.
2. Open the [visual guide](visual-guide.md) in a browser. The pictures animate on GitHub and in any browser.
3. Read [section 1 of the lesson](lesson.md#1-where-this-framing-comes-from-and-what-karpathy-actually-said)
   twice. Learners will have seen the viral posts; be ready to say plainly what the talk does and doesn't
   contain.
4. Check the prices in [sources.md](sources.md) if the date is well past December 14, 2026.

## Timing (about 3 hours)

| Time | Block | Material | Notes |
|---|---|---|---|
| 0:00 | Opening: "Delete everything, keep Graph" | Lesson section 1 | Show the viral line, then the real quote: "delete all the RNN, just keep attention". Ask the room what changed |
| 0:15 | The ladder | Lesson sections 2 and 3, the ladder picture | One rung at a time. For each, ask "what does this add, and what can now go wrong?" |
| 0:55 | Lab steps 1 and 2 | [Lab guide](labs/README.md) | Pairs. Ask each pair to explain the 6% unsafe for the agent before moving on |
| 1:25 | Break | | |
| 1:35 | Tradeoffs | Lesson section 4, the tradeoffs picture | Put cost, p95 and repeatable path on the board, side by side |
| 1:55 | Lab steps 3 to 5 | Lab guide | Let each pair set their own `--bar` and `--p95` and defend the result |
| 2:25 | Not a staircase | Lesson sections 5 and 6 | Run `--better-model` live: the prompt stays below 70% |
| 2:40 | Exercises and quiz | [quiz.md](quiz.md), `labs/check.py` | `choose_stage` makes a good closing discussion |
| 3:00 | End | | |

For a 90-minute slot: sections 1, 2 and 4 of the lesson, lab steps 1, 4 and 5, and questions 1, 5, 9 and 11
from the quiz.

## Teaching moments

- **The LLM row reads 0% correct.** That is not because the model is weak: it never sees your knowledge
  base or the account. Ask "what would you have to give it?" and you have rung 2 and rung 3.
- **The prompt stops at about 63%.** Run `--step 4 --ticket T01`. The right action depends on whether the
  account is locked, and no prompt contains that. Some gaps are architecture, not intelligence.
- **The agent is the first rung that can be unsafe.** It can act, so it can act wrongly. Ask who approved
  the laptop order.
- **The loop wins on correctness and loses on p95.** 29 seconds at p95 is fine for an email triage queue and
  unacceptable for a chat window. The bar decides, not the ladder.
- **The graph is cheap and repeatable but rigid.** T15 (a software install) has no edge, so a person gets
  it. Run `--teach-graph-software` to show that adding an edge is cheap, but someone has to notice first.
- **Human minutes are a cost.** The graph is safe partly because people do the hard part. Put that column
  next to the dollars.

## Myths to expect

| Myth | What to say |
|---|---|
| "Karpathy said delete everything, keep Graph" | He said the 2017 paper's idea was to delete the RNN and keep attention. The ladder comes from posts and re-edited videos, not the talk |
| "The percentages show how capable each level is" | They are a teaching device with no measurement behind them. The lab's own numbers come from a mock model with stated assumptions |
| "Higher is always better" | Step 3 of the lab: for triage alone, a good prompt is 93% correct at a quarter of the agent's cost |
| "A graph replaces agents" | A graph can have an agent or a loop inside one node. They combine |
| "Graph means multi-agent with memory" | That is how the viral summaries define it. Agents, evaluators and memory can all be nodes in a graph, but memory across sessions brings its own costs: stale or poisoned entries, privacy duties and runs that are harder to repeat |
| "A better model fixes it" | `--better-model` halves every error. The prompt still can't read account data |

## Likely questions

**Is a graph the same as LangGraph?** LangGraph is one library for building graphs. You can draw the same
graph in plain Python, as the lab does. Inference Engineering
[lab 10](../inference-engineering/labs/lab10/README.md) builds one in both.

**Where do Anthropic's "workflows" fit?** A workflow is a graph: the steps are fixed in code. Anthropic's
agents are rung 3, and its evaluator-optimizer pattern is rung 4.

**Can the numbers be trusted?** They are modelled, not measured: see "What is modelled, not measured" in
[sources.md](sources.md). Use them to compare designs in the room, then measure your own task before you
choose.

**What about multi-agent systems?** Several agents are still rung 3 or 4 per agent; the edges between them
are a graph. Ask which edges the model chooses and which the code fixes.
