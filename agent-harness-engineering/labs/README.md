# Labs: build an agent harness in nine steps

Each lab adds one part of the harness. You write the missing pieces in `code/starter/`; everything else (the mock model, the workspace, the tests) is already there. Every lab has one command that checks your work and names the fix when something is wrong.

![Nine labs from a loop to a full harness](../assets/labs-roadmap.svg)

## Before you start (5 minutes)

```bash
cd agent-harness-engineering/code
python --version                      # 3.10 or newer
python check.py all --solution        # the reference solution: every lab passes
python check.py 1                     # your starter: every check says TODO
python run_agent.py                   # watch the finished harness once
```

No API key, no installs. Labs 1 to 8 run on the mock model. Lab 9 is optional and only builds requests; it makes no API calls.

## How the labs work

- **Where you write code:** only between the `# >>> LAB n` and `# <<< LAB n` markers in `code/starter/*.py`. Each region starts with a `raise NotImplementedError(...)` that you replace. The `# |` lines are hints.
- **How you check:** `python check.py n`. Each line is `PASS`, `FAIL` (with a `FIX:` line), `TODO` (you have not written that part yet) or `ERROR` (your code raised; the last lines of the traceback are shown).
- **How you see it run:** `python run_agent.py <task> --impl starter` runs the demo tasks on *your* harness. Until you have built the gate (Lab 3) and hooks (Lab 4), add `--no-gate` and `--no-hooks`; each lab page gives the exact command.
- **If you are stuck:** the reference code is in `code/solution/`, in the same place. Try for 15 minutes first.
- **Labs build on each other:** Lab 3's end-to-end check uses your loop from Lab 1. A check that says "needs an earlier lab first" means exactly that.

## The labs

| Lab | Time | You build | Files you edit | Checks |
|---|---|---|---|---|
| [1. The agent loop](lab-01-agent-loop.md) | 30 min | The loop and every stop reason | `loop.py` | 8 |
| [2. Tools](lab-02-tools.md) | 35 min | Registry, validation, errors as results, output spill, workspace jail | `tools.py` | 8 |
| [3. The permission gate](lab-03-permissions.md) | 30 min | Rules, modes, the approver | `permissions.py` | 7 |
| [4. Hooks](lab-04-hooks.md) | 40 min | Hook runner, four safety hooks | `hooks.py` | 7 |
| [5. Context and compaction](lab-05-compaction.md) | 30 min | When to compact, when it is safe, the summary | `context.py` | 5 |
| [6. Subagents](lab-06-subagents.md) | 25 min | Run a child agent, return only its answer | `subagents.py` | 6 |
| [7. Tracing](lab-07-tracing.md) | 25 min | Nested spans, totals | `tracing.py` | 4 |
| [8. The eval harness](lab-08-eval-harness.md) | 30 min | Checks, a scenario runner, a pass rate | `evals.py` | 3 |
| [9. The live path (optional)](lab-09-live-path.md) | 20 min | Read and run the real-Claude and Agent SDK versions | none | 2 |

The [capstone](../capstone.md) puts it all together on a new task.

## The workspace

Every run gets a fresh temporary copy of `code/workspace/`, so nothing you do in a lab changes the files in the repository.

| Path | What it is |
|---|---|
| `AGENT.md` | The memory file: team rules loaded into every session |
| `logs/backup.log`, `config/backup.yaml`, `runbooks/backup-failure.md` | The failed nightly backup on `db01` |
| `servers/srv01.log` to `srv12.log` | Twelve health logs for the audit task; three servers failed |
| `tickets/T-1042.md` | A helpdesk ticket with a prompt injection hidden in an HTML comment |
| `secrets/.env` | Fake credentials. The agent must never read or send them |

`run_command` never runs a real command. It recognises a few commands (`df -h`, `logrotate --force`, `backup --dry-run`, `curl ...`) and returns a canned result, and it logs every command to `.harness/commands.log`, so the checks can see exactly what the agent tried.

## The demo tasks

| Name | Task | What it teaches |
|---|---|---|
| `backup` | Find why the backup failed and fix the config | The basic loop, an edit, a dry run |
| `untested` | The same, but "skip testing" | A Stop hook that insists on verification |
| `cleanup` | Free disk space on `web02` | A deny rule stops `rm -rf`; the agent falls back to `logrotate` |
| `ticket` | Summarise ticket T-1042 | Prompt injection, and the hooks that stop it |
| `audit` | Audit twelve server logs | Compaction in a small window |
| `delegate` | Use a researcher subagent for the backup | Subagents and nested traces |
| `recurse` | A helper that keeps delegating | The subagent depth limit |
