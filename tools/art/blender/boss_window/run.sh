#!/bin/bash
# 从头出一遍（约 3 分钟）：bash run.sh [贴图和模型放哪，默认 $WK/pack]
set -e; cd "$(dirname "$0")"; export WK="${WK:-/home/user/work/wk}"; P=../../bin/blender-py; O="${1:-$WK/pack}"; mkdir -p "$WK"/{ref,out,cache,tex,pack} "$O"
[ -f "$WK/ref/orig.png" ] || { echo "先把参考图放到 $WK/ref/orig.png（832x1248，在用户电脑 ComfyUI output\\烛城\\boss_gacha_wave4 里，wave4_06）"; exit 1; }
$P front.py                              # 正面每个像素是哪一件
$P lines.py & $P skin.py & $P glasstex.py & wait      # 描荆棘；展开；玻璃
$P paint.py                              # 画贴图
$P export.py "$O" 白骑士                 # .blend .glb
$P check.py "$O/白骑士.glb"              # 自检
