$ErrorActionPreference = "Stop"

$ProjectRoot = "C:\workspace\self_manage"
$LogDir = Join-Path $ProjectRoot "logs"
$LogFile = Join-Path $LogDir "prepare_daily_exercises.log"

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
Set-Location $ProjectRoot

function Write-PrepareLog {
    param([string]$Message)
    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -Path $LogFile -Value "[$Timestamp] $Message"
}

try {
    Write-PrepareLog "Starting daily exercise prepare."

    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $DockerOutput = docker compose up -d db 2>&1
    $DockerExitCode = $LASTEXITCODE
    $ErrorActionPreference = $PreviousErrorActionPreference
    Write-PrepareLog "docker output: $DockerOutput"
    if ($DockerExitCode -ne 0) {
        throw "docker compose failed with exit code $DockerExitCode"
    }
    Write-PrepareLog "Database container ready."

    $Output = uv run python scripts\on_demand_exercise.py prepare 2>&1
    $ExitCode = $LASTEXITCODE
    Write-PrepareLog "prepare output: $Output"

    if ($ExitCode -ne 0) {
        throw "prepare failed with exit code $ExitCode"
    }

    Write-PrepareLog "Daily exercise prepare completed."
} catch {
    Write-PrepareLog "ERROR: $_"
    throw
}
