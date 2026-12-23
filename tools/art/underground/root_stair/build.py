"""蜡根石阶的东西：石阶、崖、当中的石柱、右边那道弯石阶，和从高处淌下来的蜡根。
用法：build.py      存 WORK/根.npz、WORK/灯.npy（根缝里透出来的光：位置、强弱）"""
import math, os, sys, time, numpy as np
import plan as p
import kit as k
from kit import M, fbm, noise1, ss, unit
from plan import A, at
sys.path.insert(2, os.path.join(p.HERE, '..', 'needle_ring'))
import rock, roots as r, walk as w
from rock import crust
GLOW = []          # 根缝里的光：(x, y, z, 强弱, 照多远)
def glow(q, s=1.0, far=2.6): GLOW.append((*np.asarray(q, float), s, far))


# ---------- 石阶 ----------
def riser(g, i, lo, up):
    """脚下那两级高台阶：一整排凿得很糙的大石头，踏面前沿崩过，石头之间开着缝。"""
    s0 = p.STEPS[i][0]; hw = float(p.half(s0)) + .15; x = np.arange(-hw, hw + .04, .055); t = np.r_[np.linspace(-.95, -.09, 13), [-.05, -.02, 0, .012, .03], np.linspace(.06, up - lo + .16, 9)]; X, T = np.meshgrid(x, t); cut = [-hw]
    while cut[-1] < hw: cut.append(cut[-1] + g.uniform(.45, 1.15))
    cut = np.array(cut); e = np.abs(X[..., None] + .05 * fbm(np.stack([T * 3, X * 0, X * 0], -1), 5 + i, 2)[..., None] - cut).min(-1); j = np.searchsorted(cut, X); front = np.clip(T, 0, None); back = np.clip(-T, 0, None); n = .055 * fbm(np.stack([X * 1.1, T * 1.1, 0 * X + i], -1), 21 + i, 3) + .045 * rock.facet(X, T, .30, .22, 31 + i) + .02 * rock.facet(X, T, .12, .10, 33 + i) + g.normal(0, .03, len(cut) + 1)[j]; chip = .10 * np.clip(fbm(np.stack([X * 2.6, 0 * X, 0 * X + i], -1), 41 + i, 3) - .05, 0, 1) * np.exp(-(T / .09) ** 2); groove = .045 * np.exp(-(e / .016) ** 2)
    f = T > 0; out = np.where(f, n, 0) - chip * 1.2 - np.where(f, groove, 0); z = up - np.where(f, front, 0) + np.where(f, 0, .22 * n) - chip * .8 - np.where(f, 0, groove); S = s0 + back - out; V = np.stack([S, X, z], -1); B = p.bend(V[..., 0].ravel(), -V[..., 1].ravel()); return k.grid(np.c_[B[:, :2], V[..., 2].ravel()].reshape(V.shape))
def stairs():
    g = k.rng(11); m = M()
    for i, (a, b, z) in enumerate(p.STEPS):
        if i == 0: continue
        up = z - p.STEPS[i - 1][2]
        if i <= 2: m.put(riser(g, i, p.STEPS[i - 1][2], z)); a = a + .9
        if b - a < .1: continue
        rows = np.linspace(a, b, max(1, round((b - a) / .62)) + 1); hw = float(p.half((a + b) / 2)) + .14
        for q, (c, d) in enumerate(zip(rows[:-1], rows[1:])):
            n = max(2, round(2 * hw / g.uniform(.42, .72))); x = -hw + np.r_[0, np.cumsum(np.exp(g.normal(0, .3, n)))]; x = -hw + (x + hw) / (x[-1] + hw) * 2 * hw; j = np.r_[0, g.normal(0, .03, n - 1), 0]
            for h in range(n): Q = np.array([(c + (g.normal(0, .014) if q == 0 else 0), x[h]), (d, x[h] + j[h]), (d, x[h + 1] + j[h + 1]), (c + (g.normal(0, .014) if q == 0 else 0), x[h + 1])]); t = w.stone(Q[::-1] if False else Q, 0.0, g, gap=.012, e=.028, deep=max(abs(up), .10) + .14); V0 = lambda V: np.c_[p.bend(V[:, 0], -V[:, 1])[:, :2], V[:, 2] + z]; m.put(orient(t), V0)
    return m
def orient(t):
    """(第几米, 左右) 里画的石板，顶面要朝上。"""
    V, F, C = t.tris(); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); top = np.abs(n[:, 2]) > .9 * np.linalg.norm(n, axis=1); F = F if n[top][:, 2].sum() > 0 else F[:, ::-1]; return M().add(V, F, C)
def ground():
    """脚下的石板地：大块、开着裂；右边断下去一截，碎石头和水洼，再往外掉进深处。"""
    x = np.arange(-5.6, 9.6, .058); y = np.arange(.5, 10.2, .058); X, Y = np.meshgrid(x, y); Q = np.stack([X, Y, 0 * X], -1); from scipy.spatial import cKDTree; g = k.rng(5); c = np.c_[g.uniform(-6, 2, 60), g.uniform(0, 6, 60)]; W = np.stack([X, Y], -1) + .10 * np.stack([fbm(Q * 1.4, 1, 3), fbm(Q * 1.4 + 9, 2, 3)], -1); d, j = cKDTree(c).query(W, 2); e = (d[..., 1] - d[..., 0]); t = g.normal(0, .022, (60, 2)); slab = ((W - c[j[..., 0]]) * t[j[..., 0]]).sum(-1) - .055 * np.exp(-(e / .045) ** 2) + .012 * fbm(Q * 3, 3, 3) + g.normal(0, .010, 60)[j[..., 0]]
    line = .62 + .30 * fbm(np.stack([Y * .9, 0 * Y, 0 * Y], -1), 7, 3) + .22 * (Y - 4.2) * (Y > 4.2); low = -.20 + .13 * rock.facet(X, Y, .75, .75, 8) + .09 * rock.facet(X, Y, .28, .28, 9) + .05 * fbm(Q * 1.3, 10, 3); root = np.interp(X, [-1, .7, 1.4, 2.2, 4, 6, 9], [7.0, 5.7, 5.3, 5.15, 5.0, 4.9, 4.8]); low = low - 5.5 * ss(.35, 3.4, Y - root) - .6 * ss(.2, .7, Y - root) - 1.6 * ss(6.0, 9, X) * 0; T = track(BIG[0]); d, i = cKDTree(T[:, :2]).query(W); low = np.maximum(low, T[i, 2] - .86 * T[i, 3] - .22 * np.maximum(d - .5 * T[i, 3], 0) ** 1.2 - 9 * ss(1.3, 2.4, d) + .5 * (low + .20) * ss(.1, .6, d)); h = np.where(X < line, np.maximum(slab, np.where(Y > 4.6, low - .1, -9)), low); m = k.grid(np.stack([X, Y, h], -1)); V, F, _ = m.tris(); V, F, _ = k.slim(V, F, 20000, agg=4); return V, F, np.ones(len(V))
def depths():
    """崖缝底下，看不太清的乱石。"""
    x = np.arange(-9, 24, .42); y = np.arange(7.5, 38, .42); X, Y = np.meshgrid(x, y); Q = np.stack([X, Y, 0 * X], -1); h = -4.8 + 1.5 * fbm(Q / 7, 61, 3) + .8 * rock.facet(X, Y, 2.2, 2.2, 62) + .35 * rock.facet(X, Y, .8, .8, 63) + 2.2 * np.exp(-(np.hypot(X - 1.3, Y - 11) / 3.4) ** 2); c = np.array([q[:3] for q in p.SIDE]); d = np.hypot(X[..., None] - c[:, 0], Y[..., None] - c[:, 1]); i = d.argmin(-1); h = np.maximum(h, np.minimum(c[i, 2] - .35 - 1.4 * np.clip(d.min(-1) - .5, 0, 9), 1.0)); m = k.grid(np.stack([X, Y, h], -1)); V, F, _ = m.tris(); V, F, _ = k.slim(V, F, 7000, agg=4); return V, F, np.ones(len(V))
def skirt(s0, s1, hw, fun, seed, deep=24.0):
    """石阶两边往下的石壁，一路斜着收进黑里。fun(s, 往右偏) → 点（高是踏面）。"""
    s = np.arange(s0, s1 + .01, .16); d = np.array([0, .05, .16, .34, .62, 1.0, 1.5, 2.2, 3.1, 4.4, 7.0, 10.5, 15.5, 24.0]); d = np.r_[d[d < deep], deep]; out = M()
    for e in (-1, 1):
        S, D = np.meshgrid(s, d); h = .10 + .20 * D ** .8 + .30 * np.minimum(D, 1.2) * rock.facet(S, D, .85, .7, seed + e) + .22 * np.minimum(D, 1) * fbm(np.stack([S / 1.2, D / .9, 0 * S + e], -1), seed + 3, 3) - .10 * (D < .02); B = fun(S.ravel(), e * (np.broadcast_to(hw(S.ravel()), S.size) + h.ravel())); B[:, 2] -= D.ravel() + .03; V = B.reshape(*S.shape, 3); V = V if e < 0 else V[:, ::-1]; out.put(k.grid(V))
    V, F, _ = out.tris(); return V, F, np.ones(len(V))


# ---------- 右边那道弯石阶 ----------
_Q = k.spline(p.SIDE, 40); _L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_Q[:, :2], axis=0), axis=1))]
def far(s, side):
    c = np.stack([np.interp(s, _L, _Q[:, i]) for i in range(3)], -1); d = .2; T = np.stack([np.interp(s + d, _L, _Q[:, i]) - np.interp(s - d, _L, _Q[:, i]) for i in (0, 1)], -1); T = unit(T); return np.c_[c[:, :2] + np.c_[T[:, 1], -T[:, 0]] * np.asarray(side)[:, None], c[:, 2]]
def side_stair():
    g = k.rng(71); m = M(); z = np.interp(np.arange(0, _L[-1], .01), _L, _Q[:, 2]); S = np.arange(0, _L[-1], .01); up = np.maximum.accumulate(z); b = [0.0]
    while b[-1] < _L[-1] - .12: j = np.searchsorted(up, np.interp(b[-1], S, up) + .17); b.append(min(S[min(j, len(S) - 1)], b[-1] + .62))
    for a, c in zip(b[:-1], b[1:]):
        top = float(np.interp(c, S, up)); hw = float(np.interp((a + c) / 2, _L, _Q[:, 3])); cut = [-hw, g.uniform(-.25, .25) * hw, hw]
        for l, h in zip(cut[:-1], cut[1:]): t = w.stone(np.array([(a, l), (c, l), (c, h), (a, h)]), 0.0, g, gap=.012, e=.03, deep=.36); m.put(orient(t), lambda V: np.c_[far(V[:, 0], -V[:, 1])[:, :2], V[:, 2] + top])
    return m


# ---------- 崖 ----------
WALLS = {
    '左': dict(no=1, wide=1.1, cell=.15, tris=24000, seg=(1.2, 4.2), rough=.42, fine=1.4, curves=[
        (-5.0, [(-7.6, -8), (-7.2, 0), (-7.0, 5), (-6.7, 9), (-6.6, 12.8), (-5.9, 15.6), (-5.15, 18.4), (-4.9, 21), (-5.3, 23.6), (-7.6, 25.8), (-10.6, 27.0)]),
        (3.0, [(-7.4, -8), (-7.0, 0), (-6.7, 5), (-6.3, 9), (-6.2, 12.8), (-5.6, 15.6), (-4.85, 18.4), (-4.62, 20.6), (-5.1, 23.2), (-7.4, 25.4), (-10.4, 26.6)]),
        (7.0, [(-7.0, -8), (-6.5, 0), (-6.1, 5), (-5.6, 9), (-5.3, 12.8), (-4.7, 15.6), (-4.15, 18.2), (-4.1, 20.0), (-4.9, 22.4), (-7.2, 24.8), (-10.2, 26.2)]),
        (15.0, [(-3.6, -8), (-2.6, 0), (-1.9, 5), (-1.6, 9), (-1.6, 12.8), (-1.2, 15.6), (-.9, 17.6), (-1.2, 19.4), (-2.6, 21.6), (-5.6, 24.0), (-9.4, 25.6)])]),
    '里': dict(no=2, wide=1.5, cell=.19, tris=34000, seg=(1.8, 6.5), rough=.55, fine=1.5, gate=True, curves=[
        (-17.0, [(-9.4, 24.0), (-10.8, 26.6), (-11.0, 30.6), (-9.6, 34.6), (-5.9, 36.8), (-2.0, 37.1), (3.0, 37.4), (8.1, 36.6), (12.0, 34.8), (15.1, 33.8), (16.9, 32.2), (17.2, 30.6), (17.5, 28.4), (19.4, 25.0), (22.4, 21.4)]),
        (-6.0, [(-9.4, 24.6), (-10.6, 27), (-10.8, 31), (-9.4, 35.2), (-5.8, 37.4), (-2.0, 37.7), (3.0, 38.1), (8.2, 37.2), (12.2, 35.4), (15.4, 34.4), (17.2, 32.8), (17.5, 31.2), (17.7, 29.0), (19.6, 25.6), (22.6, 22)]),
        (9.0, [(-9.0, 25), (-10.0, 27.4), (-10.0, 31.2), (-8.6, 34.9), (-5.5, 36.8), (-2.0, 37.3), (3.0, 37.8), (8.2, 36.9), (12.2, 35.2), (15.4, 34.3), (17.2, 32.8), (17.5, 31.2), (17.7, 29.0), (19.6, 25.6), (22.6, 22)]),
        (25.0, [(-4, 25), (-6, 28), (-6, 31), (-5, 33.2), (-2.6, 34.0), (0, 34.3), (3.4, 34.4), (7.2, 33.6), (10.4, 32.0), (12.8, 30.6), (14.4, 29.2), (15.0, 27.8), (15.6, 26.2), (17.4, 23.6), (20, 20.6)])]),
    '右': dict(no=3, wide=1.2, cell=.15, tris=26000, seg=(1.2, 4.2), rough=.45, fine=1.5, curves=[
        (-6.0, [(15.5, 24), (12.6, 21.4), (10.0, 18.6), (8.8, 15.6), (8.0, 12.6), (8.0, 9.4), (8.4, 6.2), (9.8, 3.4), (12.6, .6)]),
        (3.5, [(14.4, 24), (10.8, 21.4), (8.6, 18.4), (7.75, 15.4), (7.0, 12.4), (7.1, 9.2), (7.8, 6.0), (9.2, 3.2), (12, .4)]),
        (8.5, [(11.6, 24), (8.0, 21.2), (5.6, 18.2), (4.3, 15.2), (4.2, 12.2), (4.8, 9.2), (6.1, 6.2), (7.8, 3.6), (10.6, 1)]),
        (15.0, [(5, 24), (2.4, 21.4), (-.2, 18.6), (-1.2, 15.8), (-1.0, 12.8), (.4, 9.6), (2.4, 7.0), (4.8, 4.6), (7.6, 2.2)])]),
}
GATE = dict(mid=A(17.45, 31.4), T=unit(A(.08, -1.0)), half=.95, spring=1.75, crown=2.85, z=7.12); GATE['N'] = A(GATE['T'][1], -GATE['T'][0])
def gate_dist(X, Z): q = X - GATE['mid']; x, y, h = np.abs(q @ GATE['T']), q @ GATE['N'], Z - GATE['z']; a, c = GATE['half'] + .32, GATE['crown'] + .32; d = np.where(h < GATE['spring'], x - a, np.hypot(x, (h - GATE['spring']) * a / (c - GATE['spring'])) - a); return np.where(np.abs(y) < 4, d, 9.0)
def bulge(n, S, Z):
    """这面墙在 (沿墙几米, 多高) 往外鼓多少。"""
    c = WALLS[n]; h = crust(np.asarray(S, float), np.asarray(Z, float), c['wide'], 900 + c['no']); return np.minimum(h, .28 + 9 * ss(2.4, 4.5, np.abs(Z - 10))) if c.get('gate') else h          # 路边那一段别鼓到路上来
def cliffs():
    out = {}
    for n, c in WALLS.items():
        g = k.rng(900 + c['no']); wall = rock.Wall(c['curves']); z0, z1, a = wall.Z[0], wall.Z[-1], c['cell']; s = np.linspace(0, wall.long, int(wall.long / a) + 1); z = np.linspace(z0, z1, int((z1 - z0) / a / 1.15) + 1); S, Z = np.meshgrid(s, z); X, N = wall.at(np.interp(s, wall.s, wall.t), z); h = bulge(n, S, Z)
        if c.get('gate'): d = gate_dist(X, Z); h = h * ss(-.1, 1.8, d) - .10 * (1 - ss(0, .6, d))
        V, F, _ = k.grid(np.concatenate([X + N * h[..., None], Z[..., None]], -1)).tris(); q = V[F].mean(1); F = F[~(gate_dist(q[:, :2], q[:, 2]) < -.16)] if c.get('gate') else F; V, F, _ = k.slim(V, F, c['tris'], agg=4); out['崖_' + n] = (V, F, np.ones(len(V)))
    return out
def bark(T, Z):
    """石柱真正的面：大形上再加劈出来的棱角。根也顺着这层爬，不会时隐时现。"""
    T, Z = np.broadcast_arrays(np.asarray(T, float), np.asarray(Z, float)); X = p.pile(T, Z); d = .03; N = unit(np.cross(p.pile(T + d, Z) - p.pile(T - d, Z), p.pile(T, Z + d) - p.pile(T, Z - d))); U = (T % (2 * np.pi)) * 1.6; h = .20 * rock.facet(U, Z, .75, .9, 81) + .09 * rock.facet(U, Z, .3, .35, 82) + .06 * fbm(X * 1.5, 83, 3); return X + N * (h * (1 - .7 * ss(3.2, 5.2, Z)))[..., None]
def pile():
    T, Z = np.meshgrid(np.linspace(0, 2 * np.pi, 97), np.linspace(-5, 13.5, 150)); X = bark(T, Z); X[:, -1] = X[:, 0]; V, F, _ = k.grid(X).tris(); V, F, _ = k.slim(V, F, 11000, agg=4); return V, F, np.ones(len(V))


# ---------- 蜡根 ----------
GIANT = [          # 左边那一大片：图上的 (u, v, 离镜头多远, 多粗像素)，从脚往上
    [(-80, 640, 5.0, 26), (-30, 624, 4.96, 62), (10, 597, 5.0, 90), (36, 545, 5.12, 98), (54, 470, 5.45, 93), (76, 390, 5.75, 80), (96, 320, 6.0, 70), (126, 235, 6.35, 68), (172, 135, 6.7, 68), (228, 35, 7.0, 64), (280, -60, 7.2, 62), (320, -140, 7.3, 60)],
    [(356, 573, 6.0, 10), (330, 566, 6.03, 40), (290, 548, 6.08, 72), (242, 514, 6.08, 88), (197, 474, 6.0, 88), (160, 424, 5.95, 80), (139, 370, 5.9, 74), (137, 305, 5.9, 71), (152, 238, 5.95, 76), (184, 168, 6.05, 80), (230, 92, 6.2, 78), (286, 8, 6.4, 72), (340, -90, 6.7, 68)],
    [(346, 569, 6.25, 8), (320, 551, 6.3, 25), (286, 518, 6.4, 37), (250, 476, 6.5, 39), (212, 428, 6.6, 37), (186, 380, 6.65, 31), (172, 330, 6.7, 25), (168, 280, 6.78, 20), (176, 220, 6.85, 16)],
    [(362, 513, 9.7, 8), (340, 503, 9.5, 22), (316, 484, 9.1, 36), (294, 440, 8.7, 44), (286, 390, 8.5, 42), (290, 325, 8.4, 45), (284, 250, 8.3, 47), (276, 195, 8.2, 47), (296, 130, 8.2, 54), (338, 66, 8.3, 58), (374, 6, 8.5, 50), (402, -76, 8.6, 46)],
    [(268, 530, 7.0, 34), (234, 445, 7.1, 52), (206, 350, 7.1, 58), (206, 260, 7.2, 58), (240, 160, 7.3, 55), (295, 50, 7.5, 52), (345, -60, 7.7, 50)],
    [(350, 488, 10.2, 12), (324, 425, 9.8, 26), (312, 332, 9.5, 31), (326, 230, 9.4, 31), (352, 130, 9.4, 29), (384, 20, 9.5, 27), (408, -90, 9.6, 25)],
    [(356, 458, 11.4, 10), (337, 385, 11.0, 15), (344, 280, 10.8, 17), (362, 180, 10.7, 17), (384, 80, 10.7, 17), (404, -20, 10.8, 17), (420, -110, 10.9, 16)],
    [(-120, 225, 5.6, 58), (0, 184, 5.8, 68), (90, 148, 6.1, 64), (175, 78, 6.4, 60), (245, -20, 6.7, 56), (290, -120, 7.0, 52)],
    [(-120, 150, 5.9, 54), (10, 108, 6.1, 62), (110, 60, 6.4, 58), (190, -20, 6.8, 54), (240, -110, 7.1, 50)],
    [(-120, 70, 6.1, 52), (20, 34, 6.4, 56), (110, -24, 6.8, 52), (170, -100, 7.2, 48)],
    [(-110, 372, 5.5, 44), (-10, 306, 5.7, 50), (62, 262, 5.9, 50), (120, 192, 6.2, 46), (190, 90, 6.5, 44), (255, -10, 6.8, 42), (300, -100, 7.0, 40)],
    [(-90, 560, 5.2, 62), (-26, 430, 5.5, 64), (22, 330, 5.7, 58), (70, 236, 5.9, 54), (130, 136, 6.2, 50), (210, 20, 6.5, 48), (270, -90, 6.8, 46)],
    [(150, 500, 6.7, 22), (118, 440, 6.7, 34), (112, 360, 6.7, 40), (130, 270, 6.8, 42), (175, 170, 6.9, 42), (235, 60, 7.1, 40), (290, -50, 7.3, 38)],
    [(300, 508, 8.0, 18), (262, 440, 7.9, 30), (244, 350, 7.8, 36), (250, 250, 7.8, 38), (284, 150, 7.9, 37), (330, 40, 8.0, 36), (372, -70, 8.2, 34)],
]
BIG = [          # 从石柱上淌下来、搭上石阶右边、横过脚前的那一根，和它背后分出来的一根
    [(618, 330, 12.3, 22), (598, 368, 12.3, 26), (572, 402, 12.3, 30), (538, 428, 12.4, 33), (503, 446, 12.3, 36), (474, 459, 12.0, 39), (461, 474, 11.2, 42), (468, 490, 10.0, 46), (490, 506, 8.9, 50), (524, 519, 7.9, 54), (566, 532, 7.1, 58), (612, 545, 6.5, 62), (660, 560, 6.1, 66), (712, 580, 5.7, 70), (772, 606, 5.35, 74), (850, 634, 5.05, 78), (940, 653, 4.85, 82), (1040, 656, 4.75, 86), (1140, 650, 4.65, 92), (1240, 656, 4.5, 100), (1344, 678, 4.3, 108), (1500, 715, 4.05, 116), (1700, 760, 3.85, 120)],
    [(490, 505, 8.9, 20), (498, 502, 8.8, 26), (508, 498, 8.72, 30), (524, 494, 8.72, 33), (546, 492, 8.8, 35), (575, 491, 8.8, 37), (610, 497, 8.6, 39), (660, 512, 8.0, 42), (720, 536, 7.3, 46), (790, 562, 6.8, 50), (860, 590, 6.4, 52), (935, 618, 6.05, 50), (1010, 640, 5.75, 44), (1080, 655, 5.5, 30)],
]
def track(L, extra=0.0, m=0):
    """图上的一串点 → 世界里的 (点, 半径)；extra：顶上再往高处接几米。"""
    Q = np.array([(*at(u, v, y), px / 2 / p.F * y) for u, v, y, px in L]); e = Q[0]; Q = np.vstack([e + [-3.0, -.7, -.5, 0], e + [-1.5, -.4, -.2, 0], Q]) if L[0][0] < -85 else Q          # 从画面左边外头来的，接进崖里
    Q = np.vstack([Q, np.r_[Q[-1, :3] + unit(Q[-1, :3] - Q[-2, :3]) * extra, Q[-1, 3]]]) if extra else Q; long = np.linalg.norm(np.diff(Q[:, :3], axis=0), axis=1).sum(); return r.bend(Q, m or int(long / .085))
def gaps(T, g, n, eye=p.CAM):
    """粗根和粗根之间的缝里，从图那个镜头看得见的地方：挑 n 个点放光。"""
    C = np.vstack([t[:, :3] for t in T]); R = np.concatenate([t[:, 3] for t in T]); W = np.repeat(np.arange(len(T)), [len(t) for t in T]); i = g.integers(len(C), size=30000); Q = C[i] + unit(g.normal(0, 1, (30000, 3))) * (R[i] + g.uniform(.05, .13, 30000))[:, None]; Q = Q[(Q[:, 2] > .5)]; out = []
    for q in Q:
        d = np.linalg.norm(C - q, axis=1) - R; a = np.array([d[W == w].min() for w in range(len(T))]); a.sort()
        if a[0] < .045 or a[1] > .20: continue
        v = q - eye; l = np.linalg.norm(v); v /= l; k_ = (C - eye) @ v; miss = np.linalg.norm(C - eye - k_[:, None] * v, axis=1) - R
        if ((miss < .01) & (k_ < l - .05) & (k_ > 0)).any() or any(np.linalg.norm(q - o) < .42 for o in out): continue
        out.append(q)
        if len(out) >= n: break
    return out
def melted(s, R, long=.9):
    """根脚：不收尖，越到头越扁、越往两边摊，头上圆的。返回 (半径, 摊扁)。"""
    f = ss(long, 0, s); return R * np.sqrt(np.clip(1 - (1 - np.clip(s / (.9 * R.max()), 0, 1)) ** 2, .02, 1)), np.stack([1 + .35 * f, 1 - .62 * f], -1)
def giants(m, g):
    """左边那一大片。每一根都是两三股并着长的，身上还盘着细的；脚压扁了化在台阶上。"""
    for i, L in enumerate(GIANT):
        Q = track(L, 3.6); P = r.wander(Q[:, :3], .06, 700 + i, .8); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; big_ = Q[:, 3].max() > .20; R = Q[:, 3] * (1 + .10 * noise1(s / .55 + i, 720 + i)); R, flat = melted(s, R) if i < 2 else (R * np.clip(s / (2.2 * Q[:, 3].max()), .12, 1) ** .6, None)
        r.put(m, P, R * (.88 if big_ else 1), 700 + i, 24 if big_ else 14, lump=.12, flute=.10, twist=.35, ring=.030 if big_ else .020, flat=flat); e = np.linspace(.10 * s[-1] if i > 1 else .35, s[-1], 80); C = np.stack([np.interp(e, s, P[:, c]) for c in range(3)], -1); W = np.interp(e, s, R); _, E, U = r.frames(C)
        for j in range(6 if big_ else 2): thick = j < 2; a = 2 * np.pi * (j + g.random()) / (2 if thick else 4) + g.choice([-1, 1]) * g.uniform(.10, .34) * e + 1.0 * noise1(e / 2.2 + 7 * j, 7000 + 10 * i + j); h = np.clip(.62 + .7 * noise1(e / 1.6 + 3 * j, 7300 + 10 * i + j), .12, 1.1) * ss(0, .6, e - e[0]); q = W * (g.uniform(.48, .62) if thick else g.uniform(.18, .32)) * h; r.put(m, C + (E * np.cos(a)[:, None] + U * np.sin(a)[:, None]) * (W * .93 - q * .55)[:, None], q, 7600 + 10 * i + j, 12 if thick else 9, lump=.10, flute=.05, twist=.2, ring=.02 if thick else 0)
    wall = rock.Wall(WALLS['左']['curves']); f = r.face(wall, .0, lambda t, z: bulge('左', t, z)); up3 = wall.up(3.0)[:, 1]; up3 = up3[:int(np.argmax(up3))]; from scipy.ndimage import maximum_filter1d, uniform_filter1d          # 后头再垫一排细的，贴着崖的真面走，不然一截一截陷进石头里
    for i in range(34):
        y0 = g.uniform(3.4, 12.6); z = np.linspace(g.uniform(.2, 1.3), 11, 70); t = np.interp(y0 + 1.6 * np.linspace(0, 1, 70) * g.uniform(.2, 1), up3, wall.s[:len(up3)]); R = g.uniform(.05, .13); X = f(t, z); X[:, 0] = uniform_filter1d(uniform_filter1d(maximum_filter1d(X[:, 0], 17), 17), 11) + R * 1.1 + g.uniform(-.05, .40); P = r.wander(X, .05, 740 + i, 1.0); r.put(m, r.bend(P, 70), R * np.clip(np.linspace(.4, 3, 70), 0, 1), 740 + i, 8)
    [glow(q, .30, 1.9) for q in gaps([track(L, 3.6, 160) for L in GIANT], g, 22)]
    for x, y, z in ((-5.0, 8.2, 6.2), (-4.9, 6.6, 7.0), (-5.0, 9.8, 4.6), (-5.1, 11.2, 3.0), (-4.7, 10.4, 7.2)): glow((x, y, z), .8)
SEAM = [(172, 215, 24, 75, 1.0), (168, 322, 16, 34, .9), (205, 425, 32, 48, 1.0), (246, 466, 26, 26, .7), (292, 452, 18, 48, 1.0), (304, 486, 14, 24, .8), (302, 135, 26, 32, 1.0), (332, 108, 20, 22, .7), (356, 88, 16, 32, .6), (378, 60, 10, 44, .6), (76, 176, 46, 20, 1.0), (98, 160, 18, 12, 1.0), (100, 20, 40, 14, .9), (200, 45, 16, 28, .6), (216, 14, 16, 18, .7), (330, 14, 12, 18, .6), (232, 380, 12, 64, .8), (215, 345, 10, 28, .5), (12, 520, 22, 22, .6), (56, 560, 26, 26, .35),
        (1130, 662, 60, 24, .7), (1010, 652, 36, 16, .3), (640, 592, 30, 10, .28), (478, 504, 12, 22, .34), (540, 540, 30, 9, .25), (930, 660, 24, 14, .3)]          # 图上哪儿透光：(u, v, 横多宽, 竖多高, 多亮)
def seep(V, lines, wide, floor=0.0):
    """每个点自己透多少光：在图上亮的那几处，越贴着缝越亮。"""
    q = p.px(V); s = sum(w * np.exp(-((q[:, 0] - u) / a) ** 2 - ((q[:, 1] - v) / b) ** 2) for u, v, a, b, w in SEAM); near = r.seams(V, lines, wide); return np.clip(s * (floor + (1 - floor) * near) * (.75 + .6 * fbm(V * 5.0, 31, 3)), 0, 1) * (V[:, 1] > 3)
def main_root():
    """最粗的那一根拆成两截：上半截从石柱背后淌到石阶边，跟着石柱一起剖开；下半截的头顺着石阶边收细，接到栏杆上，平时埋在上半截里头。返回两截的 (点, 半径) 四列。"""
    Q = track(BIG[0]); P = np.c_[r.wander(Q[:, :3], .035, 760, .7), Q[:, 3]]; j = int(np.argmax(Q[:, 1] < 9.7)); y = np.array([14.8, 14.0, 13.2, 12.4, 11.6, 10.8]); s = np.array([p.s_at(q) for q in y]); K = np.c_[p.bend(s, p.half(s) + .10, .04), [.03, .055, .085, .125, .18, .24]]
    X = np.array([[*p.pile(np.array(th), np.array(z)), q] for th, z, q in ((2.2, 11.5, .05), (2.3, 9.0, .09), (2.42, 6.9, .12), (2.5, 5.2, .15), (2.55, 4.2, .18))]); e = np.arange(7, j + 9, 6); U = P[e]; U[:, 3] *= 1 - .30 * ss(j - 2, j + 8, e); U = np.vstack([X, U, [*P[j + 9, :3], P[j + 9, 3] * .68]])
    return r.bend(U, 2 * j + 70), r.bend(np.vstack([K, P[j::8]]), len(Q) - j + 60)
def big(m, g):
    P = main_root()[1]; r.put(m, P[:, :3], P[:, 3], 760, 24, lump=.20, flute=.09, twist=.3, ring=.034); Q = track(BIG[1]); r.put(m, r.wander(Q[:, :3], .035, 761, .7), Q[:, 3] * np.clip(np.arange(len(Q))[::-1] / 9, .15, 1), 761, 14, lump=.20, flute=.09, twist=.3, ring=.034)
    Q = track(BIG[0]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q[:, :3], axis=0), axis=1))]; e = np.linspace(3.2, s[-1], 110); C = np.stack([np.interp(e, s, Q[:, c]) for c in range(3)], -1); W = np.interp(e, s, Q[:, 3]); _, E, U = r.frames(C)
    for j in range(3): a = 2 * np.pi * (j + .5 * g.random()) / 3 + (-1) ** j * g.uniform(.20, .45) * e; q = W * g.uniform(.24, .40) * np.clip(.80 + .45 * noise1(e / 1.3 + 3 * j, 7930 + j), .45, 1.15) * ss(0, 3.0, e - e[0]) * ss(0, 1.2, e[-1] - e + .6); r.put(m, C + (E * np.cos(a)[:, None] + U * np.sin(a)[:, None]) * (W * 1.02 - q * .42)[:, None], q, 7960 + j, 12, lump=.12, flute=.05, twist=.2, ring=.02)
    T = unit(np.gradient(C, axis=0)); o = unit(np.cross(T, [0, 0, 1.0]))          # 贴地的两边化开：一滩挨着一滩，垫在根底下
    for i in range(46): j = int(g.uniform(.34, 1) * 109); d = 1 if i % 3 or C[j][1] > 6.2 else -1; q = C[j] + o[j] * d * W[j] * g.uniform(.55, 1.15); q[2] = C[j][2] - W[j] * .93; w_ = W[j] / .3; q[0] > BOX[1][0] - .2 and r.puddle(m, q, (g.uniform(.16, .46) * w_, g.uniform(.10, .22) * w_), 7700 + i, g.uniform(.035, .075) * w_, math.atan2(T[j][1], T[j][0]) + g.normal(0, .35), 1.0, 5, 22)
    for u, v, y in ((700, 520, 7.2), (1130, 700, 4.9), (610, 480, 9.0), (540, 470, 11.2)): glow(at(u, v, y), .25, 1.8)
def pile_roots(m, g):
    P = main_root()[0]; r.put(m, P[:, :3], P[:, 3], 760, 24, lump=.20, flute=.09, twist=.3, ring=.034)
    P = r.bend([at(724, 60, 10.9), at(712, 170, 10.6), at(684, 252, 10.5), at(640, 300, 10.7), at(603, 352, 11.2), at(576, 408, 12.0), at(530, 441, 12.7), at(490, 452, 12.6), at(470, 470, 11.6)], 90); r.rope(m, P, np.interp(np.linspace(0, 1, 90), [0, .35, .8, 1], [.22, .42, .30, .20]), 22, .066, 780, g, 7, .10, .8, .35, vary=.45)
    turn = lambda u: 2 * np.pi * u - .45 * math.cos(2 * np.pi * u)          # 朝着镜头的一面密一些
    for i in range(84): r.crawl(m, bark, turn((i + g.random() * .8) / 84), 12.8, 2.6 - 4.4 * g.random() ** .7, g.uniform(.045, .098), 1000 + i, g, 7 if i % 2 else 6, .18, .34, split=int(g.integers(1, 3)), out=.10 * (i % 3) / 2, spread=.55, calm=5.6)
    for i in range(30): z = g.uniform(4.2, 5.8); r.crawl(m, bark, turn((i + g.random()) / 30), z, z - g.uniform(3.4, 5.6), g.uniform(.022, .038), 1100 + i, g, 5, .18, .42, split=int(g.random() < .6), out=.0, spread=.7, calm=3.6)
    for i in range(26): th = g.uniform(0, 2 * np.pi); z = g.uniform(5.2, 8.4); q = p.pile(np.array(th), np.array(z)); o = A(math.cos(th), math.sin(th), 0); r.put(m, r.wander(r.bend([q - o * .05 - A(0, 0, .5), q + o * .05, q + o * g.uniform(.10, .22) + A(0, 0, .45), q + o * g.uniform(.25, .60) + A(0, 0, g.uniform(.8, 1.3))], 14), .04, 1150 + i, .3), g.uniform(.018, .036) * np.clip(1.1 - np.linspace(0, 1, 14), .08, 1), 1170 + i, 5, lump=.05, flute=0)
    for i in range(16): u = i / 16 * 2 * np.pi; z = [8.6, 6.9, 5.4, 4.2][i % 4]; q = p.pile(np.array(u), np.array(z)); glow(q + A(math.cos(u), math.sin(u), 0) * .10, .55, 1.6)
    for th, z in ((2.7, 3.4), (3.4, 3.2), (4.2, 3.3), (4.9, 3.5), (5.5, 3.3), (2.2, 3.3), (1.2, 3.3), (.2, 3.4)): q = p.pile(np.array(th), np.array(z)); glow(q + A(math.cos(th), math.sin(th), .1) * .16, .6, 1.9)
DOOR = p.FROM + 49.75, p.FROM + 51.15          # 右边那道弯石阶上到路边的口子，从第几米到第几米
def rails(m, g):
    """石阶两边的根，当栏杆；外头披着鱼骨一样的须子。右边那道弯石阶上来的地方断开一个口子。"""
    a, b = p.s_at(13.0), p.LONG - 2.6; S = np.arange(a, b, .12)
    for i, (e, s0, s1, wd) in enumerate(((-1, a, b + 9, .15), (1, p.s_at(12.7), DOOR[0], .13), (1, DOOR[1], b + 9, .13))): s = S[(S >= s0) & (S <= s1)]; X = p.bend(s, e * (p.half(s) + .08 + .06 * noise1(s / 1.1, 7 + e)), .0); X[:, 2] += .05 + .07 * noise1(s / .8, 9 + e); r.rope(m, X, wd * (1 + .30 * noise1(s / .9, 11 + e)) * np.clip(np.minimum(s - s0, s1 - s) / .9 + .2, 0, 1), 5, .072, (1180, 1220, 1260)[i], g, 6, .22, .85, .35, step=.17, tail=1.1 if s1 > b else .5, head=1.3 if i < 2 else .5)
    s = np.arange(p.s_at(14.5), b, .12); L = lambda s, e: (p.bend(s, e * (p.half(s) + .10), -.02), np.c_[p.across(s), 0 * s] * e); P, n = L(s, -1); long = s[-1] - s[0]; r.fringe(m, P, n + A(0, 0, -.35), int(long * 4.5), 1.0, .034, 1300, g, 5, 1.0, -.4, hi=(p.s_at(25.8) - s[0]) / long)
    for i, q in enumerate((s[s < DOOR[0] - .1], s[s > DOOR[1] + .1])): P, n = L(q, 1); r.fringe(m, P, n + A(0, 0, -.45), int((q[-1] - q[0]) * 6.5), 1.2, .034, 1700 + 40 * i, g, 5, 1.1, -.4)
    for q in np.arange(p.s_at(15), b, 2.3): e = -1 if q < p.s_at(26) and int(q) % 2 else 1; glow(p.bend(np.array([q]), np.array([e * (float(p.half(q)) + .28)]), -.25)[0], .40, 1.7)
def side_roots(m, g):
    """右边那道弯石阶边上披下来的一大把。"""
    G = np.array([at(u, v, y) for u, v, y in ((985, -40, 31.4), (930, 30, 30.6), (893, 105, 30.0), (882, 160, 29.6), (884, 200, 29.5), (892, 245, 29.3), (912, 305, 29.0), (944, 348, 28.6), (978, 388, 28.2), (1004, 428, 27.4), (1003, 466, 26.4), (984, 508, 25.0), (966, 560, 23.8), (975, 625, 22.6))]); P = r.bend(G, 90); r.rope(m, P, np.interp(np.linspace(0, 1, 90), [0, .22, .42, .68, 1], [.30, .50, 1.0, .62, .30]), 40, .092, 1400, g, 6, .03, .8, .22)
    r.fringe(m, P, A(.85, -.4, -.35), 130, 1.9, .050, 1450, g, 5, 1.1, .8, lo=.42, jitter=.07); r.fringe(m, P, A(-.4, -.6, -.9), 70, 2.3, .050, 1550, g, 5, 1.4, .6, lo=.28, hi=.78, jitter=.08)
    s = np.arange(.2, _L[-1], .15); hw = np.interp(s, _L, _Q[:, 3]); u = np.clip((s[-1] - s) / .5, .3, 1) ** .6
    for e, q in ((1, .115), (-1, .10)): X = far(s, e * (hw + .05 + .06 * noise1(s / 1.1, 5 + e))); X[:, 2] += .06 + .08 * noise1(s / .8, 7 + e); r.rope(m, X, q * u * (1 + .35 * noise1(s / .9, 3 + e)), 4, .050, 1470 + 20 * e, g, 6, .22, .85, .35, step=.17)
    for j in np.linspace(6, 84, 9).astype(int): glow(P[j] + A(.1, .25, 0), 1.0, 3.0)
VEILS = [(-4.6, 1.15, 40), (.4, .95, 32), (5.4, 1.25, 42), (9.6, .9, 30), (13.6, .75, 22)]          # 最里头崖上一帘帘淌下来的：在 x 多少、半宽、几根
def falls(m, g):
    P = r.bend([(-2.0, 35.0, 23), (-1.4, 35.7, 17.4), (-2.8, 36.2, 14.4), (-5.0, 36.0, 11.6), (-4.7, 36.05, 9.8), (-3.6, 36.55, 8.6), (-2.2, 36.85, 8.1), (-.6, 36.95, 7.9)], 100); r.rope(m, P, np.interp(np.linspace(0, 1, 100), [0, .3, .6, .82, 1], [.8, .6, .5, .62, .30]), 22, .068, 1600, g, 5, .05, .5, .45, step=.22, tail=2.4); r.fringe(m, P, A(0, -.8, -.6), 40, 1.5, .040, 1660, g, 5, 1.3, .7, lo=.2, hi=.95)
    wall = rock.Wall(WALLS['里']['curves']); f = r.face(wall, .02, lambda t, z: bulge('里', t, z)); mid = wall.up(9.0); ok = mid[:, 1] > 30
    for i, (x, wd, n) in enumerate(VEILS):
        t0 = float(wall.s[np.where(ok, np.abs(mid[:, 0] - x), 99).argmin()]); r.veil(m, f, t0, wd, n, 25.5, 7.9 - .5 * (i > 2), .072, 1700 + 50 * i, g, 5, .24, .42)
        for z in (9.0, 10.2, 11.6, 13.2, 15.5): glow(f(np.array(t0 + g.normal(0, .35) * wd), np.array(z)) + A(0, -.02, 0), .9, 2.6)
    left = rock.Wall(WALLS['左']['curves']); f = r.face(left, .0, lambda t, z: bulge('左', t, z)); y = left.up(3.0)[:, 1]          # 左边崖上几缕细的
    for i in range(13): t0 = float(np.interp(g.uniform(12.5, 20.0), y[:np.argmax(y)], left.s[:np.argmax(y)])); r.crawl(m, f, t0, g.uniform(6, 12), g.uniform(1.6, 3.4), g.uniform(.014, .032), 2000 + i, g, 5, .22, .45, split=2, out=.0, tone=.8, sprout=.12)
BOX = A(-5.5, 3.7, -.12), A(1.1, 8.6, 1.5)          # 脚前这几级，蜡化成一片；再往上只有一滩滩薄的
def ground_(X, Y):
    """脚下多高、在路上第几米。出了石阶两边就是地面。"""
    from scipy.spatial import cKDTree
    Q = np.stack([X, Y], -1); i = cKDTree(p._P[:, :2]).query(Q)[1]; n = p.across(p._S)[i]; d = Q - p._P[i, :2]; s = p._S[i] + d[..., 0] * -n[..., 1] + d[..., 1] * n[..., 0]; return np.where(np.abs((d * n).sum(-1)) < p.half(s) + .14, p.tread(s), 0.0), s
def spill():
    """脚前几级台阶上的蜡：一滩滩，从沿上翻下去的一股股，粗根脚下洇开的一圈。"""
    g = k.rng(77); S = p.STEPS; z = [q[2] for q in S]; F = lambda u, v, h: A((u - p.W / 2) / p.F * (1.5 - h) * p.F / (v - p.HORIZON), (1.5 - h) * p.F / (v - p.HORIZON), h); B, L, R = [], [], []; edge = lambda n: S[n][0] if n else -9.0; down = lambda x, y: tuple(float(v[0]) for v in ground_(A(x), A(y))); level = lambda s: int(np.clip(np.searchsorted(p._E, s, side='right') - 1, 0, len(S) - 1))
    for u, v, n, a, b, t in [(66, 730, 0, .62, .34, .040), (230, 712, 0, .44, .15, .034), (400, 702, 0, .50, .16, .036), (560, 678, 0, .62, .17, .032), (680, 670, 0, .36, .11, .03), (18, 702, 0, .38, .22, .045), (120, 628, 1, .34, .20, .040), (240, 624, 1, .60, .17, .034), (420, 620, 1, .30, .12, .025), (545, 610, 1, .40, .13, .03), (650, 604, 1, .30, .12, .03), (160, 565, 2, .50, .22, .06), (420, 566, 2, .34, .09, .030), (590, 562, 2, .36, .11, .04), (296, 571, 2, .45, .15, .06), (300, 556, 2, .45, .20, .07), (500, 548, 3, .28, .09, .03), (400, 531, 4, .28, .12, .03), (470, 528, 4, .22, .11, .03), (360, 518, 4, .25, .15, .04)]: B.append((*F(u, v, z[n]), a, b, t, g.normal(0, .15), edge(n)))
    for n in range(1, 8):          # 两根粗的当中，一级一级往下淌
        for _ in range(5): s = g.uniform(S[n][0] + .05, S[n][1]); q = p.bend(np.array([s]), np.array([-float(p.half(s)) + g.uniform(.0, .9)]))[0]; B.append((q[0], q[1], z[n], g.uniform(.12, .32), g.uniform(.08, .18), g.uniform(.03, .055), g.uniform(-.6, .6), edge(n)))
    spot = lambda n, u: float(np.interp(u, p.px(np.c_[p.bend(np.full(200, S[n][0]), np.linspace(-2.6, 2.6, 200))[:, :2], np.full(200, z[n])])[:, 0], np.linspace(-2.6, 2.6, 200)))          # 第 n 级的沿上、图里横坐标 u 的地方，在路中间往右几米
    def lip(n, side, back=0.0): return p.bend(np.array([S[n][0] - .035 + back]), np.array([side]))[0][:2]
    def out(n, side): return unit(np.r_[lip(n, side) - lip(n, side, .15), 0])[:2]
    def flow(n, side, r_):          # 粗粗一股从沿上翻下去，落地化开
        e, o, up, lo = lip(n, side), out(n, side), z[n], z[n - 1]; h = up - lo; L.append([(*lip(n, side, .16), up, 1.5 * r_), (*(e - o * .02), up - .012, 1.4 * r_), (*(e + o * .01), up - .30 * h, .85 * r_), (*(e + o * .018), up - .72 * h, .72 * r_), (*(e + o * .03), lo + .012, 1.7 * r_)])
        B.append((*lip(n, side + g.normal(0, .5) * r_, .10), up, g.uniform(4, 8) * r_, 2.6 * r_, .026, g.normal(0, .15), edge(n))); B.append((*(e + o * .08), lo, g.uniform(4, 7) * r_, 3.0 * r_, .034, g.normal(0, .2), edge(n - 1)))
    def heap(n, side, r_):          # 沿上只挂着几道细的，落到底下堆成一摊，越往下越宽
        e, o, up, lo = lip(n, side), out(n, side), z[n], z[n - 1]; h = up - lo; B.append((*(e + o * .05), lo, g.uniform(6, 10) * r_, 3.4 * r_, .036, g.normal(0, .15), edge(n - 1))); B.append((*(e + o * .02), lo + .02, 2.6 * r_, 2.0 * r_, .30 * h, 0, edge(n - 1)))
        for d in g.permutation([-1.7, -.5, .6, 1.8])[:int(g.integers(2, 4))]: q = side + d * r_ * g.uniform(.8, 1.4); t = side + .35 * d * r_; top = up if g.random() < .7 else up - g.uniform(.2, .45) * h; L.append([(*lip(n, q, .05), top, .30 * r_), (*(lip(n, q) + o * .004), top - .02, .30 * r_), (*(lip(n, (q + t) / 2) + o * .012), lo + .48 * h, .36 * r_), (*(lip(n, t) + o * .02), lo + .16 * h, .75 * r_)])
        B.append((*lip(n, side, .08), up, g.uniform(3, 7) * r_, 1.8 * r_, .020, g.normal(0, .15), edge(n)))
    def bead(n, side, r_, far):          # 没淌到底，梢头收尖
        e, o, up = lip(n, side), out(n, side), z[n]; h = up - z[n - 1]; L.append([(*lip(n, side, .06), up, 1.2 * r_), (*(e - o * .01), up - .012, 1.2 * r_), (*(e + o * .008), up - .4 * far * h, .8 * r_), (*(e + o * .01), up - far * h, .006)]); B.append((*lip(n, side + g.normal(0, 2) * r_, .06), up, g.uniform(4, 10) * r_, 2.2 * r_, .018, g.normal(0, .1), edge(n)))
    for f, n, u, r_ in ((flow, 1, 408, .058), (heap, 1, 494, .040), (heap, 1, 594, .052), (heap, 1, 236, .050), (flow, 1, 96, .036), (heap, 2, 330, .046), (heap, 2, 440, .050), (heap, 2, 556, .040), (heap, 2, 622, .052), (flow, 2, 214, .034), (heap, 2, 150, .050)): f(n, spot(n, u), r_)
    for _ in range(26): n = int(g.choice([1, 1, 2])); hw = float(p.half(S[n][0])); bead(n, g.uniform(-hw, hw), g.uniform(.010, .022), g.uniform(.2, .75) ** 1.3)
    for b in list(B[:7]):          # 脚前那几滩是一层叠一层的
        for _ in range(4): t = g.uniform(0, 6.3); B.append((b[0] + .55 * b[3] * math.cos(t), b[1] + .55 * b[4] * math.sin(t), b[2] + .7 * b[5], b[3] * g.uniform(.25, .5), b[4] * g.uniform(.3, .6), b[5] * .8, g.normal(0, .3), b[7]))
    for i, n, c in ((0, .40, 22), (1, .34, 26), (2, .3, 8), (3, .25, 10), (4, .25, 9)):          # 粗根悬着的地方垂下来的，和脚下洇开的一圈
        Q = track(GIANT[i]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q[:, :3], axis=0), axis=1))]; R.append((Q[::1, :3], (Q[:, 3] * (1 - (.60 if i < 2 else .2) * ss(.9, 0, s)) * np.clip(s / (1.2 * Q[:, 3].max()) + .3, 0, 1) - .02)[::1])); Q = Q[:int(len(Q) * n)]; T = unit(np.gradient(Q[:, :3], axis=0)); o = unit(np.cross(T, [0, 0, 1.0]))
        for _ in range(c):
            j = int(g.uniform(.02, .98) * (len(Q) - 1)); e = g.choice([-1, 1], p=[.3, .7]); a = g.uniform(.4, 1.3); w_ = Q[j, 3]; at_ = Q[j, :3] + o[j] * e * w_ * .92 * math.cos(a) - A(0, 0, 1) * w_ * .92 * math.sin(a); f, s_ = down(*at_[:2]); h = at_[2] - f; q = w_ * g.uniform(.05, .12); t = o[j] * e * g.uniform(.03, .10)
            if .03 < h < .5: L.append([(*(at_ + A(0, 0, .5 * q)), 2.0 * q), (*(at_ + t * .5 - A(0, 0, .35 * h)), .8 * q), (*(at_ + t * .9 - A(0, 0, .8 * h)), .7 * q), (*(at_ + t * 1.2 - A(0, 0, h - .01)), 1.6 * q)])
            if h < .5: B.append((*(at_ + t * 1.4)[:2], f, q * g.uniform(3.5, 8.0), q * g.uniform(2.2, 4.5), g.uniform(.026, .045), g.uniform(-.5, .5), edge(level(s_))))
        for j in range(0, int(len(Q) * (.5 if i < 2 else .25)), 3): f, s_ = down(*Q[j, :2]); Q[j, 2] - .8 * Q[j, 3] - f < .12 and B.append((*Q[j, :2], f, Q[j, 3] * g.uniform(1.25, 1.7), Q[j, 3] * g.uniform(1.15, 1.5), g.uniform(.05, .08), g.uniform(0, 3), edge(level(s_))))
    Q = track(BIG[0]); R.append((Q[:, :3], Q[:, 3] * .93)); T = unit(np.gradient(Q[:, :3], axis=0)); o = unit(np.cross(T, [0, 0, 1.0]))
    for _ in range(60):          # 横着那一根，靠石阶这边
        j = int(g.integers(len(Q))); q = Q[j, :3] + o[j] * g.choice([-1, 1]) * Q[j, 3] * g.uniform(.6, 1.2)
        if not (BOX[0] + .2 < q).all() or not (q < BOX[1] - .2).all(): continue
        f, s_ = down(*q[:2]); w_ = Q[j, 3] / .3; B.append((*q[:2], f, g.uniform(.12, .36) * w_, g.uniform(.09, .20) * w_, g.uniform(.03, .06), math.atan2(T[j][1], T[j][0]) + g.normal(0, .35), edge(level(s_))))
    return r.pool(B, L, R, ground_, *BOX, 1801, 42000)
def thin(m, g):
    """再往上的台阶：一滩滩薄的。"""
    for i in range(46):
        s = g.uniform(p.s_at(6.6), p.s_at(16)); e = g.choice([-1, 1]); q = p.bend(np.array([s]), np.array([e * float(p.half(s)) * g.uniform(.45, .98)]))[0]; q[2] = float(p.tread(s)) + .003; z = g.uniform(.12, .34), g.uniform(.07, .16); t, a = g.uniform(.02, .045), g.uniform(0, 3); q[1] > BOX[1][1] - .1 and r.puddle(m, q, z, 1900 + i, t, a, 1.0, 4, 18)
def exit_(m, g):
    """崖缝口上挂着的几股。"""
    G = GATE; b = A(*G['mid'], G['z'])
    for e in (-1,): r.rope(m, r.bend([b + A(*(G['T'] * e * 1.5 + G['N'] * .5), q) for q in (-.3, 1.2, 2.6)] + [b + A(*(G['T'] * e * .8 + G['N'] * .55), 4.2), b + A(*(G['T'] * e * 1.4 + G['N'] * .5), 7.5)], 60), .28, 9, .07, 2300 + e, g, 7, .10, .6, .5)
    for i, (x, q) in enumerate(((-1.25, .75), (-1.02, .30), (-.80, .50), (1.30, .55), (1.12, .22))): r.icicle(m, b + A(*(G['T'] * x + G['N'] * .42), 3.25 - .30 * x * x), q, .030 + .02 * q, 2340 + i, 6)
    glow(b + A(*(G['N'] * -1.6), 1.4), 3.0, 6.0); glow(b + A(*(G['N'] * .9 + G['T'] * 1.2), 2.2), .30, 2.5); glow(b + A(*(G['N'] * .7 - G['T'] * 1.3), 1.2), .8, 2.5)


def lit(n, V, F, C):
    """根_左、根_大多带一列：自己透多少光。"""
    if n == '根_左': return V, F, np.c_[C, seep(V, [(Q[:, :3], Q[:, 3]) for Q in (track(L, 3.6, 200) for L in GIANT)], .055)]
    if n == '根_大': return V, F, np.c_[C, seep(V, [(Q[:, :3], Q[:, 3]) for Q in map(track, BIG)], .10, .8)]
    return V, F, C
def build():
    t = time.time(); g = k.rng(1); o = {}; say = lambda s: print(s, round(time.time() - t, 1), flush=True)
    o['阶'] = stairs().tris(); V, F, C = side_stair().tris(); o['阶_右'] = V, F, C * 2.4; o['地'] = ground(); o['深'] = depths(); a = p.s_at(6.8); o['壁'] = skirt(a, p.LONG, lambda s: p.half(s) + .10, lambda s, e: np.c_[p.bend(s, e)[:, :2], p.tread(s)], 41); o['壁_右'] = skirt(0, _L[-1], lambda s: np.interp(s, _L, _Q[:, 3]), far, 51, 4.0); say('石阶')
    o.update(cliffs()); o['柱'] = pile(); say('崖'); G = GATE; b = A(*G['mid'], G['z']); o['门'] = w.gate(b, G['T'], G['N'], G['half'], G['spring'], G['crown'], frame=.34, seed=9).tris(); o['洞'] = w.tube(b, G['T'], G['N'], G['half'] + .04, G['spring'], G['crown'] + .08, [(-.02, 0, 0, 1), (1.5, 0, 0, 1), (3.2, -.3, 0, .95), (6, -1.4, 0, .9)], 33)
    q = M(); [q.put(k.crag(300 + i, A(*g.uniform(.10, .34, 2), g.uniform(.10, .24)), 90), k.move((x, y, -.22), 1.0, rz=g.random() * 6)) for i, (x, y) in enumerate(np.c_[g.uniform(.9, 7.5, 46), g.uniform(2.2, 4.6, 46)])]; o['碎'] = q.tris()
    for n, f in (('根_左', giants), ('根_大', big), ('根_柱', pile_roots), ('根_栏', rails), ('根_右', side_roots), ('根_里', falls), ('根_薄', thin), ('根_门', exit_)): m = r.Strands(); f(m, k.rng(sum(map(ord, n)))); o[n] = m.tris(); o[n] = lit(n, *o[n]); say(n + ' ' + str(len(o[n][1])))
    o['根_滩'] = spill(); say('根_滩 ' + str(len(o['根_滩'][1])))
    k.save(f'{p.WORK}/根.npz', {n: (*v[:3], None) for n, v in o.items()}); np.save(f'{p.WORK}/灯.npy', np.array(GLOW)); print({n: len(v[1]) for n, v in o.items()}, '共', sum(len(v[1]) for v in o.values()), '光', len(GLOW))


if __name__ == '__main__': build()
