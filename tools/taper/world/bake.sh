#!/usr/bin/env bash
# 重出外头那片地形的网格：pack.py 搭好、上色、切块，save.gd 存成 taper/world/chapter1.scn。四五秒。
# 要 numpy、scipy、shapely；看一眼俯瞰图用 python3 terrain.py <存到哪.png>，另要 pillow。
#   rooms3d.py   每间房在世界里的位置，照地图来     terrain.py   山、水、路基的高低
#   props.py     远处的房子、桥、塔                 chapter1.py  第一章走得到跟前的东西
# 找 Godot 的顺序：环境变量 GODOT、tools/art/bin/godot、系统里的 godot。
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
top="$here/../../.."
godot="${GODOT:-}"
[ -n "$godot" ] || { [ -x "$top/tools/art/bin/godot" ] && godot="$top/tools/art/bin/godot"; } || godot=godot
raw="$(mktemp)"
trap 'rm -f "$raw"' EXIT
(cd "$here" && python3 -B pack.py "$raw")
"$godot" --headless --path "$top/taper" --script "$here/save.gd" -- "$raw" res://world/chapter1.scn
