#!/bin/bash
# land.sh 名字 出图.png 中心x 中心y 中心t 视野 宽 高 [偏转]：只看坡的大形，不烘不开引擎，二三十秒一张。
# 件的 .cpp 里要有 LAND()、land(x, t)，后头跟着 base(v3 p)；高低图做出来的坡、远山、泥岸才用得上。水边的件前头写 LOW=1
P=$(cd "$(dirname "$0")" && pwd); n=$1; out=$2; shift 2; T=/tmp/taper-props/land; mkdir -p $T
python3 - "$P/$n.cpp" $T/$n.cpp <<'PY'
import re, sys
s = open(sys.argv[1]).read()
s = s[:re.search(r'static float base\(v3 \w\)', s).start()]
s = '\n'.join(l for l in s.split('\n') if not l.startswith(('#include "cliff.hpp"', '#include "scan.hpp"', 'static float clods(', 'static const lumpq ')))
open(sys.argv[2], 'w').write(s + '\n#include "land_view.hpp"\n')
PY
[ -x $T/$n ] && cmp -s $T/$n.cpp $T/$n.old || g++ -std=c++20 -O3 -march=native -ffast-math -fopenmp ${LOW:+-DLAND_LOW=-0.905f} -I"$P" -o $T/$n $T/$n.cpp || exit 1
cp $T/$n.cpp $T/$n.old; $T/$n $T/$n.ppm "$@" && "$P/../.venv/bin/python" -c "from PIL import Image; Image.open('$T/$n.ppm').save('$out')"
