#!/usr/bin/env bash
# 《烛城》新工程的自检：先导入一遍资源，再不开窗口跑所有自检。GitHub 上跑的也是这个文件。
#   bash taper/check.sh              全部
#   bash taper/check.sh move,camera  只跑这几条
# 找 Godot 的顺序：环境变量 GODOT、tools/art/bin/godot、系统里的 godot。
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
godot="${GODOT:-}"
[ -n "$godot" ] || { [ -x "$here/../tools/art/bin/godot" ] && godot="$here/../tools/art/bin/godot"; } || godot=godot
log="$(mktemp)"
trap 'rm -f "$log"' EXIT

# 引擎报了错，就算自检自己说通过了也不算过
clean() { ! grep -E "SCRIPT ERROR|SHADER ERROR|Parse Error|^ERROR" "$log"; }

bring() { "$godot" --headless --path "$here" --import >"$log" 2>&1; }
bring || bring || { cat "$log"; echo "导入没成功"; exit 1; }        # 从头导入，引擎偶尔自己崩一下，再来一遍就补齐
clean || { echo "导入时报了错"; exit 1; }

only=""; [ $# -eq 0 ] || only="=$1"
timeout 600 "$godot" --headless --path "$here" --fixed-fps 60 -- "--selftest$only" 2>&1 | tee "$log"
code=${PIPESTATUS[0]}
clean || { echo "跑的时候报了错"; exit 1; }
grep -q "全部通过" "$log" || exit 1
exit "$code"
