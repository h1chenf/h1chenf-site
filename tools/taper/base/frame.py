# -*- coding: utf-8 -*-
"""排画框用：一幅画里哪块地整个在里头、哪块切掉一截，照 plots.py 的地块算。
  python frame.py 正中x 一屏几米 镜头照多高的地摆 [up]
镜头照多高的地摆 = 路面高，脚就在从下往上三成的地方；再加一成的一屏，脚到两成，底下那条黑少一成。up = 上半村那条路（晒坪、廊桥）。x、高低都照底图。"""
import math, sys
import plots as P

HALF, TILT = math.tan(math.radians(10)), .055                    # 跟 taper/camera/follow_cam.gd 一样：竖着张 20 度，低头 0.055


def put(x, y, z, cx, view, at, z0=0.0):
    """图上的一点落在画面哪儿：从左往右几成、从下往上几成。z0 = 人走的那条线在多深。"""
    d = view / 2 / HALF; a = math.atan((at + .2 * view + math.sin(TILT) * d - y) / (far := z0 + math.cos(TILT) * d - z))
    return .5 + (x - cx) / (far / math.cos(a) * math.cos(a - TILT) * HALF * 16 / 9) / 2, .5 - math.tan(a - TILT) / (2 * HALF)


def show(cx, view, at, up=False):
    z0 = P.UPZ if up else 0.0; print("左右 x %.1f 到 %.1f" % (cx - view * 8 / 9, cx + view * 8 / 9))
    for p in P.P:
        if (p["line"] == "up") != up: continue
        l, r = (put(x, p["y"], p["z"], cx, view, at, z0)[0] for x in (p["x0"], p["x1"])); t = put(cx, p["y"] + p["h"], p["z"], cx, view, at, z0)[1]
        if r > 0 and l < 1: print("  %2d %s：左右 %d%% 到 %d%%，顶在 %d%%%s" % (p["n"], p["name"], l * 100, r * 100, t * 100, "" if l >= 0 and r <= 1 and t <= 1 else "，切掉一截"))


if __name__ == "__main__":
    if len(sys.argv) < 4: sys.exit(__doc__)
    show(*map(float, sys.argv[1:4]), up="up" in sys.argv[4:])
