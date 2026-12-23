#!/bin/bash
# 每块壳单独一个 .glb、单独一套贴图；再加三块碎壳。用法：./single.sh 输出目录 [壳 碎]
set -eo pipefail; cd "$(dirname "$0")"; P=${PY:-../../.venv/bin/python}; O=${1:?输出目录}; W=${2:-壳碎}; R=${HB_SHARD:-/home/user/work/hb/shard}
one() { $P - "$1" <<'PY'
import sys, scene
n = [x for x in scene.names() if x != '黑影身子']; k = int(sys.argv[1]); print('\n'.join(n[k::4]))
PY
}
run() { if grep -q '!!' "$1"; then cat "$1"; exit 1; fi; tail -${2:-1} "$1"; }
L=$(mktemp -d)
if [[ $W == *壳* ]]; then
  $P atlas.py 单片 > $L/a 2>&1; run $L/a 3
  for k in 0 1 2 3; do (mapfile -t N < <(one $k); $P export.py 单片 "$O" "${N[@]}" > $L/e$k 2>&1) & done; wait; for k in 0 1 2 3; do run $L/e$k; done
fi
if [[ $W == *碎* ]]; then
  $P shard.py > $L/s 2>&1; run $L/s 6
  HB_PARTS=$R/parts/ HB_TEX=$R/tex/ HB_AO=$R/ao/ HB_CACHE=$R/cache/ HB_PACK=$R/pack/ $P export.py 单片 "$O" 肩弧碎壳 胸甲碎壳 锐片碎壳 2>/dev/null | grep 面 || true
fi
