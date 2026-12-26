#!/usr/bin/env bash
# 从头算出地底五间场景，存到 tools/art/godot/underground/stage/。四核上五到八分钟。
#   run.sh                 细纹、主角剪影、地底五间
#   run.sh 云上风廊        不在地底，单独算；要用户那张图和旧的天（WIND_REF、WIND_SKY，见 wind_gallery/README.md）
#   run.sh 裁缝戏台        不在地底，单独算；要用户那张图（TAILOR_PIC）和放大图用的模型，见 tailor_stage/README.md
#   run.sh 蜡根桥 …        只算这几间
# 针尖黑湖要用户那张图：设 LAKE_REF（图在哪见 README）
# 换地方存就设 STAGE；中间文件在 UNDER_WORK（默认 ~/work/underground）。
set -euo pipefail
cd "$(dirname "$0")"
P="$PWD/../.venv/bin/python"; export STAGE="${STAGE:-$PWD/../godot/underground/stage}"; W="${UNDER_WORK:-$HOME/work/underground}"
export RING_WORK="$W/针尖栈道" SEA_WORK="$W/空壳静海" ROOT_WORK="$W/蜡根石阶" BRIDGE_WORK="$W/蜡根桥" LAKE_WORK="$W/针尖黑湖" WIND_WORK="${WIND_WORK:-$W/云上风廊}" TAILOR_WORK="${TAILOR_WORK:-$W/裁缝戏台}"
"$P" -c "import embreex, triangle, fast_simplification, scipy, cv2" 2>/dev/null || "$P" -m pip install -q embreex triangle fast-simplification scipy pillow opencv-python-headless
mkdir -p "$STAGE"; touch "$STAGE/.gdignore"
[ $# -gt 0 ] || { "$P" tex.py "$STAGE"; "$P" hero_sheet.py "$STAGE/人.png"; }
for r in "${@:-空壳静海 针尖栈道 蜡根石阶 蜡根桥 针尖黑湖}"; do
  for n in $r; do
    echo "== $n"
    case "$n" in
      空壳静海) (cd shell_sea && "$P" build.py && "$P" room.py) ;;
      空壳静海新) (cd shell_sea && "$P" ../style/man.py && "$P" look.py 搭 && "$P" look.py) ;;          # 新的料子和光，见 style/README.md
      针尖栈道) (cd needle_ring && "$P" rock.py && "$P" walk.py && "$P" shore.py && "$P" room.py) ;;
      蜡根石阶) (cd root_stair && "$P" build.py && "$P" room.py) ;;
      蜡根桥) (cd root_bridge && "$P" build.py && "$P" room.py) ;;
      针尖黑湖) mkdir -p "$LAKE_WORK"; (cd needle_lake && { "$P" cut.py & "$P" water.py & wait -n && wait -n; } && "$P" room.py) ;;
      云上风廊) (cd wind_gallery && "$P" build.py && "$P" paint.py && "$P" room.py) ;;
      裁缝戏台) mkdir -p "$TAILOR_WORK"; [ -f "$TAILOR_WORK/ref2.png" ] || "$P" ../cutout/up.py "$TAILOR_PIC" "$TAILOR_WORK/ref2.png"
        [ -f "$TAILOR_WORK/层.npz" ] || (cd ../cutout/tailor && "$P" cut.py)
        (cd tailor_stage && for s in tower drape hall props dress box paint room; do "$P" $s.py; done) ;;
      *) echo "没有这一间：$n"; exit 1 ;;
    esac
  done
done
