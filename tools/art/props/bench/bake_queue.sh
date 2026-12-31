#!/bin/bash
# 一件一件排着烘：/tmp/queue.txt 一行一件“zc_名字 --fine 2”，从上往下拿，随时能插队；记在 /tmp/runq.log。空了等十五分钟就收
#   echo "zc_drop_b --fine 2" >> /tmp/queue.txt; (nohup setsid ./bake_queue.sh > /dev/null 2>&1 &)
cd "$(dirname "$0")/.."; idle=0
while [ $idle -lt 900 ]; do
  line=$(head -1 /tmp/queue.txt 2>/dev/null)
  if [ -z "$line" ]; then sleep 2; idle=$((idle+2)); continue; fi
  idle=0; sed -i 1d /tmp/queue.txt; name=${line%% *}; args=${line#$name}
  echo "$(date -u +%H:%M:%S) 开烘 $line" >> /tmp/runq.log
  ARGS="$args" ./cliffs.sh $name >> /tmp/runq.log 2>&1
  echo "$(date -u +%H:%M:%S) 完 $name　$(tail -1 /tmp/make_$name.log | cut -c1-80)" >> /tmp/runq.log
done
