#!/usr/bin/env bash
# 第二套光：灯换一套再烘一遍（配置里的 moods），只存它是第一套的几倍。先跑完 run.sh，中间目录还在。
#
#   bash night.sh 场地名 哪一种 输出目录          图只要 2048，四核上约二十分钟；输出目录里那份 glb 会重新打包
set -euo pipefail
cd "$(dirname "$0")"
ARENA="$1"; MOOD="$2"; OUT="$(mkdir -p "$3" && cd "$3" && pwd)"
PY=../../bin/blender-py
SITE="$(ls -d ../../.venv/lib/python3*/site-packages)"
export ARENA_WORK="${ARENA_WORK:-$HOME/work/arena_lite/$ARENA}"
FIRST="$ARENA_WORK"; SMALL="${NIGHT_SIZE:-2048}"
read -r NAME SHEETS TURNS < <(python3 -c "import json,sys; c=json.load(open(f'scenes/{sys.argv[1]}.json')); print(c['name'], c['atlases'], len(c['samples']))" "$ARENA")

ARENA_SIZE="$SMALL" "$PY" mood.py "$ARENA" "$MOOD" | tail -1
export ARENA_WORK="$FIRST/$MOOD" ARENA_SIZE="$SMALL"
"$PY" threads.py "$ARENA" | tail -1
"$PY" verts.py "$ARENA" | tail -1
for turn in $(seq 0 $((TURNS - 1))); do
  for i in $(seq 0 $((SHEETS - 1))); do "$PY" bake.py "$ARENA" "$i" "$turn" | grep ' s$'; done
done
mkdir -p "$ARENA_WORK/out"
LD_LIBRARY_PATH="$SITE/bpy/lib" ../../.venv/bin/python tex.py "$ARENA" "$ARENA_WORK/out"
export ARENA_WORK="$FIRST"; unset ARENA_SIZE
../../.venv/bin/python night.py "$ARENA" "$MOOD" "$OUT"
"$PY" pack.py "$ARENA" "$OUT/${NAME}_轻量.glb" | tail -1
