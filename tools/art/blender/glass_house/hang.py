"""吊着的东西：柱前一圈琉璃灯，穹顶骨架之间斜拉的银线。
银线是她的影子丝：几根并成一股，从穹顶的骨上扯到枯树的梢头，像竖琴的弦。每股照图上的走势反投影，两头落在真的骨和枝上。"""
import math, numpy as np
import plan as p, kit as k, house, garden, carve
from plan import A, Part, here
from kit import M, ss, rng, unit, curve, tube, lathe, circle, flame, rim, resample
ZL = 9.1                                       # 灯身正中多高
ZH = 12.98                                     # 钩子多高：灯和链子的原点都在这里，绕着它晃
REACH = 1.75                                   # 灯离柱心多远


def lantern():
    """一盏灯，原点在灯身正中：上头一顶莲花盖和一圈焰芽，中间八棱的琉璃筒，底下一只小盏，坠一颗滴。返回 (铁, 琉璃, 火)。"""
    m, gl, fi = M(), M(), M(); n = 8; ph = math.pi / n
    m.put(lathe([(.60, .66), (.64, .70), (.62, .76), (.50, .84), (.40, .98), (.24, 1.12), (.15, 1.22), (.20, 1.30), (.22, 1.36), (.12, 1.44), (.07, 1.62), (.12, 1.72), (.12, 1.78), (.04, 1.88), (.03, 2.02)], n * 2, ph)); m.put(lathe([(.50, -.74), (.58, -.72), (.60, -.66), (.52, -.60), (.44, -.60)], n * 2, ph)); m.put(lathe([(.44, .60), (.60, .60), (.62, .66), (.60, .70)], n * 2, ph)); m.put(lathe([(.47, .02), (.50, .05), (.47, .08)], n * 2, ph))
    for i in range(n):
        a = math.tau * (i + .5) / n; c, s = math.cos(a), math.sin(a); m.put(tube([(.485 * c, .485 * s, -.64), (.485 * c, .485 * s, .64)], .026, 6)); X = curve(A((.60, .70), (.70, .84), (.62, 1.02), (.70, 1.14)), 9); m.put(tube(np.c_[X[:, 0] * c, X[:, 0] * s, X[:, 1]], np.linspace(.028, .012, 9), 5, up=(s, -c, 0))); X = curve(A((.58, -.70), (.62, -.86), (.44, -1.0), (.26, -1.06)), 9); m.put(tube(np.c_[X[:, 0] * c, X[:, 0] * s, X[:, 1]], .022, 5, up=(s, -c, 0)))
    for i in range(n): a = math.tau * i / n; m.put(carve.leaf(.40, .30, 14, 70, 130, 12, 7), lambda V, a=a: k.move((0, 0, .70), 1, a)(V + [.52, 0, 0])); m.put(carve.leaf(.34, .22, 6, 60, 120, 12, 7), lambda V, a=a: k.move((0, 0, -1.16), 1, a)((V + [.20, 0, 0]) * [1, -1, 1]))        # 盖沿一圈翻开的瓣，盏底一圈小的
    m.put(lathe([(.30, -1.16), (.34, -1.12), (.30, -1.06), (.20, -1.02)], 16)); m.put(lathe([(0, -1.86), (.03, -1.80), (.055, -1.72), (.03, -1.62), (.05, -1.56), (.10, -1.48), (.07, -1.40), (.16, -1.30), (.22, -1.20), (.20, -1.14)], 12)); gl.put(lathe([(.455, -.62), (.455, .62)], n, ph, close=True)); gl.put(lathe([(.30, -1.10), (.38, -.92), (.46, -.74)], 16, close=True)); m.put(tube([(0, 0, -.66), (0, 0, -.10)], .07, 8))
    t = np.linspace(0, 1, 12); f = t ** .5 * (1 - t); f = f / f.max() * .06; q = lathe(np.c_[np.maximum(f, 1e-4), -.07 + t * .34], 8); fi.put(q); fi.C[-1] = np.clip((q.arrays()[0][:, 2] + .07) / .34, 0, 1); return m, gl, fi


def bracket():
    """柱子上伸出来的一只弯钩。原点在柱心的地面，-y 朝厅里。"""
    m = M(); z = 13.3; P = curve(A((-.7, z - 1.7), (-.95, z - .7), (-1.35, z - .05), (-REACH, z + .05), (-REACH - .18, z - .14), (-REACH, z - .30)), 26); m.put(tube(np.c_[0 * P[:, 0], P[:, 0], P[:, 1]], np.linspace(.075, .035, 26), 7, up=(1, 0, 0))); P = curve(A((-.7, z - .2), (-1.05, z - .02), (-1.2, z - .35), (-1.02, z - .55), (-.90, z - .38)), 20); m.put(tube(np.c_[0 * P[:, 0], P[:, 0], P[:, 1]], np.linspace(.05, .025, 20), 6, up=(1, 0, 0)))
    m.put(carve.leaf(.62, .26, 4, 74, 150), lambda V: k.move((0, 0, 0), 1, -math.pi / 2)(V) + [0, -.72, z - 1.75]); return m


def chain():
    """一环扣一环的链子，从钩子到灯顶。原点在钩子上。"""
    m = M(); L = ZH - ZL - 2.0; n = int(L / .17); e = np.arange(8) * math.tau / 8
    for i in range(n): a = i % 2 * math.pi / 2; m.put(tube(A(0, 0, -(i + .5) * L / n) + np.c_[.045 * np.cos(e) * math.cos(a), .045 * np.cos(e) * math.sin(a), .105 * np.sin(e)], .013, 5, up=(math.sin(a), -math.cos(a), 0), closed=True))
    return m


# ---------- 银线 ----------
def on_rib(x, y):
    """图上一点最靠近哪根穹顶骨的里弦：返回那里的世界坐标。"""
    P, N, _ = house.profile(240); best = None
    for i in range(p.N): a = (i + .5) * p.STEP; X = p.at(a, P[:, 0] - N[:, 0] * .16, P[:, 1] - N[:, 1] * .16); X = X[X[:, 1] > -10]; d = np.linalg.norm(p.px(X) - [x, y], axis=1); j = d.argmin(); best = (d[j], X[j]) if best is None or d[j] < best[0] else best
    return best[1]
def on_tree(x, y, name='中'): P = np.vstack([q for q, _, _ in garden.bones(name)]); return P[np.linalg.norm(p.px(P) - [x, y], axis=1).argmin()]


# (一股几根, 粗细, 起头在骨(r)还是树(t), 收尾在骨还是树, 图上的折线)
STRINGS = [(5, .025, 'r', 't', [(215, 35), (285, 105), (330, 150), (400, 205), (460, 232), (530, 243), (640, 255)]), (4, .023, 'r', 'r', [(240, 153), (320, 145), (400, 130), (460, 115), (510, 85), (550, 45), (580, 4)]), (3, .018, 'r', 'r', [(222, 185), (250, 185), (320, 150), (352, 122)]),
    (4, .023, 'r', 'r', [(742, 2), (780, 60), (820, 120), (880, 165), (920, 190), (1000, 212)]), (6, .025, 'r', 't', [(1092, 3), (1050, 40), (1000, 100), (950, 150), (880, 215), (830, 245), (760, 262), (680, 258)]), (3, .018, 'r', 'r', [(700, 20), (740, 130), (780, 180), (850, 225)]), (3, .017, 'r', 't', [(1010, 3), (1035, 60), (1062, 118), (1096, 160)])]


def strings():
    """每股一块网格。返回 {名字: 网格}。"""
    g = rng(4); out = {}
    for i, (n, r, a, b, Q) in enumerate(STRINGS):
        m = out[f'银线_{i + 1}'] = M()
        e0 = on_rib(*Q[0]) if a == 'r' else on_tree(*Q[0]); e1 = on_rib(*Q[-1]) if b == 'r' else on_tree(*Q[-1], '右' if i == 6 else '中'); Q = np.asarray(Q, float); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; u /= u[-1]; d0, d1 = e0[1] + p.D, e1[1] + p.D; d = 1 / (1 / d0 + (1 / d1 - 1 / d0) * u)          # 图上走一半，进深也走一半
        X = np.stack([p.world(x, y, q - p.D) for (x, y), q in zip(Q, d)]); X[0], X[-1] = e0, e1; C = curve(X, 60); t = np.linspace(0, 1, 60); T = unit(np.gradient(C, axis=0)); U = unit(np.cross(T, (0, 0, 1))); W = np.cross(U, T); w = .07 + .12 * np.sin(math.pi * t) ** .7
        for j in range(n): h = math.tau * j / n + 1.3 * t * (1 if i % 2 else -1); s = w * g.uniform(.8, 1.2); m.put(tube(C + U * (np.cos(h) * s)[:, None] + W * (np.sin(h) * s)[:, None] - np.c_[0 * t, 0 * t, .14 * g.uniform(0, 1) * np.sin(math.pi * t)], r, 6))
        for q in (e0, e1): m.put(lathe([(0, -.10), (.09, -.06), (.11, 0), (.09, .06), (0, .10)], 8), k.move(q))                                  # 两头的结
    return out


def parts():
    a = [here(*p.at(x, p.R)[:2], 0, -x) for i, x in enumerate(p.PIER) if i not in (1, len(p.PIER) - 2)]                      # 从前往后数第二根柱子上不挂：主镜头里它正好躲在第一盏后头，两盏看着像一盏
    at = [T @ here(0, -REACH, ZH) for T in a]; L = [M().put(m, k.move((0, 0, ZL - ZH))) for m in lantern()]; f = L[2]; f.C = [np.clip((f.arrays()[0][:, 2] - (ZL - ZH) + .07) / .34, 0, 1)]
    return {'吊灯_铁': Part('吊灯', [(L[0].put(chain()), '白铁')], at), '吊灯_琉璃': Part('玻璃', [(L[1], '灯玻璃')], at), '吊灯_火': Part('吊灯', [(f, '火')], at), '吊灯_弯钩': Part('吊灯', [(bracket(), '白铁')], a), **{n: Part('银线', [(m, '银')]) for n, m in strings().items()}}
