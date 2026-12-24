<#
  在真显卡上量裁缝戏台轻量版的帧数。在看不见的桌面里跑，屏幕上不会弹出窗口。
  结果写在旁边的 量出来的数\ 里。

  .\量帧.ps1                     默认显卡，和双击 看帧数.bat 用的一样，量两遍
  .\量帧.ps1 -名 集显 -第几块 1    换一块显卡量（走 Vulkan；第几块看 集显.log 里 Devices 那几行）
#>
param(
    [string]$名 = "独显",
    [int]$第几块 = -1,
    [int]$遍 = 2,
    [string]$Godot = $env:GODOT
)
$ErrorActionPreference = "Stop"
if (-not $Godot) { throw "没找到 Godot：加 -Godot 写上 Godot 4.7.2 的 exe 在哪，或者设环境变量 GODOT" }
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$这 = $PSScriptRoot
$藏 = Join-Path (Split-Path $这 -Parent) "工具\隐藏桌面运行.ps1"
$放 = Join-Path $这 "量出来的数"
New-Item -ItemType Directory -Force $放 | Out-Null

Write-Output "== 电脑"
Get-CimInstance Win32_VideoController | ForEach-Object { "显卡 $($_.Name)，驱动 $($_.DriverVersion)，屏幕 $($_.CurrentHorizontalResolution)x$($_.CurrentVerticalResolution) @ $($_.CurrentRefreshRate)" }
Get-CimInstance Win32_Battery | ForEach-Object { "电池状态 $($_.BatteryStatus)（2 = 插着电），电量 $($_.EstimatedChargeRemaining)%" }
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) { nvidia-smi --query-gpu=name,driver_version,pstate,utilization.gpu,clocks.gr,clocks.max.gr,power.draw,memory.used,memory.total --format=csv }

for ($i = 1; $i -le $遍; $i++) {
    $头 = Join-Path $放 "$名$i"
    Remove-Item "$头.*" -ErrorAction SilentlyContinue
    $参数 = "--log-file `"$头.log`" --main-pack `"$这\stage.pck`""
    if ($第几块 -ge 0) { $参数 = "--verbose --rendering-method mobile --rendering-driver vulkan --gpu-index $第几块 " + $参数 }
    $参数 += " res://bench.tscn -- --bench `"$头.json`" --orig `"$这\orig.pck`""
    & $藏 -程序 $Godot -参数 $参数 -目录 $这 -超时秒 150
    Write-Output "== $名 第 $i 遍"
    if (-not (Test-Path "$头.json")) { Write-Output "没写出结果，看 $头.log"; continue }
    $数 = Get-Content "$头.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Output "$($数.gpu)，$($数.api)，装载 $($数.load_ms) 毫秒，贴图 $($数.texture_mb) MB，网格 $($数.mesh_mb) MB"
    foreach ($s in $数.steps) {
        Write-Output ("{0}：{1} 帧/秒，一帧平均 {2:N3} 毫秒，99% 在 {3:N3} 以内，最长 {4:N2}；显卡 {5:N3} 毫秒，99% 在 {6:N3} 以内；{7} 面，{8} 次绘制" -f $s.name, $s.fps, $s.ms_mean, $s.ms_99, $s.ms_max, $s.gpu_ms, $s.gpu_ms_99, $s.tris, $s.draws)
    }
}
