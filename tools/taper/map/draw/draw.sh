#!/usr/bin/env bash
# 把地图的纸、墨、影子、名字重画一遍，写进 taper/ui/map/。两三分钟。要 numpy、scipy、numba、shapely、skia-python、pillow、fonttools、brotli。
# 用法：bash tools/taper/map/draw/draw.sh [模型夹子]      模型默认去项目文件的资产库里拿
set -e
cd "$(dirname "$0")"
export MAP_WORK="${MAP_WORK:-/tmp/taper_map}"
MODELS="${1:-/mnt/project-files/art-tools/烛城资产库_12-30/模型}"
FONT="$MAP_WORK/font/package/files/ma-shan-zheng-chinese-simplified-400-normal.woff2"          # 马善政楷体，SIL OFL。只拿来画名字，不进游戏
mkdir -p "$MAP_WORK/font"
if [ ! -f "$FONT" ]; then
	(cd "$MAP_WORK/font" && npm pack --silent @fontsource/ma-shan-zheng@6.0.1 && tar xzf ./*.tgz)
fi
python3 ink.py
python3 things.py "$FONT" "$MODELS"
python3 pack.py
echo "画好了。接着跑：godot --headless --path taper --import；bash taper/check.sh map"
