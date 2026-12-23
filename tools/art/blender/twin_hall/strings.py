"""从天上落下来的线：正中一束最亮，落进托线的小座；两边各几把，再散着一百多根极细的，挂在尽头墙前头。
线是直的，绷着的。粗细按离镜头多远给：三十来米远，半径两三厘米才看得见一根。"""
import math, numpy as np
import plan as p, kit as k
from forms import Part, tube
from kit import M, A, rng
from plan import YD
SKY = 92.0                                                  # 线往上到多高：早就进了天窗的白光里


def rod(x, y, r, z0, z1=SKY, n=5, dx=0.0, dy=0.0): return tube([(x, y, z0), (x + dx * .4, y + dy * .4, z0 + (z1 - z0) * .4), (x + dx, y + dy, z1)], r, n, caps=False)


def core():
    """正中那一束：十三根，下头收得紧，往上略散。里头几根发亮，外头几根是银灰的，衬着白云才看得见。返回 (亮的, 灰的)。"""
    g, d = M(), M(); r = rng(3)
    for i in range(13): a, e = i * 2.4, .05 + .036 * i; (d if i % 2 or i > 8 else g).put(rod(e * math.cos(a), YD + e * math.sin(a), r.uniform(.020, .036), 2.2, dx=e * .9 * math.cos(a), dy=e * .9 * math.sin(a)))
    return g, d


CLUMPS = [(16.4, 30.0, 6, .95), (9.7, 32.0, 4, .85), (3.1, 32.5, 3, .55), (12.6, 36.0, 3, .8), (6.4, 37.0, 3, .7), (19.6, 27.0, 3, .8)]           # 一把把的线 (x, y, 几根, 散多开)


def clumps(side):
    g = M(); r = rng(31 if side > 0 else 32)
    for x, y, n, w in CLUMPS:
        for i in range(n): g.put(rod(side * (x + w * ((i + .5) / n - .5) * 1.6 + r.normal(0, .06)), y + r.normal(0, .5), r.uniform(.020, .034), .02))
    return g


def rain():
    """散着的细线：有的落到地上，有的半空就断了头，坠着一小滴。"""
    g = M(); r = rng(8)
    for i in range(74):
        x, y = r.uniform(-21, 21), r.uniform(29, 42.5)
        if math.hypot(x, y - p.YC) > p.RW - 2.2 or abs(x) < .8: continue
        z0 = .02 if r.random() < .66 else r.uniform(4, 17); g.put(rod(x, y, r.uniform(.009, .017), z0, n=4))
        if z0 > 1: g.put(k.lathe([(.004, .16), (.03, .05), (.036, 0), (.02, -.04), (.002, -.05)][::-1], 6), k.move((x, y, z0)))
    return g


def parts(): return {'线_正中': Part('线', list(zip(core(), ('银亮', '银')))), '线_右': Part('线', [(clumps(1), '银')]), '线_左': Part('线', [(clumps(-1), '银')]), '线_细': Part('线', [(rain(), '银细')])}


if __name__ == '__main__':
    for n, q in parts().items(): print(n, [(x, m.n) for m, x in q.meshes])
