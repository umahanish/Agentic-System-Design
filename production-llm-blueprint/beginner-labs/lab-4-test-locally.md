# Lab 4: Test that the parts connect, locally

[Beginner labs](README.md) · previous: [Lab 3 Docker images](lab-3-docker-images.md) · next: [Lab 5 Pipelines](lab-5-pipelines.md)

**Goal:** all five containers run together on your laptop, and a smoke test proves that each part can
reach the parts it needs: UI → agent → database, model and MCP server. **Time:** 30 minutes.
**Cost:** free. **Needs:** the images from lab 3 (Compose builds any that are missing).

Test connections **before** the cloud. A wrong host name, port or password costs one minute to fix here,
and an hour of reading cloud logs later.

## How the parts find each other

[`compose.yaml`](app/compose.yaml) describes the five containers. Docker Compose puts them on private
networks where each container is reachable **by its service name**: the agent reaches the database at
`db:5432`, the model at `model:11434` and the MCP server at `mcp-tools:8000`. Kubernetes in lab 7 uses the
same names, so nothing in the code changes between your laptop and the cloud.

```text
your browser ──► ui :3000 ──(frontend network)──► agent :8080 ──(backend network)──► db :5432
                                                                                   ├─► model :11434
                                                                                   └─► mcp-tools :8000
```

The `backend` network is **internal**: the database, the model and the MCP server cannot reach the
internet, and nothing outside Docker can reach them. Only the UI (port 3000) and the agent API (port 8080)
are published, and only on `127.0.0.1`, your own laptop.

## Steps

Run everything from the `app` folder.

**1. Create the `.env` file with a database password.** Compose reads it; Git ignores it.

Windows (PowerShell):

```powershell
Copy-Item .env.example .env
$pw = -join ((48..57) + (97..102) | Get-Random -Count 32 | ForEach-Object {[char]$_})
(Get-Content .env) -replace '^POSTGRES_PASSWORD=.*', "POSTGRES_PASSWORD=$pw" | Set-Content .env
```

Mac/Linux:

```bash
cp .env.example .env
sed -i.bak "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 16)/" .env && rm .env.bak
```

Check: `.env` now has a line `POSTGRES_PASSWORD=` followed by 32 letters and digits.

**2. Start everything.** Choose one:

With your real model (you built `coding-helper-model:local` in lab 3, step 3):

```bash
docker compose up --build -d --wait
```

Without the model download (slow connection or small laptop):

```bash
docker compose -f compose.yaml -f compose.offline.yaml up --build -d --wait
```

Expected, after one to three minutes: a list ending with each container `Healthy`. `--wait` waits until
every health check passes. The offline option runs the plain Ollama image and the agent's fake model:
every connection is still real, only the answers are not clever.

**3. See what is running:**

```bash
docker compose ps
```

Expected: `agent`, `db`, `mcp-tools`, `model` and `ui`, each `Up ... (healthy)`.

**4. Run the smoke test** (with your virtual environment active):

```bash
python smoke_test.py
```

Expected:

```text
PASS  agent API answers at http://localhost:8080/health
PASS  1. UI page loads at http://localhost:3000
PASS  2. UI reaches the agent through nginx (/api/health)
PASS  3. agent -> database: PostgreSQL answers
PASS  3. agent -> model: coding-helper is loaded at http://model:11434
PASS  3. agent -> mcp: 3 tools at http://mcp-tools:8000/mcp: get_time, word_count, python_term
PASS  4. agent -> MCP server: word_count tool answered 3
PASS  5. agent -> sandbox: Python printed 42
Asking the model a question (a laptop model can take a minute the first time) ...
PASS  6. agent -> model: answered 'A Python list is an ordered collection ...'
PASS  7. agent -> database: 6 messages saved for this conversation

10 of 10 checks passed. Every part can reach the parts it needs.
```

**5. Use the app in your browser:** open http://localhost:3000. The **Connections** box shows the same
three checks in green. Ask the agent something, then reload the page: the conversation comes back,
because it is saved in the database.

![The app at localhost:3000: three green connection checks and a chat](../assets/beginner-labs-ui.png)

(This picture is from the offline option, so the model line says `fake model`; with your model it says
`coding-helper is loaded at http://model:11434`.)

**6. Prove the database keeps data across restarts:**

```bash
docker compose restart agent db
python smoke_test.py
```

Reload http://localhost:3000: your earlier conversation is still there. The data lives in the
`db-data` volume, not inside the container.

**7. Prove the internal network works.** The MCP server must not reach the internet:

```bash
docker compose exec mcp-tools python -c "import urllib.request; urllib.request.urlopen('https://pypi.org', timeout=5)"
```

Expected: an error ending in `Temporary failure in name resolution` (or `Name or service not known`).
That error is the success: the backend is closed.

**8. Optional: run the scheduled job** every hour as its own container:

```bash
docker compose --profile schedules up -d
docker compose logs scheduler
```

Expected: `Daily summary ...: N messages in M conversations in the last 24 hours.`

**9. Stop it when you are done:**

```bash
docker compose down          # stops the containers, keeps the database volume
docker compose down -v       # also deletes the database volume (a clean start next time)
```

(Add `-f compose.yaml -f compose.offline.yaml` to these commands if you started with the offline option.)

## Read the logs (you will need this in every lab)

```bash
docker compose logs agent            # one part
docker compose logs -f agent         # follow it live (Ctrl+C to stop)
docker compose logs --tail 50        # the last 50 lines of every part
```

The agent writes one JSON line per turn, for example
`{"event": "turn", "session": "web-1a2b", "tools": ["run_python"], "seconds": 3.4, ...}`.

## Check it worked

- [ ] `python smoke_test.py` ends with `10 of 10 checks passed`.
- [ ] The **Connections** box at http://localhost:3000 is green three times.
- [ ] Step 7 printed a name-resolution error.

## If it fails

The smoke test prints a **Fix:** line under each failed check. The common ones:

| What you see | What to do |
|---|---|
| `required variable POSTGRES_PASSWORD is missing a value` | Step 1 was skipped, or `.env` is in another folder: it must be in `app/` |
| `dependency failed to start: container ... is unhealthy` | `docker compose logs <that service>`. For `model`: the image has no model (use the offline option, or build it in lab 3). For `db`: see the next line |
| `password authentication failed for user "agent"` | You changed the password after the database was first created. Run `docker compose down -v` (deletes the old database) and start again |
| `FAIL 3. agent -> model: ... has no model called coding-helper` | You started without the offline option but your model image is plain Ollama. Rebuild it: `docker compose build model`, then `docker compose up -d` |
| `FAIL 6. agent -> model` with `HTTP 502` or a timeout | Docker has too little memory for the model: give it 6 GB (lab 0, step 2), or use the offline option |
| `Bind for 127.0.0.1:8080 failed: port is already allocated` | Something else uses the port (lab 2's web API?). Stop it, then `docker compose up -d` |
| UI loads but the Connections box says `FAIL agent` | The agent is not healthy yet, or crashed: `docker compose logs agent` |

## What you learned

- Docker Compose runs several containers on private networks where they find each other by name.
- A smoke test that checks each connection, one by one, tells you exactly which link is broken.
- Data that must survive restarts goes in a volume; parts that need no internet go on an internal network.

Next: [Lab 5 Pipelines: MLOps for the model, CI for the app](lab-5-pipelines.md)
