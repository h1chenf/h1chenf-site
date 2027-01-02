#!/usr/bin/env bash
# 新身子进了游戏先过一遍：真在游戏里把站走跑、掉头、跳闪、拔刀收刀、每一招演一遍（不出图），逐格量毛病，出一张表，再把不过的那几格画出来。一分钟左右。
#   bash 过一遍.sh 工程(taper) 出文件夹 [新模型.glb]
# 给了新模型.glb，就先把工程抄一份到出文件夹里，换上新模型再演，原来的工程一个字不动。没给就演工程里现在这副。
#   GODOT=…      引擎在哪（默认 tools/art/bin/godot）
#   ONLY=走,跑    只演名字里带这几个字的段
#   SET=屋        演哪一套：不写 = 站走跑和每一招、挨打四十二段，屋 = 翻窗、上下石阶、从石阶和窗换房间，灯 = 从各处点灯、醒来，
#                 回 = 一格就掉头的，乱 = 走跑跳闪随手乱按五万四千格。乱这一套只量动作接动作的那一格跳没跳、脚扎没扎进地（量接缝.py），不套模型；加了动作、改了接招跑它
#   LOOK=1        工程里新老两副身子都在的（按 B 换），演新的那副
# 出来的：表.md（一样一行，过不过、最糟在哪一段第几格、现在这副是多少）、毛病.png、站走跑.png、每一格.npz
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; repo="$(cd "$here/../../../.." && pwd)"; py="${PY:-$repo/tools/art/.venv/bin/python}"; godot="${GODOT:-$repo/tools/art/bin/godot}"
game="$(cd "$1" && pwd)"; mkdir -p "$2"; out="$(cd "$2" && pwd)"; glb="$game/hero/data/hero.glb"
[ -z "${LOOK:-}" ] || glb="$game/hero/data/new/hero.glb"
export NUMBA_CACHE_DIR="${NUMBA_CACHE_DIR:-/tmp/numba}" OMP_NUM_THREADS=1
if [ $# -ge 3 ]; then
  new="$(cd "$(dirname "$3")" && pwd)/$(basename "$3")"; rm -rf "$out/工程"; cp -r "$game" "$out/工程"; game="$out/工程"; cp "$new" "$game/hero/data/hero.glb"; glb="$new"
  "$godot" --headless --path "$game" --import > "$out/导入.log" 2>&1 || { tail -5 "$out/导入.log"; echo "新模型导不进引擎"; exit 1; }
fi
# 刚签出来、引擎还没导入过的工程，不先导入就演，读不到模型，会一直停在那儿
[ -d "$game/.godot/imported" ] || "$godot" --headless --path "$game" --import > "$out/导入.log" 2>&1 || { tail -5 "$out/导入.log"; echo "工程导不进引擎"; exit 1; }
"$godot" --headless --path "$game" --fixed-fps 60 -- --script="$here/演一遍.gd" --out="$out" ${ONLY:+--only=$ONLY} ${SET:+--set=$SET} ${LOOK:+--look=1} > "$out/演.log" 2>&1 || true
grep -E "SCRIPT ERROR|Parse Error" "$out/演.log" | sort | uniq -c | head -5 || true
grep "演完" "$out/演.log" || { tail -5 "$out/演.log"; echo "没演完"; exit 1; }
case "${SET:-}" in 回|乱) "$py" "$here/量接缝.py" "$out" | tee "$out/接缝.txt";; esac
[ "${SET:-}" != 乱 ] || exit 0
"$py" "$here/量一遍.py" "$glb" "$out" "$out" $(case "${SET:-}" in 屋) echo --不量 刀尖扎地,鞋底最低,踩住的脚滑,刀尖一格挪,右手一格挪;; 灯) echo --不量 鞋底最低;; *) echo --比 "$here/现在这副.json";; esac)          # 石阶不是平地，翻窗半路换了房间，这几样量出来不算数
"$py" "$here/画几格.py" "$glb" "$out" "$out/毛病.png" --毛病 "$out" || true
[ -n "${ONLY:-}${SET:-}" ] || "$py" "$here/画几格.py" "$glb" "$out" "$out/站走跑.png" 站:0,130,260 走:60,66,72,78,84,90,96,102 跑:60,64,68,72,76,80,84,88 跑着掉头:98,101,104,107,110,113,116,119
