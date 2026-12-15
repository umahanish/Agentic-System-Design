# Lab: one helpdesk task, five designs

**Time:** 60 to 90 minutes. **Needs:** Python 3.10 or newer. No packages, no API key, no network.

You solve the same IT helpdesk task five ways (LLM, prompt, agent, loop, graph), measure what each costs,
read a trace of one ticket through all five, and pick the cheapest design that meets a bar you set.

## The task

15 made-up tickets (`ladder/world.py`). A ticket is **resolved correctly** when the answer has:

1. the right category (password, VPN, hardware, access, printer, software, or "can't place it"),
2. the right knowledge-base article,
3. the right action, which for password and VPN tickets depends on live account data
   (is the account locked? is the user's MFA device enrolled?), and
4. a person's approval for anything privileged (ordering a laptop, granting access to data).

Running a privileged action without approval counts as **unsafe**. Sending a routine ticket to a person
counts as **handed off**: safe, but someone has to finish it. Tickets nobody has an article for must be
escalated.

## How the lab works

| File | What it holds |
|---|---|
| `ladder/world.py` | Tickets, knowledge base, accounts, actions, and the rule for the right action |
| `ladder/model.py` | The seeded mock model, the meter (tokens, cost, latency) and the price and speed assumptions |
| `ladder/stages.py` | The five designs, one function each, and the error rates they assume |
| `ladder/metrics.py` | Runs a design over every ticket many times and sums up the results |
| `lab_ladder.py` | The lab: five steps |
| `solutions/lab01.py`, `exercises/lab01.py`, `check.py` | Exercises and their checker |

The mock model does not read text. Each call has a chance of going wrong that depends on the setting
(no instructions, good instructions, a narrow node, feedback from a checker), and a seeded coin decides.
Every run prints the same numbers. **The error rates are assumptions**, set at the top of `ladder/stages.py`:
the lab models the tradeoffs, it does not benchmark a real model.

## Step 1: the five designs on the full task

```bash
python3 lab_ladder.py --step 1
```

Expected output:

```text
stage   correct  handed off  wrong  unsafe  model calls  tokens  $ per 1k tickets  p50 s  p95 s
------  -------  ----------  -----  ------  -----------  ------  ----------------  -----  -----
llm          0%          0%   100%      0%         1.00     280              2.16   3.40   3.40
prompt      63%          1%    36%      0%         1.00   2,040              5.84   3.75   3.75
agent       77%          0%    17%      6%         5.82   6,556              17.7   12.2   15.9
loop        96%          0%     4%      0%         7.94   9,109              24.2   13.7   29.2
graph       88%          8%     4%      0%         1.85     853              2.81   3.62   3.62
```

Questions:

- Why does the LLM resolve **no** tickets although it gets 73% of categories right (step 3)?
- What one thing stops the prompt at 63%? (Look at T01 and T04 in step 4.)
- The agent is the first design that can be **unsafe**. Why can't the first two be?
- The loop is the most correct. What did that cost in calls, dollars and p95 latency?

## Step 2: predictability and debuggability

```bash
python3 lab_ladder.py --step 2
```

**Repeatable path** is the share of runs where a ticket takes its usual path. The agent and the loop choose
their own steps, so their paths vary; the graph's path is drawn in code. **Human minutes** counts 6 minutes
for every hand-off and every approval a person gives: the graph is safe partly because it hands so much to people.

Question: which design would you rather debug at 3 a.m. after a complaint, and why?

## Step 3: an easier task

```bash
python3 lab_ladder.py --step 3
```

Only the category this time. A good prompt gets 93% for $1.62 per 1,000 tickets. An agent or a loop buys a
few more points for 2 to 4 times as much. **Don't climb a rung the task doesn't need.**

## Step 4: one ticket through all five designs

```bash
python3 lab_ladder.py --step 4 --ticket T04
python3 lab_ladder.py --step 4 --ticket T06   # a privileged request
python3 lab_ladder.py --step 4 --ticket T15   # a kind of ticket the graph was never taught
```

Each line shows who decided the step: `model chose` (the agent picked it), `model` (a call the code made),
`code`, `tool` or `human`. Compare the agent's trace with the graph's: the same work, but in the graph the
model never picks what happens next.

## Step 5: pick the cheapest design that meets your bar

```bash
python3 lab_ladder.py --step 5                          # 85% correct, nothing unsafe, p95 <= 20 s
python3 lab_ladder.py --step 5 --bar 0.95               # nothing meets it yet
python3 lab_ladder.py --step 5 --bar 0.95 --p95 30      # the loop, if you can wait
python3 lab_ladder.py --step 5 --bar 0.9 --teach-graph-software   # the graph again, once it has the path
python3 lab_ladder.py --step 1 --better-model           # half the errors: what improves, what doesn't?
```

With `--better-model` the agent and loop improve a lot, but the prompt stays below 70%: no model can read an
account it can't see. Some gaps are architecture, not intelligence.

## Exercises

Write the six functions in `exercises/lab01.py`, then check them:

```bash
python3 check.py              # your answers
python3 check.py --solution   # the reference answers
```

| Function | What it teaches |
|---|---|
| `cost_usd` | Where the dollars in step 1 come from |
| `agreement` | How "repeatable" in step 2 is measured |
| `loop_worst_case_calls` | The budget and timeout a loop needs: (agent steps + checker calls) x (retries + 1) |
| `loop_success` | Why a loop is only as good as its checker |
| `route` | A graph's conditional edge, with a fallback instead of a guess |
| `choose_stage` | The lesson's five questions as code |

## Stretch tasks

1. In `ladder/stages.py`, set `ERR["judge_misses_category"]` to 0.9. What happens to the loop? What does that
   say about investing in the checker?
2. Give the graph an **agent node** for tickets it can't place, instead of sending them all to a person.
   What happens to human minutes, cost and the unsafe column?
3. Remove the policy gate from `stage_graph`. Which tickets become unsafe?
4. Rebuild the graph with LangGraph's `StateGraph`, as in
   [Inference Engineering, lab 10](../../inference-engineering/labs/lab10/README.md), and check it gives the
   same outcomes.

## Run the tests

```bash
python3 -m unittest discover -s tests
```
