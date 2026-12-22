"""摆走跑闪避时用的看图工具：灰模逐格图（只给做动作的人看，不是交付画面）。

  python loco_view.py walk out.png --n 12              # 一圈切 12 格
  python loco_view.py run out.png --n 14 --ink          # 纯剪影
"""
from __future__ import annotations

import argparse
import math

import numpy as np
from PIL import Image, ImageDraw

import loco as LO
from skill_view import cell


def sheet(man, sts, texts, path, ppm=110, w=250, h=250, cols=6, ink=False, views=((0, 0),), marks=()):
    rig = man.r
    a = argparse.Namespace(w=w, h=h, ppm=ppm, ink=ink)
    tris, mats = np.concatenate([rig.T, rig.ST + len(rig.V)]), np.concatenate([rig.I, rig.SI])
    cells = [cell(rig, st, v, a, tris, mats, t, k in marks) for k, (st, t) in enumerate(zip(sts, texts)) for v in views]
    im = Image.new("RGB", (cols * w, math.ceil(len(cells) / cols) * h), (30, 30, 34))
    for j, c in enumerate(cells):
        im.paste(c, (j % cols * w, j // cols * h))
    im.save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("walk", "run"))
    ap.add_argument("out")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--ppm", type=float, default=110)
    ap.add_argument("--w", type=int, default=250)
    ap.add_argument("--h", type=int, default=250)
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--ink", action="store_true")
    ap.add_argument("--view", default="0,0")
    a = ap.parse_args()
    man = LO.Man()
    L = LO.Loop(LO.Gait(man, **dict(walk=LO.WALK, run=LO.RUN)[a.what]))
    sts = [L.frame(k / a.n, L.C * k / a.n) for k in range(a.n)]
    views = [tuple(float(q) for q in v.split(",")) for v in a.view.split(";")]
    print("下摆前后两圈差 %.1f 毫米" % (L.seam * 1000))
    sheet(man, sts, ["%.2f" % (k / a.n) for k in range(a.n)], a.out, a.ppm, a.w, a.h, a.cols, a.ink, views)
