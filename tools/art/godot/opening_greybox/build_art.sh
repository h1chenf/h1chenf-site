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
wait
"$PY" "$ART/blender/diaojiao/strips_px.py" "$TMP/exr" "$HERE/art"
ls -la "$HERE/art"
