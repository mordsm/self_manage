param(
    [ValidateSet('Deploy','Start','Status','Stop')][string]$Action = 'Status',
    [ValidateRange(10,90)][int]$WaitSeconds = 60
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$runtime = Join-Path $projectRoot '.runtime'
$statePath = Join-Path $runtime 'training-cloudflare.json'
$origin = 'http://127.0.0.1:8000'
$permanentUrl = 'https://self-manage-training.chef-mind.workers.dev'
$workerConfig = Join-Path $projectRoot 'infra/cloudflare-gateway/wrangler.jsonc'
$cloudflareAuth = 'C:\workspace\chef_mind\.runtime\cloudflare-config'
New-Item -ItemType Directory -Path $runtime -Force | Out-Null

function Test-Health([string]$baseUrl) {
    try {
        $response = Invoke-RestMethod -Uri ($baseUrl.TrimEnd('/') + '/health') -TimeoutSec 10
        if ($response.status -eq 'ok') { return $true }
    } catch {}
    if ($baseUrl.StartsWith('https://') -and (Get-Command node -ErrorAction SilentlyContinue)) {
        $priorCa = $env:NODE_USE_SYSTEM_CA
        try {
            $env:NODE_USE_SYSTEM_CA = '1'
            & node -e "fetch(process.argv[1]+'/health',{signal:AbortSignal.timeout(10000)}).then(async r=>{const d=await r.json();process.exit(r.ok&&d.status==='ok'?0:1)}).catch(()=>process.exit(1))" $baseUrl.TrimEnd('/') | Out-Null
            return $LASTEXITCODE -eq 0
        } finally { $env:NODE_USE_SYSTEM_CA = $priorCa }
    }
    return $false
}

function Get-State {
    if (Test-Path -LiteralPath $statePath) {
        try { return Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json }
        catch { return $null }
    }
    return $null
}

function Get-OwnedProcess($record, [string]$kind) {
    if (-not $record) { return $null }
    $pidValue = if ($kind -eq 'server') { $record.server_pid } else { $record.tunnel_pid }
    if (-not $pidValue) { return $null }
    $candidate = Get-Process -Id $pidValue -ErrorAction SilentlyContinue
    if (-not $candidate) { return $null }
    if ($kind -eq 'server' -and $candidate.ProcessName -notlike 'python*') { return $null }
    if ($kind -eq 'tunnel' -and $candidate.ProcessName -ne 'cloudflared') { return $null }
    return $candidate
}

function Stop-Owned($record) {
    foreach ($kind in @('tunnel','server')) {
        $p = Get-OwnedProcess $record $kind
        if ($p) { $p.Kill(); $p.WaitForExit(5000) | Out-Null }
    }
}

$state = Get-State
if ($Action -eq 'Stop') {
    Stop-Owned $state
    Remove-Item -LiteralPath $statePath -Force -ErrorAction SilentlyContinue
    Write-Output 'Self Manage public gateway stopped.'
    exit 0
}

if ($Action -eq 'Status') {
    if (-not (Test-Health $origin)) { throw 'Local training server is unavailable.' }
    if (-not $state -or -not (Get-OwnedProcess $state 'tunnel')) { throw 'Training tunnel is not running.' }
    if (-not (Test-Health $state.tunnel_url)) { throw 'Training Quick Tunnel is unhealthy.' }
    if (-not (Test-Health $permanentUrl)) { throw 'Permanent Cloudflare gateway is unhealthy.' }
    Write-Output ($permanentUrl + '/static/miniapp/index.html')
    exit 0
}

$serverProcess = Get-OwnedProcess $state 'server'
if (-not (Test-Health $origin)) {
    $python = Join-Path $projectRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) { throw 'self_manage virtual environment is missing.' }
    $env:SELF_MANAGE_MINIAPP_DEV_MODE = 'false'
    $env:SELF_MANAGE_MINIAPP_SOURCE = 'auto'
    $env:VIRTUAL_ENV = $null
    $env:PYTHONPATH = $null
    $env:PYTHONHOME = $null
    $serverOut = Join-Path $runtime 'training-server.out.log'
    $serverErr = Join-Path $runtime 'training-server.err.log'
    $serverProcess = Start-Process -FilePath $python -ArgumentList @(
        '-m','uvicorn','exercise_studio.main:app','--host','127.0.0.1','--port','8000'
    ) -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput $serverOut `
      -RedirectStandardError $serverErr -PassThru
    $deadline = (Get-Date).AddSeconds(30)
    while (-not (Test-Health $origin) -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 500 }
    if (-not (Test-Health $origin)) { throw "Training server did not start. See $serverErr" }
}

$tunnelProcess = Get-OwnedProcess $state 'tunnel'
$tunnelUrl = if ($state) { $state.tunnel_url } else { $null }
if (-not $tunnelProcess -or -not $tunnelUrl -or -not (Test-Health $tunnelUrl)) {
    if ($tunnelProcess) { $tunnelProcess.Kill(); $tunnelProcess.WaitForExit(5000) | Out-Null }
    $cloudflared = (Get-Command cloudflared -ErrorAction SilentlyContinue).Source
    if (-not $cloudflared) { $cloudflared = 'C:\Program Files (x86)\cloudflared\cloudflared.exe' }
    if (-not (Test-Path -LiteralPath $cloudflared)) { throw 'cloudflared is not installed.' }
    $runId = [guid]::NewGuid().ToString('N')
    $tunnelOut = Join-Path $runtime "training-tunnel-$runId.out.log"
    $tunnelErr = Join-Path $runtime "training-tunnel-$runId.err.log"
    $tunnelProcess = Start-Process -FilePath $cloudflared -ArgumentList @(
        'tunnel','--no-autoupdate','--protocol','http2','--edge-ip-version','4','--url',$origin
    ) -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput $tunnelOut `
      -RedirectStandardError $tunnelErr -PassThru
    $deadline = (Get-Date).AddSeconds($WaitSeconds)
    $tunnelUrl = $null
    while ((Get-Date) -lt $deadline) {
        $tunnelProcess.Refresh()
        if ($tunnelProcess.HasExited) { throw "cloudflared exited. See $tunnelErr" }
        $logs = @($tunnelOut,$tunnelErr) | ForEach-Object {
            if (Test-Path -LiteralPath $_) { Get-Content -LiteralPath $_ -Raw }
        }
        $allLogs = $logs -join "`n"
        $match = [regex]::Match($allLogs, 'https://[a-z0-9-]+\.trycloudflare\.com')
        if ($match.Success -and $allLogs -match 'Registered tunnel connection') {
            $tunnelUrl = $match.Value
            break
        }
        Start-Sleep -Milliseconds 500
    }
    if (-not $tunnelUrl) {
        if (-not $tunnelProcess.HasExited) { $tunnelProcess.Kill() }
        throw "Cloudflare did not create a healthy tunnel. See $tunnelErr"
    }
}

[ordered]@{
    server_pid = if ($serverProcess) { $serverProcess.Id } else { $null }
    tunnel_pid = $tunnelProcess.Id
    tunnel_url = $tunnelUrl
    permanent_url = $permanentUrl
    updated_at = (Get-Date).ToUniversalTime().ToString('o')
} | ConvertTo-Json | Set-Content -LiteralPath $statePath -Encoding UTF8

$env:npm_config_cache = Join-Path $runtime 'npm-cache'
$env:XDG_CONFIG_HOME = $cloudflareAuth
$env:NODE_USE_SYSTEM_CA = '1'
$env:WRANGLER_SEND_METRICS = 'false'
if ($Action -eq 'Deploy') {
    & npx.cmd --yes wrangler@4.152.0 deploy --config $workerConfig
    if ($LASTEXITCODE -ne 0) { throw 'Worker deployment failed.' }
}
$tunnelUrl | & npx.cmd --yes wrangler@4.152.0 secret put TRAINING_ORIGIN --config $workerConfig
if ($LASTEXITCODE -ne 0) { throw 'Could not update TRAINING_ORIGIN.' }

$deadline = (Get-Date).AddSeconds(30)
while (-not (Test-Health $permanentUrl) -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 1 }
if (-not (Test-Health $permanentUrl)) { throw 'Permanent training gateway did not become healthy.' }
Write-Output ($permanentUrl + '/static/miniapp/index.html')
