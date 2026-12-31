#!/bin/bash
# 改了公用的头文件、并了分支以后跑：每一件都编一遍看过不过，不烘。./check.sh，或者只看几件：./check.sh rock_split timber_fork
cd "$(dirname "$0")"; L=$(mktemp -d); trap 'rm -rf "$L"' EXIT
if [ $# -gt 0 ]; then printf '%s.cpp\n' "$@"; else ls *.cpp; fi | tee "$L/all" \
	| L=$L xargs -P "$(nproc)" -I{} sh -c 'g++ -fsyntax-only -march=native -fopenmp -std=c++17 "{}" > "$L/{}.log" 2>&1 || echo "{}" >> "$L/bad"'
[ -s "$L/bad" ] || { echo "全部编得过（$(wc -l < "$L/all") 件）"; exit 0; }
sort "$L/bad" | while read -r f; do echo "编不过 $f：$(grep -m1 error "$L/$f.log" | cut -c1-160)"; done; exit 1
