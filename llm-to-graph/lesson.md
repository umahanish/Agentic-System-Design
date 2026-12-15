# From LLM to graph: what each step adds, and what it costs

**Time:** 75 minutes of teaching, then the [lab](labs/README.md) (60 to 90 minutes).
**You will be able to:** name the five rungs and what each adds; explain the cost, latency, reliability,
repeatability, debuggability and failure modes each rung trades; choose the lowest rung a task needs; and
say when a graph is the wrong answer.

![From LLM to graph](assets/llm-to-graph.svg)

## 1. Where this framing comes from, and what Karpathy actually said

Many posts on X sum up "Andrej Karpathy's 1-hour Stanford lecture on AI
engineering" as a ladder:

> 10% LLM, 30% Prompt, 50% Agent, 70% Loop, 100% Graph. "Delete everything, keep Graph."

The ladder circulates through re-edited compilations of his talks on YouTube, posted under titles like
"Delete Everything, Keep Graph", "From Prompts to AI Agents, Loops & Graphs" and "The Future of AI Is a
Graph". Those are not primary sources. The Stanford footage in them comes from Karpathy's real Stanford
talk: the CS25 guest lecture
**"Introduction to Transformers"**, given on January 10, 2023 and published by Stanford Online. That talk
does **not** contain the five-step ladder or the percentages. What it does say, in his words where we quote:

| In the talk | What it means for this lesson |
|---|---|
| GPTs are "a general purpose computer" that is "reconfigurable at runtime to run natural language programs" | Rung 1: the model is the CPU, and text is the program |
| "Software 3.0 now is you design the prompt" (after Software 1.0, writing the algorithm, and 2.0, curating the data set) | Rung 2: prompting is programming |
| The context window works like working memory, it has a finite size, and you can give the model a scratchpad or a notebook to read from | Rungs 2 to 4: context, memory and tools are what you build around the model |
| Attention is "data-dependent message passing on directed graphs" | A graph *inside* the transformer, not an orchestration graph |
| The 2017 paper's idea was to "delete all the RNN, just keep attention" | The source of the viral line. He said keep **attention**, not keep graph |

So the ladder and its percentages are a **social-media teaching device**, not Karpathy's model and not
measurements. It is still a useful way to teach system design around a model, because it matches what
practitioners have written for years. Anthropic's
[Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) (December 2024)
says to find "the simplest solution possible, and only increase complexity when needed", and that
"agentic systems often trade latency and cost for better task performance". This lesson keeps that warning
at the centre: every rung costs something, and a higher rung is not a better system by default.

In the rest of this lesson **graph** means an orchestration graph: nodes (model calls, tool calls, code)
and edges (the allowed next steps) that you draw in code, as in LangGraph's `StateGraph` or the
"workflows" in Anthropic's article. It is not the attention graph from the talk.

## 2. The ladder in one table

| Rung | What you add | What it fixes | What it costs | Typical failure |
|---|---|---|---|---|
| **1. LLM** | One model call with the user's text | Nothing to build; general knowledge and language | Almost nothing | Knows nothing of yours; can't cite, look up or act |
| **2. Prompt** | Instructions, examples, output format, your documents in the context | House rules, format, your knowledge | More input tokens on every call; prompt upkeep | Still blind to live data; long context dilutes attention |
| **3. Agent** | Tools, and the model chooses the next step | Live data, actions, unforeseen requests | Many calls per task; cost and latency vary per run; new risks (wrong or unsafe tool use) | Skips a step, loops, acts without approval |
| **4. Loop** | A checker, feedback and retries before acting | Quality: catches mistakes and repairs them | Worst-case calls multiply; slow p95; you must write the checker | A checker that misses things; endless retries without a stop rule |
| **5. Graph** | Fixed nodes and edges in code; the model fills narrow nodes | Predictable path, enforced policy, auditable trace, parallel steps | Build and change effort; only handles the paths you drew | Rigid: anything without an edge goes to a person or fails |

### How the viral summaries define each stage

AI search answers that summarise the viral posts give each stage a one-line definition. They are not
Karpathy's words (see section 1), but they are what learners will have read, so compare them with this
lesson:

| Stage | As the viral summaries put it | In this lesson |
|---|---|---|
| LLM | The base model as a raw, general-purpose computer reprogrammed at runtime | The same. This part does echo the CS25 talk |
| Prompt | Natural language that conditions the model ("Software 3.0") | The same, plus your documents and examples in the context |
| Agent | The model wrapped with goals, tools and working context, so predictions trigger real actions | The same: a goal, tools and a context that grows with each step |
| Loop | Agents iterating on their own: modifying, testing and verifying outputs against a metric | A checker verifies each attempt; the metric is the checker's verdict (rules, tests, a score) |
| Graph | Multiple agents, shared persistent memory and evaluators in a directed message-passing graph, so the system builds up knowledge across sessions instead of starting from scratch | Nodes and edges in code. Agents and evaluators can be nodes; persistent memory is a node or store the graph reads and writes. See "Graph with memory and evaluators" below |

The summaries' graph is broader than a fixed workflow: it adds **memory that outlives a session**. That
is a real design choice with its own tradeoffs, covered under rung 5.

## 3. The rungs one by one

The [lab](labs/README.md) solves the same IT helpdesk task at every rung: 15 tickets, each needing the right
category, the right knowledge-base article and the right action, with a person approving anything
privileged (ordering a laptop, granting access to data). The numbers below come from that lab: a seeded
mock model, 20 runs per ticket, Claude Sonnet 5.5 prices. They are a model of the tradeoffs, not a
benchmark; change the assumptions in `labs/ladder/stages.py` and see which conclusions hold.

### Rung 1: LLM

One call, the user's text in, an answer out. Karpathy's framing fits well here: a general-purpose computer
you program in English.

- **Gives you:** language, general knowledge, the lowest cost and latency, one step to trace.
- **Costs you:** nothing to build, but the model knows nothing about your organisation, so it guesses.
- **In the lab:** it puts 73% of tickets in the right category but resolves **none**: it can't cite an
  internal article or see an account.
- **Enough when:** the task needs only general knowledge and language (rewrite, summarise, translate, explain).

### Rung 2: Prompt

Add instructions, worked examples, an output format and your documents. This is context engineering
([Beyond Prompt Engineering, stage 1](../beyond-prompt-engineering/01-context-engineering/README.md)).

- **Gives you:** your rules and your knowledge; triage rises to about 93%; still one call, so latency
  barely moves and the run is easy to repeat and test.
- **Costs you:** input tokens on every call (2,040 tokens per ticket in the lab, against 280); prompt upkeep;
  long prompts that dilute what matters. Prompt caching cuts the cost of a large fixed prefix
  ([Inference Engineering, lesson 6](../inference-engineering/lessons/06-serving-choices-and-cost.md)).
- **In the lab:** 63% resolved. The rest fail on one thing a prompt can't give: whether this user's
  account is locked right now.
- **Enough when:** everything the model needs fits in the context and nothing must be looked up or done.

### Rung 3: Agent

Give the model tools and let it choose each step: search, look up, act, escalate
([Beyond Prompt Engineering, stage 3](../beyond-prompt-engineering/03-agent-development/README.md),
[Agent Harness Engineering](../agent-harness-engineering/README.md)).

- **Gives you:** live data and actions; it copes with requests nobody planned for.
- **Costs you:** about 6 model calls and 6,600 tokens per ticket (3 times the prompt's cost); p50 latency
  12 s instead of 4 s; a different path on most runs, so the same ticket can succeed once and fail the next
  time; a trace you must read to know what happened; and new failure modes: skipping the lookup, wandering,
  and acting without approval.
- **In the lab:** 77% resolved, but **6% unsafe**: it granted access or ordered a laptop on its own.
  An agent without guardrails is the first rung that can do harm.
- **Signs you need the next rung:** you can describe what a good answer looks like, but the agent doesn't
  always produce it; or some rules must hold on every run.

### Rung 4: Loop

Wrap the agent in a feedback loop: it proposes, a checker verifies (rules in code first, then a judge model
for what code can't see), and the agent retries with the checker's feedback. It acts only once the answer
passes. When the checker is a **metric** (tests that pass, an eval score above a threshold, a measured
latency), the loop can run on its own: modify, test, verify, repeat. That is what the viral summaries mean
by agents "verifying outputs against a metric". It works only for as long as the metric measures what you
actually want: an agent that is rewarded for passing tests can learn to weaken the tests.
The [Agent Harness module](../agent-harness-engineering/README.md) builds this loop, its stop rules
and its eval harness.

- **Gives you:** the highest quality in the lab (96% resolved, nothing unsafe), because the checker catches
  missing lookups, wrong articles and privileged actions before they run.
- **Costs you:** about 8 calls and 9,100 tokens per ticket; a p95 of 29 s, because a retry repeats the whole
  attempt; a checker to write, test and keep up to date. The loop is only as good as its checker: what the
  checker misses still ships, and more retries cannot fix that (lab exercise `loop_success`).
- **Failure modes:** endless or expensive retries. Always set a budget and a stop rule: worst-case calls are
  (agent steps + checker calls) x (retries + 1), 33 calls with the lab's limits.
- **Signs you went too far:** the task was easy (step 3 of the lab: on triage alone a loop buys about
  5 points over a good prompt and costs about twice as much), or the steps are always the same, so a
  graph would do it for a tenth of the cost.

### Rung 5: Graph

Draw the path in code: nodes and edges. The model fills narrow nodes (classify into a fixed label list,
draft a reply); code routes, looks things up in parallel, applies business rules and enforces policy. In
Anthropic's terms this is a **workflow**: "LLMs and tools orchestrated through predefined code paths".
[Inference Engineering, lab 10](../inference-engineering/labs/lab10/README.md) builds one with LangGraph.

![The helpdesk graph](assets/helpdesk-graph.svg)

- **Gives you:** 1.9 model calls and about 850 tokens per ticket (the cheapest rung that resolves tickets);
  latency like a single prompt because lookups run in parallel; the same path on almost every run; a
  policy gate that holds on every run; a trace an auditor can replay; and each node can be tested on its own.
- **Costs you:** design and build effort; every new kind of request needs a label, an edge and a rule; and
  rigidity. In the lab the knowledge base gained a "software" article after the graph was drawn, so the
  graph sends those tickets to a person (88% resolved, 8% handed off) while the agent and loop just read the
  new article. More escalations also mean more human time (2,720 minutes per 1,000 tickets, the highest).
- **Failure modes:** a missing edge (work piles up in the human queue), a misrouted ticket (a classifier
  slip sends it down the wrong branch, and the rest of the graph confidently does the wrong thing), and a
  graph that has grown so many branches that nobody can change it safely.
- **Not always the answer:** if the steps are not known in advance, a graph forces you to guess them. Use an
  agent node for the open-ended branch, or stay at the loop.

#### Graph with memory and evaluators

The viral summaries describe the top stage as several agents, shared persistent memory and evaluators
connected in a graph, so the system builds up knowledge across sessions. In graph terms:

- **Agents as nodes.** An open-ended branch gets an agent node with its own tools and budget, and the graph
  still decides when it runs and what happens to its result.
- **Evaluators as nodes.** A loop (rung 4) becomes a node: an evaluator checks a node's output and the edge
  sends it back or forward. The lab's validate node is a small one.
- **Shared persistent memory.** A store the nodes read at the start and write at the end: resolved cases,
  corrections from people, facts about users. The next session starts from what the last one learned.

Memory is the one addition the lab only hints at. When the knowledge base gained a "software" article, the
agent and the loop used it at once, but the graph did not, because no edge led to it. Memory helps only
where the graph has a path that reads it. It also brings costs of its own:

| Memory adds | It costs |
|---|---|
| Fewer repeated questions and lookups; answers that improve with use | Storage, plus a read and a write on every run (more tokens and latency) |
| Corrections from people that stick | A wrong or outdated entry keeps causing errors until someone removes it |
| Shared learning across agents | One poisoned entry (from a malicious ticket, say) reaches every agent that reads it |
| Personal context | Privacy and retention duties: what may be kept, for how long, and who can delete it |
| A system that changes over time | Runs are harder to repeat and audit, because the answer depends on what memory held that day |

So treat memory writes like any other privileged action: decide what may be written, validate it before it
is stored, keep a record of who wrote what, and give people a way to review and delete it. The
[Agent Harness module](../agent-harness-engineering/README.md) covers context and compaction within a
session; memory across sessions needs the same discipline.

![Every step up is a tradeoff](assets/tradeoffs.svg)

## 4. The tradeoffs side by side

From one run of `python3 labs/lab_ladder.py` (mock model, 15 tickets x 20 runs):

| | LLM | Prompt | Agent | Loop | Graph |
|---|---|---|---|---|---|
| Resolved correctly | 0% | 63% | 77% | 96% | 88% |
| Unsafe (privileged action with no approval) | 0% | 0% | 6% | 0% | 0% |
| Handed off to a person | 0% | 1% | 0% | 0% | 8% |
| Model calls per ticket | 1 | 1 | 5.8 | 7.9 | 1.9 |
| Cost per 1,000 tickets | $2.16 | $5.84 | $17.70 | $24.20 | $2.81 |
| Latency p50 / p95 | 3.4 / 3.4 s | 3.8 / 3.8 s | 12 / 16 s | 14 / 29 s | 3.6 / 3.6 s |
| Repeatable path (runs that match the usual path) | 100% | 100% | 42% | 38% | 91% |
| Steps the model chose | 0 | 0 | 8.5 | 9.3 | 0 |
| Build and change effort | none | low | medium | high (checker) | high (nodes, edges, rules) |

How to read it, dimension by dimension:

- **Cost:** tokens grow with context (prompt) and with steps (agent, loop). A graph cuts both: small node
  prompts and code for everything that doesn't need a model.
- **Latency:** sequential model steps add up; retries hit the tail (p95), not the median. Parallel graph
  branches add only the slowest branch.
- **Reliability:** the prompt fixes knowledge, tools fix live data, the checker fixes quality, code fixes
  policy. Each fix targets one failure; none fixes them all.
- **Repeatability (determinism):** when the model chooses the path, the path varies. When code chooses, only
  the model's node outputs vary. Repeatable paths make testing and incident review possible.
- **Debuggability and observability:** one call needs no trace. An agent needs a full trace to explain
  any result. A graph's trace has named nodes, so "which node failed?" has an answer.
- **Failure modes:** each rung adds new ones. Agents can act unsafely; loops can spin; graphs can strand
  work that has no edge.
- **Human time:** escalation is safe but not free. A graph that escalates everything it doesn't know moves
  cost from tokens to people.

## 5. The ladder is not a staircase you must climb

- **Stop at the lowest rung that meets your bar.** Step 5 of the lab picks the cheapest design that meets a
  bar you set: at 85% correct with p95 under 20 s it picks the graph; at 95% with p95 under 30 s, the loop;
  at 95% under 20 s, nothing does yet.
- **Loop and graph answer different questions.** Use a loop when you can check the result but can't list the
  steps. Use a graph when you can list the steps or a policy must hold every time. Many production systems
  combine them: a graph whose nodes contain small loops (the lab's validate-and-redraft node), or a graph with
  an agent node for the open-ended branch.
- **"Delete everything, keep Graph" is bad advice taken literally.** A graph is made of the lower rungs:
  each node is still a model call with a prompt, and the agent's tools become its nodes. A graph with weak
  prompts is a fast, repeatable way to be wrong. And a graph only knows the paths you drew.
- **A better model moves the line, not the ladder.** Run the lab with `--better-model` (half the errors on
  every call): the agent and loop improve a lot, but the prompt stays at 68%, because no model can read an
  account it can't see. Some gaps are architecture, not intelligence.

## 6. Choose the rung: five questions

1. Does the task need anything the model can't know from the text: your rules, your format, your documents?
   No: **LLM**. Yes: at least **prompt**.
2. Does it need live data or actions? No: stop at **prompt**.
3. Are the steps known in advance, or must a rule (approval, data access, spending) hold on every run?
   Yes: **graph**, with a person for anything that has no edge.
4. Can a result be checked automatically (rules, tests, a rubric a judge can apply)? Yes: **loop**, with
   a budget and a stop rule.
5. Otherwise: **agent**, with tight tool permissions, a budget, and a person close by.

This is lab exercise `choose_stage`. It is a starting point for a design discussion, not a rule.

## 7. What the lab doesn't show

- **Build and change cost.** Lines of code are a poor proxy, but a graph's rules, routes and node tests, and a
  loop's checker and eval set, are real work that a single prompt doesn't need.
- **Evaluation.** Every rung above 2 needs an eval set to know whether a change helped
  ([Beyond Prompt Engineering, stage 4](../beyond-prompt-engineering/04-responsible-ai-evaluation/README.md)).
- **Real model behaviour.** The mock's error rates are assumptions. Measure your own before you decide.
- **Operations.** More steps mean more to monitor, more timeouts to set and more places to fail over
  ([reference architecture](../00-reference-architecture/README.md)).

## 8. Check yourself

Try the [quiz](quiz.md), then the [lab](labs/README.md). Sources are in [sources.md](sources.md).
