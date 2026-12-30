# Start the local MCP hub every time you sign in to Windows, with Task Scheduler.
# Task Scheduler is built into Windows, so nothing is downloaded or installed.
#
#   powershell -ExecutionPolicy Bypass -File windows\install-startup-task.ps1
#   powershell -ExecutionPolicy Bypass -File windows\install-startup-task.ps1 -StartNow
#
# The task runs 'python hub.py run' as you, with no window, and Task Scheduler starts it
# again if it stops (3 tries, a minute apart). The supervisor inside restarts single servers.
# If Windows says "Access is denied", open PowerShell with "Run as administrator" and run it again.
param(
    [string]$TaskName = "Local MCP Hub",
    [switch]$StartNow
)
$ErrorActionPreference = "Stop"
$HubDir = Split-Path -Parent $PSScriptRoot

# Prefer pythonw.exe (no console window). Fall back to python.exe.
$python = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
if (-not $python) { throw "python.exe is not on PATH. Install Python 3.11+ from python.org and tick 'Add python.exe to PATH'." }
if ($python -like "*\WindowsApps\*") { throw "This is the Microsoft Store alias for Python, not Python itself. Install Python from python.org." }
$pythonw = Join-Path (Split-Path -Parent $python) "pythonw.exe"
$exe = if (Test-Path $pythonw) { $pythonw } else { $python }

if (-not (Test-Path (Join-Path $HubDir ".hub\keys.json"))) {
    & $python (Join-Path $HubDir "hub.py") init
}

$action = New-ScheduledTaskAction -Execute $exe -Argument "`"$HubDir\hub.py`" run" -WorkingDirectory $HubDir
$trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) `
    -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -Principal $principal -Description "Local MCP hub: MCP servers and gateway on 127.0.0.1" -Force | Out-Null
Write-Host "Registered the task '$TaskName'. It starts the hub when you sign in."

if ($StartNow) {
    Start-ScheduledTask -TaskName $TaskName
    Write-Host "Started. Check with: python hub.py status"
}
Write-Host "Remove it with: powershell -ExecutionPolicy Bypass -File windows\uninstall-startup-task.ps1"
