"""摆影子那几段用：从油灯那儿看她，影子落在白幕上是什么样（只给自己看，不交付）。

用法：python shadow_view.py 招名 t=0,20,40 [cols=5] [x=-6.45] [go=0.7] o=图.png
      x = 她站在台上哪儿，go = 头四十格里往右挪多少米（li3 挪 0.7，ying1 不挪）；红块是站在 -1.2 米的主角。

灯又低又近（在她胯那么高、离她 1.1 米），影子和平时看到的侧影不是一回事：胯以下落不到幕上，离灯近的手和剪柄会大出一截，
身子照平常那样侧着，头得往幕那边再转二十几度，影子上才有鼻子和下巴。几个数和 tailor_show.gd、stage_light.gdshaderinc 里的一样。
"""

import math
import sys

import numpy as np
from PIL import Image, ImageDraw

from preview import FT, mesh, raster, verts

LAMP = np.array([-6.28, -4.06, 0.30])      # 油灯：台上左右、往里（负 = 台口外头）、离地
HER = (-2.95, -1.0)                        # 她在裁衣台后头：往里多深、脚底多高
CURTAIN = 1.5                              # 幕挂在往里几米
WING = 8.2                                 # 幕露出来的那一段到左右多远
LOW, WALL = 60, 165                        # 影子、幕的灰


def cell(rig, st, x, w=460, h=250, ppm=26.0):
    F, _ = mesh(rig)
    d = verts(rig, st) - (LAMP - np.array([x, HER[0], HER[1]]))
    ahead = d[:, 1] > 0.05
    k = (CURTAIN - LAMP[1]) / np.maximum(d[:, 1], 0.05)
    T = F[ahead[F].all(1)]
    X = ((LAMP[0] + d[:, 0] * k)[T] + 9.0) * ppm
    Y = h - ((LAMP[2] + d[:, 2] * k)[T] + 0.4) * ppm
    im = raster(X, Y, np.zeros_like(X), np.full((len(T), 3), LOW, np.uint8), w, h)
    im = Image.fromarray(np.where(im == 70, np.uint8(WALL), im))      # 70 是 raster 的底色
    g = ImageDraw.Draw(im)
    for q in (-WING, WING):
        g.line([((q + 9) * ppm, 0), ((q + 9) * ppm, h)], fill=(90, 60, 40))
    g.line([(0, h - 0.4 * ppm), (w, h - 0.4 * ppm)], fill=(90, 60, 40))
    man = -1.2 * 17.5 / 16.0
    g.rectangle([(man + 8.75) * ppm, h - 2.15 * ppm, (man + 9.25) * ppm, h - 0.4 * ppm], fill=(120, 40, 30))
    return im


def main():
    from engine import Body, Rig
    from move_list import MOVES

    a = dict(q.split("=") for q in sys.argv[2:])
    m = MOVES[sys.argv[1]](Body(Rig()))
    m.build()
    ims = []
    for t in [float(q) for q in a["t"].split(",")]:
        k = min(max((t - 6.0) / 34.0, 0.0), 1.0)
        x = float(a.get("x", -6.45)) + float(a.get("go", 0.0)) * k * k * (3.0 - 2.0 * k)
        im = cell(m.r, m.frames[min(m.real(t), len(m.frames) - 1)], x)
        ImageDraw.Draw(im).text((4, 2), f"{t:g}", font=FT, fill=(20, 20, 120))
        ims.append(im)
    cols = int(a.get("cols", 5))
    w, h = ims[0].size
    s = Image.new("RGB", (cols * w, math.ceil(len(ims) / cols) * h))
    for q, im in enumerate(ims):
        s.paste(im, (q % cols * w, q // cols * h))
    s.save(a["o"])
    print(a["o"], s.size)


if __name__ == "__main__":
    main()
