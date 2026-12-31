#!/usr/bin/env bash
# 把新工程打成解压、双击就开的 Windows 包。两种：
#   bash tools/taper/pack.sh <放成品的文件夹>            灰模房：打开就是打濡墨鹤那间，试玩用的键都在。给用户自己试手感
#   bash tools/taper/pack.sh <放成品的文件夹> 第一章     给没玩过的人：从标题进来，没有试玩用的键；存档和流水在 exe 旁边的 试玩记录/（taper/core/guest.gd）
#                                                        画面换好、用户点头以前别往外发：对外的版本不许有占位
# 要顺便出 Linux 版自己试跑：前面加 LINUX=1。
# 先装好 Godot 4.7.2 的导出模板（只用到 windows_release_x86_64.exe；LINUX=1 时加 linux_release.x86_64）。
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
out="$(mkdir -p "$1" && cd "$1" && pwd)"
godot="${GODOT:-$root/tools/art/bin/godot}"
case "${2:-灰模房}" in
  灰模房) name="烛城灰模房"; zip="$name"; note="先看我.txt"; mark="" ;;
  第一章) name="烛城"; zip="烛城_第一章试玩"; note="先看我_第一章.txt"; mark="guest" ;;
  *) echo "只有两种：灰模房、第一章" >&2; exit 1 ;;
esac
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
p="$work/project"
box="$work/$name"
mkdir -p "$box/许可证"
cp -r "$root/taper" "$p"
rm -rf "$p/.godot" "$p/给别人试" "$p"/*我挑的.txt            # 只删抄出来的这份，别把别人试的、用户挑的带进包里
cp "$here/export_presets.cfg" "$here/licenses.gd" "$p/"
sed -i "s/\"烛城灰模房\"/\"$name\"/; s/^custom_features=\"\"/custom_features=\"$mark\"/" "$p/export_presets.cfg"
sed -i "s/^config\/version=\"\(.*\)\"/config\/version=\"\1 $(git -C "$root" rev-parse --short HEAD)\"/" "$p/project.godot"         # 流水里写着是哪一版
bring() { "$godot" --headless --path "$p" --import; }
bring || bring        # 从头导入，引擎偶尔自己崩一下（二十几回里一回），再来一遍就补齐
"$godot" --headless --path "$p" --export-release win "$box/$name.exe"
if [ -n "${LINUX:-}" ]; then "$godot" --headless --path "$p" --export-release linux "$out/$name.x86_64"; fi
"$godot" --headless --path "$p" -s res://licenses.gd -- "$box/许可证/Godot 和它用到的库.txt"
plain() { { printf "\xEF\xBB\xBF"; sed "s/$/\r/" "$1"; } > "$2"; }        # 老记事本也认得
plain "$here/$note" "$box/先看我.txt"
plain "$here/动作来源.txt" "$box/许可证/动作.txt"
plain "$root/taper/ui/menu/字体许可.txt" "$box/许可证/字体.txt"      # 两套字体要求许可证跟着走
rm -f "$out/$zip.zip"
python3 - "$work" "$name" "$out/$zip.zip" <<'P'
import os, sys, zipfile
root, name, to = sys.argv[1:]
with zipfile.ZipFile(to, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for d, _, fs in os.walk(os.path.join(root, name)):
        for f in sorted(fs):
            q = os.path.join(d, f)
            z.write(q, os.path.relpath(q, root))
P
ls -la "$out"
