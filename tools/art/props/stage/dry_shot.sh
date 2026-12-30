#!/bin/bash
# 拍布：跟 shot.sh 一样用，换成认得布的那个看样台（dry_stage.gd）。dry_shot.sh <清单> <出图文件夹> [--only=名字,名字]
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
sed -e "s#^here=.*#here=\"$here\"; repo=\"$(cd "$here/../../../.." && pwd)\"#" -e 's#--path "$here"#--path "$here" res://dry_stage.tscn#' "$here/shot.sh" > "$tmp/shot.sh"
bash "$tmp/shot.sh" "$@"
