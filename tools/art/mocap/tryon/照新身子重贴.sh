#!/usr/bin/env bash
# 新身子绑好骨头以后，一条命令：把刀照它的后背重新贴一遍；手伸到背后够刀的四段（背着就劈、背着就架、慢拔、慢收）照新位置重算；打成能装进游戏的一包。
#   bash 照新身子重贴.sh 工程(taper) 新模型.glb 出文件夹 [贴]
# 第四个写“贴”：只算刀背在哪就停（一分钟），先给做背带、托刀那片皮的人用，这时候模型上没有背带、没有贴图都行。不写就做到底（三分钟）。
#   STOW=刀背在哪.json   位置已经定了，不重贴，直接从重算四段做起
#   BLADE=…              动作设计师的 hero-blade-moves 在哪（默认在共享文件夹里）。只读，一个字不动
#   RAW=…                真人原片在哪（默认 /tmp/mocap/raw），缺的自己下
#   GODOT=…              引擎在哪（默认 tools/art/bin/godot）
# 出来的：
#   刀背在哪.json   站直的坐标：护手底下那点、刀尖方向、刃朝哪、拔刀时刀往上蹿多少、左手拽背带的两个点
#   四段/           bei guard_bei draw sheathe 的 npz，交给动作设计师
#   包/             moves.json、poses.bin.gz、hero.glb
# 接着装：按 B 换着看，python3 tools/taper/new_hero.py 出文件夹/包 新模型.glb；用户点了头、顶上去，python 换上新身子.py 工程 出文件夹/包 新模型.glb。装完 --import，再 LOOK=1 过一遍.sh
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; repo="$(cd "$here/../../../.." && pwd)"; py="${PY:-$repo/tools/art/.venv/bin/python}"; godot="${GODOT:-$repo/tools/art/bin/godot}"
game="$(cd "$1" && pwd)"; glb="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"; mkdir -p "$3"; out="$(cd "$3" && pwd)"; only="${4:-}"
blade="${BLADE:-/mnt/project-files/art-tools/hero-blade-moves}"; raw="${RAW:-/tmp/mocap/raw}"; export RAW="$raw" NUMBA_CACHE_DIR="${NUMBA_CACHE_DIR:-/tmp/numba}" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
t0=$SECONDS; say() { echo "[$((SECONDS - t0)) 秒] $*"; }

if [ -n "${STOW:-}" ]; then cp "$STOW" "$out/刀背在哪.json"; say "位置照 $STOW"
else
  rm -rf "$out/工程" "$out/站走跑"; cp -r "$game" "$out/工程"; cp "$glb" "$out/工程/hero/data/hero.glb"; mkdir -p "$out/站走跑"
  "$godot" --headless --path "$out/工程" --import > "$out/导入.log" 2>&1 || { tail -5 "$out/导入.log"; echo "新模型导不进引擎"; exit 1; }
  "$godot" --headless --path "$out/工程" --fixed-fps 60 -- --script="$here/演一遍.gd" --out="$out/站走跑" --only=站,走,跑 > "$out/演.log" 2>&1 || true
  grep "演完" "$out/演.log" || { tail -5 "$out/演.log"; echo "没演完"; exit 1; }
  say "照它的后背贴刀"
  "$py" "$here/贴.py" "$glb" "$out/站走跑" "$out/刀背在哪.json" --从 "$blade/重排总包_12-25/导进引擎/刀背在哪.json"
fi
[ "$only" != 贴 ] || { say "只贴，到这儿"; exit 0; }

say "慢拔、慢收照新位置重算"
mkdir -p "$raw" "$out/真人底子" "$out/四段"
for c in 07_12 81_01 81_18 104_35 113_21 137_28; do
  [ -s "$raw/$c.bvh" ] || curl -sSfL "https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/0${c%%_*}/$c.bvh" -o "$raw/$c.bvh" || curl -sSfL "https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/${c%%_*}/$c.bvh" -o "$raw/$c.bvh"
done
( cd "$here/../body"; export OUT="$out/真人底子" STOW="$out/刀背在哪.json" REPO="$repo" PY="$py"
  [ -s "$OUT/loop_stand.json" ] || bash 全部重算.sh > "$OUT/底子.log" 2>&1 || { tail -5 "$OUT/底子.log"; exit 1; }
  "$py" draw_stand.py 拔 > "$OUT/拔.txt" 2>&1 & "$py" draw_stand.py 收 > "$OUT/收.txt" 2>&1 & wait; tail -q -n 2 "$OUT/拔.txt" "$OUT/收.txt"; "$py" chk_ds.py | tail -12 )
say "压成游戏里的快慢；背着就劈、背着就架"
rm -rf "$out/脚本"; cp -r "$blade/背刀拔刀_12-30/脚本" "$out/脚本"
"$py" "$out/脚本/retime.py" "$out/真人底子" "$out/四段" | grep -v 左手离开
( cd "$out/脚本"; CARRY="$out/刀背在哪.json" "$py" export.py "$out/四段" bei guard_bei )

say "打包"
rm -rf "$out/总包" "$out/包"; mkdir -p "$out/总包/导进引擎" "$out/包"
cp "$blade"/重排总包_12-25/导进引擎/*.py "$blade"/重排总包_12-25/导进引擎/*.json "$out/总包/导进引擎/"; rm -f "$out/总包/导进引擎/moves.json"; cp -r "$blade/重排总包_12-25/导进引擎/数据_旧版" "$out/总包/导进引擎/"; cp -r "$blade/重排总包_12-25/数据" "$out/总包/"
cp "$out/刀背在哪.json" "$out/总包/导进引擎/"; cp "$out/四段/bei.npz" "$out/总包/数据/pi_back.npz"; cp "$out/四段/guard_bei.npz" "$out/总包/数据/guard_back.npz"; cp "$out/四段/draw.npz" "$out/四段/sheathe.npz" "$out/总包/数据/"; cp "$out/总包/导进引擎/loco.json" "$out/包/"
( cd "$out/总包/导进引擎"; export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; "$py" 打包.py --out "$out/包" --repo "$repo" | tail -2; "$py" 核对.py --dir "$out/包" --repo "$repo" | tail -3 )
"$py" "$here/前片跟腿.py" 改 "$out/包" "$out/包" | tail -1
cp "$glb" "$out/包/hero.glb"; rm -rf "$out/工程" "$out/总包" "$out/脚本"
say "好了：$out/包"
