"""在云端看游戏里的真画面：照剧本按键，每个 tick 截一张主角周围的画面，再拼成一张逐格图。

    python look.py 输出目录 房间 "剧本" [--x 起点] [--range 40-60] [--every 4] [--cols 6] [--scale 1]
    python look.py 输出目录 --again --range 40-60 --every 1        # 截过了，只换个拼法
    加 --only：只截 --range、--every 点到的那几格，别的 tick 照走但不画，油画房间快好几倍（之后换拼法要重截）

  房间：luobiying、kaichang（像素房间） / canting（油画房间）。
  剧本：逗号隔开的“几个 tick 方向 跑不跑 按键”，按键在这一段开头按：k 影穿、j 刀、w 跳、l 架刀、- 没有。
      例：站一下、往右跑、松手、点一下影穿："10 0 0 -,50 1 1 -,40 0 0 -,30 0 0 k"
  要 xvfb 和 Godot（bash tools/art/setup.sh）；别的位置的 Godot 用环境变量 GODOT 指过去。没有显卡，油画房间 150 个 tick 约两分钟。
"""
from __future__ import annotations

import argparse
import glob
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, *[".."] * 4))
FONT = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"


def godot():
    """setup.sh 装的那一份（bin/godot 包的虚拟屏幕只有 1280 宽，这里要 1920，所以直接找本体）。"""
    if os.environ.get("GODOT"):
        return os.environ["GODOT"]
    got = sorted(glob.glob(os.path.expanduser("~/.cache/**/Godot_v4*linux.x86_64"), recursive=True))
    if not got:
        sys.exit("没找到 Godot：先跑 bash tools/art/setup.sh，或者用环境变量 GODOT 指过去")
    return got[-1]


def shoot(a):
    cmd = ["xvfb-run", "-a", "-s", "-screen 0 1920x1080x24", godot(), "--path", a.game, "--rendering-driver", "opengl3", "--audio-driver", "Dummy",
           "--fixed-fps", "60", "--script", os.path.join(HERE, "shoot.gd"), "--", os.path.abspath(a.out), a.room, a.script, str(a.x) if a.x is not None else "-"]
    if a.only:
        cmd += (a.range or "0-100000").split("-") + [str(a.every)]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    bad = [s for s in (r.stdout + r.stderr).split("\n") if "SCRIPT ERROR" in s or "Parse Error" in s or "SHADER ERROR" in s]
    if bad or not os.path.exists(os.path.join(a.out, "log.txt")):
        sys.exit("没截成：\n" + "\n".join(bad or (r.stdout + r.stderr).split("\n")[-15:]))


def sheet(a):
    """每格左上角写：第几个 tick、哪一段动作、它的第几格。"""
    lo, hi = (int(v) for v in a.range.split("-")) if a.range else (0, 10 ** 9)
    what = {}
    for line in open(os.path.join(a.out, "log.txt"), encoding="utf-8"):
        q = line.split()
        if len(q) >= 3:
            what[int(q[0])] = "%s %s %s" % tuple(q[:3])
    ticks = [t for t in sorted(what) if lo <= t <= hi]
    ticks = ticks if a.only else ticks[::a.every]
    font = ImageFont.truetype(FONT, 12) if os.path.exists(FONT) else ImageFont.load_default()
    cells = []
    for t in ticks:
        im = Image.open(os.path.join(a.out, "%04d.png" % t)).convert("RGB")
        im = im.resize((int(im.width * a.scale), int(im.height * a.scale)), Image.NEAREST if a.scale >= 1 else Image.BILINEAR)
        ImageDraw.Draw(im).text((3, 2), what[t], font=font, fill=(255, 90, 40))
        cells.append(im)
    w, h = cells[0].size
    out = Image.new("RGB", (w * min(a.cols, len(cells)), h * -(-len(cells) // a.cols)))
    for i, im in enumerate(cells):
        out.paste(im, (i % a.cols * w, i // a.cols * h))
    path = os.path.join(a.out, "逐格.png")
    out.save(path)
    print(path, out.size)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("room", nargs="?", choices=("luobiying", "kaichang", "canting"))
    ap.add_argument("script", nargs="?")
    ap.add_argument("--x", type=int, help="从房间里哪儿开始（像素）")
    ap.add_argument("--game", default=os.path.join(REPO, "game"))
    ap.add_argument("--again", action="store_true", help="不重新截，只重新拼")
    ap.add_argument("--range", default="", help="只要第几到第几个 tick，如 40-60")
    ap.add_argument("--every", type=int, default=4)
    ap.add_argument("--only", action="store_true", help="只截要看的那几格")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()
    if not a.again:
        if not a.script:
            ap.error("要写房间和剧本")
        os.makedirs(a.out, exist_ok=True)
        shoot(a)
    sheet(a)
