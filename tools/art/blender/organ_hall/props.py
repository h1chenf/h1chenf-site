"""祭台、针、灯座、吊灯、从顶上圆孔垂下来的引线、光柱。"""
import math, numpy as np
import plan as p, kit as k, organ, wax as w0
from plan import DAIS, YC, ZRING, RRING
from organ import TOWERS
from kit import M, A, unit, rng, noise1, sweep, tube, lathe, box, rect, circle, flame, flame_arch, plate, rim, offset, resample, tri2d, curve
from melt import flamelet, candles, tri
ID = (np.eye(3), np.zeros(3))
ALT = dict(x=2.85, y0=15.7, y1=17.0, h=1.42)
LAMPS = [(12.4, 5.9, 8.2), (12.5, 10.1, 7.0), (12.6, 14.2, 7.6)]       # 吊灯：(x, y, 灯底高)


def altar():
    st, sv, ni = M(), M(), M(); x, y0, y1, h = (ALT[q] for q in ('x', 'y0', 'y1', 'h')); z = DAIS; H = [flame_arch(.92, z + .30, z + .72, z + 1.10, 10, c) for c in (-1.85, 0, 1.85)] + [flame_arch(.40, z + .30, z + .72, z + 1.05, 8, c) for c in (-.93, .93)]
    st.put(plate(resample(A([-x + .15, z], [x - .15, z], [x - .15, z + h], [-x + .15, z + h]), .4), [resample(q, .12) for q in H], .16, .2), k.move((0, y0 + .1, 0))); st.put(box((-x + .15, y0 + .3, z), (x - .15, y1, z + h)))
    for q in H: st.put(rim(resample(q, .12), .035, y0 + .01, 6)); f = q.mean(0); sv.put(rim(resample(flame(.20 if len(q) < 20 else .34, .46, 9, (f[0], z + .36)), .08), .022, y0 + .20, 6))
    for a, b, o, r in ((0, .16, .16, .04), (.16, .26, .08, .03), (h - .02, h + .12, .10, .04), (h + .12, h + .24, .20, .05)): st.put(box((-x + .15 - o, y0 - o, z + a), (x - .15 + o, y1 + .1, z + b), r))
    for c in (-x + .2, -1.39, 1.39, x - .2): st.put(tube([(c, y0 - .02, z + .26), (c, y0 - .02, z + h - .02)], .075, 9))
    return [(st, '石'), (sv, '银')]


def needle():
    """插在祭台上的一根大针，针眼朝上，里头一点火。"""
    n, f, b = M(), M(), M(); x, y = 0, 16.25; z0 = DAIS + ALT['h'] + .24; z1 = z0 + 3.55; e0 = z1 - .86; L = flame(.34, .86, 18); L = np.c_[L[:, 0], z1 - .02 - (L[:, 1])]; b.put(lathe([(.42, 0), (.42, .07), (.30, .12), (.20, .22), (.13, .42), (.16, .50), (.09, .60)], 16), k.move((x, y, z0)))
    n.put(tube([(x, y, z0 + .4), (x, y, z0 + 1.6), (x, y, e0 + .16)], [.040, .066, .078], 12)); E = resample(np.c_[flame(.30, .84, 18)[:, 0], e0 + .06 + flame(.30, .84, 18)[:, 1]], .06); n.put(rim(E, .052, y, 9)); f.put(flamelet(.075, .42), k.move((x, y, e0 + .20))); return [(b, '银'), (n, '针'), (f, '火')]


def lampstand():
    """祭台两旁的灯座：石座、接蜡盘，上头一支粗蜡烛。蜡烛在 table() 里。"""
    st = M().put(lathe([(.62, 0), (.62, .16), (.50, .24), (.36, .34), (.30, .55), (.30, 1.35), (.38, 1.45), (.34, 1.55), (.56, 1.78), (.62, 1.84), (.60, 1.92), (.40, 1.90)], 8, math.pi / 8)); [st.put(tube([(.30 * math.cos(a), .30 * math.sin(a), .55), (.30 * math.cos(a), .30 * math.sin(a), 1.4)], .06, 7)) for a in np.arange(8) * math.pi / 4 + math.pi / 8]; return [(st, '石')]


def table(seed=5):
    """祭台上的一排蜡烛头和灯座上的粗蜡烛，连同滴下来的蜡。"""
    g = rng(seed); z = DAIS + ALT['h'] + .24; L = []
    for i in range(22):
        x = -2.7 + 5.4 * (i + g.uniform(.2, .8)) / 22
        if abs(x) > .55: L.append((x, 15.85 + .8 * g.random(), g.uniform(4.0, 7.5), g.uniform(.14, .50) * (1.25 if abs(x) > 2 else 1)))
    ch, wk, fl = candles(L, seed, 1.6, z); ch += w0.edge(A([-2.88, 15.52, z], [2.88, 15.52, z]), A(0, -1, 0), seed, .85, .52, 5.0, .28, .10, .9)
    for q in (-1, 1): a, b, c = candles([(q * 5.9, 15.6, 24, .95), (q * 5.62, 15.42, 10, .42)], seed + 3 + q, 1.2, DAIS + 1.88); ch += a; wk.put(b); fl.put(c)
    return [(tri(ch, 2.2, 3.4), '烛'), (wk, '芯'), (fl, '火')]


def chandelier():
    """吊灯：一只小灯罩，八根骨收成一朵焰，腰上一圈蜡烛，底下一个坠子。原点在灯底。"""
    sv, wx, wk, fl = M(), M(), M(), M(); R = .74; t = np.linspace(0, 1, 16)
    for i in range(8):
        a = 2 * math.pi * i / 8; d = A(math.cos(a), math.sin(a), 0); r = np.interp(t, [0, .10, .26, .42, .62, .82, 1], [.05, .40, .70, .74, .46, .20, .06]); sv.put(tube(d * r[:, None] + A(0, 0, 1) * (2.75 * t)[:, None], .028, 6)); q = d * (R + .12); sv.put(tube(curve(A(d * .70 + [0, 0, .80], d * .98 + [0, 0, .74], d * 1.0 + [0, 0, .96]), 7), .022, 6)); sv.put(lathe([(.03, 0), (.10, .03), (.11, .06), (.05, .05)], 10), k.move(d * 1.0 + [0, 0, .95])); wx.put(lathe([(.050, 0), (.052, .22), (.040, .235), (.0, .22)], 10), k.move(d * 1.0 + [0, 0, .99])); fl.put(flamelet(.040, .17), k.move(d * 1.0 + [0, 0, 1.235]))
    for z, r, q in ((.72, .72, .045), (1.16, .74, .035), (2.05, .27, .035)): a = np.linspace(0, 2 * np.pi, 33)[:-1]; sv.put(sweep(np.c_[r * np.cos(a), r * np.sin(a), 0 * a + z], circle(q, 7), closed=True))
    sv.put(lathe([(.0, -.42), (.05, -.36), (.03, -.24), (.10, -.10), (.06, .02), (.12, .10), (.04, .16)], 12)); sv.put(lathe([(.05, 2.70), (.14, 2.78), (.10, 2.90), (.16, 2.98), (.04, 3.10)], 12)); sv.put(tube([(0, 0, 3.05), (0, 0, 33.5)], .035, 6)); return [(sv, '银'), (wx, '烛'), (fl, '火')]


def threads():
    """从圆孔绷下来的银线，一头系在箍上，一头扎进每座塔顶的烛头里，就是这些大蜡烛的芯。"""
    m, st = M(), M(); g = rng(3)
    for n, (x, y, _, z0, z1, zt, w) in TOWERS.items():
        for q in ((0,) if n == '中' else (-1, 1)):
            e = A(q * x, y + 1.0, zt + 1.1); K = 4 if n == '中' else 2
            for i in range(K): a = g.uniform(0, 2 * math.pi) if n == '中' else math.atan2(-1.5, q) + g.uniform(-.5, .5); s = A((RRING - .2) * math.cos(a), YC + (RRING - .2) * math.sin(a), ZRING - .2); m.put(tube([s, e + [0, 0, .3]], .036, 5, up=(1, 0, 0)))
    return [(m, '丝')]


def finials():
    """每座塔顶上的烛头：银托盘、一截烧剩的蜡烛，引线从上头扎进来。"""
    sv, ch, wk = M(), [], M()
    for n, (x, y, _, z0, z1, zt, w) in {**TOWERS, '华盖': (0, 14.39, 0, 0, 0, 10.62, 1.25)}.items():                          # 华盖当中那朵山花的尖上也立一支
        s = .55 + .30 * (w - 1.8)
        for q in ((-1, 1) if x else (1,)):
            c = k.move((q * x, y + 1.0, zt - .1), s); sv.put(lathe([(.16, -.2), (.16, .30), (.30, .36), (.18, .46), (.16, .70), (.42, .92), (.86, 1.04), (.92, 1.12), (.84, 1.16), (.3, 1.10)], 20), c); a, b = w0.candle((q * x, y + 1.0), 34 * s, .95 * s, int(x * 10) + q, zt - .1 + 1.08 * s, 1.5); ch += a; wk.put(tube([(q * x, y + 1.0, zt - .1 + 1.98 * s), (q * x, y + 1.0, zt + 2.35 * s)], .035, 6))
    return [(sv, '银'), (tri(ch, 3.0, 4.5), '烛'), (wk, '芯')]


def shafts():
    """从长窗斜着打下来的光：每扇窗三片，正对着镜头；上下边化开，顺着光有深浅不一的细纹。只加亮，不挡东西。"""
    m = M(); g = rng(9); u, t = np.meshgrid(np.linspace(0, 1, 61), np.linspace(0, 1, 15))
    for b in p.bays():
        q = abs(math.degrees(math.atan2(b.dm[0], -b.dm[1])))
        if b.o[1] < 4 or q < 40: continue
        k_ = (1.0 if b.o[0] < 0 else .6) * (1 if q > 60 else .55); w = 1.5 if b.kind == '直' else 2.1; dn = unit(A(*b.dm, 0) * .84 + A(0, 0, -1.0))
        for i in (-1, 0, 1):
            top, bot = 31.5 - g.uniform(0, 1.2), 9.0 + g.uniform(-1.5, 1.5); L = g.uniform(20, 25); X = (b.o + b.ey * .5 + b.ex * i * w)[None, None] + A(0, 0, 1) * (top + (bot - top) * u)[..., None] + dn * (L * t)[..., None]
            e = k.ss(0, .16, u) * k.ss(0, .45, 1 - u); a = e * (.72 + .20 * noise1(u * 9 + i * 3.7, 5) + .10 * noise1(u * 27 + i * 9.1, 8)) * k.ss(0, .12, t) * (1 - t) ** 1.6 * k_; f = k.grid(X); f.C = [np.clip(a, 0, 1).ravel()]; m.put(f)
    return [(m, '光柱')]


def parts():
    q = [(np.eye(3), A(s * x, y, z)) for x, y, z in LAMPS for s in (-1, 1)]
    return {'祭台': (altar(), [ID]), '祭台_针': (needle(), [ID]), '灯座': (lampstand(), [(np.eye(3), A(s * 5.9, 15.6, DAIS)) for s in (-1, 1)]), '祭台_蜡烛': (table(), [ID]), '吊灯': (chandelier(), q), '引线': (threads(), [ID]), '塔尖': (finials(), [ID]), '光柱': (shafts(), [ID])}


if __name__ == '__main__':
    for x, (L, at) in parts().items():
        for m, ma in L: V, Q, T, _ = m.arrays(); print(x, ma, len(V), '×', len(at), V.min(0).round(1), V.max(0).round(1))
