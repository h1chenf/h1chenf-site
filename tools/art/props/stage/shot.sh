#!/bin/bash
# 拍照：shot.sh specs/group.json <出图文件夹> [--only=all_play,all_n1]
# 清单里 @MODELS@、@TEX@ 是自己刚做出来的（/tmp/taper-props/kit），@LIB@ 是资产库里大家做好的，@STOCK@ 是铺地和拿来比的现成素材（Poly Haven，CC0）。
# 换地方就设环境变量：MODELS=… TEX=… LIB=… STOCK=… shot.sh …
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; repo="$(cd "$here/../../../.." && pwd)"
[ $# -ge 2 ] && [ -f "$1" ] || { echo "用法：shot.sh <清单> <出图文件夹> [--only=名字,名字]"; exit 1; }
kit="${TAPER_PROPS:-/tmp/taper-props}/kit"; lib="${LIB:-/mnt/project-files/art-tools/烛城资产库_12-30}"; stock="${STOCK:-$lib/看样台素材}"
[ -d "$stock/tex" ] || { echo "没有现成素材 $stock：设 STOCK 指过去（里头有 tex/ 和 models/）"; exit 1; }
godot="${GODOT:-$(ls ~/.cache/taper-tools/godot-*/Godot_v*_linux.x86_64 | tail -1)}"
spec="$(mktemp --suffix=.json)"; trap 'rm -f "$spec"' EXIT
sed -e "s#@MODELS@#${MODELS:-$kit/models}#g" -e "s#@TEX@#${TEX:-$kit/tex}#g" -e "s#@STOCK@#$stock#g" -e "s#@LIB@#$lib#g" "$1" > "$spec"
out="$(realpath -m "$2")"; shift 2
export ALSA_CONFIG_PATH=/dev/null
[ -f /opt/lavapipe/lvp_icd.json ] && export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json       # 没有显卡的机器用处理器画
export MESA_SHADER_CACHE_DIR="${TAPER_PROPS:-/tmp/taper-props}/mesa-$(printf %s "$(grep -m1 '^flags' /proc/cpuinfo)" | md5sum | cut -c1-8)"       # 编好的着色器一种处理器一份：云端重启常换机器，拿上一台的来用当场崩（Illegal instruction）
mkdir -p "$MESA_SHADER_CACHE_DIR"
timeout "${LIMIT:-280}" xvfb-run -a -s "-screen 0 1920x1080x24" "$godot" --path "$here" --audio-driver Dummy --rendering-method forward_plus --rendering-driver vulkan \
	--resolution 1920x1080 --fixed-fps 60 -- --spec="$spec" --out="$out" --hero="$repo/taper/hero/data/hero.glb" "$@" 2>&1 | grep -v -E "^(Godot Engine|Vulkan|$)|cpu-note"
