"""祭台、针、灯座、吊灯、从顶上圆孔垂下来的引线、光柱。"""
import math, numpy as np
import plan as p, kit as k, organ, wax as w0, carve as c
from plan import DAIS, YC, ZRING, RRING
from organ import TOWERS
from kit import M, A, unit, rng, noise1, sweep, tube, lathe, box, rect, circle, flame, flame_arch, plate, rim, offset, resample, tri2d, curve
from melt import flamelet, candles, tri
ID = (np.eye(3), np.zeros(3))
ALT = dict(x=2.85, y0=15.7, y1=17.0, h=1.42)
STANDS = [(16.4, 15.2), (15.6, 21.6)]                                # 落地烛台站在哪
LAMPS = [(12.4, 5.9, 8.2, 38.28), (12.5, 10.1, 7.0, 38.7), (12.6, 14.2, 7.6, 38.6)]       # 吊灯：(x, y, 灯底高, 那里的穹顶多高)
HANG = 3.06                                             # 灯顶的环离灯底多高，灯绕着它晃


def altar():
    """祭台：两层座，正面五个焰尖龛，龛间立小柱，檐下挂一圈倒焰。"""
    st, sv, ni = M(), M(), M(); x, y0, y1, h = (ALT[q] for q in ('x', 'y0', 'y1', 'h')); z = DAIS; B = [(-1.85, .92), (0, .92), (1.85, .92), (-.93, .40), (.93, .40)]; H = [flame_arch(w, z + .30, z + .72, z + (1.10 if w > .5 else 1.05), 14, u) for u, w in B]
    st.put(plate(resample(A([-x + .15, z], [x - .15, z], [x - .15, z + h], [-x + .15, z + h]), .15), [resample(q, .08) for q in H], .16, .012, 20), k.move((0, y0 + .1, 0))); st.put(k.refine(box((-x + .15, y0 + .3, z), (x - .15, y1, z + h)), .2))
    for (u, w), q in zip(B, H): st.put(c.blind(w, z + .30, z + .72, z + (1.10 if w > .5 else 1.05), y0 + .015, u, .026)); st.put(c.spike(w * .34, .44), k.move((u, y0 + .27, z + .34)))
    for u in (.595, 1.26, 2.50): [st.put(c.colonnette(h - .44, .040, 9, 6), k.move((q * u, y0 - .02, z + .26))) for q in (-1, 1)]
    for a, b, o, r in ((0, .13, .20, .03), (.12, .20, .13, .03), (.19, .26, .07, .03), (h - .03, h + .06, .07, .025), (h + .05, h + .13, .13, .03), (h + .12, h + .24, .20, .045)): st.put(box((-x + .15 - o, y0 - o, z + a), (x - .15 + o, y1 + .1, z + b), r))
    F = A([-x + .08, y0 - .07, z + h - .035], [x - .08, y0 - .07, z + h - .035]); st.put(c.lace(F, .19, .19, .011)); sv.put(c.beads(F + [0, -.075, .125], .11, .018)); sv.put(tube(F + [0, -.135, .275 - .05], .010, 5)); return [(st, '石'), (sv, '银')]


def needle():
    """插在祭台上的一根大针，针眼朝上。一根黑引线穿过针眼，火就点在线上；线顺着针垂下来，在台面上盘了几圈。"""
    n, f, b, t = M(), M(), M(), M(); x, y = 0, 16.25; z0 = DAIS + ALT['h'] + .24; z1 = z0 + 3.55; e0 = z1 - .86; b.put(lathe([(.44, 0), (.44, .05), (.38, .08), (.30, .11), (.27, .15), (.20, .22), (.14, .38), (.12, .44), (.17, .48), (.17, .53), (.10, .57), (.09, .62)], 24), k.move((x, y, z0))); q = c.leaf(.17, .32, .35, 7); [b.put(q, k.frame((x + .285 * math.cos(a), y + .285 * math.sin(a), z0 + .10), A(-math.sin(a), math.cos(a), 0), -A(math.cos(a), math.sin(a), 0), unit(A(-math.cos(a) * .42, -math.sin(a) * .42, 1)))) for a in np.arange(10) * math.pi / 5]
    n.put(tube([(x, y, z0 + .4), (x, y, z0 + 1.6), (x, y, e0 + .16)], [.040, .066, .078], 14)); L = flame(.30, .84, 20); n.put(rim(resample(np.c_[L[:, 0], e0 + .06 + L[:, 1]], .045), .052, y, 10)); f.put(flamelet(.075, .42), k.move((x, y, e0 + .21)))
    a = np.linspace(0, 7.5 * math.pi, 90); r = .16 + .27 * a / a[-1] + .02 * noise1(a, 3); coil = np.c_[x + .62 + r * np.cos(a + 2.6), y - .28 + .62 * r * np.sin(a + 2.6), 0 * a + z0 + .014 + .008 * (a % (2 * math.pi)) / 6.28]; top = A((x - .02, y + .10, e0 + .16), (x, y, e0 + .20), (x + .02, y - .10, e0 + .16), (x + .10, y - .17, e0 - .25), (x + .13, y - .19, z0 + 1.6), (x + .17, y - .20, z0 + .35), (x + .26, y - .20, z0 + .03)); t.put(tube(np.vstack([curve(np.array(top), step=.06), coil]), .011, 6, up=(.3, .2, .9)))
    return [(b, '银'), (n, '针'), (t, '芯'), (f, '火')]


def lampstand():
    """祭台两旁的灯座：八角石座，八根小柱托着一只接蜡的石盘，盘底一圈焰叶。蜡烛在 table() 里。"""
    st = M().put(lathe([(.66, 0), (.66, .12), (.58, .16), (.56, .24), (.46, .30), (.42, .36), (.30, .40), (.27, 1.42), (.40, 1.46), (.40, 1.54), (.32, 1.58), (.36, 1.66), (.56, 1.76), (.64, 1.80), (.64, 1.90), (.60, 1.93), (.52, 1.90), (.30, 1.88)], 8, math.pi / 8)); sv = M(); q = c.leaf(.27, .34, .75, 8)
    for i in range(8): a = i * math.pi / 4 + math.pi / 8; d = A(math.cos(a), math.sin(a), 0); st.put(c.colonnette(1.08, .046, 9, 5), k.move(d * .345 + [0, 0, .37])); b = a + math.pi / 8; e = A(math.cos(b), math.sin(b), 0); st.put(q, k.frame(e * .31 + [0, 0, 1.47], A(-e[1], e[0], 0), -e, unit(A(*(e[:2] * .55), 1))))
    a = np.linspace(0, 2 * math.pi, 49)[:-1]; C = np.c_[.655 * np.cos(a), .655 * np.sin(a), 0 * a + 1.80]; sv.put(c.beads(C + [0, 0, .05], .10, .018, True)); return [(st, '石'), (sv, '银')]


def table(seed=5):
    """祭台上的一排蜡烛头和灯座上的粗蜡烛，连同滴下来的蜡。"""
    g = rng(seed); z = DAIS + ALT['h'] + .24; L = []
    for i in range(22):
        x = -2.7 + 5.4 * (i + g.uniform(.2, .8)) / 22
        if abs(x) > .55: L.append((x, 15.85 + .8 * g.random(), g.uniform(4.0, 7.5), g.uniform(.14, .50) * (1.25 if abs(x) > 2 else 1)))
    ch, wk, fl = candles(L, seed, 1.6, z); ch += w0.edge(A([-2.88, 15.52, z], [2.88, 15.52, z]), A(0, -1, 0), seed, .85, .52, 5.0, .28, .10, .9)
    for q in (-1, 1): a, b, c = candles([(q * 5.9, 15.6, 24, .95), (q * 5.62, 15.42, 10, .42)], seed + 3 + q, 1.2, DAIS + 1.88); ch += a; wk.put(b); fl.put(c)
    return [(tri(ch, 2.2, 3.4), '烛'), (wk, '芯'), (fl, '火')]


def links(z0, z1, L=.17, r=.013):
    """一条链子，从 z0 到 z1，一环横一环竖。"""
    m = M(); a = np.linspace(0, 2 * np.pi, 15)[:-1]; e = L * .74; n = int((z1 - z0) / e); X = np.c_[.042 * np.cos(a), 0 * a, (L / 2 - .042) * np.sign(np.sin(a)) * (np.abs(np.sin(a)) > 1e-6) + .042 * np.sin(a)]; A_ = sweep(X, circle(r, 5), up=(0, 1, 0), closed=True); B_ = M().put(A_, k.move((0, 0, 0), rz=math.pi / 2))
    for i in range(n + 1): m.put(B_ if i % 2 else A_, k.move((0, 0, z0 + e * i)))
    return m


def drips(P, r, seed, lo=.05, hi=.22, rr=3.2):
    """接蜡盘边上挂下来的几滴蜡：一串串小坠子。P：盘边的点。"""
    g = rng(seed); return [(np.stack([q + [0, 0, .015], q + A(0, 0, -.35 * l), q + A(0, 0, -.8 * l), q + A(0, 0, -l)]), np.array([.8, .7, .62, .42]) * rr * g.uniform(.6, 1.1), None, None) for q in P for l in [g.uniform(lo, hi)] if g.random() < r]


def chandelier():
    """吊灯：一只小灯罩。八根骨收成一朵焰，腰上一圈蜡烛，烛盘边挂着蜡，底下一圈倒焰和一个坠子，一条链子吊到顶上。原点在灯顶的环上。"""
    sv, wk, fl = M(), M(), M(); ch = []; R = .74; t = np.linspace(0, 1, 22); ring_ = lambda r, z: (lambda a: np.c_[r * np.cos(a), r * np.sin(a), 0 * a + z])(np.linspace(0, 2 * np.pi, 49)[:-1]); g = rng(5); lf = c.leaf(.15, .30, .8, 7)
    for i in range(8):
        a = 2 * math.pi * i / 8; d = A(math.cos(a), math.sin(a), 0); s_ = A(-d[1], d[0], 0); r = np.interp(t, [0, .10, .26, .42, .62, .82, 1], [.05, .40, .70, .74, .46, .20, .06]); sv.put(tube(d * r[:, None] + A(0, 0, 1) * (2.75 * t)[:, None], .026, 7)); sv.put(lf, k.frame(d * .22 + [0, 0, 2.22], s_, -d, unit(A(*(d[:2] * .5), 1))))
        sv.put(tube(curve(A(d * .72 + [0, 0, .92], d * .86 + [0, 0, .72], d * 1.02 + [0, 0, .72], d * 1.03 + [0, 0, .93]), 11), .021, 6)); sv.put(tube(curve(A(d * .74 + [0, 0, 1.16], d * .90 + [0, 0, 1.22], d * .93 + [0, 0, 1.10], d * .87 + [0, 0, 1.06]), 8), .014, 6)); o = d * 1.03
        sv.put(lathe([(.022, -.05), (.045, -.02), (.035, 0), (.10, .035), (.125, .05), (.125, .065), (.05, .055)], 14), k.move(o + [0, 0, .95])); h = g.uniform(.17, .30); a_, _ = w0.candle((o[0], o[1]), 5.2, h, i + 3, 1.0, 1.0); ch += a_ + drips([o + [.118 * math.cos(q), .118 * math.sin(q), 1.005] for q in g.uniform(0, 6.28, 5)], .75, i, rr=1.9); wk.put(tube([o + [0, 0, 1.0 + h], o + [.004, 0, 1.035 + h]], .005, 5)); fl.put(flamelet(.040, .17), k.move(o + [0, 0, 1.015 + h]))
    for z, r, q in ((.72, .72, .042), (1.16, .74, .034), (2.05, .27, .030)): sv.put(sweep(ring_(r, z), circle(q, 8), closed=True)); sv.put(c.beads(ring_(r + q * 1.05, z), .13 if r > .5 else .09, .016, True))
    sv.put(c.lace(ring_(.72, .69), .19, .24, .012, 1, True)); sv.put(c.crest(ring_(.74, 1.18), .19, .17, None, 1, True)); sv.put(lathe([(.0, -.46), (.05, -.38), (.028, -.27), (.045, -.24), (.10, -.12), (.115, -.06), (.06, .02), (.12, .10), (.04, .16)], 16)); sv.put(lathe([(.05, 2.66), (.15, 2.76), (.15, 2.80), (.09, 2.88), (.16, 2.98), (.16, 3.02), (.05, 3.10)], 16)); sv.put(sweep(np.c_[.085 * np.cos(a0 := np.linspace(0, 2 * np.pi, 21)[:-1]), 0 * a0, 3.10 + .085 * np.sin(a0)], circle(.018, 7), up=(0, 1, 0), closed=True))
    L = [(sv, '银'), (tri(ch, 1.1, 1.8), '烛'), (wk, '芯'), (fl, '火')]
    for m, _ in L: m.V = [V - [0, 0, HANG] for V in m.V]                                               # 原点挪到顶上的环，晃起来才对
    return L


def chain(h):
    """吊灯的链子，原点在穹顶上，往下垂 h 米。顶上一只扣盘。"""
    return [(links(-h, -.30).put(lathe([(.03, -.52), (.10, -.46), (.06, -.38), (.16, -.28), (.34, -.14), (.44, -.03), (.44, .06), (.30, .12)], 18)), '银')]


def stand():
    """柱脚前立着的落地烛台，比人高一截：三只脚、一节节的杆、顶上一圈九支蜡烛围着当中一支高的。替掉概念图上那几尊石像。"""
    st, sv, wk, fl = M(), M(), M(), M(); ch = []; g = rng(8); H = 2.75; st.put(lathe([(.74, 0), (.74, .22), (.66, .28), (.60, .34), (.60, .50), (.66, .54), (.66, .62), (.56, .66)], 8, math.pi / 8)); z = .64
    for i in range(3): a = 2 * math.pi * i / 3 - math.pi / 2; d = A(math.cos(a), math.sin(a), 0); sv.put(tube(curve(A(d * .06 + [0, 0, z + .46], d * .16 + [0, 0, z + .30], d * .34 + [0, 0, z + .22], d * .44 + [0, 0, z + .06], d * .52 + [0, 0, z + .05], d * .50 + [0, 0, z + .13]), 20), np.linspace(.050, .022, 20), 8)); sv.put(c.leaf(.17, .30, .7, 7), k.frame(d * .13 + [0, 0, z + .34], A(-d[1], d[0], 0), -d, unit(A(*(d[:2] * .5), 1))))
    knot = lambda r, h, y: [(r, y - h), (r * 1.9, y - h * .5), (r * 2.4, y), (r * 1.9, y + h * .5), (r, y + h)]; sv.put(lathe([(.0, z + .12), (.05, z + .2), (.045, z + .5), *knot(.045, .10, z + .72), (.036, z + 1.2), *knot(.036, .08, z + 1.45), (.030, z + 1.9), (.030, H - .40), (.10, H - .30), (.06, H - .22), (.05, H + .1)], 14)); [sv.put(c.leaf(.13, .26, .6, 7), k.frame(A(.05 * math.cos(a), .05 * math.sin(a), H - .52), A(-math.sin(a), math.cos(a), 0), -A(math.cos(a), math.sin(a), 0), unit(A(.6 * math.cos(a), .6 * math.sin(a), 1)))) for a in np.arange(6) * math.pi / 3]
    ring_ = lambda r, z_: (lambda a: np.c_[r * np.cos(a), r * np.sin(a), 0 * a + z_])(np.linspace(0, 2 * np.pi, 49)[:-1]); sv.put(sweep(ring_(.56, H), rect(.05, .07, .015), closed=True)); sv.put(c.lace(ring_(.56, H - .03), .195, .27, .012, 1, True)); L = [(0, 0, 7.5, .62, H + .16)] + [(.56 * math.cos(a), .56 * math.sin(a), 5.6, g.uniform(.24, .46), H + .09) for a in np.arange(9) * 2 * math.pi / 9]
    for i in range(9): a = 2 * math.pi * i / 9; d = A(math.cos(a), math.sin(a), 0); sv.put(tube(curve(A(d * .05 + [0, 0, H - .26], d * .24 + [0, 0, H - .30], d * .42 + [0, 0, H - .16], d * .55 + [0, 0, H - .02]), 10), .016, 6))
    for i, (x, y, r, h, zz) in enumerate(L): q = r / 100; sv.put(lathe([(.03, -.07), (q * 1.2, -.04), (q * 2.3, -.01), (q * 2.4, .012), (q * 1.0, .008)], 14), k.move((x, y, zz))); a_, _ = w0.candle((x, y), r, h, 40 + i, zz, 1.0); ch += a_ + drips([A(x + q * 2.25 * math.cos(b), y + q * 2.25 * math.sin(b), zz) for b in g.uniform(0, 6.28, 5)], .8, 60 + i, .06, .30, 2.2); wk.put(tube([(x, y, zz + h), (x + .004, y, zz + h + .035)], .006, 5)); f = .19 if i else .24; fl.put(flamelet(f * .23, f), k.move((x, y, zz + h + .015)))
    ch += w0.pool((0, 0), .50, 9, 11, 3.2, 1.0, .66, False, 2); return [(st, '石'), (sv, '银'), (tri(ch, 1.3, 2.2), '烛'), (wk, '芯'), (fl, '火')]


def threads():
    """从圆孔绷下来的银线，一头系在箍上，一头扎进每座塔顶的烛头里，就是这些大蜡烛的芯。每座塔一束，原点在上头系着的地方。"""
    P = {}; g = rng(3)
    for n, (x, y, _, z0, z1, zt, w) in TOWERS.items():
        for q in ((0,) if n == '中' else (-1, 1)):
            e = A(q * x, y + 1.0, zt + 1.1); K = 4 if n == '中' else 2; m = M(); S = [A((RRING - .2) * math.cos(a), YC + (RRING - .2) * math.sin(a), ZRING - .2) for a in [g.uniform(0, 2 * math.pi) if n == '中' else math.atan2(-1.5, q) + g.uniform(-.5, .5) for _ in range(K)]]; o = np.mean(S, 0)
            for a in S: m.put(tube([a - o, e + [0, 0, .3] - o], .031, 6, up=(1, 0, 0)))
            P['引线_' + n + {0: '', -1: '左', 1: '右'}[q]] = ([(m, '丝')], [(np.eye(3), o)])
    return P


def finials():
    """每座塔顶上的烛头：银托盘、一截烧剩的蜡烛，引线从上头扎进来。"""
    sv, ch, wk = M(), [], M()
    for n, (x, y, _, z0, z1, zt, w) in {**TOWERS, '华盖': (0, 14.39, 0, 0, 0, 10.62, 1.25)}.items():                          # 华盖当中那朵山花的尖上也立一支
        s = .55 + .30 * (w - 1.8)
        for q in ((-1, 1) if x else (1,)):
            c = k.move((q * x, y + 1.0, zt - .1), s); sv.put(lathe([(.16, -.2), (.16, .30), (.30, .36), (.18, .46), (.16, .70), (.42, .92), (.86, 1.04), (.92, 1.12), (.84, 1.16), (.3, 1.10)], 20), c); a, b = w0.candle((q * x, y + 1.0), 34 * s, .95 * s, int(x * 10) + q, zt - .1 + 1.08 * s, 1.5); ch += a; wk.put(tube([(q * x, y + 1.0, zt - .1 + 1.98 * s), (q * x, y + 1.0, zt + 2.35 * s)], .035, 6))
    return [(sv, '银'), (tri(ch, 3.0, 4.5), '烛'), (wk, '芯')]


MIST = .22                                                                                             # 台阶前头那层薄雾多浓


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
    x, t = np.meshgrid(np.linspace(-15, 15, 121), np.linspace(0, 1, 19))                                # 台阶前头贴地的一层薄雾：把祭台那一带往后推，人在前头打才清楚。底边和两头都化开
    for i, (y, h) in enumerate(((7.4, 2.3), (8.4, 3.0), (9.3, 3.8))):
        a = k.ss(0, .22, t) * k.ss(0, .75, 1 - t) * k.ss(0, .22, 1 - abs(x) / 15) * (.78 + .30 * noise1(x * .22 + i * 5.1 + t * .8, 21) + .14 * noise1(x * .7 + i * 2.3 - t * 1.7, 22)); f = k.grid(np.stack([x, np.full_like(x, y), t * h], -1)); f.C = [np.clip(a * MIST, 0, 1).ravel()]; m.put(f)
    return [(m, '光柱')]


def move_to(L, o):
    """把几块网格的原点挪到 o，好让它能绕着那里动。"""
    for m, _ in L: m.V = [V - o for V in m.V]
    return L, [(np.eye(3), np.asarray(o, float))]


def parts():
    I = np.eye(3); P = {'落地烛台': (stand(), [(I, A(s * x, y, p.PLAT)) for x, y in STANDS for s in (-1, 1)]), '祭台': (altar(), [ID]), '祭台_针': move_to(needle(), A(0, 16.25, DAIS + ALT['h'] + .24)), '灯座': (lampstand(), [(I, A(s * 5.9, 15.6, DAIS)) for s in (-1, 1)]), '祭台_蜡烛': (table(), [ID]), '塔尖': (finials(), [ID]), '光柱': (shafts(), [ID])}
    P['吊灯'] = (chandelier(), [(I, A(s * x, y, z + HANG)) for x, y, z, _ in LAMPS for s in (-1, 1)])
    for i, (x, y, z, t) in enumerate(LAMPS): P[f'吊灯链_{i + 1}'] = (chain(t - z - HANG), [(I, A(s * x, y, t)) for s in (-1, 1)])
    return P | threads()


if __name__ == '__main__':
    for x, (L, at) in parts().items():
        for m, ma in L: V, Q, T, _ = m.arrays(); print(x, ma, len(V), '×', len(at), V.min(0).round(1), V.max(0).round(1))
