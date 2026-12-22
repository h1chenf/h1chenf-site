# 原有的几套自检全跑一遍，分三路同时跑，约 3 分钟：suite.sh 工程目录 记录目录 [--old-feel]
# 手感那套另外跑：--fixed-fps 60 -- --feeltest（约 40 秒）。这几套不要加 --fixed-fps：顿帧按真实时钟算。
G=${GODOT:-/home/user/.cache/godot/Godot_v4.7.1-stable_linux.x86_64}
D=$1; O=$2; shift 2; mkdir -p $O
one(){ local n=$1; shift; mkdir -p $O/home_$n; ( export HOME=$O/home_$n; cd $D; s=$(date +%s); timeout 420 $G --headless --path . -- "$@" > $O/$n.log 2>&1; echo "退出码 $? 用时 $(( $(date +%s)-s ))" >> $O/$n.log ); }
one self "$@" --selftest &
( one sk1 "$@" --skilltest chansi,chuanzhen,fanyao,feisuo; one sk2 "$@" --skilltest huifeng,huizhen,jianzhu ) &
( one sk3 "$@" --skilltest liebei,yishan,通用,残亭; one loco "$@" --locotest ) &
wait
