#!/bin/bash
# 重出关键姿势图：导姿势（并行 4）→ Godot 无头渲染（并行 3）→ 拼页。全部 18 招约一分半。
# 用法：render_sheet.sh "招名 招名 ..." "页号 页号 ..."（页号从 0 起；都不写就是全部）
# 环境变量：TAILOR_DATA 数据目录，TAILOR_OUT 输出目录，GODOT 可执行文件，PYTHON
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${TAILOR_OUT:-/tmp/taper_tailor}/key
PY=${PYTHON:-python3}
GD=${GODOT:-godot}
MOVES=${1:-"sanbu huaxian fangxian hejian yaowu yaowu_zhong zhuanli beici tiaokong jinjin hejian3 fangchui fenxian zhuicai zhan1 zhan2 huaxing jia tan bai"}
PAGES=${2:-"0 1 2 3 4 5"}
mkdir -p "$OUT"

export_one() { "$PY" "$HERE/key_sheet.py" export "$1" > "$OUT/$1.log" 2>&1 || echo "导出失败：$1（看 $OUT/$1.log）"; }
render_one() {
  xvfb-run -a "$GD" --path "$HERE/godot_sheet" --audio-driver Dummy --rendering-driver opengl3 -- "$OUT/$1" > "$OUT/$1.render.log" 2>&1 \
    || echo "渲染失败：$1（看 $OUT/$1.render.log）"
}
# 同时最多跑 $2 个
each() {
  local n=0
  for x in $MOVES; do
    "$1" "$x" &
    n=$((n + 1))
    if [ "$n" -ge "$2" ]; then wait -n; n=$((n - 1)); fi
  done
  wait
}

each export_one 4
each render_one 3
for p in $PAGES; do "$PY" "$HERE/key_sheet.py" compose "$p" & done
wait
