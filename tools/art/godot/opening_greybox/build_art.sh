#!/usr/bin/env bash
# 重新生成 art/ 下的全部图层。先跑过 tools/art/setup.sh。
#   bash tools/art/godot/opening_greybox/build_art.sh          # 全套：3D 渲染约 8 分钟 + 2D 约 1 分钟
#   SKIP_RENDER=1 bash .../build_art.sh                         # 只重跑 2D（远景、调色、前景），EXR 用上次的
#   SKIP_RENDER=1 bash .../build_art.sh village_front,road_back # 只重调这几层近景
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ART="$HERE/../.."
PY="$ART/.venv/bin/python"
TMP="${TMPDIR:-/tmp}/taper-opening-art"
mkdir -p "$TMP" "$HERE/art"
"$PY" -c "import OpenEXR, PIL, scipy" 2>/dev/null || "$ART/.venv/bin/pip" install -q OpenEXR pillow numpy scipy
# 近景（寄居巷、坡地村落、出村崖边路）：3D 场景 → 分层 EXR（颜色 + 深度）
if [ -z "${SKIP_RENDER:-}" ]; then
  for mode in alley village road; do
    SAMPLES=$([ "$mode" = village ] && echo 128 || echo 48) "$PY" "$ART/blender/diaojiao/strips.py" "$mode" "$TMP/exr" > "$TMP/$mode.log" 2>&1 &
  done
  wait
fi
# 远景（天、针塔、五层山、流云谷雾）、四角压暗、前景压边：2D 直接画
"$PY" "$HERE/paint/paint_far.py" "$HERE/art"
"$PY" "$HERE/paint/paint_fx.py" "$HERE/art"
"$PY" "$HERE/paint/paint_fg.py" "$HERE/art"
# 近景调色：按 08 的明度分层重排 EXR，出每段的图层、湿地倒影图、灯晕图和檐滴位置
"$PY" "$HERE/paint/grade_near.py" "$TMP/exr" "$HERE/art" ${1:-}
ls -la "$HERE/art"
