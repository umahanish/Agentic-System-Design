# Lab 3: Put each part in a Docker image

[Beginner labs](README.md) · previous: [Lab 2 Build the agent](lab-2-build-the-agent.md) · next: [Lab 4 Test locally](lab-4-test-locally.md)

**Goal:** five Docker images, one for each part of the app, each built and started on its own.
**Time:** 45 minutes. **Cost:** free. **Needs:** Docker running (lab 0).

## Why images

An image is the app plus everything it needs (Python, packages, settings) in one file. The same image
runs on your laptop, in GitHub Actions and in a Kubernetes cluster, so "it works on my machine" stops
being a problem. You build each part as its own image, so each can be changed, scaled and secured on its own.

| Image | Folder | Built from | What is inside | Port |
|---|---|---|---|---|
| `coding-agent-ui` (frontend) | [`ui/`](app/ui/) | `nginx-unprivileged` | The web page; nginx passes `/api/...` to the agent | 8080 |
| `coding-agent` (backend) | [`coding-agent/`](app/coding-agent/) | `python:3.12-slim` | The agent from lab 2 and its web API | 8080 |
| `coding-agent-db` (database) | [`db/`](app/db/) | `postgres:17-alpine` | PostgreSQL plus the agent's tables (`init.sql`) | 5432 |
| `coding-helper-model` (model) | [`model/`](app/model/) | `ollama/ollama` | Ollama with your `coding-helper` model already inside | 11434 |
| `coding-agent-mcp` (tools) | [`mcp-server/`](app/mcp-server/) | `python:3.12-slim` | The MCP server from lab 2 | 8000 |

Open the agent's [Dockerfile](app/coding-agent/Dockerfile) and read it top to bottom. Every Dockerfile
here follows the same good habits:

1. **A pinned, small base image** (`python:3.12-slim`, never `latest`), so builds are repeatable.
2. **Packages first, code second,** so Docker reuses the slow package layer when only your code changes.
   The images install from `requirements.lock`, which pins every package **and its hash**: if a package on
   the internet changes, the build stops instead of installing it. (`requirements.txt` is the short list
   you edit; the lock file's first lines say how to make it again after a change.)
3. **Only the files it needs** (`COPY agent.py memory.py ...`, plus a `.dockerignore`), so no secrets or junk get in.
4. **A normal user, not root** (`USER 10001`), so a bug in the app cannot take over the container.
5. **A health check,** so Docker (and later Kubernetes) knows when the part is really ready.
6. **No passwords inside.** The database password is given when the container starts, never at build time.

## Steps

Run everything from the `app` folder.

**1. Build the four small images** (a few minutes the first time; seconds after that):

```bash
docker build -t coding-agent-ui:local ui
docker build -t coding-agent:local coding-agent
docker build -t coding-agent-db:local db
docker build -t coding-agent-mcp:local mcp-server
```

Expected, at the end of each: `naming to docker.io/library/coding-agent...:local done`.

**2. List them:**

```bash
docker images "coding-agent*"
```

Expected: four lines. The UI is under 100 MB; the agent, the MCP server and the database are 250 to 450 MB each.

**3. Build the model image.** This one downloads the base model inside the build (about 1 GB) and runs
`ollama create` from your Modelfile, so the image carries the exact model you tested in lab 1:

```bash
docker build -t coding-helper-model:local model
```

Expected (near the end): `success`, then a line like `coding-helper:latest  ...  986 MB`. It takes 5 to 15
minutes on a normal connection. **On a slow connection, skip this step:** lab 4 has an offline option
that uses the plain Ollama image instead.

**4. Start one image on its own, and look inside.** Try the MCP server:

```bash
docker run --rm -d --name try-mcp -p 127.0.0.1:8000:8000 coding-agent-mcp:local
docker ps
```

Expected: `try-mcp` with status `Up ... (healthy)` after about 10 seconds. Then:

```bash
docker logs try-mcp
docker exec try-mcp id
docker stop try-mcp
```

Expected: the logs show `Uvicorn running on http://0.0.0.0:8000`, and `id` shows `uid=10001(mcp)`: not root.

**5. Try the agent image on its own,** with the fake model and SQLite (nothing else running):

```bash
docker run --rm -d --name try-agent -p 127.0.0.1:8080:8080 -e MODEL_PROVIDER=fake -e DATABASE_URL=sqlite:////tmp/memory.db coding-agent:local
```

Wait 10 seconds, then open http://localhost:8080/health/deps. Expected: `database` and `model` OK, and
`mcp` OK with `no MCP_URL set`. Stop it: `docker stop try-agent`.

The agent cannot reach the database, the model or the MCP server containers yet: separate `docker run`
containers do not know each other's names. Lab 4 connects them.

## Check it worked

- [ ] `docker images "coding-agent*"` lists four images (five with the model).
- [ ] `docker exec try-mcp id` showed a uid that is not `0`.
- [ ] The agent container answered `/health/deps`.

## If it fails

| What you see | What to do |
|---|---|
| `Cannot connect to the Docker daemon` | Start Docker Desktop and wait for **Engine running** |
| `pip ... Could not find a version` or a timeout during the build | A network problem: run the build again. Behind a company proxy, ask for its settings for Docker Desktop (Settings > Resources > Proxies) |
| The model build stops at `ollama pull` | The download failed: run the build again (Docker reuses the finished steps). Or skip it and use the offline option in lab 4 |
| `no space left on device` | Free space: `docker system prune` removes stopped containers and unused images |
| `port is already allocated` | Lab 2's servers are still running: stop them with Ctrl+C, or use another port (`-p 127.0.0.1:8081:8080`) |
| On an Apple Silicon Mac, the images are `arm64` | That is right for your Mac. The pipeline in lab 5 builds the `amd64` images the cloud uses |

## What you learned

- Each part of an app gets its own image, built from a small, pinned base, running as a normal user.
- The model can ship as an image too: the version you tested is the version that runs.
- Images that run on their own still need a network between them: that is lab 4.

Next: [Lab 4 Test that the parts connect, locally](lab-4-test-locally.md)
