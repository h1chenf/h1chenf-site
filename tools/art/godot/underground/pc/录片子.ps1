<#
  用真显卡把几间从头走一遍录成片子（1080p、4 倍去锯齿），比没有显卡的机器快几十倍。在看不见的桌面里跑，屏幕上不会弹出窗口。

  .\录片子.ps1 -ffmpeg C:\某处\ffmpeg.exe                 录空壳静海、蜡根石阶，放在旁边的 片子\ 里
  .\录片子.ps1 -ffmpeg C:\某处\ffmpeg.exe -哪几间 蜡根桥
  .\录片子.ps1 -ffmpeg C:\某处\ffmpeg.exe -哪几间 针尖黑湖 -停 7      开头在图上那个镜头多停几秒
#>
param(
    [Parameter(Mandatory = $true)][string]$ffmpeg,
    [string[]]$哪几间 = @("空壳静海", "蜡根石阶"),
    [int]$每秒 = 30,
    [double]$停 = 2.0,
    [string]$Godot = "C:\Users\h1chenf\DesktopStaging\尚硅谷\clau\Godot_v4.7.2-stable_win64.exe",
    [string]$藏 = "C:\Users\h1chenf\DesktopStaging\烛城\交接\工具\隐藏桌面运行.ps1"
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$这 = $PSScriptRoot
$放 = Join-Path $这 "片子"
New-Item -ItemType Directory -Force $放 | Out-Null
foreach ($间 in $哪几间) {
    $帧 = Join-Path ([IO.Path]::GetTempPath()) ("zhucheng_film_" + [Guid]::NewGuid().ToString("N").Substring(0, 8))
    $参数 = "--main-pack `"$这\stage.pck`" res://bench.tscn -- --room $间 --film `"$帧`" --fps $每秒 --open $停"
    & $藏 -程序 $Godot -参数 $参数 -目录 $这 -超时秒 420
    $几张 = @(Get-ChildItem $帧 -Filter *.jpg).Count
    Write-Output "== $间：$几张 张"
    # ffmpeg 的进度写在错误流里，不能让它触发 Stop
    $ErrorActionPreference = "Continue"
    & $ffmpeg -y -loglevel error -framerate $每秒 -i "$帧\%04d.jpg" -c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p -movflags +faststart "$放\$间.mp4"
    $ErrorActionPreference = "Stop"
    if ((Test-Path "$放\$间.mp4") -and (Get-Item "$放\$间.mp4").Length -gt 100KB) {
        Write-Output "$放\$间.mp4  $([math]::Round((Get-Item "$放\$间.mp4").Length / 1MB, 1)) MB"
        Write-Output "用完的帧在 $帧，可以删"
    } else { Write-Output "片子没压成，帧还在 $帧" }
}
