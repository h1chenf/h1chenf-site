#!/bin/bash
# go.sh 名字 招,招 [宽x高] [每秒几张] [别的参数…]：录一段到 /tmp/sfx/film/名字.avi、.json
export GODOT=/root/.cache/taper-tools/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64
N=$1; DO=$2; WH=${3:-1280x720}; FPS=${4:-30}; shift 4
cd /tmp/sfx/gm && time xvfb-run -a -s "-screen 0 1920x1080x24" $GODOT --path taper --rendering-driver opengl3 --resolution $WH --fixed-fps $FPS --write-movie /tmp/sfx/film/$N.avi -- --script=/tmp/sfx/src/film/录招.gd --log=/tmp/sfx/film/$N.json --do=$DO "$@" 2>&1 | grep -v "^$\|^Movie\|frame" | tail -15
