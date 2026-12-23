#!/usr/bin/env bash
# 从场地的 .blend 做到能放进 Godot 的轻量版。原来的 .blend 只读。
#
#   bash run.sh 场地名 输出目录                 正式的，四核、16 GB 内存约一小时，几乎都花在烘图（或拍照）
#   ARENA_SIZE=2048 bash run.sh 场地名 输出目录   小图试跑，约二十分钟，用来查有没有黑面、漏面
#
# 上颜色有两种办法，看配置里有没有 shots：没有就在贴图上烘（bake.py），有就从镜头的位置拍照再贴回去（shoot.py、project.py）。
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
read -r SHEETS TURNS SHOTS FLOOR < <(python3 -c "import json,sys; c=json.load(open(f'scenes/{sys.argv[1]}.json')); print(c['atlases'], len(c['samples']), len(c.get('shots', [])), int('floor' in c))" "$ARENA")
if [ "$SHOTS" -gt 0 ]; then
  for i in $(seq 0 $((SHOTS - 1))); do "$PY" shoot.py "$ARENA" "$i" | grep ' s$'; done
  "$PY" project.py "$ARENA" "$OUT"
else
  "$PY" paint.py "$ARENA"
  for turn in $(seq 0 $((TURNS - 1))); do
    for i in $(seq 0 $((SHEETS - 1))); do "$PY" bake.py "$ARENA" "$i" "$turn" | grep ' s$'; done
  done
  LD_LIBRARY_PATH="$SITE/bpy/lib" ../../.venv/bin/python tex.py "$ARENA" "$OUT"
fi
[ "$FLOOR" = 0 ] || "$PY" mirror.py "$ARENA" "$OUT"
"$PY" pack.py "$ARENA" "$OUT/${NAME}_轻量.glb"
"$PY" compare.py "$ARENA" "$OUT/对照_左轻量_右原版.png"
