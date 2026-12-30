# Call the hub from PowerShell with no extra modules (Windows PowerShell 5.1 or PowerShell 7).
# Run from the local-mcp-hub folder after: python hub.py start
#   powershell -ExecutionPolicy Bypass -File apps\powershell_examples.ps1
$ErrorActionPreference = "Stop"
$Hub = if ($env:HUB_URL) { $env:HUB_URL } else { "http://127.0.0.1:8800" }
$Secret = Get-Content (Join-Path $PSScriptRoot "..\.hub\credentials\release-gate.txt")

# 1. Sign in as the release-gate app (client credentials) and get a 15-minute token.
$tokenBody = @{ grant_type = "client_credentials"; client_id = "release-gate"; client_secret = $Secret }
$token = (Invoke-RestMethod -Method Post -Uri "$Hub/oauth/token" -Body $tokenBody).access_token
$headers = @{ Authorization = "Bearer $token"; Accept = "application/json, text/event-stream" }

# 2. What is on the platform? The registry lists servers, health and the tools you may use.
$registry = Invoke-RestMethod -Uri "$Hub/registry" -Headers $headers
$registry.servers | Select-Object name, health, endpoint, @{n = "tools"; e = { $_.tools.Count } } | Format-Table

# 3. Call a tool: one JSON-RPC message in a POST.
function Invoke-Mcp($Path, $Method, $Params) {
    $body = @{ jsonrpc = "2.0"; id = 1; method = $Method; params = $Params } | ConvertTo-Json -Depth 10
    $reply = Invoke-RestMethod -Method Post -Uri "$Hub$Path" -Headers $headers -ContentType "application/json" -Body $body
    if ($reply.error) { throw $reply.error.message }
    return $reply.result
}
$gate = Invoke-Mcp "/mcp/sast" "tools/call" @{ name = "quality_gate"; arguments = @{ project = "orders-api" } }
"SAST quality gate for orders-api passed: $($gate.structuredContent.passed)"
$gate.structuredContent.reasons

# 4. Without a token the gateway says 401, and a server port refuses calls that skip the gateway.
try { Invoke-RestMethod -Method Post -Uri "$Hub/mcp/sast" -ContentType "application/json" -Body "{}" }
catch { "Without a token: HTTP $($_.Exception.Response.StatusCode.value__)" }
try { Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8811/mcp" -ContentType "application/json" -Body "{}" }
catch { "Straight to the SAST server port: HTTP $($_.Exception.Response.StatusCode.value__)" }
