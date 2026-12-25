#!/usr/bin/env bash
# 打成双击就开的 Windows 包。先跑过 ../setup.sh；要装 Godot 4.7.2 的导出模板，只用到 windows_release_x86_64.exe。
# 用法：bash pack.sh 放成品的文件夹
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$(mkdir -p "$1" && cd "$1" && pwd)"
box="$(mktemp -d)/边走边拧"
mkdir -p "$box"
cp "$here/export_presets.cfg" "$here/../export_presets.cfg"
"$here/../../../bin/godot" --headless --path "$here/.." --export-release win "$box/边走边拧.exe"
cp "$here/量帧.ps1" "$here/说明.txt" "$box/"
rm -f "$out/边走边拧.zip"
python3 - "$box" "$out/边走边拧.zip" <<'P'
import os, sys, zipfile
with zipfile.ZipFile(sys.argv[2], "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f in sorted(os.listdir(sys.argv[1])):
        z.write(os.path.join(sys.argv[1], f), "边走边拧/" + f)
P
rm -rf "$(dirname "$box")"
ls -la "$out"
