# Windows setup: run the local MCP hub on your laptop

These steps take about 15 minutes. Every command is for PowerShell. Nothing needs admin rights except the optional Windows service in step 8.

## 1. Check Python

```powershell
python --version
```

You need **3.11 or newer**. If the command opens the Microsoft Store, that is only an alias: install Python from python.org, tick **Add python.exe to PATH**, then open a new PowerShell window. No packages are needed.

## 2. Get the folder

```powershell
cd C:\AI-Training
git clone https://github.com/umahanish/Agentic-System-Design.git agentic-system-design
cd agentic-system-design\local-mcp-hub
```

## 3. Make the keys (once)

```powershell
python hub.py init
```

This creates `.hub\` next to `hub.py`:

| File | What it holds |
|---|---|
| `.hub\keys.json` | The gateway's signing key, the gateway-to-server key, and a **hash** of every client secret |
| `.hub\credentials\<client>.txt` | Each client's secret, in plain text, so the sample apps can read it |
| `.hub\logs\` | One log per server, the supervisor's log, and `audit.jsonl` |

`.hub\` is in `.gitignore`. It sits in your user profile, so other Windows users on the laptop cannot read it.

## 4. Start the hub

```powershell
python hub.py doctor   # checks Python, ports, keys and proxy settings
python hub.py start    # runs in the background, no windows
python hub.py status
```

```text
Supervisor: running, pid 11240
component     port      pid  restarts  health
sast          8811    11244         0  up
dast          8812    11248         0  up
nexus         8813    11252         0  up
kb            8814    11256         0  up
gateway       8800    11260         0  up
```

Everything listens on **127.0.0.1** only, so Windows Defender Firewall does not ask, and nothing on your network can reach it. If Windows ever asks to allow Python through the firewall for this hub, choose **Cancel**: something has changed `host` in `hub.toml`.

Prefer to watch it? `python hub.py run` runs in the window and prints what the supervisor does. Ctrl+C stops it.

**A port is already taken?** `start` says which one. Change it in `hub.toml` (for example `gateway_port = 8900`) and start again.

## 5. Call it like an application team would

```powershell
python apps\release_gate.py orders-api 2.4.1        # exit code 1: blocked
python apps\release_gate.py customer-portal 1.8.0   # exit code 0: passed
python apps\ai_assistant.py "Can orders-api 2.4.1 be released? How do I fix it?"
powershell -ExecutionPolicy Bypass -File apps\powershell_examples.ps1
```

With Node.js installed:

```powershell
$env:HUB_CLIENT_SECRET = Get-Content .hub\credentials\release-gate.txt
node apps\node_client.mjs
Remove-Item Env:HUB_CLIENT_SECRET
```

With a local model in Ollama (optional; `ollama pull llama3.2:3b` first):

```powershell
python apps\ai_assistant.py --ollama "Which projects have critical SAST findings?"
```

## 6. Connect Claude Code

```powershell
python hub.py connect     # prints these commands with your paths filled in
$env:LOCAL_HUB_API_KEY = Get-Content .hub\credentials\claude-code.txt
claude mcp add --transport http local-hub http://127.0.0.1:8800/mcp --header "Authorization: Bearer $env:LOCAL_HUB_API_KEY"
claude mcp list           # local-hub: ... - Connected
```

Then in Claude Code, try: *"Use local-hub. Can orders-api 2.4.1 be released? Give me the blockers and the runbook for each."* Claude Code sees 14 tools named like `sast__get_findings`; it does not see `kb__propose_article`, because the `claude-code` key has no `kb:write` scope.

To keep the key out of Claude Code's own settings, copy `clients\claude-code.mcp.json` into a project folder as `.mcp.json`. Claude Code reads `${LOCAL_HUB_API_KEY}` from the environment when it starts, and asks you once to approve the server. To make the variable last across windows:

```powershell
[Environment]::SetEnvironmentVariable("LOCAL_HUB_API_KEY", (Get-Content .hub\credentials\claude-code.txt), "User")
```

Want one server per entry instead of the combined endpoint? Use `clients\claude-code-one-server.mcp.json` (`/mcp/sast`, `/mcp/nexus`).

**Behind a company proxy?** If `HTTPS_PROXY` is set, set `NO_PROXY=127.0.0.1,localhost` too, or tools may send `127.0.0.1` calls to the proxy. The hub's own clients already skip the proxy for localhost. `hub.py doctor` checks this.

## 7. Connect Claude Desktop (optional)

Claude Desktop starts local MCP servers as programs, so it reaches an HTTP server through a small bridge, `mcp-remote` from npm (needs Node.js; `npx` downloads it the first time). Copy the `local-hub` entry from `clients\claude-desktop-config.json` into Claude Desktop's config file (**Settings > Developer > Edit Config**), paste your key after `Bearer `, save, and restart Claude Desktop. This route was written from the bridge's documentation and was not tried for this guide; Claude Code (step 6) is the tested route.

## 8. Start it automatically

Pick one.

**A. At sign-in, with Task Scheduler (no download, no admin in most set-ups):**

```powershell
powershell -ExecutionPolicy Bypass -File windows\install-startup-task.ps1 -StartNow
python hub.py status
```

It registers a task called **Local MCP Hub** that runs `pythonw.exe hub.py run` (no window) when you sign in, and restarts it up to 3 times if it stops. Remove it with `windows\uninstall-startup-task.ps1`. If Windows says *Access is denied*, run PowerShell as administrator once to register it.

**B. As a Windows service, with WinSW (closest to the company servers):**

1. Download WinSW (`WinSW-x64.exe`) from its GitHub releases page yourself, and check it before you run it.
2. Copy the hub folder to a place a service can read, for example `C:\mcp-hub\local-mcp-hub`, then run `python hub.py init` there.
3. Give the service account rights on `.hub`: `icacls C:\mcp-hub\local-mcp-hub\.hub /grant "NT AUTHORITY\LocalService:(OI)(CI)M"`
4. Put `WinSW-x64.exe` in `windows\winsw\` as `local-mcp-hub.exe`, fix the two paths in `local-mcp-hub.xml`, and in an admin PowerShell: `.\local-mcp-hub.exe install` then `.\local-mcp-hub.exe start`.

`mcp-server-sast.xml` shows the other way platform teams do it: **one service per MCP server** (`hub.py serve sast`) plus one for the gateway (`hub.py serve gateway`), so each can be stopped and upgraded alone. Use either the one-service hub or per-server services, never both: they want the same ports.

**C. By hand:** `python hub.py start` after you sign in.

## 9. Day-to-day commands

| Task | Command |
|---|---|
| Is it up? | `python hub.py status` |
| What happened? | `python hub.py logs supervisor`, `python hub.py logs gateway`, `python hub.py logs sast` |
| Who called what? | `python hub.py logs audit` (one JSON line per call; argument names, never values) |
| A token to try the API by hand | `python hub.py token release-gate` |
| Replace a secret or key | `python hub.py rotate claude-code` (the old one stops at once) |
| Change ports, clients or scopes | edit `hub.toml`, then `python hub.py stop` and `python hub.py start` |
| Start again from nothing | stop the hub, delete `.hub\`, run `python hub.py init` |

## 10. Add your own MCP server

1. Copy `mcphub\servers\nexus_server.py` to `mcphub\servers\myteam_server.py`, rename the server (`MCPServer("myteam", ...)`) and change the tools.
2. Add it to `hub.toml`:
   ```toml
   [servers.myteam]
   module = "mcphub.servers.myteam_server"
   port = 8815
   title = "My team's tools"
   data = "data/myteam"
   ```
3. Add `myteam:read` to the clients that may use it, restart the hub, and check `GET /registry`.

## What was and was not tried on Windows

The test suite and the commands in steps 3 to 5 run on a Windows GitHub Actions runner on every pull request (`.github/workflows/local-mcp-hub-checks.yml`), along with registering and removing the Task Scheduler task. These were **not** tried on a real laptop: the task starting at an actual sign-in, the WinSW service, Claude Desktop through `mcp-remote`, and the Ollama model. Claude Code was tried on Linux against the hub (`claude mcp list` says Connected); the same command works on Windows.
