#!/usr/bin/env bash
# 从场地的 .blend 做到能放进 Godot 的轻量版。原来的 .blend 只读。
#
#   bash run.sh 场地名 输出目录                 正式的，四核、16 GB 内存约一小时，几乎都花在烘图
#   ARENA_SIZE=2048 bash run.sh 场地名 输出目录   小图试跑，约二十分钟，用来查有没有黑面、漏面
set -euo pipefail
cd "$(dirname "$0")"
ARENA="$1"; OUT="$(mkdir -p "$2" && cd "$2" && pwd)"
PY=../../bin/blender-py
SITE="$(ls -d ../../.venv/lib/python3*/site-packages)"
"$PY" -c "import igl, xatlas, embreex, meshoptimizer, OpenEXR, scipy" 2>/dev/null || ../../.venv/bin/pip install -q libigl xatlas embreex meshoptimizer OpenEXR scipy pillow
[ -d "$SITE/oidn" ] || ../../.venv/bin/pip install -q oidn
NAME="$(python3 -c "import json,sys; print(json.load(open(f'scenes/{sys.argv[1]}.json'))['name'])" "$ARENA")"

"$PY" pull.py "$ARENA"
"$PY" slim.py "$ARENA"
"$PY" atlas.py "$ARENA"
"$PY" hires.py "$ARENA"
"$PY" threads.py "$ARENA"
"$PY" verts.py "$ARENA"
"$PY" paint.py "$ARENA"
read -r SHEETS TURNS < <(python3 -c "import json,sys; c=json.load(open(f'scenes/{sys.argv[1]}.json')); print(c['atlases'], len(c['samples']))" "$ARENA")
for turn in $(seq 0 $((TURNS - 1))); do
  for i in $(seq 0 $((SHEETS - 1))); do "$PY" bake.py "$ARENA" "$i" "$turn" | grep ' s$'; done
done
LD_LIBRARY_PATH="$SITE/bpy/lib" ../../.venv/bin/python tex.py "$ARENA" "$OUT"
../../.venv/bin/python mirror.py "$ARENA" "$OUT"
"$PY" pack.py "$ARENA" "$OUT/${NAME}_轻量.glb"
"$PY" compare.py "$ARENA" "$OUT/对照_左轻量_右原版.png"
