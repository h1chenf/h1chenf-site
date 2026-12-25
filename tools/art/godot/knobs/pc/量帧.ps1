<#
  在真显卡上量每一档的帧数。画面在看不见的桌面里跑，屏幕上不弹窗口。五间房、七档，每档从头走到尾三秒，一遍两分钟上下。
  放在“边走边拧.exe”旁边跑，结果写在旁边的 量出来的数\ 里。

  .\量帧.ps1
  .\量帧.ps1 -大小 2560x1440
  .\量帧.ps1 -藏 路径            隐藏桌面运行.ps1 不在老地方时
#>
param(
    [string]$大小 = "1920x1080",
    [string]$藏 = "C:\Users\h1chenf\DesktopStaging\烛城\交接\工具\隐藏桌面运行.ps1"
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$这 = $PSScriptRoot
$放 = Join-Path $这 "量出来的数"
New-Item -ItemType Directory -Force $放 | Out-Null
Get-CimInstance Win32_VideoController | ForEach-Object { "显卡 $($_.Name)，驱动 $($_.DriverVersion)" }
Get-CimInstance Win32_Battery | ForEach-Object { "电池状态 $($_.BatteryStatus)（2 = 插着电）" }

$头 = Join-Path $放 $大小
Remove-Item "$头.json", "$头.log" -ErrorAction SilentlyContinue
& $藏 -程序 (Join-Path $这 "边走边拧.exe") -参数 "--log-file `"$头.log`" -- --size $大小 --bench `"$头.json`"" -目录 $这 -超时秒 400
if (-not (Test-Path "$头.json")) { Write-Output "没写出结果，看 $头.log"; exit 1 }
$数 = Get-Content "$头.json" -Raw -Encoding UTF8 | ConvertFrom-Json
Write-Output "$($数.gpu)，$($数.api)，$大小"
foreach ($r in $数.rows) {
    $四 = $r.gpu_99 * 4; $七 = $r.gpu_99 * 7
    $过 = if ($七 -le 16.7) { "1060 过" } elseif ($四 -le 16.7) { "1060 按四倍过，按最坏七倍不过" } else { "1060 不过" }
    Write-Output ("{0}　{1}：显卡 {2:N2} 毫秒，99% 在 {3:N2} 以内；一帧 {4:N2} 毫秒。{5}" -f $r.room, $r.say, $r.gpu_mid, $r.gpu_99, $r.ms_mid, $过)
}
