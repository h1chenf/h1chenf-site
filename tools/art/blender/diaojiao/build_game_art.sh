#!/usr/bin/env bash
# 重新出开场的 3D 图层，直接写进 game/art/（约 8 分钟，CPU 渲染）。先跑过 tools/art/setup.sh。
#   bash tools/art/blender/diaojiao/build_game_art.sh
# 远山、腰云、路面、松枝、檐口这几张不在这里，是 game/art/bake.cjs 画的：在 game/ 里跑 node art/bake.cjs（Node 22 以上）。
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ART="$(cd "$HERE/../.." && pwd)"
OUT="$(cd "$ART/../.." && pwd)/game/art"
PY="$ART/.venv/bin/python"
TMP="${TMPDIR:-/tmp}/taper-opening-art"
mkdir -p "$TMP"
"$PY" -c "import OpenEXR, PIL" 2>/dev/null || "$ART/.venv/bin/pip" install -q OpenEXR pillow
# 寄居巷、坡地村落、出村崖边路、远景：3D 场景 → 分层 EXR → 加雾分色的透明底 PNG
for mode in far alley village road; do
  SAMPLES=$([ "$mode" = village ] && echo 128 || echo 48) "$PY" "$HERE/strips.py" "$mode" "$TMP/exr" > "$TMP/$mode.log" 2>&1 &
done
# 12-16：崖边路活动层改由 descent 渲（同一个相机，多了下崖石阶、崖脚、石崖、残墙、空寨坡入口），后排加空寨坡台地
ONLY=front SAMPLES=48 "$PY" "$HERE/strips.py" descent "$TMP/exr" > "$TMP/descent.log" 2>&1 &
SAMPLES=48 "$PY" "$HERE/strips.py" hill "$TMP/exr" > "$TMP/hill.log" 2>&1 &
wait
"$PY" "$HERE/strips_px.py" "$TMP/exr" "$OUT"
mv -f "$OUT/descent_front.png" "$OUT/road_front.png"
ls -la "$OUT"
