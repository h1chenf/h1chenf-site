#!/bin/bash
# 亮的那套烘完以后：并进檐角、算第二套的倍数、改云、打包、搬进试看工程
set -e
cd /home/user/h1chenf-site/tools/art/blender/arena_lite
L=/home/user/work/twin/lite; S=/home/user/work/twin/scratch; PY=../../bin/blender-py; V=../../.venv/bin/python
export ARENA_WORK=$L PYTHONUNBUFFERED=1; unset ARENA_SIZE
say() { echo "$(date +%T) $*"; }
say 并檐角; $V $S/patch2.py $L $L/暗 | tail -4
say 两套之比; $V night.py twin_hall 暗 $L/out | tail -2
say 改云; cp $L/条色.pkl $L/条色_并后.pkl; $V $S/cloud4.py $L/条色_并后.pkl $L/条色.pkl
say 打包; $PY pack.py twin_hall $L/out/白蜡双拱大殿_轻量.glb 2>&1 | tail -1
say 搬; cp $L/out/* ../../godot/arena_lite/stage/; cd ../../godot/arena_lite; bash ready.sh 快
say 完
