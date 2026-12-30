#!/bin/bash
# 全部重算.sh：四段动作从真人原片重新算一遍、补齐 json、逐格查。大约半分钟。写到 $OUT（默认 /tmp/mocap/out）
cd "$(dirname "$0")"; PY=${PY:-${REPO:-$(cd ../../../.. && pwd)}/tools/art/.venv/bin/python}
$PY run4.py & $PY loops.py 站 & $PY loops.py 走 & $PY loops.py 拿刀站 & wait
$PY finish.py && $PY chk4.py m4
