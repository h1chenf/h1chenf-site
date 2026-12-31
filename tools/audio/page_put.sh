#!/bin/bash
# 把页面拼好，放到要更新的那个文件夹里
set -e
python3 -I /tmp/sfx/src/page_build.py
mkdir -p /home/user/sfx-page/clips
cp /tmp/sfx/page/index.html /home/user/sfx-page/index.html; cp /tmp/sfx/page/audio/*.mp3 /home/user/sfx-page/audio/; cp /tmp/sfx/page/clips/* /home/user/sfx-page/clips/
du -sh /home/user/sfx-page; ls /home/user/sfx-page/clips | wc -l
