#!/usr/bin/env bash
# 从头算出地底四间场景，存到 tools/art/godot/underground/stage/。四核上五到八分钟。
#   run.sh                 细纹、主角剪影、四间
#   run.sh 蜡根桥 …        只算这几间
# 换地方存就设 STAGE；中间文件在 UNDER_WORK（默认 ~/work/underground）。
set -euo pipefail
cd "$(dirname "$0")"
P="$PWD/../.venv/bin/python"; export STAGE="${STAGE:-$PWD/../godot/underground/stage}"; W="${UNDER_WORK:-$HOME/work/underground}"
export RING_WORK="$W/针尖栈道" SEA_WORK="$W/空壳静海" ROOT_WORK="$W/蜡根石阶" BRIDGE_WORK="$W/蜡根桥"
"$P" -c "import embreex, triangle, fast_simplification, scipy" 2>/dev/null || "$P" -m pip install -q embreex triangle fast-simplification scipy pillow
mkdir -p "$STAGE"; touch "$STAGE/.gdignore"
[ $# -gt 0 ] || { "$P" tex.py "$STAGE"; "$P" hero_sheet.py "$STAGE/人.png"; }
for r in "${@:-空壳静海 针尖栈道 蜡根石阶 蜡根桥}"; do
  for n in $r; do
    echo "== $n"
    case "$n" in
      空壳静海) (cd shell_sea && "$P" build.py && "$P" room.py) ;;
      针尖栈道) (cd needle_ring && "$P" rock.py && "$P" walk.py && "$P" shore.py && "$P" room.py) ;;
      蜡根石阶) (cd root_stair && "$P" build.py && "$P" room.py) ;;
      蜡根桥) (cd root_bridge && "$P" build.py && "$P" room.py) ;;
      *) echo "没有这一间：$n"; exit 1 ;;
    esac
  done
done
