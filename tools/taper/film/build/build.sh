#!/usr/bin/env bash
# 重出试验房自己建的模型：set.glb 亭子、台基、路、枯树，far.glb 石崖、峰林、塔的下半截，plants.glb 芦苇、草、稻茬，props.glb 风灯和白灯笼，
# street.glb 修锁铺外头那条街（连着 street.json，记着檐口在哪）。
#   bash tools/taper/film/build/build.sh            前四个出到 taper/rooms/film/assets/，街出到 taper/rooms/street/assets/
#   bash tools/taper/film/build/build.sh <文件夹>   都出到别处，拿来比一比
# 形状都写在 build_*.py 里，geo.py 是它们共用的小工具；街的摆法照 tools/taper/world/chapter1.py，搭法在 street_kit.py；塔是从 taper/world/chapter1.scn 拿出来的，跟第一章那座是同一座。
# 要 tools/art/setup.sh 装好的那套 Python（带 bpy），往里再装一个 shapely；还要 Godot。出完让引擎导入一遍：godot --headless --path taper --import
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
top="$(cd "$here/../../../.." && pwd)"
out="${1:-$top/taper/rooms/film/assets}"
street="${1:-$top/taper/rooms/street/assets}"
godot="${GODOT:-}"
[ -n "$godot" ] || { [ -x "$top/tools/art/bin/godot" ] && godot="$top/tools/art/bin/godot"; } || godot=godot
python="${PYTHON:-$top/tools/art/.venv/bin/python}"
tower="$(mktemp)"
trap 'rm -f "$tower"' EXIT
mkdir -p "$out" "$street"
"$godot" --headless --path "$top/taper" --script "$here/tower_out.gd" -- "$tower"
"$python" -B "$here/build_set.py" "$out"
"$python" -B "$here/build_far.py" "$out" "$tower"
"$python" -B "$here/build_plants.py" "$out"
"$python" -B "$here/build_props.py" "$out"
"$python" -B "$here/build_street.py" "$street"
