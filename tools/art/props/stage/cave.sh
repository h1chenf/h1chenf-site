#!/bin/bash
# 地底的场面拍照，用法跟 shot.sh 一样：cave.sh specs/cave_under.json <出图文件夹> [--only=名字]。场面写在 cave.gd。
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
real="${GODOT:-$(ls ~/.cache/taper-tools/godot-*/Godot_v*_linux.x86_64 | tail -1)}"
w="$(mktemp)"; trap 'rm -f "$w"' EXIT
printf '#!/bin/bash\nexec "%s" res://cave.tscn "$@"\n' "$real" > "$w"; chmod +x "$w"
GODOT="$w" "$here/shot.sh" "$@"
