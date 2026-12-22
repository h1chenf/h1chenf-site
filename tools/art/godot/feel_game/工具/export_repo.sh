# 把 new/ 里相对 base/ 改过的、新加的文件拷进仓库 tools/art/godot/feel_game/{game,改前}
set -e
R=/home/user/h1chenf-site/tools/art/godot/feel_game
B=/home/user/feel/base; N=/home/user/feel/new
mkdir -p $R/game $R/改前 $R/工具
cd $N
diff -rq $B $N | grep -v "\.uid\|/\.godot" | while read -r l; do
  case "$l" in
    Files*) f=${l#Files $B/}; f=${f%% and *}; mkdir -p "$R/game/$(dirname "$f")" "$R/改前/$(dirname "$f")"; cp "$N/$f" "$R/game/$f"; cp "$B/$f" "$R/改前/$f";;
    "Only in $N"*) d=${l#Only in }; d=${d%%: *}; f=${l##*: }; rel=${d#$N}; rel=${rel#/}; mkdir -p "$R/game/$rel"; cp -r "$d/$f" "$R/game/$rel/";;
  esac
done
find $R/game -name "*.uid" -delete; find $R/game -name "*.import" -delete
cp /home/user/feel/tools/{shoot.gd,shot.sh,crops.py,blade_trace.py,export_repo.sh} $R/工具/
[ -f /home/user/feel/tools/make_sfx.py ] && cp /home/user/feel/tools/make_sfx.py $R/工具/ || true
[ -f /home/user/feel/tools/README.md ] && cp /home/user/feel/tools/README.md $R/README.md || true
cd $R && find . -type f | sort && du -sh .
