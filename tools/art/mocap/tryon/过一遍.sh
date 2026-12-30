#!/usr/bin/env bash
# 新身子进了游戏先过一遍：真在游戏里把站走跑、掉头、跳闪、拔刀收刀、每一招演一遍（不出图），逐格量毛病，出一张表，再把不过的那几格画出来。一分钟左右。
#   bash 过一遍.sh 工程(taper) 出文件夹 [新模型.glb]
# 给了新模型.glb，就先把工程抄一份到出文件夹里，换上新模型再演，原来的工程一个字不动。没给就演工程里现在这副。
#   GODOT=…      引擎在哪（默认 tools/art/bin/godot）
#   ONLY=走,跑    只演名字里带这几个字的段
# 出来的：表.md（一样一行，过不过、最糟在哪一段第几格、现在这副是多少）、毛病.png、站走跑.png、每一格.npz
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; repo="$(cd "$here/../../../.." && pwd)"; py="${PY:-$repo/tools/art/.venv/bin/python}"; godot="${GODOT:-$repo/tools/art/bin/godot}"
game="$(cd "$1" && pwd)"; mkdir -p "$2"; out="$(cd "$2" && pwd)"; glb="$game/hero/data/hero.glb"
export NUMBA_CACHE_DIR="${NUMBA_CACHE_DIR:-/tmp/numba}" OMP_NUM_THREADS=1
if [ $# -ge 3 ]; then
  new="$(cd "$(dirname "$3")" && pwd)/$(basename "$3")"; rm -rf "$out/工程"; cp -r "$game" "$out/工程"; game="$out/工程"; cp "$new" "$game/hero/data/hero.glb"; glb="$new"
  "$godot" --headless --path "$game" --import > "$out/导入.log" 2>&1 || { tail -5 "$out/导入.log"; echo "新模型导不进引擎"; exit 1; }
fi
"$godot" --headless --path "$game" --fixed-fps 60 -- --script="$here/演一遍.gd" --out="$out" ${ONLY:+--only=$ONLY} > "$out/演.log" 2>&1 || true
grep -E "SCRIPT ERROR|Parse Error" "$out/演.log" | sort | uniq -c | head -5 || true
grep "演完" "$out/演.log" || { tail -5 "$out/演.log"; echo "没演完"; exit 1; }
"$py" "$here/量一遍.py" "$glb" "$out" "$out" --比 "$here/现在这副.json"
"$py" "$here/画几格.py" "$glb" "$out" "$out/毛病.png" --毛病 "$out" || true
[ -n "${ONLY:-}" ] || "$py" "$here/画几格.py" "$glb" "$out" "$out/站走跑.png" 站:0,130,260 走:60,66,72,78,84,90,96,102 跑:60,64,68,72,76,80,84,88 跑着掉头:98,101,104,107,110,113,116,119
