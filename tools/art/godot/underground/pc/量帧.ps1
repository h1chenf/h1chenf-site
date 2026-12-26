<#
  在真显卡上量地底几间的帧数。在看不见的桌面里跑，屏幕上不会弹出窗口。
  结果写在旁边的 量出来的数\ 里。

  .\量帧.ps1                              量空壳静海、蜡根石阶，各两遍
  .\量帧.ps1 -哪几间 蜡根桥,针尖栈道 -遍 1    换几间量
  .\量帧.ps1 -遍 1 -不去锯齿               关掉 4 倍去锯齿再量，看能省多少
#>
param(
    [string[]]$哪几间 = @("空壳静海", "蜡根石阶"),
    [int]$遍 = 2,
    [switch]$不去锯齿,
    [string]$Godot = "C:\Users\h1chenf\DesktopStaging\尚硅谷\clau\Godot_v4.7.2-stable_win64.exe",
    [string]$藏 = "C:\Users\h1chenf\DesktopStaging\烛城\交接\工具\隐藏桌面运行.ps1"
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$这 = $PSScriptRoot
$放 = Join-Path $这 "量出来的数"
New-Item -ItemType Directory -Force $放 | Out-Null

Write-Output "== 电脑"
Get-CimInstance Win32_VideoController | ForEach-Object { "显卡 $($_.Name)，驱动 $($_.DriverVersion)，屏幕 $($_.CurrentHorizontalResolution)x$($_.CurrentVerticalResolution) @ $($_.CurrentRefreshRate)" }
Get-CimInstance Win32_Battery | ForEach-Object { "电池状态 $($_.BatteryStatus)（2 = 插着电），电量 $($_.EstimatedChargeRemaining)%" }
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) { nvidia-smi --query-gpu=name,driver_version,pstate,utilization.gpu,clocks.gr,clocks.max.gr,power.draw,memory.used,memory.total --format=csv }

foreach ($间 in $哪几间) {
    for ($i = 1; $i -le $遍; $i++) {
        $头 = Join-Path $放 "$间$i$(if ($不去锯齿) { '_不去锯齿' })"
        Remove-Item "$头.json", "$头.log" -ErrorAction SilentlyContinue
        $参数 = "--log-file `"$头.log`" --main-pack `"$这\stage.pck`" res://bench.tscn -- --room $间 --bench `"$头.json`"$(if ($不去锯齿) { ' --nomsaa' })"
        & $藏 -程序 $Godot -参数 $参数 -目录 $这 -超时秒 150
        Write-Output "== $间 第 $i 遍$(if ($不去锯齿) { '，不去锯齿' })"
        if (-not (Test-Path "$头.json")) { Write-Output "没写出结果，看 $头.log"; continue }
        $数 = Get-Content "$头.json" -Raw -Encoding UTF8 | ConvertFrom-Json
        Write-Output "$($数.gpu)，$($数.api)，$($数.size)，装载 $($数.load_ms) 毫秒，贴图 $($数.texture_mb) MB，网格 $($数.mesh_mb) MB"
        foreach ($s in $数.steps) {
            Write-Output ("{0}：{1} 帧/秒，一帧平均 {2:N3} 毫秒，99% 在 {3:N3} 以内，最长 {4:N2}；显卡 {5:N3} 毫秒，最顺的一成 {11:N3}，99% 在 {6:N3} 以内，最慢一段 {7:N3}（第 {8} 米起）；{9} 面，{10} 次绘制" -f $s.name, $s.fps, $s.ms_mean, $s.ms_99, $s.ms_max, $s.gpu_ms, $s.gpu_ms_99, $s.gpu_worst, $s.gpu_worst_at, $s.tris, $s.draws, $s.gpu_ms_10)
        }
    }
}
