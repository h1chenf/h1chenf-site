#!/usr/bin/env bash
# 把算音效要的东西摆好：/tmp/sfx/ 那几个文件夹、Python 环境。脚本里的路径都写死在 /tmp/sfx/ 和 /tmp/audio/tag/，重复跑没事。
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p /tmp/sfx/out/rain48 /tmp/sfx/final /tmp/sfx/game /tmp/sfx/page/audio /tmp/audio/tag
[ -e /tmp/sfx/src ] || ln -s "$here" /tmp/sfx/src
[ -e /tmp/sfx/page/index.src.html ] || cp "$here/page/index.src.html" /tmp/sfx/page/
# 濡墨鹤每段动作有几格，时间表要对它
crane="$here/../../taper/foes/crane/data/crane.json"
[ -e "$crane" ] && [ ! -e /tmp/sfx/out/crane.json ] && cp "$crane" /tmp/sfx/out/
# 定轻重的表。重出哪一样就改哪一行，没动的照旧
kept="/mnt/project-files/sfx/第一章_12-30/成品"
for f in levels.json 音量表.csv; do
  if [ ! -e "/tmp/sfx/final/$f" ]; then
    if [ -e "$kept/$f" ]; then cp "$kept/$f" /tmp/sfx/final/; elif [ "$f" = levels.json ]; then echo '{}' > /tmp/sfx/final/levels.json; else : > "/tmp/sfx/final/$f"; fi
  fi
done
[ -x /tmp/audio/tag/v/bin/python ] || python3 -m venv /tmp/audio/tag/v
/tmp/audio/tag/v/bin/pip install -q -r "$here/requirements.txt"
# 听声模型：谷歌的 YAMNet（Apache 2.0），只用来刷掉不对劲的，成品里没有它
for f in yamnet.tflite yamnet_class_map.csv; do
  m="/mnt/project-files/sfx/第一章_12-30/做法/yamnet/$f"
  if [ ! -e "/tmp/audio/tag/$f" ]; then
    if [ -e "$m" ]; then cp "$m" /tmp/audio/tag/; else echo "缺 /tmp/audio/tag/$f：没有它，make2.py、make3.py、make4.py 跑不了"; fi
  fi
done
echo "好了。跑脚本用 /tmp/audio/tag/v/bin/python /tmp/sfx/src/脚本.py"
