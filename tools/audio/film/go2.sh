#!/bin/bash
# go2.sh 工程 谁(tailor|tower|dark) 目录 [宽x高] [每秒几张] [别的参数]：整段录下来，目录里出 谁.avi、谁.json、谁_me/foe/around/all.wav
export GODOT=/root/.cache/taper-tools/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64
mkdir -p $3; cd $1 && xvfb-run -a -s "-screen 0 1920x1080x24" $GODOT --path taper --rendering-driver opengl3 --resolution ${4:-1280x720} --fixed-fps ${5:-30} --write-movie $3/$2.avi -- --script=/tmp/sfx/src/film/录一段.gd --who=$2 --out=$3 ${6:-} 2>&1 | grep -v "^$\|^Movie\|frame" | tail -8
