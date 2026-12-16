#!/usr/bin/env bash
# 重新生成 art/ 下的全部图层（约 8 分钟，CPU 渲染）。先跑过 tools/art/setup.sh。
#   bash tools/art/godot/opening_greybox/build_art.sh
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ART="$HERE/../.."
PY="$ART/.venv/bin/python"
TMP="${TMPDIR:-/tmp}/taper-opening-art"
mkdir -p "$TMP" "$HERE/art"
"$PY" -c "import OpenEXR, PIL" 2>/dev/null || "$ART/.venv/bin/pip" install -q OpenEXR pillow
# 寄居巷、坡地村落、出村崖边路、远景：3D 场景 → 分层 EXR → 加雾分色的透明底 PNG
for mode in far alley village road; do
  SAMPLES=$([ "$mode" = village ] && echo 128 || echo 48) "$PY" "$ART/blender/diaojiao/strips.py" "$mode" "$TMP/exr" > "$TMP/$mode.log" 2>&1 &
done
# 12-16：崖边路活动层改由 descent 渲（同一个相机，多了下崖石阶、崖脚、石崖、残墙、空寨坡入口），后排加空寨坡台地
ONLY=front SAMPLES=48 "$PY" "$ART/blender/diaojiao/strips.py" descent "$TMP/exr" > "$TMP/descent.log" 2>&1 &
SAMPLES=48 "$PY" "$ART/blender/diaojiao/strips.py" hill "$TMP/exr" > "$TMP/hill.log" 2>&1 &
wait
"$PY" "$ART/blender/diaojiao/strips_px.py" "$TMP/exr" "$HERE/art"
mv -f "$HERE/art/descent_front.png" "$HERE/art/road_front.png"
# 12-16 制作人：村落后排最右边雾里那栋灰楼删掉（只删这一栋）
"$PY" "$HERE/village_back_fix.py" "$HERE/art/village_back.png"
# 注：12-16 塌方和石崖删掉以后整张重渲，崖边路那段的光会有极小差别（平均 4/255）；
#     仓里的 road_front.png 在 x<3316 保留了删之前的像素，开场逐像素不变
ls -la "$HERE/art"
