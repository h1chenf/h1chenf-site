"""管风琴：当中一座高塔，往两边一层层矮下去；上半截是管子，下半截是祭台后的华盖、两扇门、石墩。蜡在 melt.py。
每组管子都写在 GROUPS 里，改高矮宽窄只改那张表。"""
import math, numpy as np
import plan as p, kit as k
from plan import DAIS
from kit import M, A, unit, rng, sweep, tube, lathe, box, rect, circle, flame, flame_arch, plate, rim, offset, resample, tri2d
ID = (np.eye(3), np.zeros(3))
LEDGE = 12.2                                            # 托着管子的那道大檐有多高
# 塔：(x, 正面在哪 y, 管子[(横向, 往前, 半径)], 管脚 z, 管顶 z, 蜡帽尖 z, 塔宽)；x 不为 0 的左右各一座
TOWERS = dict(中=(0, 17.2, [(0, 0, .52), (-.98, .34, .44), (.98, .34, .44)], 13.9, 30.4, 34.6, 3.2), 旁=(6.0, 17.9, [(0, 0, .33), (-.64, .20, .30), (.64, .20, .30)], 13.0, 24.0, 26.7, 2.3), 里=(3.6, 20.9, [(0, 0, .26), (-.50, .14, .24), (.50, .14, .24)], 20.0, 30.0, 31.9, 1.8),
              外=(9.2, 20.1, [(0, 0, .28), (-.54, .16, .26), (.54, .16, .26)], 14.0, 23.6, 25.7, 1.9), 边=(11.7, 19.8, [(0, 0, .26), (-.50, .16, .24), (.50, .16, .24)], 11.7, 18.2, 19.4, 1.8))
# 平排：(x 从, x 到, y, 几根, 管脚 z, 管顶 z)
FLATS = dict(内排=(2.0, 4.72, 18.75, 9, 14.1, 21.6), 外排=(7.32, 8.85, 19.0, 6, 13.3, 19.6), 里小排=(1.8, 2.62, 21.1, 4, 20.0, 26.4), 矮排=(2.45, 4.75, 18.3, 9, 8.9, 11.6))
DOOR = dict(x=3.45, w=1.36, zs=4.1, zt=5.65, y=19.0)
CAN = dict(y=17.5, r=2.35, z=8.4, top=10.5)              # 祭台后头的华盖：半圆的心、半径、檐口、顶


def pipe(r, z0, z1, n=16, mouth=True):
    """一根音管：尖脚、开口、直身、敞口。正面朝 -y。返回 (银, 黑口)。"""
    f = max(r * 3.0, .55); s, d = M(), M(); zm = z0 + f; cut = r * 1.15; s.put(lathe([(r * .20, z0), (r * .97, zm - .02), (r, zm), (r, z1 - r * .3), (r * 1.05, z1 - r * .22), (r * 1.05, z1 - r * .05), (r * .97, z1), (r * .90, z1 - .01), (r * .86, z1 - r * .8)], n, math.pi / n)); d.put(lathe([(0, z1 - r * .7), (r * .88, z1 - r * .7)], n))
    if mouth:
        w = r * .80; y = -r * 1.0; d.put(box((-w, y - r * .10, zm + .02), (w, y + r * .30, zm + cut * .42)))                                                                          # 开口：一道黑缝
        up = A([-w, zm + cut * .42], [w, zm + cut * .42], [w * .55, zm + cut * 1.5], [0, zm + cut * 2.1], [-w * .55, zm + cut * 1.5]); s.put(plate(up, th=r * .10), k.move((0, y - r * .06, 0))); lo = A([-w, zm + .02], [-w * .45, zm - f * .42], [0, zm - f * .62], [w * .45, zm - f * .42], [w, zm + .02]); s.put(plate(lo, th=r * .10), k.move((0, y * .93, 0), rx=-.10) if 0 else k.move((0, y - r * .02, 0)))          # 上唇、下唇
    return s, d


def tower(name, side):
    x, y, P, z0, z1, zt, w = TOWERS[name]; x *= side; sv, dk, st, bk = M(), M(), M(), M(); g = rng(len(name) + int(abs(x) * 10))
    for dx, dy, r in P: a, b = pipe(r, z0 + .25 * dy, z1 - 2.0 * abs(dx) * r, 18); c = g.uniform(.92, 1.08); sv.put(a, k.move((x + dx, y + r + dy, 0)), c); dk.put(b, k.move((x + dx, y + r + dy, 0)))
    for q in (-1, 1):                                                                                  # 两边的立柱：一根粗的带两根细的
        X = x + q * (w / 2 - .02); Y = y + .95; st.put(tube([(X, Y, z0 - .6), (X, Y, z1 + .3)], .17, 10)); [st.put(tube([(X + a, Y + b, z0 - .6), (X + a, Y + b, z1 + .3)], .075, 8)) for a, b in ((-.17, -.10), (.17, -.10))]
        for z in (z0 + (z1 - z0) * .36, z0 + (z1 - z0) * .70): st.put(lathe([(.17, -.10), (.26, -.05), (.26, .04), (.17, .10)], 12), k.move((X, Y, z)))
    n = 9; a = np.linspace(-math.pi, 0, n); C = np.c_[x + w / 2 * np.cos(a), y + 1.0 + (w / 2 - .1) * np.sin(a)]                                      # 顶上的檐：半圆出挑
    for z, h, o in ((z1 - .05, .22, .02), (z1 + .20, .28, .14)): O = np.vstack([np.c_[x + (w / 2 + o) * np.cos(a), y + 1.0 + (w / 2 - .1 + o) * np.sin(a)], [[x + w / 2 + o, y + 2.0], [x - w / 2 - o, y + 2.0]]]); st.put(_slab(O, z, z + h))
    bk.put(box((x - w / 2 + .05, y + 1.25, z0 - .8), (x + w / 2 - .05, y + 1.45, z1 + .1))); st.put(box((x - w / 2, y + 1.45, z0 - .8), (x + w / 2, y + 2.6, z1 + .2), .05))
    # 塔脚：半圆的托，底下收成一朵倒着的焰
    if name in ('中', '旁', '边'): rr = w / 2 + .12; h = {'中': 3.4, '旁': 2.6, '边': 1.6}[name]; st.put(M().put(lathe([(.05, -h), (.24, -h * .84), (.20, -h * .74), (rr * .46, -h * .48), (rr * .80, -h * .22), (rr * .96, -h * .10), (rr, -h * .06), (rr, 0), (rr * .92, .04)], 20), k.move((x, y + 1.0, z0 - .02))))
    return sv, dk, st, bk


def _slab(O, z0, z1):
    up = lambda V: np.stack([V[:, 0], V[:, 2], -V[:, 1] + (z0 + z1) / 2], 1); m = M(); m.put(plate(O, th=z1 - z0), up); m.put(sweep(np.c_[O, np.full(len(O), (z0 + z1) / 2)], circle((z1 - z0) * .5, 8), closed=True)); return m


def _sheet(V, T, y=.04): m = M(); m.add(np.c_[V[:, 0], np.full(len(V), y), V[:, 1]], T); return m


def flat(name, side):
    x0, x1, y, n, z0, z1 = FLATS[name]; sv, dk, st, bk = M(), M(), M(), M(); d = (x1 - x0) / n; g = rng(n + int(x0 * 10)); small = name == '矮排'
    for i in range(n):
        u = (i + .5) / n; x = side * (x0 + d * (i + .5)); q = abs(2 * u - 1); a, b = pipe(d * .43, z0 + .22 * (1 - q ** 2), z1 - .5 * math.sin(math.pi * u), 12, not small); sv.put(a, k.move((x, y, 0)), g.uniform(.90, 1.08)); dk.put(b, k.move((x, y, 0)))
    if not small: st.put(box((side * x0, y - d * .55, z0 + .95 if 0 else z0 - .14), (side * x1, y + d * .5, z0 + .04), .03)); dk.put(box((side * x0, y - d * .52, z0 + 1.30), (side * x1, y - d * .40, z0 + 1.38)))      # 管脚的座、横着的压条
    bk.put(box((side * x0, y + .40, z0 - .5), (side * x1, y + .55, z1 + .2))); st.put(box((side * (x0 - .1), y + .55, z0 - .6), (side * (x1 + .1), y + 2.0, z1 + .5), .04)); return sv, dk, st, bk


def ledge():
    """托着整排管子的大檐：跟着琴身一凹一凸地走，三层线脚。"""
    st, sv = M(), M(); pts = [(-12.7, 20.6), (-12.6, 19.6), (-11.7, 19.2), (-10.6, 19.4), (-10.0, 19.0), (-8.6, 18.3), (-7.5, 18.1), (-7.1, 17.6), (-6.0, 17.2), (-4.9, 17.6), (-4.5, 18.0), (-2.4, 18.0), (-1.9, 17.4), (-1.2, 16.7), (0, 16.4)]; Q = A(*pts, *[(-x, y) for x, y in pts[-2::-1]])
    from kit import curve
    C = curve(np.c_[Q, 0 * Q[:, 0]], step=.25)
    for z, w, h, o in ((LEDGE - .95, .7, .34, .0), (LEDGE - .55, .9, .40, -.16), (LEDGE - .12, 1.1, .34, -.32)): st.put(sweep(C + [0, o + .45, z], rect(w, h, .08)))
    sv.put(tube(C + [0, -.42, LEDGE - .32], .05, 6)); O = np.vstack([Q + [0, .2], [[12.7, 22.6], [-12.7, 22.6]]]); st.put(_slab(O, LEDGE - .25, LEDGE)); return st, sv


def gables():
    """华盖檐上的一圈焰形山花，当中那朵最高：[(朝哪边, 宽, 高, 脚在多高)]。"""
    return [(math.pi + math.pi * (i + .5) / 7, *((1.26, 1.85), (1.04, 1.42), (.98, 1.16), (.92, .95))[abs(i - 3)], CAN['z'] + .42) for i in range(7)]


def lower():
    """下半截：石墩、门、暗处、华盖、壁龛。"""
    st, sv, dr, dk, ni, bk = (M() for _ in range(6)); Z0 = DAIS; ZT = LEDGE - 1.0; Y = DOOR['y']; dw, dx = DOOR['w'], DOOR['x']
    H = [flame_arch(dw, Z0 - .1, DOOR['zs'], DOOR['zt'], 12, q * dx) for q in (-1, 1)]; O = A([-4.75, Z0 - .1], [4.75, Z0 - .1], [4.75, 8.75], [-4.75, 8.75]); c = CAN; nich = A([-2.05, Z0 - .08], [2.05, Z0 - .08], [2.05, 8.3], [-2.05, 8.3]); st.put(plate(resample(O, .7), [resample(h, .3) for h in H] + [resample(nich, .5)], .4, 1.0), k.move((0, Y, 0)))
    for h, q in zip(H, (-1, 1)):                                                                       # 门：三层往里收的门套、两扇门
        for d, r, yy in ((.0, .07, -.24), (.17, .10, -.28), (.36, .07, -.24)): (st if r > .08 else sv).put(rim(resample(flame_arch(dw + 2 * d, Z0 - .1, DOOR['zs'], DOOR['zt'] + 1.9 * d, 14, q * dx), .25), r, Y + yy, 8))
        V, T = tri2d(resample(h, .4)); dr.add(np.c_[V[:, 0], np.full(len(V), Y + .34), V[:, 1]], T); dr.put(box((q * dx - .05, Y + .22, Z0), (q * dx + .05, Y + .34, 5.0), .02))
        for e in (-1, 1): f = flame_arch(.44, Z0 + .5, 3.5, 4.5, 8, q * dx + e * .32); dr.put(rim(resample(f, .2), .03, Y + .31, 6)); sv.put(lathe([(.03, -.02), (.06, 0), (.03, .02)], 8), k.move((q * dx + e * .10, Y + .24, 2.3)))
        f = flame(.78, 1.9, 14, (q * dx, 6.05)); st.put(rim(resample(f, .2), .06, Y - .24, 7)); sv.put(rim(resample(flame(.44, 1.1, 10, (q * dx, 6.25)), .15), .03, Y - .22, 6))                                        # 门头上一朵焰
        st.put(sweep([(q * 2.3, Y - .35, 8.55), (q * 4.85, Y - .35, 8.55)], rect(.7, .34, .07))); sv.put(tube([(q * 2.3, Y - .72, 8.42), (q * 4.85, Y - .72, 8.42)], .05, 6))
        # 石墩：托着旁塔，正面一道长焰龛
        x = q * 5.75; w = .92; f = flame_arch(.72, 2.6, 6.7, 8.1, 12, x); st.put(plate(resample(A([x - w, Z0], [x + w, Z0], [x + w, ZT], [x - w, ZT]), .5), [resample(f, .25)], .25, .8), k.move((0, 17.45, 0))); st.put(rim(resample(f, .25), .06, 17.31, 7)); sv.put(rim(resample(offset(f, .15), .3), .03, 17.31, 6)); V, T = tri2d(f); ni.add(np.c_[V[:, 0], np.full(len(V), 17.75), V[:, 1]], T)
        for e in (-1, 1): st.put(box((x + e * w - .04, 17.35, Z0), (x + e * w + .04, 19.4, ZT), .02)); st.put(tube([(x + e * (w - .02), 17.34, Z0), (x + e * (w - .02), 17.34, ZT)], .13, 10))
        st.put(box((x - w - .18, 17.1, Z0), (x + w + .18, 19.4, Z0 + .55), .06)); st.put(box((x - w - .12, 17.16, 8.7), (x + w + .12, 19.4, 9.05), .07))
        # 暗处：琴身下头一条过道
        dk.put(k.grid(np.stack([A([q * 6.6, 20.9, Z0], [q * 8.5, 20.9, Z0]), A([q * 6.6, 20.9, ZT], [q * 8.5, 20.9, ZT])])))
        # 外侧的墙：两道长焰龛
        a, b = 8.3, 12.35; fs = [flame_arch(.9, 2.7, 7.4, 9.2, 12, q * u) for u in (9.35, 11.1)]; O2 = A([a, Z0], [b, Z0], [b, ZT], [a, ZT]) * [q, 1]; O2 = O2 if q > 0 else O2[::-1]; st.put(plate(resample(O2, .7), [resample(f, .3) for f in fs], .3, 1.0), k.move((0, 18.9, 0)))
        for f in fs: st.put(rim(resample(f, .3), .07, 18.72, 7)); V, T = tri2d(f); ni.add(np.c_[V[:, 0], np.full(len(V), 19.2), V[:, 1]], T)
        for u in (a, 10.2, b): st.put(tube([(q * u, 18.72, Z0), (q * u, 18.72, ZT)], .16, 10))
        st.put(box((q * a, 18.95, Z0), (q * (a + .25), 21.0, ZT))); st.put(box((q * (b - .15), 18.95, Z0), (q * b, 23, ZT)))
    # 华盖：两束细柱托着半圆的檐，里头一圈壁龛
    a = np.linspace(-math.pi, 0, 25); E = lambda r, z: np.c_[r * np.cos(a), c['y'] + r * np.sin(a), 0 * a + z]
    for q in (-1, 1):
        for u, y, r in ((2.28, c['y'] - .05, .17), (2.02, c['y'] - .28, .10), (2.50, c['y'] + .30, .10)): st.put(tube([(q * u, y, Z0 + .5), (q * u, y, c['z'])], r, 10))
        st.put(lathe([(.42, 0), (.42, .30), (.34, .40), (.34, .50), (.22, .58)], 8, math.pi / 8), k.move((q * 2.26, c['y'], Z0))); sv.put(lathe([(.18, -.3), (.30, -.24), (.26, -.12), (.40, 0)], 12), k.move((q * 2.26, c['y'], c['z'] - .1)))
        st.put(box((q * 2.05, c['y'], Z0), (q * 2.45, 19.2, c['z'])))
    for r, z, h, w in ((c['r'] - .02, c['z'] + .08, .22, .34), (c['r'] + .14, c['z'] + .34, .26, .40)): st.put(sweep(E(r, z), rect(w, h, .05)))
    O = np.vstack([E(c['r'] + .1, 0)[:, :2], [[c['r'] + .1, 19.0], [-c['r'] - .1, 19.0]]]); st.put(_slab(O, c['z'] + .1, c['z'] + .45)); 
    for i in (0, 1, 2, 4, 5, 6): t = math.pi + math.pi * (i + .5) / 7; e = c['r'] + .16; f = flame(.62, 1.1, 10); st.put(rim(resample(f, .15), .045, 0, 6), k.frame((e * math.cos(t), c['y'] + e * math.sin(t), c['z'] - .95), A(-math.sin(t), math.cos(t), 0), -A(math.cos(t), math.sin(t), 0), A(0, 0, 1)))        # 檐底下一圈倒焰格，当中空着露出针
    for a_, w, h, z in gables():                                                                       # 檐上一圈焰形山花：灯罩的骨，里头糊着纸
        o, t = A(math.cos(a_), math.sin(a_), 0), A(-math.sin(a_), math.cos(a_), 0); F = k.frame(A(0, c['y'], z) + o * (c['r'] + .06), t, -o, unit(A(0, 0, 1) - .16 * o)); f = flame(w, h, 16); st.put(rim(resample(f, .12), .075, 0, 8), F); sv.put(rim(resample(offset(f, -.15), .12), .028, -.03, 6), F); V, T = tri2d(offset(f, -.02)); ni.put(_sheet(V, T), F); st.put(tube([(0, .02, h * .18), (0, .02, h * .97)], .030, 6), F)
    ch = np.linspace(0, 1, 9); r_ = (c['r'] - .05) * (1 - ch) ** 1.35 + .30; z_ = c['z'] + .45 + 2.1 * ch ** .8; W = np.stack([np.c_[r * np.cos(a), c['y'] + r * np.sin(a), 0 * a + zz] for r, zz in zip(r_, z_)]); ni.put(k.grid(W))                       # 后头收上去的罩顶
    for i in range(8): e = -math.pi + math.pi * i / 7; st.put(tube(np.c_[r_ * math.cos(e), c['y'] + r_ * math.sin(e), z_], .055, 7))
    b = np.linspace(0, math.pi, 17); W = np.stack([np.c_[2.05 * np.cos(b), 18.1 + 1.75 * np.sin(b), 0 * b + z] for z in np.linspace(Z0, c['z'] + .3, 8)]); ni.put(k.grid(W))
    for i in range(8): t = math.pi * i / 7; X = (1.98 * math.cos(t), 18.1 + 1.68 * math.sin(t)); st.put(tube([(*X, Z0), (*X, c['z'])], .09, 8))
    # 琴身后头整块垫实，免得从缝里看穿
    bk.put(box((-12.2, 21.2, Z0), (12.2, 21.4, LEDGE + 1.2))); bk.put(box((-8.4, 21.3, LEDGE), (8.4, 21.5, 19.0))); st.put(box((-2.0, 18.6, LEDGE), (2.0, 21.2, 30.0), .1)); st.put(box((-5.0, 21.4, 12), (5.0, 22.6, 24.0), .1)); st.put(box((-10.3, 21.2, 12), (10.3, 22.4, 17.0), .1)); return st, sv, dr, dk, ni, bk


def parts():
    P = {}; at = [ID]; acc = lambda L, *names: [(m, n) for m, n in zip(L, names) if m.V]
    for n in TOWERS:
        for s, t in ((-1, '左'), (1, '右')) if TOWERS[n][0] else ((1, ''),): P[f'琴_{n}塔{t}'] = (acc(tower(n, s), '管', '管口', '架', '管后'), at)
    for n in FLATS:
        for s, t in ((-1, '左'), (1, '右')): P[f'琴_{n}{t}'] = (acc(flat(n, s), '管', '管口', '架', '管后'), at)
    P['琴_大檐'] = (acc(ledge(), '架', '银'), at); P['琴_下半截'] = (acc(lower(), '架', '银', '门', '暗', '龛', '管后'), at); return P


if __name__ == '__main__':
    n = 0
    for x, (L, at) in parts().items():
        for m, ma in L: V, Q, T, _ = m.arrays(); n += len(Q) * 2 + len(T); print(x, ma, len(V), V.min(0).round(1), V.max(0).round(1))
    print('共', n, '三角')
