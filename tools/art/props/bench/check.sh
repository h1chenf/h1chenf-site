#!/bin/bash
# 成品查一遍，五样一起跑，十来秒：check.sh 件（不带 zc_） gaps 的位置 glance 的正中 视野 [大小]
#   ./check.sh drop_b 0,-3.5,0 1.6,-4.9,1.0 5.5
# 依次是：贴近看的图（$LOOK/ck_件.png）、有没有洞、从边上看进去透不透、薄皮、一溜黑点（拉链）
cd "$(dirname "$0")/.."; P=../.venv/bin/python; n=$1; O=${LOOK:-/tmp/look}; mkdir -p "$O"
K=/tmp/taper-props/keep/$(ls -t /tmp/taper-props/keep/ | grep "^$n-[0-9a-f]*\.bin" | head -1)
($P holes.py zc_$n | tail -4 > "$O/ck_$n.1") & ($P gaps.py zc_$n --at=$2 2>&1 | tail -3 > "$O/ck_$n.2") & ($P skins.py $K 2>&1 | tail -3 > "$O/ck_$n.3") & ($P zipper.py $K 2>&1 | tail -4 > "$O/ck_$n.4") &
$P glance.py zc_$n $3 $4 "$O/ck_$n.png" --size ${5:-1100x1100} | tail -1; wait; cat "$O/ck_$n".[1234]
