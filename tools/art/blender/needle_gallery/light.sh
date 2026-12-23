#!/usr/bin/env bash
# 从搭好的场景做到能放进 Godot 的轻量版。四核、16 GB 内存约四十分钟，几乎都花在烘光。
#
#   bash light.sh                  全跑一遍，产出放进 tools/art/godot/needle_gallery/stage/
#   SAMPLES=2 bash light.sh        少采几次，约一刻钟，粗看有没有黑面、漏面
#
# 要先有场景的中间文件（天、蜡、深浅），没有的话先跑一次 scene.py。缺的 Python 库见 arena_lite/run.sh。
set -euo pipefail
cd "$(dirname "$0")"
PY=../../.venv/bin/python
STAGE=../../godot/needle_gallery/stage
SITE="$(cd ../../.venv/lib/python3*/site-packages && pwd)"
OUT="$($PY -c 'import light; print(light.OUT)')"
N="${SAMPLES:-12}"
quiet() { grep '^第\|^地\|^高_\|Error' || true; }

$PY light.py
$PY light_bake.py 备 | quiet
for i in 0 1 2 3; do
  $PY light_bake.py 光 $i "$N" | quiet
  $PY light_bake.py 底 $i | quiet
done
$PY light_bake.py 地 $((N * 8 / 3)) | quiet
for i in 0 1 2 3 地 天; do LD_LIBRARY_PATH="$SITE/bpy/lib" $PY light_bake.py 图 $i; done
cp "$OUT"/图[0-3].png "$OUT"/地.png "$OUT"/天.png "$STAGE"/
$PY light_pack.py "$STAGE/针廊_轻量.glb"
