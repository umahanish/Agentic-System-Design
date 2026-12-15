# Quiz

Twelve questions on the lesson and the lab. Answers are folded under each question.

### Where the framing comes from

**1.** Which Stanford talk do the viral "keep Graph" videos take their footage from, and does it contain the
five-step ladder?
<details><summary>Answer</summary>CS25 "Introduction to Transformers", a guest lecture on January 10, 2023, published by Stanford Online. It does not contain the ladder or the percentages.</details>

**2.** What did Karpathy actually say to "delete" and "keep"?
<details><summary>Answer</summary>Describing the 2017 transformer paper: delete all the RNN, just keep attention.</details>

**3.** In this lesson, what does "graph" mean, and how is it different from the graph in the talk?
<details><summary>Answer</summary>An orchestration graph: nodes (model calls, tools, code) and edges (allowed next steps) fixed in code. The talk's graph is attention inside the transformer, as message passing on a directed graph.</details>

### The rungs

**4.** In the lab, the LLM rung gets 73% of categories right but resolves 0% of tickets. Why?
<details><summary>Answer</summary>A full resolution needs the right knowledge-base article and the right action from live account data. With no documents and no tools, the model can't cite the article or read the account.</details>

**5.** What is the first rung that can be unsafe, and why can't the rungs below it be?
<details><summary>Answer</summary>The agent. It has tools, so it can act; the LLM and prompt rungs only produce text.</details>

**6.** A loop has an agent of up to 10 steps, one checker call, and 2 retries. What is its worst case in model calls?
<details><summary>Answer</summary>(10 + 1) × (2 + 1) = 33 calls. Set the budget and timeout from that number.</details>

**7.** A loop's checker catches half of the wrong answers. The agent is right 70% of the time and gets 2 retries. What is the loop's success rate?
<details><summary>Answer</summary>0.7 + 0.7 × (0.3 × 0.5) + 0.7 × (0.3 × 0.5)² ≈ 0.7 + 0.105 + 0.016 ≈ 82%. A weak checker limits the loop.</details>

**8.** Name two things the graph rung gives up in exchange for a repeatable path.
<details><summary>Answer</summary>Flexibility for cases it has no edge for (they go to a person, like T15) and build work: someone must design and maintain the nodes and edges. It also spends people's time on hand-offs.</details>

### Tradeoffs and choice

**9.** For triage alone (step 3), which rung would you choose at a 90% bar, and why not the agent?
<details><summary>Answer</summary>The prompt: 93% for $1.62 per 1,000 tickets. The agent gets 96% for $6.08, nearly four times as much, and is slower and less repeatable.</details>

**10.** A chat assistant needs answers in under 5 seconds at p95. Which of the lab's designs are ruled out?
<details><summary>Answer</summary>The agent (about 16 s) and the loop (about 29 s). The prompt and the graph fit; the LLM fits but resolves nothing.</details>

**11.** Every privileged action must have a person's approval on every run. Which rung does the five-question guide point to, and why?
<details><summary>Answer</summary>The graph. A rule that must hold every time belongs in code on an edge, not in a prompt the model may skip.</details>

**12.** A colleague says "a better model will fix the prompt". Using `--better-model`, what do you tell them?
<details><summary>Answer</summary>Halving every error moves the prompt only from 63% to 68%. Its gap is missing live data, which is architecture, not intelligence. The agent and loop improve much more.</details>
