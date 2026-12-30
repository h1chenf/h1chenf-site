#!/usr/bin/env bash
# 把标题、选档、停住、设置这几页用的字体、窗、笔画、鼠标指针重做一遍，写进 taper/ui/menu/；游戏的图标也在这儿画，写进 taper/。一分钟。要 numpy、scipy、shapely、pillow、skia-python、fonttools、brotli，下字体要 npm。
# 用法：bash tools/taper/menu/menu.sh [type|windows|strokes|needle|icon]      不写就全做
set -e
cd "$(dirname "$0")"
WORK="${MENU_WORK:-/tmp/taper_menu}"
get() {                                          # 开源字体从 npm 上拿：包名、版本、放哪儿
	[ -d "$WORK/$3/package" ] && return
	mkdir -p "$WORK/$3"
	(cd "$WORK/$3" && npm pack --silent "$1@$2" && tar xzf ./*.tgz)
}
only="${1:-all}"
if [ "$only" = all ] || [ "$only" = type ]; then
	get @fontsource/noto-serif-sc 6.0.1 song
	get @free-fonts/zhuque-fangsong 1.0.0 fang
	python3 type.py "$WORK/song/package" "$WORK/fang/package"
fi
if [ "$only" = all ] || [ "$only" = windows ]; then python3 windows.py; fi
if [ "$only" = all ] || [ "$only" = strokes ]; then python3 strokes.py; fi
if [ "$only" = all ] || [ "$only" = needle ]; then python3 needle.py; fi
if [ "$only" = all ] || [ "$only" = icon ]; then python3 icon.py; fi
echo "做好了。接着跑：godot --headless --path taper --import；bash taper/check.sh menu"
