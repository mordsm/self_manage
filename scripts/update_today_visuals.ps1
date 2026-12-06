$ErrorActionPreference = "Stop"

$ProjectRoot = "C:\workspace\self_manage"
$DailyFile = Join-Path $ProjectRoot "data\daily_exercises.json"

$Visuals = @{
    "Distraction control drill" = "/static/img/on_demand_distraction_control_drill.png"
    "Single-leg balance" = "/static/img/on_demand_single_leg_balance.png"
    "Wall posture reset" = "/static/img/on_demand_wall_posture_reset.png"
    "Calf raises" = "/static/img/on_demand_calf_raises.png"
    "1 small talk interaction" = "/static/img/on_demand_small_talk_interaction.png"
}

$Data = Get-Content -Raw -LiteralPath $DailyFile | ConvertFrom-Json
$Updated = @()

foreach ($Exercise in $Data.exercises) {
    if ($Exercise.status -eq "pending" -and $Visuals.ContainsKey($Exercise.title)) {
        $Exercise.visual_asset = $Visuals[$Exercise.title]
        $Updated += $Exercise.title
    }
}

$Data | ConvertTo-Json -Depth 10 | Set-Content -Encoding UTF8 -LiteralPath $DailyFile
$Updated | ForEach-Object { Write-Output $_ }
