# Lab 2: Build the agent

[Beginner labs](README.md) · previous: [Lab 1 Local model](lab-1-local-model.md) · next: [Lab 3 Docker images](lab-3-docker-images.md)

**Goal:** run a coding agent on your laptop that uses your `coding-helper` model, tools from an MCP
server, a sandbox for running code, and a memory that lasts between conversations; and know what each
file in its folder does. **Time:** 60 minutes. **Cost:** free.

## The folder layout

The agent lives in [`app/coding-agent/`](app/coding-agent/) and follows the folder layout that Claude
Managed Agents uses: one job per file or folder, so you always know where to look.

```text
coding-agent/
├── agent.py           Define the harness and choose the model
├── instructions.md    Set the system prompt that guides the agent's behaviour
├── skills/            Task-specific playbooks the agent loads when it needs them
├── sandbox/           An isolated folder and process for running code
├── middleware/        Code that runs at specific points in the agent loop
├── tools/
│   └── mcp.py         Connect to remote MCP servers that provide tools
├── channels/          Make the agent available in places like a terminal, a web API or Slack
├── schedules/         Run the agent's jobs on a recurring schedule
└── memory.py          Keep knowledge across conversations
```

| Part | File to open | What to notice |
|---|---|---|
| Harness | [`agent.py`](app/coding-agent/agent.py) | `choose_model()` reads `MODEL_PROVIDER`: `ollama` (lab 1), `openai` (vLLM or any OpenAI-compatible server) or `fake` (no model). `Agent.run()` is the loop: ask the model, run the tools it asks for, ask again, at most `MAX_STEPS` times |
| System prompt | [`instructions.md`](app/coding-agent/instructions.md) | Plain English rules. Change them and the agent changes, no code needed |
| Skills | [`skills/`](app/coding-agent/skills/) | Each `.md` file has `triggers`. A skill is added to the prompt only when a message contains a trigger, so the prompt stays short |
| Sandbox | [`sandbox/runner.py`](app/coding-agent/sandbox/runner.py) | Each run gets a fresh folder, an empty environment (no passwords), a time limit and memory limits |
| Middleware | [`middleware/`](app/coding-agent/middleware/) | `limits.py` (message size, tool calls per turn), `redact.py` (hides emails, card numbers, keys), `logger.py` (one log line per turn) |
| MCP tools | [`tools/mcp.py`](app/coding-agent/tools/mcp.py) | Asks the MCP server at `MCP_URL` for its tools and offers them to the model |
| Channels | [`channels/`](app/coding-agent/channels/) | `cli.py` for your terminal, `web.py` for the web API the UI uses in lab 3 |
| Schedules | [`schedules/`](app/coding-agent/schedules/) | `daily_summary.py` counts the day's conversations and saves a note |
| Memory | [`memory.py`](app/coding-agent/memory.py) | Saves messages and notes in SQLite on your laptop, or PostgreSQL in Docker and Kubernetes (`DATABASE_URL`) |

## Steps

You need **three terminals**, each in the `app` folder with the virtual environment active
(Windows: `.venv\Scripts\Activate.ps1`; Mac/Linux: `source .venv/bin/activate`).

**1. Install the agent's two packages** (terminal 1):

```bash
python -m pip install -r coding-agent/requirements.txt -r mcp-server/requirements.txt
```

Expected: `Successfully installed ... mcp-2.4.1 ... psycopg-3.3.11 ...`

**2. Try the agent with no model at all.** This shows the loop, the skills and the sandbox before the model is involved.

Windows (PowerShell):

```powershell
cd coding-agent
$env:MODEL_PROVIDER = "fake"
python -m channels.cli
```

Mac/Linux:

```bash
cd coding-agent
MODEL_PROVIDER=fake python -m channels.cli
```

Expected:

```text
Coding agent (model: fake). Type /quit to stop.
  OK   database: SQLite file memory.db answers
  OK   model: fake model: answers without a download
  OK   mcp: no MCP_URL set: built-in tools only
```

Type these, one at a time, and read what comes back:

```text
/tools                       ->  run_python, save_note
/run print(sum(range(10)))   ->  {"exit_code": 0, "stdout": "45\n", ...}   (the sandbox ran it)
explain this: x = [1, 2]     ->  (fake model) ...  [skills: explain-code]   (the skill was loaded)
my email is me@example.com   ->  (fake model) You asked: my email is [email]   (middleware hid it)
/quit
```

**3. Start the MCP server** (terminal 2):

```bash
cd mcp-server
python server.py
```

Expected: `Uvicorn running on http://0.0.0.0:8000`. Leave it running. Check it in a browser:
http://localhost:8000/health shows `{"status":"ok","tools":3}`.

**4. Run the agent with your model and the MCP tools** (terminal 1, still in `coding-agent`). Ollama must
be running, with `coding-helper` from lab 1.

Windows (PowerShell):

```powershell
$env:MODEL_PROVIDER = "ollama"
$env:MCP_URL = "http://localhost:8000/mcp"
python -m channels.cli
```

Mac/Linux:

```bash
MODEL_PROVIDER=ollama MCP_URL=http://localhost:8000/mcp python -m channels.cli
```

Expected: three `OK` lines, now `model: coding-helper is loaded at http://localhost:11434` and
`mcp: 3 tools at http://localhost:8000/mcp: get_time, word_count, python_term`.

Try:

```text
/tools                                         ->  run_python, save_note, get_time, word_count, python_term
/tool python_term {"term": "loop"}             ->  Code that repeats: for goes through items, ...
/tool get_time {"timezone": "Asia/Qatar"}      ->  2026-12-27 15:10 +03
Write a function that reverses a string and test it
What time is it in Doha? Use your tools.
Remember that I prefer short answers.
/notes                                         ->  the note the model saved (if it chose to save one)
```

The `/tool` and `/run` commands skip the model, so they always work. The questions go to the model,
which decides on its own whether to call a tool; a 1.5-billion-parameter model does not always use its
tools, and that is normal. Its answers show `[tools: ...]` when it does.

**5. Run the agent as a web API** (terminal 3). This is what the UI and the cloud use.

Windows (PowerShell):

```powershell
cd coding-agent
$env:MCP_URL = "http://localhost:8000/mcp"
python -m channels.web
```

Mac/Linux:

```bash
cd coding-agent
MCP_URL=http://localhost:8000/mcp python -m channels.web
```

Expected: `coding-agent listening on http://0.0.0.0:8080  (model: coding-helper)`. Open
http://localhost:8080/health/deps in a browser: `database`, `model` and `mcp` each say `"ok": true`.

Send a message from terminal 1:

Windows (PowerShell):

```powershell
Invoke-RestMethod -Uri http://localhost:8080/chat -Method Post -ContentType "application/json" -Body '{"session_id": "me", "message": "/run print(6 * 7)"}'
```

Mac/Linux:

```bash
curl -s -X POST http://localhost:8080/chat -H "Content-Type: application/json" \
  -d '{"session_id": "me", "message": "/run print(6 * 7)"}'
```

Expected: a reply containing `"stdout": "42\n"`. Then open http://localhost:8080/history?session_id=me:
the conversation is saved in memory.

**6. Run the scheduled job once** (terminal 1, in `coding-agent`):

```bash
python -m schedules.daily_summary
```

Expected: `Daily summary 2026-12-27 12:00 UTC: 6 messages in 2 conversations in the last 24 hours.`
The agent sees this note in its prompt from now on.

Stop the servers with **Ctrl+C** in terminals 2 and 3.

## Exercises (each one touches one folder)

1. **Skills:** add `skills/write-tests.md` with `triggers: test, unit test` and steps for writing a
   `unittest` test. Ask "write a unit test for a function that adds two numbers" and check that the
   answer shows `[skills: write-tests, ...]`.
2. **Middleware:** in `middleware/redact.py`, add a pattern that hides Qatar mobile numbers
   (`\b[3567]\d{7}\b`). Test it by typing a number in the chat.
3. **MCP tools:** in `mcp-server/server.py`, add a tool `reverse_text(text: str) -> str`. Restart the
   server and check `/tools` shows it.
4. **Instructions:** add a rule to `instructions.md` ("End every answer with one tip."). See the change.

After any change, run the tests from the `app` folder: `python -m unittest discover -s tests`.

## Check it worked

- [ ] With `MODEL_PROVIDER=fake`, `/run print(sum(range(10)))` printed `45`.
- [ ] With your model, the CLI shows three `OK` lines and `/tools` lists five tools.
- [ ] http://localhost:8080/health/deps shows `"ok": true` three times.

## If it fails

| What you see | What to do |
|---|---|
| `ModuleNotFoundError: No module named 'agent'` | Run the commands from inside `coding-agent/` (the `-m channels.cli` form needs that folder) |
| `ModuleNotFoundError: No module named 'mcp'` | Step 1 was skipped, or the virtual environment is not active |
| `FAIL model: cannot reach http://localhost:11434` | Ollama is not running: start it |
| `FAIL model: ... has no model called coding-helper` | Build it again: lab 1, step 5 |
| `FAIL mcp: cannot list tools at http://localhost:8000/mcp` | The MCP server in terminal 2 is not running, or `MCP_URL` has a typo (it must end in `/mcp`) |
| `OSError: [Errno 98] Address already in use` / `Only one usage of each socket address` | Something else uses port 8080 or 8000: stop it, or start with another port (`$env:PORT = "8081"` / `PORT=8081 ...`) |
| `(error) message is ... characters; the limit is 4000` | The limits middleware stopped a very long message: that is it working |
| The model never uses tools | Normal for a small model. Use `/tool` to test the tools themselves; a bigger model (for example `qwen2.5:7b`) uses them more often |

## What you learned

- An agent is a loop around a model: prompt, tool calls, results, answer.
- Each concern has its own place: model choice, prompt, skills, sandbox, middleware, tools, channels,
  schedules, memory. That is what makes it easy to change one thing at a time.
- `/health/deps` tells you, part by part, whether the agent can reach what it needs. You use it in every later lab.

Next: [Lab 3 Put each part in a Docker image](lab-3-docker-images.md)
