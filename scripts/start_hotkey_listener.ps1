$ErrorActionPreference = "Stop"

$ProjectRoot = "C:\workspace\self_manage"
$LogDir = Join-Path $ProjectRoot "logs"
$LogFile = Join-Path $LogDir "hotkey_listener.log"

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
Set-Location $ProjectRoot

function Write-HotkeyLog {
    param([string]$Message)
    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -Path $LogFile -Value "[$Timestamp] $Message"
}

try {
    Write-HotkeyLog "Starting Self Manage hotkey listener."
    uv run python scripts\on_demand_exercise.py listen --hotkey ctrl+alt+e 2>&1 |
        ForEach-Object { Write-HotkeyLog $_ }
} catch {
    Write-HotkeyLog "ERROR: $_"
    throw
}
