#!/usr/bin/env bash
# 把台球打成别人解压就能玩的 Windows 压缩包（不带烛城别的内容）。
# 用法：GODOT=/路径/godot bash pack.sh <放成品的文件夹>
# 先装好 Godot 4.7.2 的导出模板（只用到 windows_release_x86_64.exe）；要试跑 Linux 版再加 linux_release.x86_64。
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$(mkdir -p "$1" && cd "$1" && pwd)"
godot="${GODOT:-godot}"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
p="$work/project"
box="$work/台球试玩"
mkdir -p "$p" "$box/许可证"
cp -r "$here/../../../game/billiards" "$p/billiards"
cp "$here"/{project.godot,export_presets.cfg,icon.png,licenses.gd} "$p/"
# 号码图和声音是照原样读的，不走 Godot 的导入，要写明“原样留着”，不然打包时会被丢掉
for f in "$p"/billiards/look/digits.png "$p"/billiards/sound/*.wav; do printf '[remap]\n\nimporter="keep"\n' > "$f.import"; done
"$godot" --headless --path "$p" --import
"$godot" --headless --path "$p" --export-release win "$box/台球试玩.exe"
if [ -n "${LINUX:-}" ]; then "$godot" --headless --path "$p" --export-release linux "$out/台球试玩.x86_64"; fi
"$godot" --headless --path "$p" -s res://licenses.gd -- "$box/许可证/Godot 和它用到的库.txt"
cp "$p/billiards/第三方许可证/pooltool_LICENSE.txt" "$box/许可证/"
printf '\xef\xbb\xbf%s\r\n' '球的物理是从 pooltool（https://github.com/ekiefl/pooltool，作者 Evan Kiefl 等，Apache 2.0）改写过来的：换成了 GDScript，去掉了跳球和飞出台，加了可以调的带偏和加塞强度。许可证原文见 pooltool_LICENSE.txt。' '游戏引擎是 Godot（MIT）。球上的号码用的是 Liberation Serif（SIL OFL 1.1）。' > "$box/许可证/说明.txt"
cp "$here/先看我.txt" "$box/"
rm -f "$out/台球试玩.zip"
python3 - "$work" "$out/台球试玩.zip" <<'P'
import os, sys, zipfile
root, to = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(to, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for d, _, fs in os.walk(os.path.join(root, "台球试玩")):
        for f in sorted(fs):
            q = os.path.join(d, f)
            z.write(q, os.path.relpath(q, root))
P
ls -la "$out"
