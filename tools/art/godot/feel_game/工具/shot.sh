# 用法：. shot.sh; shot 名字 场景 敌人 招 [--to ..]；最后 wait
G=/home/user/.cache/godot/Godot_v4.7.1-stable_linux.x86_64
GAME=${GAME:-/home/user/feel/new}
shot(){ local name=$1; shift; ( export HOME=/tmp/runs/home_$name; mkdir -p $HOME; rm -rf /home/user/feel/shots/$name; timeout $((${SHOT_SEC:-100}+15)) xvfb-run -a -s "-screen 0 1920x1080x24" $G --path $GAME --rendering-driver opengl3 --audio-driver Dummy --fixed-fps 60 --script /home/user/feel/tools/shoot.gd -- /home/user/feel/shots/$name "$@" > /tmp/runs/shot_$name.log 2>&1 ) & }
