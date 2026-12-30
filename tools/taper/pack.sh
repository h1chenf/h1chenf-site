#!/usr/bin/env bash
# 把新工程打成用户解压、双击就开的 Windows 包。
# 用法：bash tools/taper/pack.sh <放成品的文件夹>      要顺便出 Linux 版自己试跑：前面加 LINUX=1
# 先装好 Godot 4.7.2 的导出模板（只用到 windows_release_x86_64.exe；LINUX=1 时加 linux_release.x86_64）。
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
out="$(mkdir -p "$1" && cd "$1" && pwd)"
godot="${GODOT:-$root/tools/art/bin/godot}"
name="烛城灰模房"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
p="$work/project"
box="$work/$name"
mkdir -p "$box/许可证"
cp -r "$root/taper" "$p"
rm -rf "$p/.godot"
cp "$here/export_presets.cfg" "$here/licenses.gd" "$p/"
"$godot" --headless --path "$p" --import
"$godot" --headless --path "$p" --export-release win "$box/$name.exe"
if [ -n "${LINUX:-}" ]; then "$godot" --headless --path "$p" --export-release linux "$out/$name.x86_64"; fi
"$godot" --headless --path "$p" -s res://licenses.gd -- "$box/许可证/Godot 和它用到的库.txt"
plain() { { printf "\xEF\xBB\xBF"; sed "s/$/\r/" "$1"; } > "$2"; }        # 老记事本也认得
plain "$here/先看我.txt" "$box/先看我.txt"
plain "$root/taper/ui/menu/字体许可.txt" "$box/许可证/字体.txt"      # 两套字体要求许可证跟着走
rm -f "$out/$name.zip"
python3 - "$work" "$name" "$out/$name.zip" <<'P'
import os, sys, zipfile
root, name, to = sys.argv[1:]
with zipfile.ZipFile(to, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for d, _, fs in os.walk(os.path.join(root, name)):
        for f in sorted(fs):
            q = os.path.join(d, f)
            z.write(q, os.path.relpath(q, root))
P
ls -la "$out"
