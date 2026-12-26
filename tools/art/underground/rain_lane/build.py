"""雨巷：把东西摆出来，存成 巷.npz。面数从一开始就按游戏里跑得动的来。
名字是“材质_哪一样”。材质在 room.py 里配。"""
import math, sys, time, numpy as np
import plan as p
import kit as k
from kit import fbm, ss
from plan import A
from style import house as h
from style.house import bar, disc, face, join, loft, post, rect, slab, solid
S = h.Set(); g = k.rng(2026); LAMPS, DRIP, HANG = [], [], []          # 灯；檐口滴水的线；挂着会晃的东西


# ---------- 墙、楼 ----------
def wall(tag, at, turn, posts, levels, fill, top=None, level=2, foot=0.0, r=.105, glow=.95, dark=1.0, wide=.20):
    """一面穿斗墙。at：左下角；turn：0 朝镜头，90 朝右。posts：柱子离左头多远；levels：横枋多高；fill[j][i]：第 j 层第 i 格填什么：泥、板、窗（没点灯）、亮（点着灯）、无。top(u)：柱子通到多高（山墙）。"""
    xf = k.move(at, 1.0, rz=math.radians(turn)); side = '木进' if turn else '木横'; far = '' if level == 2 else '远'; L = posts[-1]
    for u in posts: S.put(f'{far}木竖_{tag}', post(u, 0, -foot, levels[-1] if top is None else top(u), r, 9 if level == 2 else 5, g if level == 2 else None, 1 + g.normal(0, .06)), xf)
    for i, z in enumerate(levels): S.put(f'{far}{side}_{tag}', bar((-.06, -.035, z), (L + .06, -.035, z), .085, .17 if 0 < i < len(levels) - 1 else .20, (0, 0, 1), .012 if level == 2 else 0), xf)
    for j, (lo, hi) in enumerate(zip(levels, levels[1:])):
        for i, (a, b) in enumerate(zip(posts, posts[1:])):
            q = fill[j][i % len(fill[j])]; to = lambda V, a=a, lo=lo: xf(V + [a, 0, lo]); w, t = b - a, hi - lo; e = int(g.integers(1 << 20))
            if q == '泥': S.put(f'{far}泥_{tag}', h.clay(w, t, g, e, dark, .17 if level == 2 else .8), lambda V: to(V + [0, .07, 0]))
            elif q == '板': S.put(f'{far}木竖_{tag}', h.planks(w, t, g, wide, .9 * dark, level), lambda V: to(V + [0, .05, 0]))
            elif q in '窗亮':
                f = r * .9; W, P = h.lattice(w - 2 * f, t - .10, g, glow if q == '亮' else 0.0, (g.uniform(.3, .7), g.uniform(.2, .45)), .55 + .2 * w / 2, level=level); S.put(f'{far}木竖_{tag}', W, lambda V: to(V + [f, .02, .05])); S.put(f'{far}窗纸_{tag}', P, lambda V: to(V + [f, .02, .05]))
                if q == '亮' and level == 2: LAMPS.append((*to(A([w * .5, -.35, t * .42]))[0], .85 * w * t / 2.5, .45, 7.0))          # 透过纸出来的那点光
def gable(tag, x, y0, y1, z0, rf, level=2, turn=90, posts=5, dark=1.0):
    """山墙尖上那一块三角：顺着屋顶往上收，柱子一根根通到瓦底下。rf(y)：屋顶底下多高。"""
    n = 25; Y = np.linspace(y0, y1, n); Z = np.array([rf(y) for y in Y]) - .16; u = np.linspace(0, 1, 9)[:, None]; zz = z0 + (np.maximum(Z, z0) - z0) * u; P = np.stack([np.full(zz.shape, x), np.repeat(Y[None], 9, 0), zz], -1); s = 1 if turn == 90 else -1; d = .014 * fbm(P * 1.2, 7, 3); far = '' if level == 2 else '远'; S.put(f'{far}泥_{tag}', face(P - A(s, 0, 0) * (.07 + d[..., None]), (s, 0, 0), dark * (1 + .14 * fbm(P, 3, 3))))
    for y in np.linspace(y0, y1, posts):
        if rf(y) - .12 > z0 + .15: S.put(f'{far}木竖_{tag}', post(x, y, z0 - .1, rf(y) - .12, .10, 9 if level == 2 else 5))
    for z in np.arange(z0 + 1.05, Z.max() - .3, 1.05): q = Y[Z > z + .05]; S.put(f'{far}木进_{tag}', bar((x + s * .035, q[0] - .05, z), (x + s * .035, q[-1] + .05, z), .08, .16))
def top_of(at, front, back, rise): return lambda y: at[2] + (lambda t: rise * (1 - t) * (1 - .30 * t))(np.clip(np.abs(y - at[1]) / (front if y < at[1] else back), 0, 1))
def roof(tag, at, w, front, back, rise, seed, level=2, turn=0, drip=True, dark=1.0, **q):
    xf = k.move(at, 1.0, rz=math.radians(turn)); far = '' if level == 2 else '远'; name = {'瓦': '瓦', '脊': '瓦', '檐底': '檐底', '椽': '木进', '博风': '木进'}
    for n, m in h.roof(w, front, back, rise, seed, level=level, **q).items(): S.put(f'{far}{name[n]}_{tag}', m, xf, dark)
    if drip and level == 2: x = np.arange(-w / 2 + .15, w / 2, .29); e = np.abs(2 * x / w); fl = q.get('flick', .75); DRIP.append(xf(np.c_[x, -front * (1 + .05 * e ** 4) - .02, fl * np.clip((e - .42) / .58, 0, 1) ** 2.3 - .10]))


# ---------- 挂的、放的 ----------
def lantern(x, y, z, drop=.3, r=.165, tall=.40):
    P, W = h.lantern(g, r, tall, drop); HANG.append(('灯笼纸', '灯笼木', (x, y, z), P, W))
def cloth(x, y, z, w, tall, seed, folds=5): HANG.append(('布', None, (x, y, z), h.cloth(w, tall, g, seed, folds), None))
def trunk(x, y, z, turn=0.0, s=1.0): xf = k.move((x, y, z), s, rz=turn); B, W, P = h.trunk(g); S.put('竹编_箱', B, xf); S.put('木横_箱', W, xf); S.put('封条_箱', P, xf)
def jar(x, y, z, r=.42, tall=.70): S.put('缸_缸', solid(k.lathe(np.array([(.62, 0), (.70, .02), (.95, .38), (1.0, .60), (.93, .84), (.86, .92), (.98, .955), (1.0, .985), (.90, 1.0), (.84, .95), (.80, .80), (.82, .55)]) * [r, tall], 26, g.random(), False)), k.move((x, y, z)))
def carved(x, y, z): S.put('木竖_垂头', solid(k.lathe([(.0, -.30), (.055, -.285), (.10, -.22), (.115, -.16), (.09, -.10), (.075, -.075), (.115, -.05), (.115, 0), (.09, .02)], 10)), k.move((x, y, z)))          # 吊着的柱头，雕成一个瓜


def oil_lamp(x, y, z, power, reach):
    """挂着的油灯，点着的：一根细铁钩、铜的顶和底、四根细条，火苗在当中。(x, y, z) 是挂钩。"""
    q = A(x, y, z); S.put('铜_油灯', join([loft([(0, 0, 0), (0, 0, -.42)], slab(.014, .014), (0, 1, 0)), solid(k.lathe([(.0, -.47), (.085, -.46), (.06, -.425), (.02, -.41)], 14)), solid(k.lathe([(.05, -.86), (.10, -.84), (.115, -.80), (.10, -.77), (.04, -.755)], 14)), *[loft([(sx * .10, sy * .10, -.80), (sx * .075, sy * .075, -.46)], slab(.010, .010), (0, 1, 0)) for sx in (-.8, .8) for sy in (-.8, .8)]]), k.move(q)); LAMPS.append((x, y, z - .68, power, .07, reach))


def left_house():
    """最左边一栋：铺面的门板都上着，没人住了。"""
    x0, x1 = p.H1; y = p.FRONT; L = x1 - x0; u = list(np.linspace(0, L, 7)); xc = (x0 + x1) / 2
    S.put('台阶_左脚', h.rubble(L + .3, .34, g, .5), k.move((x0 - .15, y - .30, 0))); S.put('台阶_左脚', solid(k.block((x0 - .2, y - .36, .30), (x1 + .15, y + .3, .38), .02)))
    wall('左', (x0, y, .38), 0, u, [0, .55, 2.10, 2.42], ['板' * 6, '板板板泥板板', '泥' * 6], wide=.27)
    roof('左披', (xc, y, 2.70), L + 1.0, 1.45, 1, 1.05, 11, single=True, flick=.42); [S.put('木进_左', bar((x0 + a, y - .02, 2.05), (x0 + a, y - 1.15, 2.68), .09, .13)) for a in u]
    y2 = y - .85; wall('左上', (x0, y2, 3.68), 0, u, [0, .72, 1.80, 2.25], ['板' * 6, '窗板窗板板窗', '板' * 6], foot=.42); [carved(x0 + a, y2, 3.26) for a in u]; [S.put('木进_左', bar((x0 + a, y2 - .22, 3.58), (x0 + a, y + .3, 3.58), .10, .15)) for a in np.linspace(.1, L - .1, 12)]
    at = (xc, y + 2.3, 5.05); roof('左顶', at, L + 2.0, 4.15, 4.0, 4.0, 12); wall('左侧', (x1, y, .38), 90, [0, 1.7, 3.5, 5.6], [0, .9, 2.42], ['板板板', '泥泥泥']); wall('左侧上', (x1, y2, 3.68), 90, [0, 1.9, 3.9, 6.4], [0, 1.0, 2.25], ['板板板', '泥泥泥']); gable('左侧上', x1, y2, y2 + 6.4, 5.93, top_of(at, 4.15, 4.0, 4.0))
    for a, d in ((1.7, .35), (5.9, .55), (9.4, .30)): lantern(x0 + a, y - 1.25, 2.72, d * .5)
    lantern(x0 + 3.6, y2 - 1.35, 5.1, .75); lantern(x0 + 8.2, y2 - 1.35, 5.1, .45); trunk(x0 + 8.0, y - .75, 0, .06); trunk(x0 + 8.05, y - .72, .60, -.10, .92); trunk(x0 + 7.05, y - .80, 0, -.12, .9)


def mid_house():
    """当中一栋：有人住，一楼门开着，灯光淌到街上；楼上一扇花格窗亮着。"""
    x0, x1 = p.H2; y = p.FRONT; L = x1 - x0; u = [0, 1.75, 3.30, 4.90, 6.6, 8.4, 10.4, L]; xc = (x0 + x1) / 2
    S.put('台阶_中脚', h.rubble(L + .3, .36, g, .5), k.move((x0 - .15, y - .32, 0))); S.put('台阶_中脚', solid(k.block((x0 - .2, y - .40, .34), (x1 + .22, y + .3, .42), .02))); [S.put('台阶_中脚', solid(k.block((x0 + 3.2 - q, y - .40 - .36 * (i + 1), 0), (x0 + 5.0 + q, y - .40 - .36 * i + .02, .28 - .14 * i), .025))) for i, q in ((0, 0), (1, .12))]
    wall('中', (x0, y, .42), 0, u, [0, .92, 2.16, 2.48], ['板板无泥泥板泥', '泥窗无泥泥泥窗', '泥泥泥泥泥泥泥'])
    # 开着的门：两扇板门往里推开，屋里一盏油灯，半截蓝靛门帘
    a, b = x0 + u[2] + .10, x0 + u[3] - .10; z0 = .42; S.put('木横_门', join([bar((a, y - .02, z0 + 2.12), (b, y - .02, z0 + 2.12), .10, .12), bar((a, y - .02, z0 + .03), (b, y - .02, z0 + .03), .12, .10)]))
    for x, s in ((a, 1), (b, -1)): S.put('木竖_门', h.planks(.66, 2.02, g, .17), k.move((x, y + .05, z0 + .07), (s, 1, 1), rz=s * math.radians(74)))
    r0, r1, yb = a - .55, b + .9, y + 2.5; S.put('泥_屋里', join([face([[[r0, yb, z0], [r1, yb, z0]], [[r0, yb, z0 + 2.45], [r1, yb, z0 + 2.45]]], (0, -1, 0)), face([[[r1, y + .12, z0], [r1, yb, z0]], [[r1, y + .12, z0 + 2.45], [r1, yb, z0 + 2.45]]], (-1, 0, 0)), face([[[r0, y + .12, z0], [r0, yb, z0]], [[r0, y + .12, z0 + 2.45], [r0, yb, z0 + 2.45]]], (1, 0, 0))])); S.put('木进_屋里', join([face([[[r0, y, z0], [r1, y, z0]], [[r0, yb, z0], [r1, yb, z0]]], (0, 0, 1)), face([[[r0, y, z0 + 2.45], [r1, y, z0 + 2.45]], [[r0, yb, z0 + 2.45], [r1, yb, z0 + 2.45]]], (0, 0, -1))]))
    S.put('木横_屋里', join([solid(k.block((b - .75, yb - .75, z0 + .68), (b + .35, yb - .15, z0 + .74), .01)), *[bar((x, q, z0), (x, q, z0 + .68), .06, .06, (0, 1, 0)) for x in (b - .68, b + .28) for q in (yb - .68, yb - .22)], bar((r0, yb - .03, z0 + 1.2), (r1, yb - .03, z0 + 1.2), .06, .10)])); S.put('木竖_屋里', join([post(a + .30, yb - .05, z0, z0 + 2.45, .07), post(b - .95, yb - .05, z0, z0 + 2.45, .07)]))
    LAMPS.append((b - .25, yb - .50, z0 + 1.02, 9.0, .10, 13.0)); S.put('铜_屋里灯', solid(k.lathe([(.09, 0), (.10, .015), (.03, .04), (.025, .10), (.075, .13), (.085, .16), (.05, .185), (.02, .20)], 14)), k.move((b - .25, yb - .50, z0 + .745))); HANG.append(('布', None, (a + .02, y - .06, z0 + 2.05), h.cloth(b - a - .04, .46, g, 31, 6, .03), None))
    oil_lamp(p.DOOR_LAMP[0], p.DOOR_LAMP[1], p.DOOR_LAMP[2] + .68, 6.0, 12.0)
    # 披檐、挑出来的二楼
    roof('中披', (xc, y, 2.78), L + 1.1, 1.55, 1, 1.12, 21, single=True, flick=.45); [S.put('木进_中', bar((x0 + a, y - .02, 2.10), (x0 + a, y - 1.22, 2.76), .09, .13)) for a in u]
    y2 = y - 1.0; wall('中上', (x0, y2, 3.88), 0, u, [0, .78, 2.02, 2.50], ['板' * 7, '窗板窗亮亮窗板', '板' * 7], foot=.45); [carved(x0 + a, y2, 3.43) for a in u]; [S.put('木进_中', bar((x0 + a, y2 - .24, 3.78), (x0 + a, y + .3, 3.78), .10, .15)) for a in np.linspace(.1, L - .1, 14)]; S.put('木横_中', bar((x0 - .2, y2 - .16, 3.80), (x1 + .2, y2 - .16, 3.80), .10, .20))
    at = (xc, y2 + 3.6, 5.62); q = (4.75, 4.4, 4.6); roof('中顶', at, L + 2.3, *q, 22, flick=.95)
    wall('中侧', (x1, y, .42), 90, [0, 1.6, 3.3, 5.0, 6.4], [0, .92, 2.48], ['板板板板', '泥窗泥泥']); wall('中侧上', (x1, y2, 3.88), 90, [0, 1.7, 3.4, 5.2, 7.2], [0, 1.0, 2.50], ['板板板板', '泥窗泥泥']); gable('中侧上', x1, y2, y2 + 7.2, 6.38, top_of(at, *q)); S.put('木进_中', bar((x1 + .10, y2 - .3, 3.80), (x1 + .10, y2 + 7.2, 3.80), .10, .22))
    lantern(x0 + 2.55, y - 1.32, 2.80, .10); lantern(x0 + 5.75, y - 1.32, 2.80, .16); lantern(x0 + 1.0, y2 - 1.0, 5.75, .55); lantern(x0 + 9.4, y2 - 1.0, 5.75, .95); lantern(x0 + 10.3, y2 - 1.0, 5.75, .50); cloth(x0 + 10.7, y2 - .45, 5.72, 1.3, 1.9, 33, 5); S.put('木横_竿', bar((x0 + 10.4, y2 - .45, 5.75), (x0 + 12.5, y2 - .45, 5.78), .045, .045))
    trunk(x0 + .85, y - .78, 0, .05); trunk(x0 + .95, y - .74, .60, .16, .9); jar(x0 + 9.5, y - .95, 0); jar(x0 + 10.45, y - .82, 0, .30, .52); S.put('木横_凳', join([solid(k.block((x0 + 6.9, y - .95, .40), (x0 + 8.3, y - .66, .46), .012)), *[bar((x, y - .80, 0), (x, y - .80, .40), .24, .05, (0, 1, 0)) for x in (x0 + 7.1, x0 + 8.1)]]))


def big_house():
    """右边的大吊脚楼：整栋楼板挑在路上头，底下只有一根根细腿，落在石墩上。"""
    x0, x1, y0, y1 = p.BIG; under = p.UP + p.BIG_UNDER; X = np.linspace(x0 + .8, x1 - .8, 7)
    for x in X:
        gz = float(p.ground(x))
        for y in (1.5, 5.1, 8.4): z = gz if y < 2.6 else p.UP; S.put('台阶_石墩', solid(k.lathe([(.27, 0), (.27, .08), (.215, .10), (.25, .20), (.25, .28), (.20, .38), (.17, .40)], 14, g.random())), k.move((x, y, z))); S.put('木竖_腿', post(x, y, z + .38, under + .1, .118, 9, g))
        S.put('木进_撑', loft([(x, 1.5, under - 1.45), (x, .85, under - .85), (x, .10, under - .30), (x, -.35, under - .06)], rect(.09, .16), (1, 0, 0) if False else (0, 0, 1), [1, 1.15, 1.1, .9]))
        for s in (-1, 1): S.put('木横_撑', loft([(x, 1.5, under - .95), (x + s * .38, 1.5, under - .42), (x + s * .78, 1.5, under - .10)], rect(.08, .13), (0, 0, 1)))
        carved(x, y0 + .15, under - .02); S.put('木竖_廊柱', post(x, y0 + .15, under, 7.35 + .4, .085, 9, g))
    for y in (1.5, 5.1, 8.4): S.put('木横_大梁', bar((x0, y, under - .06), (x1, y, under - .06), .17, .27))
    [S.put('木进_楞', bar((x, y0, under + .16), (x, y1, under + .16), .10, .17, e=0)) for x in np.arange(x0 + .2, x1, .60)]; S.put('木进_楼板', face(np.stack(np.meshgrid(np.linspace(x0, x1, 40), np.linspace(y0, y1, 20)), -1)[..., [0, 1, 1]] * [1, 1, 0] + [0, 0, under + .25], (0, 0, -1), .8)); S.put('木横_楼沿', bar((x0 - .15, y0, under + .14), (x1 + .15, y0, under + .14), .12, .30))
    fl = under + .28; r = np.arange(x0 + .1, x1, .165); S.put('木竖_靠', join([loft([(x, y0 + .10, fl), (x, y0 - .10, fl + .38), (x, y0 - .34, fl + .92)], slab(.042, .030), (1, 0, 0)) for x in r])); S.put('木横_靠', join([bar((x0, y0 - .36, fl + .95), (x1, y0 - .36, fl + .95), .15, .07), solid(k.block((x0, y0 + .06, fl + .36), (x1, y0 + .48, fl + .41), .012)), bar((x0, y0 - .12, fl + .42), (x1, y0 - .12, fl + .42), .05, .05)]))          # 美人靠：一排往外弯的栏杆
    u = list(X - X[0]); wall('大', (X[0], 1.25, fl), 0, u, [0, .80, 2.05, 2.55], ['板' * 6, '窗板亮窗板窗', '板' * 6], glow=.55); at = ((x0 + x1) / 2, 4.3, fl + 2.05); q = (6.05, 5.6, 5.2); roof('大顶', at, x1 - x0 + 2.4, *q, 41, flick=1.05, fine=.78); wall('大侧', (X[0], 8.4, fl), -90, [0, 2.4, 4.8, 7.15], [0, 1.0, 2.55], ['板板板', '泥窗泥'], dark=.9); gable('大侧', X[0], 1.25, 8.4, fl + 2.55, top_of(at, *q), turn=-90); S.D['泥_大侧'] += [(V + [.14, 0, 0], F[:, ::-1], C * [.45, 1, 1]) for V, F, C in S.D['泥_大侧']]
    for x, d in ((X[0] + 1.1, .10), (X[1] + .9, .30), (X[2] + 1.3, .08), (X[2] + 1.95, .36), (X[4] + .6, .20), (X[5] + 1.4, .12)): lantern(x, y0 + .02, under - .02, d)
    oil_lamp(X[3] + 1.2, 1.5, under - .20, 4.2, 13.0)
    trunk(X[5] + .7, 3.2, p.UP, .1); trunk(X[5] + 1.65, 3.3, p.UP, -.08); trunk(X[5] + 1.15, 3.2, p.UP + .60, .05, .95); trunk(X[1] + 1.3, 2.6, p.UP, .25, .95); jar(X[4] + 1.4, 2.3, p.UP, .36, .62)


# ---------- 远处的楼 ----------
def far_house(tag, x0, x1, y, z, seed, level=1, tall=(1.2, 2.3, 2.3), lit=(), depth=5.5, rise=3.4, legs=True, side=0):
    """后头几排：腿、两层楼、一个大顶。lit：哪几格窗亮着（层，格）。"""
    L = x1 - x0; n = max(2, round(L / 1.9)); u = list(np.linspace(0, L, n + 1)); a, b, c = tall; zf = z + a; far = '远'
    if legs:
        for q in u: S.put(f'{far}木竖_{tag}', post(x0 + q, y, z - .6, zf, .10, 5)); S.put(f'{far}木竖_{tag}', post(x0 + q, y + 2.6, z - .6, zf, .10, 5))
    f1 = ''.join('亮' if (0, i) in lit else g.choice(list('泥泥窗板')) for i in range(n)); f2 = ''.join('亮' if (1, i) in lit else g.choice(list('窗板板窗')) for i in range(n)); wall(tag, (x0, y, zf), 0, u, [0, .8, b], ['板' * n, f1], level=level, glow=.75, r=.10); wall(tag, (x0, y - .55, zf + b), 0, u, [0, .7, c], ['板' * n, f2], level=level, glow=.75, r=.10); at = ((x0 + x1) / 2, y + depth / 2 - .4, zf + b + c - .55); q = (depth / 2 + 1.35, depth / 2 + 1.2, rise); roof(tag, at, L + 1.8, *q, seed, level, flick=.8)
    if side: x = x1 if side > 0 else x0; t = 90 if side > 0 else -90; ys = [0, depth / 2, depth]; wall(tag, (x, y if side > 0 else y + depth, zf), t, ys, [0, .8, b], ['板板', '泥泥'], level=level, r=.10); wall(tag, (x, y - .55 if side > 0 else y + depth, zf + b), t, ys, [0, .8, c], ['板板', '泥泥'], level=level, r=.10); gable(tag, x, y - .5, y + depth, zf + b + c, top_of(at, *q), level, t, 4)
def bridge():
    """风雨廊桥：连着上下半村，一长条廊子，顶上三座小亭。"""
    x0, x1, y, z = p.BRIDGE; n = 9; X = np.linspace(x0, x1, n)
    for d in (0, 2.2): [S.put('远木竖_桥', post(x, y + d, z, z + 2.5, .10, 5)) for x in X]; S.put('远木横_桥', join([bar((x0, y + d, z + w), (x1, y + d, z + w), .10, t, e=0) for w, t in ((.0, .34), (.45, .08), (.95, .12), (2.45, .22))]))
    S.put('远木横_桥', join([bar((x, y - .02, z + .05), (x, y - .02, z + .95), .05, .04, (0, 1, 0), 0) for x in np.arange(x0, x1, .33)])); S.put('远檐底_桥', solid(k.box((x0, y, z - .1), (x1, y + 2.2, z)))); roof('桥', ((x0 + x1) / 2, y + 1.1, z + 2.35), x1 - x0 + 1.4, 1.95, 1.8, 1.15, 61, 1, flick=.45, horn=False)
    for x, w, t in ((x0 + 2.2, 3.4, 1.0), ((x0 + x1) / 2, 4.6, 1.5), (x1 - 2.2, 3.4, 1.0)): S.put('远木竖_桥', join([post(x + a * w * .36, y + b, z + 3.0, z + 3.0 + t, .09, 5) for a in (-1, 1) for b in (.4, 1.8)])); roof('桥', (x, y + 1.1, z + 2.9 + t), w, 1.75, 1.6, 1.35, 62 + int(w), 1, flick=.70)
    for x in (x0 + 4.4, x1 - 4.4): S.put('台阶_桥墩', h.rubble(1.7, 12.0, k.rng(5), 1.8, .8), k.move((x - .85, y + .2, z - 12.2))); [S.put('远木横_桥', loft([(x, y + .8, z - 2.2), (x + s * 1.1, y + .8, z - .8), (x + s * 2.4, y + .8, z - .12)], slab(.22, .26), (0, 0, 1))) for s in (-1, 1)]
    V, F, C = solid(k.box((-.08, -.08, -.12), (.08, .08, .12))); S.put('灯火_桥', (V, F, C * [1, 0, 1] + [0, 1, 0]), k.move(((x0 + x1) / 2 - 1.0, y + .4, z + 1.9)))


# ---------- 地 ----------
def ground():
    S.put('街面', h.flags(-14.5, p.STEP0 + .05, -7.8, p.FRONT - .28, 71)); S.put('地底_街', face([[[-15, -8, -.10], [24, -8, -.10]], [[-15, 9, -.10], [24, 9, -.10]]], (0, 0, 1), .4)); S.put('街面', h.flags(12.9, 22.4, p.FRONT - .28, 4.4, 72))
    S.put('台阶_上街', h.stairs([(p.STEP0, -3.65, 0), (p.STEP1 + .3, -3.65, 0)], 12.5, p.UP / p.STEPS, .40, g)); S.put('上街_面', h.flags(p.STEP1, 55, -9.9, 9.3, 73, size=(.6, 1.05), long=(.8, 1.9)), k.move((0, 0, p.UP))); S.put('地底_上街', face([[[p.STEP1, -9.9, p.UP - .10], [56, -9.9, p.UP - .10]], [[p.STEP1, 9.3, p.UP - .10], [56, 9.3, p.UP - .10]]], (0, 0, 1), .4))
    S.put('台阶_坎', h.rubble(4.3, p.UP, g, .5), k.move((22.2, 2.55, 0))); S.put('台阶_坎', h.rubble(2.0, p.UP, g, .5), k.move((22.2, 4.50, 0), 1.0, rz=-math.pi / 2)); S.put('上街_坎', h.flags(22.2, p.STEP1 + .1, 2.7, 9.3, 74), k.move((0, 0, p.UP))); S.put('台阶_沿', join([solid(k.block((x, 9.2, p.UP - .1), (x + a - .03, 9.6, p.UP + t), .03), 1 + g.normal(0, .1)) for x, a, t in [(x, 1.25, .34 + g.normal(0, .02)) for x in np.arange(22.3, 55, 1.25)]]))
    P = np.c_[p.LANE, np.zeros(len(p.LANE))]; from_ = k.spline(p.LANE, 12); S.put('台阶_巷', h.stairs(np.c_[from_, 0 * from_[:, 0]], 2.15, p.LANE_RISE, p.LANE_RUN, g))
    # 石阶两边一层层的坎：前头一道墙，靠石阶那边一道挡墙，跟着石阶的边走
    edge = lambda y, s: float(np.interp(y, p.LANE[:, 1], p.LANE[:, 0])) + s * 1.09
    def terrace(tag, y, y1, a, b, lo, z1, s):
        """a、b：左右两头，靠石阶的那头写 None。s：-1 在石阶左边，1 在右边。"""
        n = 5; Y = np.linspace(y, y1 + .4, n); xa, xb = (np.array([edge(q, s) for q in Y]) if v is None else np.full(n, float(v)) for v in (a, b)); S.put(f'台阶_坎{tag}', h.rubble(xb[0] - xa[0], z1 - lo, g, .5, .42), k.move((xa[0], y, lo))); S.put(f'地底_坎{tag}', face(np.stack([np.stack([xa, Y, np.full(n, z1)], -1), np.stack([xb, Y, np.full(n, z1)], -1)], 1), (0, 0, 1), 1.0, 0, .8))
        q, r = (A(edge(y, s), y), A(edge(y1, s), y1))[::1 if s < 0 else -1]; d = r - q; S.put(f'台阶_坎{tag}', h.rubble(np.linalg.norm(d), z1 - lo + .5, g, .4, .42), k.move((*q, lo - .5), 1.0, rz=math.atan2(d[1], d[0])))
    for i, (y, y1, a) in enumerate(((4.3, 7.6, 12.9), (7.6, 11.4, 12.9), (11.4, 15.2, 10.0), (15.2, 20, 9.0), (20, 27, 8.0))): lo = 0 if i == 0 else float(p.lane_z(y)) - .65; terrace('左', y, y1, a, None, lo, max(float(p.lane_z(y1)) - .65, lo + .4), -1)
    for i, (y, y1, b) in enumerate(((4.4, 8.4, 22.3), (8.4, 12.6, 22.6), (12.6, 17.0, 23.4), (17.0, 22.4, 24.0))): lo = 0 if i == 0 else float(p.lane_z(y)) - .65; z1 = max(float(p.lane_z(y1)) - .65, p.UP); terrace('右', y, y1, None, b, lo, z1, 1); S.put('台阶_坎右', h.rubble(y1 - y, z1 - lo + 3, g, .5, .5), k.move((b, y, lo - 3), 1.0, rz=math.pi / 2))
    S.put('台阶_墙头', h.rubble(12.0, 5.2, g, .6, .45), k.move((p.H3[0], .9, p.UP))); S.put('台阶_墙头', h.rubble(8.5, 5.2, g, .6, .45), k.move((p.H3[0], 9.4, p.UP), 1.0, rz=-math.pi / 2)); S.put('台阶_前沿', join([solid(k.block((x, -6.7, -.05), (x + a - .04, -6.15, t), .035), .8) for x, a, t in [(x, 1.35, g.uniform(.14, .24)) for x in np.arange(-14, p.STEP0 - .5, 1.35)]]))


# ---------- 天边 ----------
def hills():
    """喀斯特的峰：一座座孤立的，陡的，圆头；越远越高。只要影子，一层一片。"""
    for i, (y, base, top, seed, w) in enumerate(((78, -14, 20, 81, 15), (118, -14, 38, 82, 22), (172, -16, 62, 83, 30), (240, -16, 74, 84, 40))):
        x = np.arange(-1.0 * y - 60, 1.25 * y + 80, .9 + y / 160); r = k.rng(seed); c = np.arange(x[0], x[-1], w) + r.uniform(-.35, .35, len(np.arange(x[0], x[-1], w))) * w; tall = top * r.uniform(.30, 1.0, len(c)); gap = np.exp(-((c - (17 - .03 * y)) / (.10 * y + 6)) ** 2); tall = tall * (1 - .62 * gap); half = w * r.uniform(.30, .52, len(c)); z = np.full(len(x), 0.0)
        for a, t, q in zip(c, tall, half): u = np.abs(x - a) / q; z = np.maximum(z, t * np.clip(1 - np.clip(u - .10, 0, None) ** 1.35 * .62, 0, 1) ** .72)
        z = z * (1 + .10 * fbm(np.c_[x / (w * .35), 0 * x + seed, 0 * x], seed, 4)) + 1.6 * fbm(np.c_[x / 7, 0 * x, 0 * x + seed], seed + 1, 3); m = 9; v = np.linspace(0, 1, m)[:, None]; Z = base + (z - base) * v; Y = y + (z * .22) * v ** 1.6 + 2.2 * fbm(np.stack([np.repeat(x[None], m, 0) / 9, Z / 22, 0 * Z + seed], -1), seed + 2, 3); S.put(f'山{i + 1}_峰', face(np.stack([np.repeat(x[None], m, 0), Y, Z], -1), (0, -1, .2)))
    S.put('天幕', face(np.stack(np.meshgrid(np.linspace(-900, 960, 20), np.linspace(-90, 700, 14)), -1)[..., [0, 0, 1]] * [1, 0, 1] + [0, 520, 0], (0, -1, 0)))
def tower():
    """针塔：一根扎进大地的白蜡石巨针，略歪；针眼里那一点火不晃。脚被山脊挡住，腰上横着一层云，外头绕着三段断环。"""
    x, y = p.TOWER; R = 7.6; H = 262; lean = lambda z: x + .030 * z; n = 24; body = np.array([(z, r) for z, r in ((-10, 1.50), (25, 1.26), (80, 1.06), (150, .90), (205, .82), (213, .87))]); S.put('针塔', loft(np.c_[lean(body[:, 0]), np.full(len(body), y), body[:, 0]], disc(R, n), (0, 1, 0), body[:, 1]))
    for s in (-1, 1): z = np.linspace(210, 248, 11); u = (z - 210) / 38; S.put('针塔', loft(np.c_[lean(z) + s * R * (.44 + .24 * np.sin(np.pi * u) - .40 * ss(.72, 1, u)), np.full(11, y), z], disc(R, 12) * [.34, .60], (0, 1, 0), .95 - .38 * u))
    z = np.array([244, 249, 255, 268]); S.put('针塔', loft(np.c_[lean(z), np.full(4, y), z], disc(R, 14), (0, 1, 0), [.54, .47, .27, .02])); p.FIRE = A(lean(226), y - 1, 226); V, F, C = solid(k.lathe([(0, -2.6), (1.1, -1.2), (1.4, .3), (1.0, 2.4), (0, 5.0)], 12)); S.put('塔火', (V, F, C * [1, 0, 1] + [0, 1, 0]), k.move(p.FIRE))
    for q in S.D['针塔']: q[2][:, 1] = (.86 + .14 * np.sign(lean(q[0][:, 2]) - q[0][:, 0])) * .16 + .50 * np.exp(-np.abs(q[0][:, 2] - 226) / 30) + .10 * ss(90, 226, q[0][:, 2])
    for z, r, a0, a1, tilt in ((112, 2.35, .3, 4.6, .16), (128, 2.05, 2.4, 7.0, -.10), (141, 1.80, -.6, 2.9, .13)): a = np.linspace(a0, a1, 22); ring = loft(np.c_[lean(z) + R * r * np.cos(a), y + R * r * np.sin(a), z + R * r * tilt * np.cos(a)], rect(1.0, 2.6, .2), (0, 0, 1), .55 + .45 * np.sin(np.pi * (a - a0) / (a1 - a0)) ** .5); ring[2][:, 1] = .16; S.put('针塔', ring)


if __name__ == '__main__':
    t = time.time(); left_house(); mid_house(); big_house(); ground(); hills(); tower(); bridge()
    far_house('甲', 7.6, 14.9, 11.2, 2.7, 51, 1, lit=((1, 3),), side=1); far_house('乙', 9.0, 15.4, 19.0, 5.4, 52, 1, (1.0, 2.2, 2.2), ((0, 2),), side=1); far_house('丁', 1.0, 9.0, 26.0, 8.0, 54, 0); far_house('戊', 38.9, 46.5, 21.6, 6.2, 55, 1, (1.2, 2.3, 2.3), ((0, 1), (1, 2)), side=-1); far_house('己', 32.5, 39.0, 35.0, 10.0, 56, 1, lit=((1, 0),)); far_house('庚', 43.0, 51.0, 37.0, 12.5, 57, 1, lit=((0, 2),)); far_house('辛', 25.0, 31.0, 47.0, 9.0, 58, 0)
    for i, (a, w, y, z) in enumerate(((23.5, 6.5, 17.5, -4.6), (32.2, 7.0, 21.0, -4.0), (41.0, 7.5, 17.0, -3.6), (27.6, 6.5, 29.0, -2.6), (37.2, 6.0, 32.0, -1.2), (48.0, 7.0, 26.0, -2.0))): far_house(f'沟{i}', a, a + w, y, z, 65 + i, 1, (1.2, 2.2, 2.2), ((1, 1),) if i in (1, 3) else (), legs=False, side=1 if i in (0, 3) else -1 if i == 4 else 0)
    P = S.parts(); np.savez(f'{p.WORK}/巷.npz', **{f'{n}|{q}': a.astype(np.int32 if q == 'F' else np.float32) for n, v in P.items() for q, a in zip('VFC', v)}); np.save(f'{p.WORK}/灯.npy', np.array(LAMPS)); np.save(f'{p.WORK}/塔火.npy', p.FIRE)
    import pickle; pickle.dump((DRIP, HANG), open(f'{p.WORK}/挂.pkl', 'wb')); n = {q: sum(len(v[1]) for m, v in P.items() if m.split('_')[0] == q) for q in sorted({m.split('_')[0] for m in P})}; print(n, '共', sum(n.values()), '挂', sum(len(q[3][1]) + (len(q[4][1]) if q[4] else 0) for q in HANG), '灯', len(LAMPS), round(time.time() - t, 1), 's')
