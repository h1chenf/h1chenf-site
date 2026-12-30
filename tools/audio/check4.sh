#!/bin/bash
# 整套自检分四份一起跑：先导入一回，再四个进程各跑几条，各用各的存档文件夹。用法 check4.sh 工程文件夹（taper 在里头的那一层）
R=$1; G=${GODOT:?}; O=$(mktemp -d); $G --headless --path $R/taper --import > $O/import 2>&1 || { cat $O/import; exit 1; }
grep -E "SCRIPT ERROR|SHADER ERROR|Parse Error|^ERROR" $O/import && exit 1
all=$(cd $R/taper/test && ls t_*.gd | sed 's/^t_//;s/\.gd$//' | tr '\n' ' '); i=0; for t in $all; do g[$((i%4))]="${g[$((i%4))]:+${g[$((i%4))]},}$t"; i=$((i+1)); done
for k in 0 1 2 3; do mkdir -p $O/d$k; (XDG_DATA_HOME=$O/d$k timeout 280 $G --headless --path $R/taper --fixed-fps 60 -- --selftest=${g[$k]} > $O/log$k 2>&1; echo "退出 $?" >> $O/log$k) & done; wait
n=0; bad=0; for k in 0 1 2 3; do grep -E "没过|SCRIPT ERROR|SHADER ERROR|Parse Error|^ERROR" $O/log$k | sort | uniq -c | head -20; grep -qE "SCRIPT ERROR|SHADER ERROR|Parse Error|^ERROR" $O/log$k && bad=1; c=$(grep -o "全部通过（[0-9]*" $O/log$k | grep -o "[0-9]*$"); [ -n "$c" ] && grep -q "退出 0" $O/log$k && n=$((n+c)) || { bad=1; echo "第 $k 份没过：${g[$k]}"; tail -3 $O/log$k; }; done
[ $bad = 0 ] || echo "没过"; [ $bad = 0 ] && echo "四份全部通过，一共 $n 条（$all）"; rm -rf $O; exit $bad
