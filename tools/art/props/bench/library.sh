#!/bin/bash
# 主美过了的件放进资产库和借用_崖壁，等十秒再从头对一遍：library.sh 件…（不带 zc_）
# 先看 /tmp/make_zc_件.log 最后一行是不是“封好了”，没封好就拷，两边会不一样
A=/mnt/project-files/art-tools; K=/tmp/taper-props/kit
for n in "$@"; do grep -q "封好了" /tmp/make_zc_$n.log 2>/dev/null || { echo "$n 还没封好，先不拷"; exit 1; }; done
for D in "$A/烛城资产库_12-30" "$A/塔外资产_共用/借用_崖壁"; do for n in "$@"; do cp $K/models/zc_$n.glb "$D/模型/"; for t in alb.jpg nor.png arm.jpg; do cp $K/tex/zc_${n}_$t "$D/贴图/"; done; done; done
sleep 10
"$(dirname "$0")/../../.venv/bin/python" - "$@" <<'PY'
import sys, filecmp, numpy as np
from PIL import Image
K = "/tmp/taper-props/kit/"; A = "/mnt/project-files/art-tools/"
for D in (A + "烛城资产库_12-30/", A + "塔外资产_共用/借用_崖壁/"):
    for n in sys.argv[1:]:       # 共用文件夹会改 jpg 头上那几行字，贴图比像素，不比字节
        ok = filecmp.cmp(f"{K}models/zc_{n}.glb", f"{D}模型/zc_{n}.glb", False) and all(np.array_equal(np.asarray(Image.open(f"{K}tex/zc_{n}_{t}")), np.asarray(Image.open(f"{D}贴图/zc_{n}_{t}"))) for t in ("alb.jpg", "nor.png", "arm.jpg"))
        print(n, "一样" if ok else "不一样！", D.split("/")[-2])
PY
