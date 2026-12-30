#!/usr/bin/env bash
# shoot.sh <名字> "图名:人站哪:镜头,…" [参数…]   镜头 0 平时、1 特写、2 看景
#   TAPER 工程在哪（放好 rooms/one/ 的那份拷贝）   GODOT 引擎，不写就用 tools/art/bin/godot
#   OUTD 图存哪，不写就是 out/                      RES 多大，不写就是 960x540
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
godot="${GODOT:-$here/../../../bin/godot}"
export OUTD="${OUTD:-$here/../out}"
mkdir -p "$OUTD"
name="$1"; list="$2"; shift 2
timeout "${LIMIT:-600}" xvfb-run -a -s "-screen 0 1920x1080x24" "$godot" --path "${TAPER:?先写 TAPER=工程在哪}" --rendering-method forward_plus --rendering-driver vulkan \
	--audio-driver Dummy --fixed-fps 60 --resolution "${RES:-960x540}" -- --room=one --what="$name" --script=res://rooms/one/multi.gd --list="$list" "$@" 2>&1 \
	| grep "拍好了\|ERROR\|rror:\|at:" | cut -c1-260 | sort | uniq -c
