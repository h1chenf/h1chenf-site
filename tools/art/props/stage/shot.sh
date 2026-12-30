#!/bin/bash
# 拍照：shot.sh specs/group.json <出图文件夹> [--only=all_play,all_n1]
# 清单里 @MODELS@、@TEX@ 是我们自己的模型和贴图，@STOCK@ 是拿来比、铺地用的现成素材（Poly Haven）。换地方就设环境变量：
#   MODELS=…/模型 TEX=…/贴图 STOCK=…/taper/rooms/film/assets shot.sh …
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; repo="$(cd "$here/../../../.." && pwd)"
[ $# -ge 2 ] && [ -f "$1" ] || { echo "用法：shot.sh <清单> <出图文件夹> [--only=名字,名字]"; exit 1; }
kit="${TAPER_PROPS:-/tmp/taper-props}/kit"; stock="${STOCK:-$repo/taper/rooms/film/assets}"
[ -d "$stock/tex" ] || { echo "没有现成素材 $stock：先用残亭试验房的 tools/taper/film/fetch.py 取，或者设 STOCK"; exit 1; }
godot="${GODOT:-$(ls ~/.cache/taper-tools/godot-*/Godot_v*_linux.x86_64 | tail -1)}"
spec="$(mktemp --suffix=.json)"; trap 'rm -f "$spec"' EXIT
sed -e "s#@MODELS@#${MODELS:-$kit/models}#g" -e "s#@TEX@#${TEX:-$kit/tex}#g" -e "s#@STOCK@#$stock#g" "$1" > "$spec"
out="$(realpath -m "$2")"; shift 2
export ALSA_CONFIG_PATH=/dev/null
[ -f /opt/lavapipe/lvp_icd.json ] && export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json       # 没有显卡的机器用处理器画
timeout "${LIMIT:-280}" xvfb-run -a -s "-screen 0 1920x1080x24" "$godot" --path "$here" --audio-driver Dummy --rendering-method forward_plus --rendering-driver vulkan \
	--resolution 1920x1080 --fixed-fps 60 -- --spec="$spec" --out="$out" --hero="$repo/taper/hero/data/hero.glb" "$@" 2>&1 | grep -v -E "^(Godot Engine|Vulkan|$)|cpu-note"
