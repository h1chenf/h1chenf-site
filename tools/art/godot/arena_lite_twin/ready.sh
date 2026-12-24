#!/usr/bin/env bash
# 把 stage/ 里的模型和贴图导入好。场地的图（图0.png 起）压成显卡直接读的格式，带一级级缩小的图；天、人的图不压。
#   bash ready.sh          正式的，压 BC7，四张 4096 的图要几分钟
#   bash ready.sh 快       试看，图不压，只带缩小的图
set -euo pipefail
cd "$(dirname "$0")"
GODOT="${GODOT:-../../bin/godot}"
"$GODOT" --headless --path . --import > /tmp/arena_import.log 2>&1 || { tail -20 /tmp/arena_import.log; exit 1; }
MODE=2; [ "${1:-}" = 快 ] && MODE=0
for f in stage/图[0-9]*.png.import stage/人_跑.png.import stage/映.png.import; do
  [ -e "$f" ] || continue
  m=$MODE; case "$f" in *人_跑*|*映*) m=0 ;; esac
  sed -i "s|^compress/mode=.*|compress/mode=$m|; s|^compress/high_quality=.*|compress/high_quality=true|; s|^mipmaps/generate=.*|mipmaps/generate=true|; s|^detect_3d/compress_to=.*|detect_3d/compress_to=0|" "$f"
done
# 模型的点别压成 16 位：一件分在两张贴图里的时候，两半各压各的，接缝上会漏出零星的黑点
sed -i "s|^meshes/force_disable_compression=.*|meshes/force_disable_compression=true|" stage/*.glb.import
for f in stage/天*.png.import; do [ -e "$f" ] && sed -i "s|^detect_3d/compress_to=.*|detect_3d/compress_to=0|" "$f"; done
"$GODOT" --headless --path . --import > /tmp/arena_import.log 2>&1 || { tail -20 /tmp/arena_import.log; exit 1; }
grep -i "error" /tmp/arena_import.log | sort | uniq -c | head -5 || true
