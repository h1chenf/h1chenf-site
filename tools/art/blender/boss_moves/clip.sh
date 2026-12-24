#!/bin/bash
# 出一段会动的样片：四个进程隔着出每一张画面，齐了编成 mp4。
#   ./clip.sh 脚本.py 画面名 张数 片名        例：./clip.sh anim_xhai.py xhai 86 满壳的自己_劈海
set -euo pipefail
cd "$(dirname "$0")"
script=$1 name=$2 frames=$3 title=$4
py=${PY:-../../bin/blender-py} jobs=${JOBS:-4}
out=${TAPER_BOARD:-$HOME/taper_board}
mkdir -p "$out/film"

pids=()
for ((k = 0; k < jobs; k++)); do
    TH=1 nice -n 10 "$py" "$script" clip "$k" "$frames" "$jobs" > "$out/film/$name$k.log" 2>&1 &
    pids+=($!)
done
for pid in "${pids[@]}"; do
    wait "$pid" || { echo "有一个进程断了，看 $out/film/$name*.log" >&2; exit 1; }
done

ffmpeg -v error -y -framerate 24 -i "$out/film/${name}_%03d.jpg" -c:v libx264 -preset slow -crf 19 \
    -pix_fmt yuv420p -movflags +faststart "$out/film/$title.mp4"
echo "$out/film/$title.mp4"
