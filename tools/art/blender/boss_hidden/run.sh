#!/bin/bash
# 从头到尾跑一遍：建壳 → 深度图 → 缝线 → 裂纹场 → 把左臂右肘烧开 → 上色 → 遮挡 → 拼贴图 → 剑和线环 → 绑骨 → 火 → 出成品。
# 用法：./run.sh 输出目录 [从哪一步开始：壳 烧 色 图 骨]。没烧的那套：HB_BURN=0 ./run.sh 输出目录（另给一套 HB_PARTS HB_TEX HB_AO HB_PACK，免得盖掉烧过的）
set -eo pipefail; cd "$(dirname "$0")"; P=${PY:-../../.venv/bin/python}; O=${1:?输出目录}; S=${2:-壳}; BURN=${HB_BURN:-1}; bad() { if grep -q '!!' "$1"; then grep -A12 '!!' "$1"; exit 1; fi; }
mkdir -p "$O"; L=$(mktemp -d); STEPS=(壳 烧 色 图 骨); from() { local a=-1 b=-1 k; for k in "${!STEPS[@]}"; do [ "${STEPS[k]}" = "$S" ] && a=$k; [ "${STEPS[k]}" = "$1" ] && b=$k; done; [ $a -ge 0 ] || { echo "没有这一步：$S"; exit 1; }; [ $a -le $b ]; }
if from 壳; then      # 先切完好的：图上的裂纹、针脚都照没烧的胳膊量
  export HB_BURN=0
  $P pieces.py > $L/a 2>&1; bad $L/a; $P pieces.py > $L/a 2>&1; bad $L/a          # 跑两遍：第二遍才知道邻片的边在哪，对缝才严
  $P solid.py > $L/a 2>&1; bad $L/a
  if [ "$BURN" = 1 ]; then HB_BURN=1 $P pieces.py 披风左 > $L/a 2>&1; bad $L/a; fi          # 披风烧短了一圈，针脚要照烧短的贴，不然会悬空
  $P -c "import scene; scene.depth(True)"; $P thread.py | tail -1; $P -c "import scene; scene.crackfield(True)"
fi
export HB_BURN=$BURN
if [ "$BURN" = 1 ] && from 烧; then $P pieces.py $($P -c "import burn; print(*burn.CUT, '右肘缠壳', '披风左')") > $L/a 2>&1; bad $L/a; $P solid.py 左臂内火 右肘内火 > $L/a 2>&1; bad $L/a; fi
if from 色; then $P paint.py > $L/b 2>&1; bad $L/b; $P ao.py > $L/c 2>&1; bad $L/c; fi
if from 图; then $P atlas.py 整身 4096 | tail -1; $P export.py 整身 "$O" 2>/dev/null | grep 物体; $P sword.py; $P ring.py; $P export.py 附件 "$O" 2>/dev/null | tail -1; fi
$P skel.py | tail -1; $P flame.py; $P fire.py "${HB_PACK:-/home/user/work/hb/pack/}火.json"; $P bind.py 绑骨 "$O/绑骨" 2>/dev/null | tail -2
