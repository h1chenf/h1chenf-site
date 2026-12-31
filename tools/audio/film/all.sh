#!/bin/bash
# 四段壳各录一遍：八个技能、断岳、平砍三刀、醒来
for p in 0:0 1:4 2:12 3:20; do
  bash /tmp/sfx/src/film/go.sh 壳${p%%:*} chansi,fanyao,chuanzhen,huifeng,liebei,yishan,feisuo,huizhen,duanyue,slashes,wake 960x540 60 --at=village:100 --deaths=${p##*:} --seed=1${p%%:*}
done
echo 录完了
