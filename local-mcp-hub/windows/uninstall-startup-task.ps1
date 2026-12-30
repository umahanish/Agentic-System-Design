# Stop the hub and remove the Task Scheduler task made by install-startup-task.ps1.
param([string]$TaskName = "Local MCP Hub")
$HubDir = Split-Path -Parent $PSScriptRoot
python (Join-Path $HubDir "hub.py") stop
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    Write-Host "Removed the task '$TaskName'."
} else {
    Write-Host "There is no task called '$TaskName'."
}
