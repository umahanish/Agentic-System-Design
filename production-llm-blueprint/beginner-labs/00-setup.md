# Lab 0: Set up your laptop

[Beginner labs](README.md) · next: [Lab 1 Run and create a model locally](lab-1-local-model.md)

**Goal:** every tool the labs use is installed and answers. **Time:** 30 to 60 minutes (mostly downloads).
**Cost:** free.

## What you need

- Windows 10/11, macOS 13 or newer, or Linux, with **8 GB of memory** or more and **15 GB of free disk**
- A GitHub account (free)
- For labs 6 and 7 only: an account on Google Cloud, AWS or Azure that you are allowed to spend a little money on

## Steps

**1. Install the tools.** Install each one with its normal installer, then **close and reopen your terminal**
so it finds them.

| Tool | Why | Windows | Mac | Linux |
|---|---|---|---|---|
| Git | Get the code, push changes | [git-scm.com](https://git-scm.com/downloads) | `xcode-select --install` | `sudo apt install git` |
| Python 3.10 or newer | Run the agent and the tests | [python.org](https://www.python.org/downloads/) (tick **Add python.exe to PATH**) | [python.org](https://www.python.org/downloads/) or `brew install python` | `sudo apt install python3 python3-venv` |
| Docker Desktop (Windows, Mac) or Docker Engine (Linux) | Run the containers (labs 3, 4, 7) | [docker.com](https://www.docker.com/products/docker-desktop/) (it turns on WSL 2 for you) | [docker.com](https://www.docker.com/products/docker-desktop/) | [docs.docker.com/engine/install](https://docs.docker.com/engine/install/) |
| Ollama | Run the model (labs 1 and 2) | [ollama.com/download](https://ollama.com/download) | [ollama.com/download](https://ollama.com/download) | [ollama.com/download](https://ollama.com/download) |
| VS Code (or any editor) | Read and change the code | [code.visualstudio.com](https://code.visualstudio.com/) | same | same |

You install `kubectl`, `kind` and your cloud's command-line tool later, in labs 6 and 7.

**2. Give Docker enough memory.** Windows and Mac: Docker Desktop > **Settings** > **Resources**: set
**Memory to 6 GB** or more (the model container needs about 3 GB), then **Apply & restart**. On Linux,
Docker uses the machine's memory directly.

**3. Check that everything answers.** Open a terminal (Windows: **PowerShell**; Mac: **Terminal**) and run:

```bash
git --version
python --version          # Mac/Linux: python3 --version
docker --version
docker compose version
docker run --rm hello-world
ollama --version
```

You should see a version number for each, and Docker prints `Hello from Docker!`.

**4. Get your own copy of the code.** On GitHub, open the course repository and press **Fork** (top right)
to make your own copy. Then clone **your** fork (replace `YOUR-USER`):

```bash
git clone https://github.com/YOUR-USER/Agentic-System-Design.git
cd Agentic-System-Design/production-llm-blueprint/beginner-labs/app
```

Every lab starts from this `app` folder unless it says otherwise.

**5. Make a Python virtual environment** (a private folder of packages for this course):

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install pyyaml==6.0.4
```

Mac/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install pyyaml==6.0.4
```

Your prompt now starts with `(.venv)`. Run the activate line again each time you open a new terminal.

**6. Run the unit tests** to prove your copy works:

```bash
python -m unittest discover -s tests
```

Expected, at the end:

```text
Ran 25 tests in 4.1s

OK
```

## Check it worked

- [ ] Every command in step 3 printed a version, and `hello-world` ran.
- [ ] The unit tests in step 6 say `OK`.

## If it fails

| What you see | What to do |
|---|---|
| `python` is not recognised (Windows) | Reinstall Python and tick **Add python.exe to PATH**, or use `py` instead of `python` |
| `...Activate.ps1 cannot be loaded because running scripts is disabled` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer `Y`, and try again |
| `Cannot connect to the Docker daemon` / `docker: error during connect` | Start Docker Desktop and wait until it says **Engine running**. Linux: `sudo systemctl start docker`, and add yourself to the docker group: `sudo usermod -aG docker $USER`, then log out and in |
| Docker Desktop on Windows asks for WSL | Accept; or run `wsl --install` in an Administrator PowerShell and restart |
| `ollama` is not recognised | Restart the terminal. On Windows, check that Ollama is running in the system tray |
| A test fails | Read the first `FAIL` or `ERROR` block; most often Python is older than 3.10 (`python --version`) |

Next: [Lab 1 Run and create a model locally](lab-1-local-model.md)
