#!/bin/bash
# 二十七件从头做一遍，出到 /tmp/taper-props/kit/{models,tex}。build.sh [件名里的几个字]　只做带这几个字的，比如 build.sh reed
# 长在石头上的那几件要先有石头：$KIT/models/zc_stone.glb（资产库里拷一份，或者照上一层的 README 做）
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1
py="${PYTHON:-../../.venv/bin/python}"; kit="${TAPER_PROPS:-/tmp/taper-props}/kit"; stone="$kit/models/zc_stone.glb"; log="$(mktemp -d)"
mkdir -p "$kit/models" "$kit/tex"
lib="${LIB:-/mnt/project-files/art-tools/烛城资产库_12-30}"
[ -f "$stone" ] || cp "$lib/模型/zc_stone.glb" "$stone" || exit 1
jobs=(
	"reed.py a" "reed.py b" "reed.py c" "reed.py d" "typha.py a" "typha.py b" "calamus.py" "rush.py" "lotus.py" "float.py a" "float.py b" "caught.py"
	"sward.py a" "sward.py b" "sward.py c d" "weeds.py umbel" "weeds.py dock" "weeds.py thistle" "weeds.py teasel" "fern.py b" "litter.py a b"
	"fern.py"
	"fern.py on $stone zc_fern_stone_a --piece zc_stone_a --crack '0.06,1.12 0.24,0.86 -0.18,0.66'"
	"moss.py tex && $py moss.py on $stone zc_moss_stone_a --piece zc_stone_a --low 0.3 --shy 0.1 --drip 0.2 --seed 9 --thick 0.024 --tris 1400"
	"moss.py on $stone zc_moss_stone_b --piece zc_stone_b --low 0.16 --shy 0.08 --drip 0.12 --seed 5 --thick 0.03 --tris 2000"
)
i=0
for j in "${jobs[@]}"; do
	[ -n "$1" ] && [[ "$j" != *"$1"* ]] && continue
	while [ "$(jobs -rp | wc -l)" -ge "${JOBS:-4}" ]; do wait -n; done
	i=$((i + 1)); (eval "$py $j" > "$log/$i" 2>&1 || echo "没做成：$j" >> "$log/$i") &
done
wait
grep -h "面，远处那份\|没做成\|Error" "$log"/*
