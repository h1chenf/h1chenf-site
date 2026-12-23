#!/bin/bash
# 从头到尾跑一遍：建壳 → 深度图 → 缝线 → 裂纹场 → 上色 → 遮挡 → 拼贴图 → 出成品。用法：./run.sh 输出目录 [从哪一步开始：壳 色 图]
set -eo pipefail; cd "$(dirname "$0")"; P=${PY:-../../.venv/bin/python}; O=${1:?输出目录}; S=${2:-壳}; bad() { if grep -q '!!' "$1"; then grep -A12 '!!' "$1"; exit 1; fi; }
L=$(mktemp -d)
if [ "$S" = 壳 ]; then
  $P pieces.py > $L/a 2>&1; bad $L/a; $P pieces.py > $L/a 2>&1; bad $L/a          # 跑两遍：第二遍才知道邻片的边在哪，对缝才严
  $P solid.py > $L/a 2>&1; bad $L/a; $P -c "import scene; scene.depth(True)"; $P thread.py | tail -1; $P -c "import scene; scene.crackfield(True)"
fi
if [ "$S" = 壳 ] || [ "$S" = 色 ]; then $P paint.py > $L/b 2>&1; bad $L/b; $P ao.py > $L/c 2>&1; bad $L/c; fi
$P atlas.py 整身 4096 | tail -1; $P export.py 整身 "$O" 2>/dev/null | grep 物体
