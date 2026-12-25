<#
  在真显卡上量每种画面的帧数。画面在看不见的桌面里跑，屏幕上不会弹窗口。结果写在旁边的 量出来的数\ 里。
  旁边要有打好的 画面.pck。

  .\量帧.ps1                                1080p，两遍
  .\量帧.ps1 -遍 1 -大小 2560x1440
  .\量帧.ps1 -Godot 路径 -藏 路径            两个工具不在老地方时
#>
param(
    [int]$遍 = 2,
    [string]$大小 = "1920x1080",
    [string]$Godot = "C:\Users\h1chenf\DesktopStaging\尚硅谷\clau\Godot_v4.7.2-stable_win64.exe",
    [string]$藏 = "C:\Users\h1chenf\DesktopStaging\烛城\交接\工具\隐藏桌面运行.ps1"
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$这 = $PSScriptRoot
$放 = Join-Path $这 "量出来的数"
New-Item -ItemType Directory -Force $放 | Out-Null

Write-Output "== 电脑"
Get-CimInstance Win32_VideoController | ForEach-Object { "显卡 $($_.Name)，驱动 $($_.DriverVersion)" }
Get-CimInstance Win32_Battery | ForEach-Object { "电池状态 $($_.BatteryStatus)（2 = 插着电）" }

for ($i = 1; $i -le $遍; $i++) {
    $头 = Join-Path $放 "$大小`_$i"
    Remove-Item "$头.json", "$头.log" -ErrorAction SilentlyContinue
    $参数 = "--log-file `"$头.log`" --main-pack `"$这\画面.pck`" -- --size $大小 --bench `"$头.json`""
    & $藏 -程序 $Godot -参数 $参数 -目录 $这 -超时秒 300
    Write-Output "== $大小 第 $i 遍"
    if (-not (Test-Path "$头.json")) { Write-Output "没写出结果，看 $头.log"; continue }
    $数 = Get-Content "$头.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    Write-Output "$($数.gpu)，$($数.api)，贴图 $($数.texture_mb) MB，网格 $($数.mesh_mb) MB"
    foreach ($r in $数.rows) {
        $四 = $r.gpu_99 * 4; $七 = $r.gpu_99 * 7
        $过 = if ($七 -le 16.7) { "1060 过" } elseif ($四 -le 16.7) { "1060 按四倍过，按最坏七倍不过" } else { "1060 不过" }
        Write-Output ("{0} {1}（{2}）：一帧平均 {3:N2} 毫秒，99% 在 {4:N2} 以内；显卡 {5:N2} 毫秒，99% 在 {6:N2} 以内；{7} 面，{8} 次绘制。{9}" -f $r.look, $r.what, $r.size, $r.ms_mean, $r.ms_99, $r.gpu_mid, $r.gpu_99, $r.tris, $r.draws, $过)
    }
}
