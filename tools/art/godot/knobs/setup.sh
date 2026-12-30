#!/usr/bin/env bash
# 把不进仓库的数据备齐，放进 stage/。每个新环境跑一次，不到一分钟。
# 用法：bash setup.sh [project-files 在哪]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
art="$here/../../.."
from="${1:-/mnt/project-files}/art-tools/boss-arenas/地底四间/重打光_12-24_续/五间_自己走一遍.zip"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
unzip -q "$from" stage.pck -d "$tmp"
cat > "$tmp/take.gd" <<'G'
extends SceneTree
func _init() -> void:
	for f in DirAccess.get_files_at("res://stage"):
		FileAccess.open(OS.get_cmdline_user_args()[0].path_join(f), FileAccess.WRITE).store_buffer(FileAccess.get_file_as_bytes("res://stage/" + f))
	quit()
G
mkdir -p "$here/stage"
(cd "$tmp" && "$art/art/bin/godot" --headless --main-pack stage.pck -s "$tmp/take.gd" -- "$here/stage")
"$art/art/bin/blender-py" "$art/art/blender/knobs/crane.py" "$here/stage"
"$art/art/.venv/bin/python" "$art/art/blender/knobs/blade.py" "$here/stage/人.png" "$here/stage/人_刀.png"
# 裁缝站着的那几份是烘好存着的；要重烘看 ../../blender/knobs/tailor.py 开头
cp "${1:-/mnt/project-files}"/art-tools/knobs/裁缝_站/* "$here/stage/"
# 照原样读图，自己带缩小的几档；让 Godot 导入的话没有那几档，石头一走就闪
for f in "$here"/stage/*.png; do printf '[remap]\n\nimporter="keep"\n' > "$f.import"; done
rm -rf "$here/.godot"
"$art/art/bin/godot" --headless --path "$here" --import
