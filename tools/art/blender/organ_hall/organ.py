"""管风琴：当中一座高塔，往两边一层层矮下去；上半截是管子，下半截是祭台后的华盖、两扇门、石墩。蜡在 melt.py。
每组管子都写在 GROUPS 里，改高矮宽窄只改那张表。"""
import math, numpy as np
import plan as p, kit as k
from plan import DAIS
import carve as c
from kit import M, A, unit, rng, sweep, tube, lathe, box, rect, circle, flame, flame_arch, plate, rim, offset, resample, tri2d, curve
ID = (np.eye(3), np.zeros(3)); UP = A(0, 0, 1)
LEDGE = 12.2                                            # 托着管子的那道大檐有多高
# 塔：(x, 正面在哪 y, 管子[(横向, 往前, 半径)], 管脚 z, 管顶 z, 蜡帽尖 z, 塔宽)；x 不为 0 的左右各一座
TOWERS = dict(中=(0, 17.2, [(0, 0, .52), (-.98, .34, .44), (.98, .34, .44)], 13.9, 30.4, 34.6, 3.2), 旁=(6.0, 17.9, [(0, 0, .33), (-.64, .20, .30), (.64, .20, .30)], 13.0, 24.0, 26.7, 2.3), 里=(3.6, 20.9, [(0, 0, .26), (-.50, .14, .24), (.50, .14, .24)], 20.0, 30.0, 31.9, 1.8),
              外=(9.2, 20.1, [(0, 0, .28), (-.54, .16, .26), (.54, .16, .26)], 14.0, 23.6, 25.7, 1.9), 边=(11.7, 19.8, [(0, 0, .26), (-.50, .16, .24), (.50, .16, .24)], 11.7, 18.2, 19.4, 1.8))
CHASE = dict(中=(1, 2), 旁=(1, 0), 里=(2, 0), 外=(2, 0))                              # 哪几根管子上錾花：(当中那根, 两边的)，1 叠焰 2 斜线
# 平排：(x 从, x 到, y, 几根, 管脚 z, 管顶 z)
FLATS = dict(内排=(2.0, 4.72, 18.75, 9, 14.1, 21.6), 外排=(7.32, 8.85, 19.0, 6, 13.3, 19.6), 里小排=(1.8, 2.62, 21.1, 4, 20.0, 26.4), 矮排=(2.45, 4.75, 18.3, 9, 8.9, 11.6))
DOOR = dict(x=3.45, w=1.36, zs=4.1, zt=5.65, y=19.0)
CAN = dict(y=17.5, r=2.35, z=8.4, top=10.5)              # 祭台后头的华盖：半圆的心、半径、檐口、顶


def tower(name, side):
    """一座塔：三根大管，两边各一束小柱，顶上两层檐、檐下挂一圈倒焰，脚下半圆的托收成一朵倒着的焰。"""
    x, y, P, z0, z1, zt, w = TOWERS[name]; x *= side; sv, st, bk = M(), M(), M(); g = rng(len(name) + int(abs(x) * 10)); chase = CHASE.get(name, (0, 0))
    for i, (dx, dy, r) in enumerate(P): sv.put(c.pipe(r, z0 + .25 * dy, z1 - 2.0 * abs(dx) * r, 20 if r > .4 else 14, chase[0 if i == 0 else 1]), k.move((x + dx, y + r + dy, 0)), g.uniform(.93, 1.07))
    for q in (-1, 1):                                                                                  # 两边的立柱：一根粗的带两根细的
        X = x + q * (w / 2 - .02); Y = y + .95; h = z1 - z0 + .55; st.put(c.colonnette(h, .15, 10, 6, False), k.move((X, Y, z0 - .6))); [st.put(tube([(X + a, Y + b, z0 - .6), (X + a, Y + b, z1 - .3)], .065, 8)) for a, b in ((-.18, -.10), (.18, -.10))]
        for z in np.arange(z0 + 2.6, z1 - 1.5, 3.3): st.put(lathe([(.15, -.13), (.22, -.10), (.22, -.05), (.27, 0), (.22, .05), (.22, .10), (.15, .13)], 12, close=True), k.move((X, Y, z)))
    n = 25; a = np.linspace(-math.pi, 0, n); E = lambda o, z: np.c_[x + (w / 2 + o) * np.cos(a), y + 1.0 + (w / 2 - .1 + o) * np.sin(a), 0 * a + z]                                      # 顶上的檐：半圆出挑
    for z, h, o in ((z1 - .05, .22, .02), (z1 + .20, .28, .14)): O = np.vstack([E(o, 0)[:, :2], [[x + w / 2 + o, y + 2.0], [x - w / 2 - o, y + 2.0]]]); st.put(_slab(O, z, z + h))
    st.put(sweep(E(.05, z1 - .16), rect(.10, .16, .03))); sv.put(c.beads(E(.12, z1 - .10), .13, .036)); sv.put(tube(E(.12, z1 - .22), .024, 6)); st.put(c.lace(E(.05, z1 - .24), .30, lambda u: .42 + .85 * abs(2 * u - 1) ** 1.7, .024))                                              # 檐上头整个埋在蜡帽里，不用再立小焰
    bk.put(box((x - w / 2 + .05, y + 1.25, z0 - .8), (x + w / 2 - .05, y + 1.45, z1 + .1))); st.put(box((x - w / 2, y + 1.45, z0 - .8), (x + w / 2, y + 2.6, z1 + .2), .05)); [st.put(c.blind(.84, z0 - .5, z1 - 1.6, z1 - .3, 0, 0, .038), k.frame((x + e * (w / 2 + .01), y + 2.02, 0), A(0, e, 0), A(-e, 0, 0), UP)) for e in (-1, 1)]
    if name in ('中', '旁', '边'):
        rr = w / 2 + .12; h = {'中': 3.4, '旁': 2.6, '边': 1.6}[name]; F = [(.05, -h), (.24, -h * .84), (.20, -h * .74), (rr * .46, -h * .48), (rr * .80, -h * .22), (rr * .96, -h * .10), (rr, -h * .06), (rr, 0), (rr * .92, .04)]; o = A(x, y + 1.0, z0 - .02); st.put(lathe(F, 24), k.move(o)); C = curve(np.c_[A(*F[2:6]), np.zeros(4)], 9)
        for t in np.linspace(-math.pi, 0, 9): sv.put(tube(o + np.c_[(C[:, 0] + .02) * math.cos(t), (C[:, 0] + .02) * math.sin(t), C[:, 1]], .026, 6))
        st.put(c.ball(.20, 12), k.move(o - [0, 0, h + .08])); st.put(c.spike(.22, .5), k.frame(o - [0, 0, h + .2], A(1, 0, 0), A(0, 1, 0), A(0, 0, -1)))
    return sv, st, bk


def _slab(O, z0, z1):
    up = lambda V: np.stack([V[:, 0], V[:, 2], -V[:, 1] + (z0 + z1) / 2], 1); m = M(); m.put(plate(O, th=z1 - z0), up); m.put(sweep(np.c_[O, np.full(len(O), (z0 + z1) / 2)], circle((z1 - z0) * .5, 8), closed=True)); return m


def _sheet(V, T, y=.04): m = M(); m.add(np.c_[V[:, 0], np.full(len(V), y), V[:, 1]], T); return m


def flat(name, side):
    """两座塔之间的一排小管：底下一道座、一道压条，顶上一道梁，梁下挂着镂花的管帘，当中短、两头长。"""
    x0, x1, y, n, z0, z1 = FLATS[name]; sv, st, bk = M(), M(), M(); d = (x1 - x0) / n; g = rng(n + int(x0 * 10)); small = name == '矮排'; P = lambda a, b, yy, z: A([side * a, yy, z], [side * b, yy, z])[::side]
    for i in range(n):
        u = (i + .5) / n; q = abs(2 * u - 1); sv.put(c.pipe(d * .43, z0 + .22 * (1 - q ** 2), z1 - .5 * math.sin(math.pi * u), 12, 0, 0, not small), k.move((side * (x0 + d * (i + .5)), y, 0)), g.uniform(.91, 1.07))
    if not small:
        st.put(box((side * x0, y - d * .55, z0 - .14), (side * x1, y + d * .5, z0 + .04), .03)); zb = z0 + 1.62; sv.put(box((side * x0, y - d * .62, zb - .035), (side * x1, y - d * .46, zb + .035), .02)); sv.put(M().put(c.beads(P(x0, x1, y - d * .66, zb), d, .034)))                       # 管脚的座、横着的压条
        zt = z1 + .30; st.put(box((side * x0, y - .46, zt), (side * x1, y + .1, zt + .22), .04)); sv.put(tube(P(x0, x1, y - .47, zt + .03), .028, 6)); L = lambda u: .55 + 1.35 * abs(2 * u - 1) ** 1.6; st.put(c.lace(P(x0 + .05, x1 - .05, y - .40, zt), .36, L, .026)); st.put(c.lace(P(x0 + .23, x1 - .23, y - .33, zt), .36, lambda u: L(u) * .72, .018))
    bk.put(box((side * x0, y + .40, z0 - .5), (side * x1, y + .55, z1 + .2))); st.put(box((side * (x0 - .1), y + .55, z0 - .6), (side * (x1 + .1), y + 2.0, z1 + .5), .04)); return sv, st, bk


def ledge():
    """托着整排管子的大檐：跟着琴身一凹一凸地走，三层线脚，底下挂一圈倒焰。"""
    st, sv = M(), M(); pts = [(-12.7, 20.6), (-12.6, 19.6), (-11.7, 19.2), (-10.6, 19.4), (-10.0, 19.0), (-8.6, 18.3), (-7.5, 18.1), (-7.1, 17.6), (-6.0, 17.2), (-4.9, 17.6), (-4.5, 18.0), (-2.4, 18.0), (-1.9, 17.4), (-1.2, 16.7), (0, 16.4)]; Q = A(*pts, *[(-x, y) for x, y in pts[-2::-1]]); C = curve(np.c_[Q, 0 * Q[:, 0]], step=.22)
    for z, w, h, o in ((LEDGE - .95, .7, .34, .0), (LEDGE - .55, .9, .40, -.16), (LEDGE - .12, 1.1, .34, -.32)): st.put(sweep(C + [0, o + .45, z], rect(w, h, .08)))
    sv.put(tube(C + [0, -.42, LEDGE - .32], .05, 6)); sv.put(c.beads(C + [0, -.20, LEDGE - .77], .24, .055)); st.put(c.lace(C + [0, .14, LEDGE - 1.10], .44, .55, .028)); O = np.vstack([Q + [0, .2], [[12.7, 22.6], [-12.7, 22.6]]]); st.put(_slab(O, LEDGE - .25, LEDGE)); return st, sv


def gables():
    """华盖檐上的一圈焰形山花，当中那朵最高：[(朝哪边, 宽, 高, 脚在多高)]。"""
    return [(math.pi + math.pi * (i + .5) / 7, *((1.26, 1.85), (1.04, 1.42), (.98, 1.16), (.92, .95))[abs(i - 3)], CAN['z'] + .42) for i in range(7)]


Z0, ZT = DAIS, LEDGE - 1.0


def door_leaf(e):
    """一扇门。原点在合页脚下，往门缝那边长（e=1 往 -x，门在右；e=-1 往 +x）：一条条竖板、一圈边框、一串叠焰、两道焰头合页、门环。"""
    w, zs, zt = DOOR['w'], DOOR['zs'] - Z0, DOOR['zt'] - Z0; dr, sv = M(), M(); F = flame_arch(w - .04, 0, zs, zt - .02, 16); R = F[1:18]; R = R[R[:, 0] > .012]; O = np.vstack([[[.012, 0]], R, [[.012, float(np.interp(-.012, -R[::-1, 0][::-1], R[:, 1]))]]]); hinge = w / 2 - .02
    loc = lambda V: np.c_[(hinge - V[:, 0]) * -e, V[:, 1], V[:, 2]]; put = lambda m, X, c_=1.0: m.put(X, loc, c_); cut = lambda x: float(np.interp(x, R[::-1, 0], R[::-1, 1])) if x < R[0, 0] else zs
    put(dr, plate(resample(O, .16), th=.07)); xs = np.linspace(.012, w / 2 - .02, 6)
    for x in xs[1:-1]: put(dr, box((x - .008, -.045, .02), (x + .008, -.030, cut(x) - .06)), .35)                                                      # 板缝
    I = offset(O, -.055); put(dr, rim(resample(I, .12), .034, -.045, 7)); cx = (.012 + w / 2 - .02) / 2; put(dr, c.stack(.30, .62, 2.55, 2, .016, -.05, cx))
    for z in (.50, 2.72): put(sv, box((cx - .24, -.062, z - .035), (w / 2 - .02, -.040, z + .035), .008)); put(sv, M().put(c.spike(.12, .26), k.frame((cx - .22, -.05, z), A(0, 0, 1), A(0, 1, 0), A(-1, 0, 0)))); [put(sv, M().put(c.ball(.018, 6), k.move((x, -.066, z)))) for x in np.linspace(cx - .18, w / 2 - .06, 4)]
    a = np.linspace(0, 2 * np.pi, 19)[:-1]; put(sv, sweep(np.c_[.085 + .062 * np.cos(a), 0 * a - .085, 1.42 + .075 * np.sin(a)], circle(.011, 6), up=(0, -1, 0), closed=True)); put(sv, M().put(lathe([(.045, 0), (.045, .012), (.022, .03), (.0, .034)], 10), k.frame((.085, -.036, 1.50), A(1, 0, 0), A(0, 0, 1), A(0, -1, 0)))); return [(dr, '门'), (sv, '银')]


def doors():
    """两扇门的门套：三道往里收的焰尖拱、两旁的小柱、拱上爬着的焰叶、门头一朵大焰。"""
    st, sv, ni = M(), M(), M(); Y = DOOR['y']; dw, dx, zs, zt = DOOR['w'], DOOR['x'], DOOR['zs'], DOOR['zt']; H = [flame_arch(dw, Z0 - .1, zs, zt, 14, q * dx) for q in (-1, 1)]; O = A([2.05, Z0 - .1], [4.75, Z0 - .1], [4.75, 8.75], [2.05, 8.75])
    for h, q in zip(H, (-1, 1)): st.put(plate(resample((O * [q, 1])[::q], .5), [resample(h, .2)], .4, .25, 20), k.move((0, Y, 0)))                                    # 左右各一片，当中让给壁龛
    for h, q in zip(H, (-1, 1)):
        for d, r, yy in ((.0, .06, -.22), (.13, .075, -.26), (.40, .085, -.25)): st.put(rim(resample(flame_arch(dw + 2 * d, Z0 - .1, zs, zt + 1.9 * d, 18, q * dx), .16), r, Y + yy, 9))
        for d, r, yy in ((.07, .022, -.29), (.27, .026, -.27), (.50, .024, -.25)): sv.put(rim(resample(flame_arch(dw + 2 * d, Z0 - .1, zs, zt + 1.9 * d, 18, q * dx), .16), r, Y + yy, 6))
        for e in (-1, 1): st.put(c.colonnette(zs - Z0 + .05, .062, 10, 6), k.move((q * dx + e * (dw / 2 + .265), Y - .30, Z0)))
        F = flame_arch(dw + .98, Z0, zs, zt + .93, 18, q * dx); C = np.c_[F[2:, 0], 0 * F[2:, 0], F[2:, 1]]; m = len(C) // 2
        for seg, s_ in ((C[:m], 1), (C[m + 1:][::-1], -1)):                                              # 拱背上一片片往上爬的焰叶
            Q, T, _ = c.spots(seg, .34)
            for o_, t in zip(Q, T): nrm = A(t[2], 0, -t[0]) * s_; ax = unit(nrm * .55 + t * .85); st.put(c.leaf(.17, .34, .9, 7), k.frame(o_ + [0, Y - .27, 0], A(0, 1, 0) * s_, unit(np.cross(ax, A(0, 1, 0))) * 1.0 if s_ > 0 else -unit(np.cross(ax, A(0, 1, 0))), ax))
        top = zt + .93; st.put(rim(resample(flame(.72, 1.7, 16, (q * dx, top - .06)), .11), .052, Y - .25, 8)); sv.put(rim(resample(flame(.46, 1.12, 13, (q * dx, top + .10)), .10), .022, Y - .25, 6)); st.put(c.spike(.20, .56), k.move((q * dx, Y - .25, top + .30))); sv.put(c.ball(.055, 9), k.move((q * dx, Y - .27, top - .06)))
        st.put(sweep([(q * 2.3, Y - .35, 8.55), (q * 4.85, Y - .35, 8.55)], rect(.7, .34, .07))); sv.put(tube([(q * 2.3, Y - .72, 8.42), (q * 4.85, Y - .72, 8.42)], .04, 6)); B = A([2.35 * q, Y - .60, 8.36], [4.80 * q, Y - .60, 8.36])[::q]; st.put(c.lace(B, .30, .34, .018))
        for x in (2.52, 4.62): st.put(tube([(q * x, Y - .22, Z0), (q * x, Y - .22, 8.36)], .07, 8))
    return [(st, '架'), (sv, '银')]


def piers():
    """托着旁塔的石墩：正面一道长焰龛，棱上一对小柱。再往外是一段墙，两道长焰龛。"""
    st, sv, ni, dk = M(), M(), M(), M()
    for q in (-1, 1):
        x = q * 5.75; w = .92; f = flame_arch(.80, 2.6, 6.7, 8.1, 16, x); st.put(plate(resample(A([x - w, Z0], [x + w, Z0], [x + w, ZT], [x - w, ZT]), .4), [resample(f, .18)], .25, .16, 20), k.move((0, 17.45, 0))); st.put(rim(resample(f, .18), .055, 17.31, 8)); sv.put(rim(resample(flame_arch(1.04, 2.48, 6.7, 8.45, 16, x), .2), .026, 17.31, 6)); V, T = tri2d(resample(f, .2), area=.02, minang=20); ni.add(np.c_[V[:, 0], np.full(len(V), 17.72), V[:, 1]], T); st.put(c.stack(.46, 2.75, 7.55, 5, .024, 17.66, x))
        st.put(rim(resample(flame(.62, 1.05, 14, (x, 1.42)), .1), .035, 17.31, 7)); st.put(c.spike(.20, .46), k.move((x, 17.31, 1.60)))                                             # 龛脚下一朵
        for e in (-1, 1): st.put(box((x + e * w - .04, 17.35, Z0), (x + e * w + .04, 19.4, ZT), .02)); st.put(c.colonnette(8.72 - Z0 - .5, .11, 10, 6), k.move((x + e * (w - .02), 17.27, Z0 + .5))); st.put(c.colonnette(ZT - 9.0, .09, 10, 6, False), k.move((x + e * (w - .02), 17.27, 9.0)))
        st.put(box((x - w - .22, 17.02, Z0), (x + w + .22, 19.4, Z0 + .36), .05)); st.put(box((x - w - .15, 17.09, Z0 + .34), (x + w + .15, 19.4, Z0 + .55), .06)); st.put(box((x - w - .16, 17.10, 8.7), (x + w + .16, 19.4, 9.02), .06)); B = A([x - w - .1, 17.12, 8.70], [x + w + .1, 17.12, 8.70]); st.put(c.lace(B, .26, .32, .017)); sv.put(c.beads(B + [0, -.03, .16], .15, .030)); st.put(c.crest(B + [0, .04, .32], .26, .34))
        dk.put(k.grid(np.stack([A([q * 6.6, 20.9, Z0], [q * 8.5, 20.9, Z0]), A([q * 6.6, 20.9, ZT], [q * 8.5, 20.9, ZT])])))                                             # 琴身下头一条暗的过道
        a, b = 8.3, 12.35; fs = [flame_arch(.95, 2.7, 7.4, 9.2, 16, q * u) for u in (9.35, 11.1)]; O2 = A([a, Z0], [b, Z0], [b, ZT], [a, ZT]) * [q, 1]; O2 = O2 if q > 0 else O2[::-1]; st.put(plate(resample(O2, .5), [resample(f, .2) for f in fs], .3, .25, 20), k.move((0, 18.9, 0)))
        for f, u in zip(fs, (9.35, 11.1)): st.put(rim(resample(f, .2), .065, 18.72, 8)); V, T = tri2d(resample(f, .25), area=.03, minang=20); ni.add(np.c_[V[:, 0], np.full(len(V), 19.18), V[:, 1]], T); st.put(c.stack(.52, 2.9, 8.5, 5, .026, 19.10, q * u))
        for u in (a, 10.2, b): st.put(c.colonnette(ZT - Z0, .14, 10, 6), k.move((q * u, 18.70, Z0)))
        st.put(box((q * a, 18.95, Z0), (q * (a + .25), 21.0, ZT))); st.put(box((q * (b - .15), 18.95, Z0), (q * b, 23, ZT))); st.put(box((q * (a - .1), 18.55, Z0), (q * (b + .1), 19.0, Z0 + .5), .06))
    return [(st, '架'), (sv, '银'), (ni, '龛'), (dk, '暗')]


def canopy():
    """华盖：祭台上头的一只灯罩。两束细柱托着半圆的檐，檐下一圈倒焰，檐上一圈焰形山花；底下看上去是一把撑开的骨。"""
    st, sv, ni = M(), M(), M(); cn = CAN; a = np.linspace(-math.pi, 0, 49); E = lambda r, z: np.c_[r * np.cos(a), cn['y'] + r * np.sin(a), 0 * a + z]
    for q in (-1, 1):
        for u, y, r in ((2.28, cn['y'] - .05, .15), (2.02, cn['y'] - .28, .085), (2.50, cn['y'] + .30, .085)): st.put(c.colonnette(cn['z'] - Z0 - .5, r, 12, 8), k.move((q * u, y, Z0 + .5)))
        st.put(lathe([(.46, 0), (.46, .22), (.38, .30), (.36, .42), (.24, .52)], 8, math.pi / 8), k.move((q * 2.26, cn['y'], Z0))); st.put(box((q * 2.05, cn['y'] + .1, Z0), (q * 2.45, 19.2, cn['z'])))
    for r, z, h, w in ((cn['r'] - .02, cn['z'] + .08, .22, .34), (cn['r'] + .14, cn['z'] + .34, .26, .40)): st.put(sweep(E(r, z), rect(w, h, .05)))
    sv.put(c.beads(E(cn['r'] + .20, cn['z'] + .16), .15, .036)); st.put(c.lace(E(cn['r'] + .06, cn['z'] - .02), .37, lambda u: .62 + .30 * abs(2 * u - 1), .026)); O = np.vstack([E(cn['r'] + .1, 0)[:, :2], E(cn['r'] - .32, 0)[::-1, :2]]); st.put(_slab(O, cn['z'] + .1, cn['z'] + .45))
    o_, n = A(0, 18.6, cn['z'] + .55), 8                                                                # 底下：八根骨从壁龛顶上撑开，搭到檐上，骨间绷着纸
    t = np.linspace(0, 1, 13); R_ = lambda th: np.stack([(1 - t) * o_[i] + t * v_ for i, v_ in enumerate(((cn['r'] - .2) * math.cos(th), cn['y'] + (cn['r'] - .2) * math.sin(th), cn['z'] + .02))], 1) + A(0, 0, 1) * (.42 * np.sin(np.pi * t ** .8))[:, None]
    W = np.stack([R_(th) for th in np.linspace(-math.pi, 0, 43)], 1); ni.put(k.grid(W + [0, 0, .05])); [st.put(tube(R_(th), .055, 8)) for th in np.linspace(-math.pi, 0, n)]; [sv.put(tube(R_(th) - [0, 0, .06], .016, 5)) for th in np.linspace(-math.pi, 0, n)]
    top = lambda b: A(2.05 * math.cos(b), 18.1 + 1.75 * math.sin(b), cn['z'] + .5); lip = np.linspace(A((cn['r'] - .2), cn['y'], cn['z'] + .02), top(0), 5)[:-1]; E_ = np.vstack([lip, [top(b) for b in np.linspace(0, math.pi, 43)], lip[::-1] * [-1, 1, 1]])      # 往后半圈也撑到壁龛的墙头上，把龛顶封住
    B_ = lambda e: (1 - t)[:, None] * o_ + t[:, None] * e + A(0, 0, 1) * (.42 * np.sin(np.pi * t ** .8))[:, None]; ni.put(k.grid(np.stack([B_(e) for e in E_], 1) + [0, 0, .05])); st.put(tube(np.array([top(b) * [.985, 1, 1] - [0, .04 * math.sin(b), -.02] for b in np.linspace(0, math.pi, 43)]), .062, 8))      # 墙头一圈圆线脚，压住接缝
    for b in np.linspace(0, math.pi, 8): R = B_(top(b)) - A(0, 0, 1) * (.26 * k.ss(.72, 1, t))[:, None]; st.put(tube(R, .050, 8)); sv.put(tube(R - [0, 0, .055], .015, 5))                                                      # 每根小柱顶上接一根
    st.put(c.spike(.34, .8), k.frame(A(0, 17.75, cn['z'] + .72), A(1, 0, 0), A(0, 1, 0), A(0, 0, -1))); sv.put(c.ball(.10, 10), k.move((0, 17.75, cn['z'] + .70)))
    for a_, w, h, z in gables():                                                                       # 檐上一圈焰形山花：灯罩的骨，里头糊着纸
        o, t_ = A(math.cos(a_), math.sin(a_), 0), A(-math.sin(a_), math.cos(a_), 0); F = k.frame(A(0, cn['y'], z) + o * (cn['r'] + .06), t_, -o, unit(A(0, 0, 1) - .16 * o)); f = flame(w, h, 20); st.put(rim(resample(f, .10), .07, 0, 9), F); sv.put(rim(resample(flame(w - .34, h - .42, 18, (0, .12)), .10), .024, -.03, 6), F); V, T = tri2d(resample(flame(w - .04, h - .06, 18, (0, .02)), .12), area=.01, minang=20); ni.put(_sheet(V, T), F); st.put(c.spike(w * .26, h * .46), lambda V, F=F, h=h: F(V + [0, 0, h * .20]))
    ch = np.linspace(0, 1, 15); r_ = (cn['r'] - .05) * (1 - ch) ** 1.35 + .30; z_ = cn['z'] + .45 + 2.1 * ch ** .8; ni.put(k.grid(np.stack([np.c_[r * np.cos(a), cn['y'] + r * np.sin(a), 0 * a + zz] for r, zz in zip(r_, z_)])))                       # 后头收上去的罩顶
    for i in range(8): e = -math.pi + math.pi * i / 7; st.put(tube(np.c_[r_ * math.cos(e), cn['y'] + r_ * math.sin(e), z_], .055, 7))
    b = np.linspace(0, math.pi, 85); ni.put(k.grid(np.stack([np.c_[2.05 * np.cos(b), 18.1 + 1.75 * np.sin(b), 0 * b + z] for z in np.linspace(Z0, cn['z'] + .5, 34)]))); at_ = lambda th, e=0.0: A((2.05 - e) * math.cos(th), 18.1 + (1.75 - e) * math.sin(th), 0)          # 壁龛
    for i in range(8): st.put(c.colonnette(cn['z'] - Z0 + .2, .066, 10, 6), k.move(at_(math.pi * i / 7, .09) + [0, 0, Z0]))
    for i in range(7): th = math.pi * (i + .5) / 7; T_ = unit(A(-2.05 * math.sin(th), 1.75 * math.cos(th), 0)); nrm = unit(np.cross(A(0, 0, 1), T_)); nrm = nrm if nrm @ (at_(th) - A(0, 18.1, 0)) > 0 else -nrm; F = k.frame(at_(th, .05), np.cross(nrm, A(0, 0, 1)), nrm, A(0, 0, 1)); st.put(c.blind(.60, 3.05, 6.7, 8.0, 0, 0, .034), F); st.put(rim(resample(flame(.46, 1.1, 13, (0, 1.72)), .1), .022, 0, 6), F)
    return [(st, '架'), (sv, '银'), (ni, '龛')]


def back():
    """琴身后头整块垫实，免得从缝里看穿。"""
    st, bk = M(), M(); bk.put(box((-12.2, 21.2, Z0), (12.2, 21.4, LEDGE + 1.2))); bk.put(box((-8.4, 21.3, LEDGE), (8.4, 21.5, 19.0))); st.put(box((-2.0, 18.6, LEDGE), (2.0, 21.2, 30.0), .1)); [st.put(c.blind(1.05, LEDGE + .3, 27.6, 29.4, 0, 0, .045), k.frame((e * 2.01, y, 0), A(0, e, 0), A(-e, 0, 0), UP)) for e in (-1, 1) for y in (19.25, 20.55)]; st.put(box((-5.0, 21.4, 12), (5.0, 22.6, 24.0), .1)); st.put(box((-10.3, 21.2, 12), (10.3, 22.4, 17.0), .1)); return [(st, '架'), (bk, '管后')]


def parts():
    P = {}; at = [ID]; acc = lambda L: [(m, n) for m, n in zip(L, ('管', '架', '管后')) if m.V]
    for n in TOWERS:
        for s, t in ((-1, '左'), (1, '右')) if TOWERS[n][0] else ((1, ''),): P[f'琴_{n}塔{t}'] = (acc(tower(n, s)), at)
    for n in FLATS:
        for s, t in ((-1, '左'), (1, '右')): P[f'琴_{n}{t}'] = (acc(flat(n, s)), at)
    a, b = ledge(); P['琴_大檐'] = ([(a, '架'), (b, '银')], at)
    for n, f in (('门套', doors), ('石墩', piers), ('华盖', canopy), ('垫背', back)): P['琴_' + n] = (f(), at)
    for e, t in ((1, '右开'), (-1, '左开')): P['琴_门扇_' + t] = (door_leaf(e), [(np.eye(3), A(q * DOOR['x'] + e * (DOOR['w'] / 2 - .02), DOOR['y'] + .26, Z0)) for q in (-1, 1)])
    return P


if __name__ == '__main__':
    n = 0
    for x, (L, at) in parts().items():
        for m, ma in L: V, Q, T, _ = m.arrays(); q = (len(Q) * 2 + len(T)) * len(at); n += q; print(x, ma, q, V.min(0).round(1), V.max(0).round(1))
    print('共', n, '三角')
