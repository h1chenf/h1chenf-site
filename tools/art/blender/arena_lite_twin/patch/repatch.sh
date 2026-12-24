#!/bin/bash
# 改了形状以后：重算深浅 → 清悬空 → 换件 → 两套光各烘点色 → 拼
T=/home/user/h1chenf-site/tools/art; W=/home/user/work/twin
cd $T/blender/twin_hall; [ "$1" = 只换件 ] || { echo "$(date +%T) 深浅"; timeout 200 ../../bin/blender-py tone.py 2>&1 | grep 三角; timeout 100 ../../bin/blender-py check.py 清 2>&1 | tail -1; }
echo "$(date +%T) 换件"; for m in 亮 暗; do (S=$W/lite; [ $m = 暗 ] && S=$S/暗; timeout 115 ../../bin/blender-py $W/scratch/patch1.py $S $W/补/$m > /tmp/p1_$m.txt 2>&1) & done; wait; grep -E "那一块|补 |rror" /tmp/p1_亮.txt | cut -c1-200; tail -1 /tmp/p1_暗.txt
cd ../arena_lite; echo "$(date +%T) 烘点色"; for m in 亮 暗; do ARENA_WORK=$W/补/$m timeout 115 ../../bin/blender-py verts.py twin_hall 2>&1 | tail -1 | cut -c1-240; done; echo "$(date +%T) 好"
