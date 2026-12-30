#!/bin/bash
# 大崖一条龙：cliffs.sh 套名 [套名…]，一件接一件：烘贴图、出网格，压水光（清单里写了 dull 的才压），再给后头封一层挡光的粗壳。日志在 /tmp/make_<套名>.log，最后一行是“封好了”才算完
# 快看：ARGS="--fine 1 --rays 5"（默认）；出成品：ARGS="--fine 2"。几处同时叫也不怕，后叫的自己排队
cd "$(dirname "${BASH_SOURCE[0]}")"; unset DRAFT ZOOM SEED TAPER_FORM TAPER_COARSE
exec 9> /tmp/cliffs.lock; flock 9
for n in "$@"; do
	(nice -n 5 ../.venv/bin/python make.py "$n" ${ARGS:---fine 1 --rays 5} && nice -n 5 ../.venv/bin/python dull.py "$n" && nice -n 5 ../.venv/bin/python shell.py "$n" && echo "封好了 $(date +%H:%M:%S)") > "/tmp/make_$n.log" 2>&1 9>&-
done
