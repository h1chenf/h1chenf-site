#!/bin/bash
# 把新做的石头放进第一章真房间里看。只在另抄出来的一份里改，不碰那边的分支，拍完也不提交。
#   准备一次： git worktree add --detach /home/user/wt-edge 4fbe8eab        # 房间那条分支 claude/project-thread-x85orx；第一章那十二件已经在里头了
#              git -C /home/user/wt-edge apply "$PWD/try.patch"             # 给房间添一句：照清单摆、照名字藏
#              ./room.sh base                                               # 四间自己垒的底模不进仓库：换了提交先重出一遍，不然拍的是旧房间（吃过亏）
#   换件：     ./room.sh put drop_b toe_d                                     # 刚烘好的模型、贴图抄进去，导入一次；拍的时候别跑
#   拍：       ./room.sh shoot 出图夹 'edge=E1:-5.4,E2:3.4' 'shore=S1:-0.4' 'foot=F1:-13,F2:-3,F3:5.2' 'fall=T1:-4.4,T2:-1.95'
#              冒号后头是人站的 x。一幅半分钟到一分钟，两条命令能同时跑
#   换着试：   HIDE=zc_far_e,zc_shore_f NEWFAR=/绝对路径/清单.json ./room.sh shoot …    # 先藏掉点了名的，再照清单摆；清单抄 sample.json：
#              写了 pale 是雾里的远山，near 是近处压边的黑石头，都不写是岸和别的石头
W=${ROOMS:-/home/user/wt-edge}; H=$(cd "$(dirname "$0")" && pwd); GD=$(ls ~/.cache/taper-tools/godot-*/Godot_v*_linux.x86_64 | tail -1)
cd "$W" || exit 1; what=$1; shift
if [ "$what" = base ]; then
  P=$(cd "$H/../../.." && pwd)/.venv/bin/python
  for r in edge shore foot fall; do mkdir -p taper/rooms/$r/assets; "$P" -B tools/taper/film/build/build_$r.py taper/rooms/$r/assets > /tmp/base_$r.log 2>&1 || echo "$r 没出来，看 /tmp/base_$r.log" & done; wait
  timeout 600 "$GD" --headless --path taper --import > /tmp/import.log 2>&1; echo "底模重出好了 $(date -u +%H:%M:%S)"; exit
fi
if [ "$what" = put ]; then
  A=$W/taper/rooms/film/assets; K=/tmp/taper-props/kit
  for n in "$@"; do cp $K/models/zc_$n.glb $A/models/; cp $K/tex/zc_${n}_alb.jpg $K/tex/zc_${n}_nor.png $K/tex/zc_${n}_arm.jpg $A/tex/; done
  timeout 600 "$GD" --headless --path taper --import > /tmp/import.log 2>&1; echo "导入完 $(date -u +%H:%M:%S)"; exit
fi
export ALSA_CONFIG_PATH=/dev/null; [ -f /opt/lavapipe/lvp_icd.json ] && export VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json
R=${RES:-1280x720}; o=$1; shift
for q in "$@"; do
  mkdir -p "$o/${q%%=*}"
  timeout ${LIMIT:-500} xvfb-run -a -s "-screen 0 ${R}x24" "$GD" --path taper --audio-driver Dummy --rendering-method forward_plus --rendering-driver vulkan --resolution $R --fixed-fps 60 -- \
    --room=${q%%=*} --script=res://rooms/film/shoot.gd --out="$o/${q%%=*}" --list="${q#*=}" --clean 2>&1 | grep "拍好了\|错"
done; echo "全完 $(date -u +%H:%M:%S)"
