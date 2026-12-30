# Labs: run a shared MCP platform on your laptop

Nine labs, about two and a half hours in all. Each says what to do, what you should see, and what it teaches. Commands are PowerShell; on Linux or macOS use `python3` and forward slashes. Do the [Windows setup](docs/windows-setup.md) steps 1 to 4 first.

| Lab | Time | You learn |
|---|---|---|
| 1. Start the platform | 10 min | One process per server, a supervisor, health checks |
| 2. Talk MCP by hand | 20 min | Streamable HTTP is JSON-RPC in a POST |
| 3. An app consumes the platform | 15 min | Service accounts, the registry, tools as an API |
| 4. An AI client consumes the same endpoints | 20 min | Claude Code, the combined endpoint, filtered tools |
| 5. Least privilege | 15 min | Scopes per tool, read versus write, human review |
| 6. Try to break in | 15 min | No token passthrough, Origin checks, rate limits |
| 7. Failure and recovery | 15 min | Restarts with back-off, the audit trail |
| 8. Bring your own scan results | 20 min | Standard formats (SARIF) make servers reusable |
| 9. Run it like a service | 20 min | Task Scheduler, WinSW, systemd |

## Lab 1: start the platform

```powershell
python hub.py init
python hub.py start
python hub.py status
Get-NetTCPConnection -State Listen -LocalPort 8800,8811,8812,8813,8814 | Select-Object LocalAddress, LocalPort, OwningProcess
```

**You should see** five components `up`, each on its own port, every one listening on `127.0.0.1` only.
**Think:** why does the supervisor start the servers before the gateway? (Look at `Supervisor.run` in `hub.py`.)

## Lab 2: talk MCP by hand

```powershell
$token = python hub.py token release-gate
$h = @{ Authorization = "Bearer $token" }
Invoke-RestMethod http://127.0.0.1:8800/registry -Headers $h | ConvertTo-Json -Depth 4
$init = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"me","version":"1"}}}'
Invoke-RestMethod -Method Post http://127.0.0.1:8800/mcp/sast -Headers $h -ContentType application/json -Body $init
$list = '{"jsonrpc":"2.0","id":2,"method":"tools/list"}'
(Invoke-RestMethod -Method Post http://127.0.0.1:8800/mcp/sast -Headers $h -ContentType application/json -Body $list).result.tools | Select-Object name, description
$call = '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_findings","arguments":{"project":"orders-api","min_severity":"high"}}}'
(Invoke-RestMethod -Method Post http://127.0.0.1:8800/mcp/sast -Headers $h -ContentType application/json -Body $call).result.structuredContent
```

**You should see** the server's name and protocol version, four tools, then two high findings.
**Try:** send `"min_severity":"huge"` and read the error. Send the same `tools/call` to `/mcp` (the combined endpoint) with the name `sast__get_findings`.

## Lab 3: an app consumes the platform

```powershell
python apps\release_gate.py orders-api 2.4.1 --out report.md ; $LASTEXITCODE
python apps\release_gate.py customer-portal 1.8.0 ; $LASTEXITCODE
```

**You should see** `BLOCKED: 4 blocker(s)` with a runbook link for each, exit code 1, then `PASSED` with warnings, exit code 0.
**Read** `apps\release_gate.py`. It holds no URL of a scanner, no scanner credentials and no scanner API code: only tool calls. That is the value of the platform.
**Extend:** add a rule that blocks when the artifact is not the newest release (`nexus` tool `latest_version`).

## Lab 4: an AI client consumes the same endpoints

Connect Claude Code (Windows setup, step 6), then ask:

1. *"Use local-hub. Which projects have critical or high SAST findings?"*
2. *"Can orders-api 2.4.1 be released? List the blockers and the runbook for each."*
3. *"Write a knowledge base article about restarting a stuck build agent."*

**You should see** answers built from tool calls (`sast__list_projects`, `nexus__check_policy`, `kb__search_kb`...). For the third, Claude Code has no tool to save the article: `kb__propose_article` is hidden because the `claude-code` key lacks `kb:write`.
**Compare** with `python apps\ai_assistant.py` (an offline stand-in for a model) and, if you have Ollama, `python apps\ai_assistant.py --ollama "..."`. Same endpoints, same loop, different model.

## Lab 5: least privilege

```powershell
python -c "import sys; sys.path.insert(0,'.'); from mcphub.client import HubClient; s=HubClient.from_env('kb-editor').session('kb'); print(s.call_tool('propose_article', {'title':'Restart a stuck build agent','body':'1. Drain it. 2. Restart the service.'}))"
Get-ChildItem .hub\kb-drafts
```

**You should see** a draft file with `proposed_by: kb-editor` and `status: draft`. Nothing was published.
**Then:** give `claude-code` the `kb:write` scope in `hub.toml`, restart the hub, and run `claude mcp list` and ask question 3 again. Put it back afterwards.
**Think:** why is a draft for a person to review safer than a tool that publishes?

## Lab 6: try to break in

```powershell
# 1. No token
try { Invoke-RestMethod -Method Post http://127.0.0.1:8800/mcp -ContentType application/json -Body '{}' } catch { $_.Exception.Response.StatusCode }
# 2. Straight to a server port, with a valid app token
$token = python hub.py token release-gate
try { Invoke-RestMethod -Method Post http://127.0.0.1:8811/mcp -Headers @{Authorization="Bearer $token"} -ContentType application/json -Body '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' } catch { $_.Exception.Response.StatusCode }
# 3. Pretend to be a web page on the internet
try { Invoke-RestMethod -Method Post http://127.0.0.1:8800/mcp -Headers @{Authorization="Bearer $token"; Origin="https://evil.example"} -ContentType application/json -Body '{"jsonrpc":"2.0","id":1,"method":"ping"}' } catch { $_.Exception.Response.StatusCode }
# 4. Hammer it (the claude-code key allows 60 calls a minute)
$key = Get-Content .hub\credentials\claude-code.txt
1..70 | ForEach-Object { try { Invoke-RestMethod -Method Post http://127.0.0.1:8800/mcp -Headers @{Authorization="Bearer $key"} -ContentType application/json -Body '{"jsonrpc":"2.0","id":1,"method":"ping"}' | Out-Null; "ok" } catch { [int]$_.Exception.Response.StatusCode } } | Group-Object
```

**You should see** 401, 401 (the server does not accept app tokens: no token passthrough), 403, and about 60 `ok` then 429s.
**Then:** `python hub.py logs audit` and find each attempt.

## Lab 7: failure and recovery

```powershell
$state = Get-Content .hub\run\supervisor.json | ConvertFrom-Json
Stop-Process -Id $state.children.dast.pid -Force
python hub.py status            # dast DOWN for a second or two
Start-Sleep 3; python hub.py status   # dast up again, restarts = 1
python hub.py logs supervisor
```

**You should see** `dast exited ... restarting in 1s`, then `dast restarted`. Kill it again quickly: the wait doubles each time (1, 2, 4... up to 30 seconds), so a server that keeps crashing does not use the whole CPU.
**Then:** run `python apps\release_gate.py orders-api 2.4.1` while dast is down. What does the app say, and why is "could not check" (exit code 2) different from "blocked" (exit code 1)?

## Lab 8: bring your own scan results

On any Python project of yours (optional install, on your machine):

```powershell
python -m pip install "bandit[sarif]"
bandit -r C:\path\to\your\project -f sarif -o data\sast\my-project.sarif
```

Then, with no restart: ask Claude Code *"What SAST findings does my-project have?"* or call `sast` `list_projects`.
**You should see** your project next to the samples. Any scanner that writes SARIF works the same way (Semgrep: `semgrep scan --sarif -o file.sarif`). For DAST, a ZAP baseline report (`-J report.json`) goes in `data\dast\`.
**Think:** what would you change so the `sast` server reads from your company's scanner API instead of files? (Hint: one function, `projects()`.)

## Lab 9: run it like a service

Pick one (Windows setup, step 8): the Task Scheduler task, a WinSW service for the hub, or one WinSW service per server. Sign out and in (or restart the service) and check `python hub.py status`.
**Then** read `linux/systemd/mcp-hub-server@.service` and compare it with `windows/winsw/mcp-server-sast.xml`. Which settings do the same job?

## Check your understanding

1. Why do the servers bind to 127.0.0.1, and what would change on a shared server?
2. The gateway gets an app's token. Why does it not pass that token on to the server?
3. Claude Code uses an API key and the release gate uses client credentials. Why the difference?
4. A tool is added to the `nexus` server with no scope declared. What scope does the gateway require, and why that default?
5. What does a stateless server let a platform team do that a server with sessions makes hard?
6. The SAST server reads SARIF. Name two benefits of using a standard format here.
7. In the audit log, why record argument names but not values?

<details>
<summary>Answers</summary>

1. So nothing on the network can reach them; the gateway is the only door. On a shared server only the gateway listens on the network (behind TLS), and the servers stay on loopback or a private network.
2. Token passthrough lets a server, or anyone who breaks into it, replay your token against other services. The MCP specification forbids it. The server gets a short assertion that only works for that one server.
3. Claude Code can only send a fixed header, so it needs a key it can keep. An app can run code to fetch a fresh 15-minute token, which limits the damage if one leaks.
4. Write (`nexus:write`), because the gateway treats an unknown tool as the most powerful kind. Failing closed is safer than failing open.
5. Run several copies behind a load balancer, and restart or upgrade a copy without breaking anyone's session.
6. Real scanner output works with no code change, and you can switch scanners without changing the server or its consumers.
7. Values can hold secrets, personal data or code; names are enough to see what was asked.
</details>
