#!/bin/bash
# shoot.sh 脚本.gd 出到哪 总格数 几份 [参数]：分几份一起画
s=$1; as=$2; N=$3; P=$4; shift 4; mkdir -p /tmp/mocap; cd /tmp/mocap; G=${GODOT:?先说 GODOT 在哪}; rm -rf shots/$as
for i in $(seq 0 $((P-1))); do a=$((N*i/P)); b=$((N*(i+1)/P))
 LP_NUM_THREADS=1 timeout 400 xvfb-run -a -s "-screen 0 ${W:-960}x${H:-1080}x24" $G --rendering-driver opengl3 --resolution ${W:-960}x${H:-1080} --path ${TAPER:?先说 taper 工程在哪} --fixed-fps 60 -- --script=$s --as=$as --from=$a --to=$b "$@" > run_${as}_$i.log 2>&1 &
done; wait; echo "$as $(ls shots/$as | wc -l) / $N"; grep -hE "SCRIPT ERROR|Parse Error|^x " run_${as}_*.log | sort -u | head -${L:-6}
