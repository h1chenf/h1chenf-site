#!/usr/bin/env bash
# 重出第一章的底图：开着引擎拍 24 处真画面、量镜头，画分段图、叠线、总览，搭能转的灰模，写说明。一分钟上下。
#   bash tools/taper/base/make.sh <存到哪>         房间没改、只改了 plots.py，就在前头加 SKIP_SHOTS=1，用那儿原来的真画面
# 数全写在 plots.py：每块地在哪、多大、什么不能动，出城门洞新的样子。游戏文件一个不碰。
# 要的东西：
#   Godot 4.7.2（tools/art/setup.sh 装）、xvfb、node 和 playwright
#   PY=装了 numpy scipy shapely pillow contourpy 的 python；BPY=装了 bpy 5.3.1 的 python。不写就都用 python3
#   BASE_SANS=npm 的 @fontsource/noto-sans-sc@5 解开后的 files 文件夹。不写就用系统里的中文字，排版会差一点
# 图和模型不进仓库，放项目文件夹的 art-tools/第一章_底图_12-30/。
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; top="$(cd "$here/../../.." && pwd)"
[ $# = 1 ] || { sed -n 2,3p "$0"; exit 2; }
mkdir -p "$1/真画面" "$1/镜头"; out="$(cd "$1" && pwd)"; shots="$out/真画面"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
godot="${GODOT:-}"; [ -n "$godot" ] || { [ -x "$top/tools/art/bin/godot" ] && godot="$top/tools/art/bin/godot"; } || godot=godot
py="${PY:-python3}"; bpy="${BPY:-$py}"; export PYTHONDONTWRITEBYTECODE=1

shoot() {     # 四份一起拍，各写各的 cam_*.json
	xvfb-run -a -s "-screen 0 1920x1080x24" timeout 200 "$godot" --path "$top/taper" --fixed-fps 60 --resolution 1920x1080 -- --room=grey --script="$here/shots.gd" "--at=$2" "--out=$shots" "--tag=$1" 2>&1 | { grep "SCRIPT\|Parse" || true; }
}
if [ -z "${SKIP_SHOTS:-}" ]; then
	rm -f "$shots"/cam_*.json
	shoot a "V1:village:-36:-1;V2:village:-22;V3:village:-8;V4:village:6.4;V6:village:34" &
	shoot b "V7:village:47;V8:village:58;V9:village:70;V10:village:81;V5:village:20" &
	shoot c "V11:village:88.4;V12:village:100;V13:village:109;U1:upper:12;U2:upper:30" &
	shoot d "U3:upper:50;U4:upper:66;C1:cliff:119;C2:cliff:135;C3:cliff:149;P1:pavilion:-10;P2:pavilion:0;P3:pavilion:13;S1:shop:0" &
	wait
fi
[ "$(ls "$shots"/*.png | wc -l)" = 24 ] && [ "$(ls "$shots"/cam_*.json | wc -l)" = 4 ] || { echo "真画面没拍全：$shots"; exit 1; }

"$py" "$here/now.py" "$tmp/now.npz"
"$py" "$here/sheet.py" "$shots" "$out" "$tmp"
"$py" "$here/overlay.py" "$shots" "$out/镜头" "$tmp"
"$py" "$here/overview.py" "$shots" "$out" "$tmp"
for n in sheets over overview; do node "$here/shoot.js" "$tmp/$n.json" > "$tmp/$n.log"; ! grep "^错" "$tmp/$n.log"; done
"$bpy" "$here/blend.py" "$shots" "$out" "$tmp" 2>&1 | grep "Blender 的镜头\|^面\|Error\|line "
mkdir "$tmp/empty"; echo 'config_version=5' > "$tmp/empty/project.godot"       # 读回引擎核对，用一个空工程，不碰 taper/
"$godot" --headless --path "$tmp/empty" --script "$here/glb.gd" -- "$out/第一章_底子.glb" "$shots" | grep "^镜头"
"$py" "$here/behind.py" "$shots" | grep "看不见"                                     # 他走到哪儿会糊进黑里
"$py" "$here/readme.py" "$shots" "$out"
cp "$here/崖脚_断墙到灯.md" "$out/"
echo "好了：$out"
