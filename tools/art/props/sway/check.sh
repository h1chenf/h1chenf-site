#!/bin/bash
# 查带骨架的模型：check.sh [feet=-0.3,0.05] 模型.glb …（不开窗口）。要“全部通过”；feet = 人踩的板在多高，另量它挪多少
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ $# -ge 1 ] || { echo "用法：check.sh 模型.glb …"; exit 1; }
godot="${GODOT:-$(ls ~/.cache/taper-tools/godot-*/Godot_v*_linux.x86_64 | tail -1)}"
p="$(mktemp -d)"; trap 'rm -rf "$p"' EXIT
printf 'config_version=5\n\n[application]\n\nconfig/name="查骨架"\n' > "$p/project.godot"
cp "$here/rope_sway.gd" "$here/check.gd" "$p/"
files=(); for f in "$@"; do case "$f" in feet=*) files+=("$f");; *) files+=("$(realpath "$f")");; esac; done
"$godot" --headless --path "$p" --import > /dev/null 2>&1
"$godot" --headless --path "$p" --script res://check.gd -- "${files[@]}" 2>&1 | grep -v -E "^(Godot Engine|$)|cpu-note"
exit "${PIPESTATUS[0]}"
