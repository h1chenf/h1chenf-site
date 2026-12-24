"""崖壁：黑玄武岩，一根根石柱挨着站，断得一高一低，断口是平的，接得到上头的光。
先在俯视图上把崖占的那一圈切成碎块（泰森多边形），一块就是一根柱子；墙越往上越往里退，靠外的柱子就断得矮，露出一级级平顶。
每根柱子再横着断成几截，每一截是倒了棱、磕了角的一块石头，错开一点。看不见的面打光的时候扔掉（room.py）。
用法：rock.py [只要哪几面，用逗号隔开]      存 WORK/崖.npz"""
import sys, time, numpy as np
import plan as p
import kit as k
from kit import M, fbm, ss, unit
from plan import A

# ---------- 墙：[(高, 平面上的点...)]，顺时针绕湖一圈，湖总在右手边。每个高度的点数一样，一一对应 ----------
# sheet：背后那层只垫到多高；a：柱子多粗；seg：一截最短、平均多长；slab、slant、few：斜着叠的长石头，多宽多长、歪几度、空掉几成；back：往山里头填多深；skirt：脚下往湖里再撒几米断桩；e：棱倒多宽；rough：顶上高低差几米；step：成片地断，每隔几米高一级平台
WALLS = {
    '左下': dict(no=0, a=1.7, seg=(1.8, 6.5), back=17, skirt=.8, e=.075, rough=.55, step=13.0, cap=True, sheet=16.0, slab=(1.25, 7.5), slant=4.0, few=.55, curves=[
        (-2.0, [(-80, -72), (-62, -57), (-52.5, -46), (-45.5, -40.5), (-38.5, -38), (-33.5, -37.5), (-29, -38), (-24, -37.3), (-21.2, -34.4), (-25, -27.5), (-30.4, -20.6), (-33.4, -13), (-36.4, -5), (-40.4, 3), (-44, 12.5), (-46.2, 22), (-53, 31)]),
        (12.0, [(-75, -61), (-60.8, -48), (-52, -36.5), (-47, -30), (-41, -30), (-36.5, -30), (-31, -32.5), (-25.4, -35.2), (-22.2, -33.8), (-26.6, -26.6), (-31.8, -19.6), (-35, -12.8), (-37.8, -5.6), (-41.6, 2.8), (-45.4, 12.6), (-47.6, 22), (-54, 30.5)]),
        (21.7, [(-71.5, -53), (-60.5, -40), (-53, -29.5), (-49.8, -22.6), (-42, -25), (-37.9, -22.4), (-31.4, -28.2), (-25.6, -33.7), (-22.9, -33.4), (-28.6, -25.4), (-33.6, -18.6), (-36.6, -12.8), (-39.2, -6.2), (-42.9, 2.6), (-46.7, 12.7), (-48.6, 22), (-54.6, 30)])]),
    '左上': dict(no=1, a=1.95, seg=(1.8, 7.0), back=5.5, skirt=.5, e=.085, rough=1.2, step=10.0, arch=True, curves=[
        (20.5, [(-72, -52), (-61, -39), (-54.5, -28.5), (-50.6, -21.0), (-48.2, -18.05), (-44.8, -15.75), (-43.9, -11.0), (-45.2, -4.0), (-47.6, 4.5), (-49.6, 13.5), (-50.9, 21.5), (-52.6, 26.5), (-59, 29.5), (-67, 31)]),
        (48.0, [(-70, -50), (-58, -38), (-51.5, -28.5), (-48.6, -22.0), (-46.9, -18.0), (-44.8, -14.6), (-45.2, -9.5), (-47.0, -2.5), (-49.4, 5.5), (-51.2, 14.0), (-52.0, 22.0), (-53.6, 27), (-60, 30), (-68, 31)])]),
    '左凹': dict(no=2, a=2.6, seg=(5, 18), back=5, skirt=1.0, e=0, rough=5, curves=[
        (-2.0, [(-55, 33), (-59.5, 36), (-60, 42), (-55, 46.5), (-48, 45)]),
        (48.0, [(-60, 31), (-64, 36), (-64.5, 44), (-60, 49), (-53, 48)])]),
    '左后': dict(no=3, a=2.2, seg=(4, 14), back=8, skirt=2.5, e=.09, rough=2.0, step=14.0, curves=[
        (-2.0, [(-53, 46), (-46, 39.5), (-39.5, 38), (-33.5, 43), (-30.0, 52), (-29.5, 62), (-33, 74), (-40, 86), (-54, 94)]),
        (14.0, [(-56, 49), (-50, 42.5), (-44, 41), (-38, 45.5), (-35.0, 54), (-34.5, 64), (-38, 76), (-46, 88), (-58, 97)]),
        (48.0, [(-60, 52), (-54.5, 45.5), (-49, 44), (-43.5, 48.5), (-40.5, 57), (-40.5, 67), (-44, 79), (-52, 91), (-64, 100)])]),
    '远': dict(no=4, a=4.4, seg=(8, 26), back=9, skirt=3, e=0, rough=8, curves=[
        (-2.0, [(-62, 100), (-56, 118), (-52, 136), (-50, 156), (-44, 172), (-30, 180), (-14, 178), (0, 184), (14, 196), (30, 204), (48, 206), (66, 200), (78, 184), (80, 162), (74, 140)]),
        (48.0, [(-68, 104), (-62, 122), (-58, 140), (-56, 160), (-48, 178), (-32, 187), (-14, 185), (0, 191), (14, 203), (30, 212), (50, 214), (70, 207), (84, 189), (87, 165), (81, 142)])]),
    '远_一': dict(no=9, a=3.0, seg=(6, 20), back=9, skirt=2.5, e=0, rough=4, step=12.0, ring=(-33.5, 141.0, 9.2, 6.6)),
    '远_二': dict(no=10, a=2.4, seg=(6, 18), back=7, skirt=2.0, e=0, rough=4, step=12.0, ring=(-13.5, 119.0, 6.6, 4.9)),
    '远_三': dict(no=11, a=2.6, seg=(6, 18), back=7, skirt=2.0, e=0, rough=4, step=10.0, ring=(41.0, 158.0, 7.4, 5.4)),
    '右后': dict(no=5, a=3.1, seg=(6, 20), back=8, skirt=3, e=0, rough=7, curves=[
        (-2.0, [(68, 128), (60, 117), (54.5, 106), (53.5, 95), (56, 85), (63, 78), (74, 74), (84, 70)]),
        (48.0, [(76, 130), (68, 119), (62, 107), (61, 96), (63, 87), (69, 80), (79, 75), (88, 71)])]),
    '右': dict(no=6, a=2.3, seg=(4, 15), back=9, skirt=2.5, e=.09, rough=2.0, step=13.0, curves=[
        (-2.0, [(84, 71), (70, 66), (57, 56), (48.5, 45), (43.5, 33), (40.5, 20), (40, 8), (42.5, -4), (48, -15), (57, -25), (70, -34)]),
        (12.0, [(86, 74), (73, 69), (61, 59), (53, 48), (47.5, 35.5), (44.5, 22), (44, 9), (46, -3), (51, -13.5), (60, -23), (72, -32)]),
        (48.0, [(92, 82), (80, 77), (70, 68), (63, 57), (57, 43), (53.5, 28), (52.5, 13), (53.5, 0), (57, -11), (65, -20), (76, -29)])]),
    '右缺': dict(no=8, a=2.8, seg=(5, 18), back=5, skirt=1.5, e=0, rough=5, curves=[
        (-2.0, [(66, -30), (66, -40), (58, -47), (46, -50.5), (34, -52), (22, -52.6)]),
        (48.0, [(74, -25), (74, -40), (64, -50), (50, -54), (36, -55.4), (22, -55.6)])]),
    '右前': dict(no=7, a=.92, back=5, slab=(.86, 3.9), slant=-15.0, curves=[
        (-2.0, [(30, -52.5), (16, -52), (4.9, -50.9), (-4.4, -49.8), (-7.0, -51.6), (-5.6, -55.2), (-0.6, -60), (7.4, -67)]),
        (18.0, [(30, -54), (16, -53.2), (6.3, -51.9), (-1.6, -50.7), (-4.4, -52.0), (-3.0, -55.6), (2.2, -61), (9.4, -68)]),
        (48.0, [(30, -55), (17, -54.6), (8.9, -53.1), (1.4, -51.5), (-1.7, -52.6), (-0.4, -56), (4.0, -62), (11.0, -69)])]),
}


def ring(x, y, r0, r1, seed):
    """单立的一根大柱子，一圈轮廓：脚下半径 r0，顶上 r1。首尾多接一段，免得留缝。"""
    a = -np.arange(11) * 2 * np.pi / 9; w = 1 + .16 * k.noise1(np.arange(11) % 9 * 1.7, seed); return [(z, [(x + r * q * np.cos(t), y + r * q * np.sin(t)) for t, q in zip(a, w)]) for z, r in ((-2.0, r0), (12.0, .5 * r0 + .5 * r1), (48.0, r1))]
for _w in WALLS.values():
    if 'ring' in _w: _w['curves'] = ring(*_w['ring'], _w['no'])


class Wall:
    """几条轮廓上下放样成一面墙。"""
    def __init__(s, curves):
        from scipy.interpolate import PchipInterpolator, CubicSpline
        s.Z = np.array([z for z, _ in curves], float); s.n = len(curves[0][1]); s.t = np.linspace(0, s.n - 1, 24 * (s.n - 1) + 1); s.up = PchipInterpolator(s.Z, np.stack([CubicSpline(np.arange(s.n), np.array(c, float))(s.t) for _, c in curves]), axis=0)
    def deep(s, P, z):
        """平面上的点在高 z 那条轮廓里头多深（负的在湖那边），离轮廓两头多近。"""
        from scipy.spatial import cKDTree
        R = s.up(np.clip(z, s.Z[0], s.Z[-1])); T = unit(np.gradient(R, axis=0)); i = cKDTree(R).query(P)[1]; o = P - R[i]; return -(o[:, 0] * T[i, 1] - o[:, 1] * T[i, 0]), np.minimum(i, len(R) - 1 - i)
    def top(s, P, n=24):
        """这一点上，崖有多高（湖那边的给 -99）；脚下那条轮廓里头多深；是不是在轮廓的两头外面。"""
        Z = np.linspace(s.Z[0], s.Z[-1], n); D = np.array([s.deep(P, z)[0] for z in Z]); low, end = s.deep(P, s.Z[0]); h = np.full(len(P), -99.0)
        for a in range(n - 1): m = D[a] > 0; f = np.clip(D[a] / np.maximum(D[a] - D[a + 1], 1e-6), 0, 1); h = np.where(m, np.where(D[a + 1] > 0, Z[a + 1], Z[a] + f * (Z[a + 1] - Z[a])), h)
        return h, low, end < 3


def cells(g, box, a, bare=.24):
    """俯视的一格格：点阵挪一挪、拿掉几个，大小就不一样了。返回一串逆时针的多边形。"""
    from scipy.spatial import Voronoi
    n = np.ceil((np.array(box[1]) - box[0]) / a).astype(int); q = np.stack(np.meshgrid(np.arange(n[0]), np.arange(n[1])), -1).reshape(-1, 2).astype(float); q[:, 0] += .5 * (q[:, 1] % 2); q = np.array(box[0]) + (q + g.uniform(-.36, .36, q.shape)) * a; q = q[g.random(len(q)) > bare]; V = Voronoi(q); out = []
    for i in range(len(q)):
        r = V.regions[V.point_region[i]]
        if -1 in r or len(r) < 3: continue
        v = V.vertices[r]; c = v.mean(0)
        if np.linalg.norm(v - c, axis=1).max() > 2.4 * a: continue
        v = v[np.argsort(np.arctan2(*(v - c).T[::-1]))]; keep = [v[0]]; [keep.append(x) for x in v[1:] if np.linalg.norm(x - keep[-1]) > .22 * a]; v = np.array(keep if np.linalg.norm(keep[0] - keep[-1]) > .22 * a or len(keep) < 4 else keep[:-1])
        if len(v) > 2: out.append(v)
    return out


def hull(q):
    """一堆点的外壳。"""
    from scipy.spatial import ConvexHull
    h = ConvexHull(q); V = q[h.vertices]; ix = np.full(len(q), -1); ix[h.vertices] = np.arange(len(V)); F = ix[h.simplices]; b = (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * h.equations[:, :3]).sum(1) < 0; F[b] = F[b][:, ::-1]; return V, F
def chunk(g, q, z0, z1, e, tilt=.05, chip=.12):
    """一截石柱：俯视是多边形 q，上下两头各斜一点，棱倒掉 e 宽，偶尔磕掉一个角。"""
    n = len(q); c = q.mean(0); a, b = unit(np.roll(q, 1, 0) - q), unit(np.roll(q, -1, 0) - q); i = unit(a + b + 1e-9); out = []; span = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1).min()
    for z, s in ((z1, -1), (z0, 1)):
        h = z + np.clip((q - c) @ g.normal(0, tilt, 2), -.3 * (z1 - z0), .3 * (z1 - z0))
        if e <= 0: out.append(np.c_[q, h]); continue
        w = np.minimum(e * g.uniform(.5, 1.7, n) * np.where(g.random(n) < chip, g.uniform(3, 7, n), 1), .42 * min(span, z1 - z0))[:, None]; h = h[:, None]; out += [np.c_[q + i * w * 1.2, h], np.c_[q + a * w, h + s * w], np.c_[q + b * w, h + s * w]]
    return hull(np.vstack(out))


WIDE = p.ARCH['half'] + .66          # 拱门连门框的半宽
def beside_arch(P):
    """在拱门跟前的坐标：沿墙多远，朝外多远。"""
    q = P - p.ARCH_MID; return q @ p.ARCH_T, q @ p.ARCH_N
def road(P):
    """离路的中线多远（往湖那边是正的），那儿的路面多高。"""
    from scipy.spatial import cKDTree
    i = cKDTree(p._C[:, :2]).query(P)[1]; o = P - p._C[i, :2]; T = p._T[i]; return o[:, 0] * -T[:, 1] + o[:, 1] * T[:, 0], p._C[i, 2], p._S[i]
def beyond(q, a, n):
    """只留下多边形 q 在过 a 点、朝 n 那一边的部分。"""
    d = (q - a) @ n; o = []
    for i in range(len(q)):
        j = (i + 1) % len(q)
        if d[i] >= 0: o.append(q[i])
        if d[i] * d[j] < 0: o.append(q[i] + (q[j] - q[i]) * d[i] / (d[i] - d[j]))
    return np.array(o) if len(o) > 2 else np.zeros((0, 2))
def plaza(P):
    """在不在平台上。"""
    r = np.zeros(len(P), bool)
    for (x0, y0), (x1, y1) in zip(p.TERRACE, np.roll(p.TERRACE, -1, 0)): r ^= ((y0 > P[:, 1]) != (y1 > P[:, 1])) & (P[:, 0] < (x1 - x0) * (P[:, 1] - y0) / (y1 - y0 + 1e-12) + x0)
    return r


def stack(g, w):
    """一面墙的全部石头。"""
    wall = Wall(w['curves']); a, e = w['a'], w['e']; R = np.concatenate([wall.up(z) for z in wall.Z]); Q = cells(g, (R.min(0) - w['back'], R.max(0) + w['back']), a); C = np.array([q.mean(0) for q in Q]); h, low, end = wall.top(C); m = M(); z0, z1 = wall.Z[0], wall.Z[-1]; bump = fbm(np.c_[C / (7 * a), 0 * C[:, 0]], w['no'] + 3, 2); lean = g.normal(0, .02, 2)
    off, floor, at = road(C); n_ = np.cumsum([len(q) for q in Q])[:-1]; on_ = np.split(plaza(np.vstack(Q)), n_); yard = np.array([2 if o.all() else int(o.any()) for o in on_]); deep_top = wall.deep(C, z1)[0]
    for q, c, h_, d, d1, o, f, s, y, u, b in zip(Q, C, h, low, deep_top, off, floor, at, yard, bump, end):
        if b or d < -w['skirt'] or d1 > w['back']: continue
        z = z0
        if d < 0: top = z0 + 2 + (1 + d / w['skirt']) * g.gamma(2, .9) * a          # 脚下的断桩
        elif h_ >= z1 - .01 and not w.get('cap'): top = z1 + 1
        else: top = h_ if 'step' not in w else w['step'] * (np.floor(h_ / w['step'] + 1.6 * u) + 1 - 1.6 * u); top = min(top + g.normal(0, w['rough']) * (3 if g.random() < .15 else 1), z1 + 1)
        if w.get('cap'):          # 顶上接着路和平台：贴着路底下，离开路再慢慢高低不平
            lie = f - 1.18 + .30 * np.clip(abs(o) - 2.3, 0, 6) * (o < 0) + (.34 * g.normal() + .5 * u) * (abs(o) > 2.2) - .10 * g.random(); lie = p.FLOOR - (.13 if y == 2 else 1.15) - .08 * g.random() if y else lie; x_, n_ = beside_arch(c); lie = min(lie, p.FLOOR - .3) if abs(x_) < WIDE + 1.5 and n_ < .6 else lie; top = lie if d1 > 0 or y else min(top, lie)          # 门洞里头也别冒出来
        if w.get('arch'):          # 让开拱门、门里的洞和路
            x, n = beside_arch(c[None]); x, n = x[0], n[0]; r = np.linalg.norm(q - c, axis=1).mean()
            if abs(x) < WIDE - .15 and n > -10: z = p.FLOOR + p.ARCH['crown'] + 1.0 + .5 * g.random(); top = max(top, z + 2.5)          # 门洞顶上接着往上长
            elif abs(x) < WIDE + 1.2 * r and n > -10: q = beyond(q, p.ARCH_MID + p.ARCH_T * WIDE * np.sign(x), p.ARCH_T * np.sign(x)); c = q.mean(0) if len(q) > 2 else c
            if len(q) < 3 or plaza(c[None])[0] or (abs(o) < 1.75 + .8 * r and s < 56): continue
        if top - z < .5: continue
        q = c + (q - c) * (1 - np.minimum(.018 * a + .02 * a * g.random(), .4) * 2 / np.linalg.norm(q - c, axis=1, keepdims=True).mean()); b_ = [top]
        while b_[-1] > z + w['seg'][0]: b_.append(b_[-1] - w['seg'][0] - g.exponential(w['seg'][1] - w['seg'][0]))
        b_[-1] = z if len(b_) < 2 or b_[-2] - z > .6 * w['seg'][0] else b_.pop() and z; b_ = sorted(set(b_)); tone = np.clip(1 + g.normal(0, .10), .7, 1.3); slide = np.zeros(2)
        for lo, hi in zip(b_[:-1], b_[1:]):
            if hi < z0 - 1: continue
            t = g.normal(0, .06); K = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]); v = c + slide + ((q - c) @ K.T) * (1 - abs(g.normal(0, .045))) + lean * (lo + hi - z0 - z1) / 2; slide = slide * .5 + g.normal(0, .035 * a, 2); V, F = chunk(g, v, lo, hi, e, 0 if y == 2 else .10 if hi == top else .05, .30 if hi == top else .12); m.add(V, F, float(np.clip(tone + g.normal(0, .06), .65, 1.35)))
    return m


def crag(g, w):
    """不是一根根站着的柱子，是一条条斜着叠上去的长石头：每条是个歪歪扭扭、两头收窄的凸块，互相咬住，棱和沟都朝一边倒。"""
    wall = Wall(w['curves']); m = M(); a, b = w['slab']; few = w.get('few', 0); Z = np.arange(wall.Z[0] + (1 if few else 8), wall.Z[-1] + (-.42 if few else .5) * b, b * .40)
    for j, z in enumerate(Z):
        z_ = float(np.clip(z, wall.Z[0], wall.Z[-1])); R = wall.up(z_); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]
        for s in np.arange(a * .5 * (j % 2), d[-1], a * .78):
            if few and g.random() < few: continue
            i = min(int(np.searchsorted(d, s + g.normal(0, .25 * a))), len(R) - 2); T = unit(np.r_[R[min(i + 3, len(R) - 1)] - R[max(i - 3, 0)], 0]); out = A(-T[1], T[0], 0); up = unit(A(*(wall.up(min(z_ + 2, wall.Z[-1]))[i] - wall.up(max(z_ - 2, wall.Z[0]))[i]), 4.0)); q = np.radians(w['slant'] + g.normal(0, 7)); U = unit(up * np.cos(q) + T * np.sin(q) + out * g.normal(.01, .05)); S = unit(np.cross(U, out)); O = np.cross(S, U)
            size = A(a * g.uniform(.55, 1.05), a * g.uniform(.45, .85), b * g.uniform(.38, .72)); n = 6; t = (np.arange(n) + g.uniform(-.32, .32, n)) / n * 2 * np.pi; ring_ = np.c_[np.cos(t), np.sin(t)] * g.uniform(.82, 1.12, (n, 1)); P = []
            for h, r in ((-1, .70), (-.55, .98), (.45, 1.0), (1, .66)): P.append(np.c_[ring_ * size[:2] * r * g.uniform(.86, 1.14, (n, 1)) + g.normal(0, .10, 2) * a, np.full(n, h * size[2]) + g.normal(0, .10, n) * size[2]])
            V, F = hull(np.vstack(P)); c = A(*R[i], z + g.normal(0, .12 * b)) - out * (size[1] * .62 + g.normal(0, .10) * a)
            if few: X = c + np.linspace(-1, 1, 7)[:, None] * U * size[2]; o_, f_, _ = road(X[:, :2]); low_ = np.minimum(np.where(np.abs(o_) < 2.4 + size[0], f_, 99), np.where(plaza(X[:, :2]), p.FLOOR, 99)) - 1.3
            if few and (X[:, 2] > low_).any(): continue          # 别从路上、平台上冒出来
            m.add(c + V[:, :1] * S + V[:, 1:2] * O + V[:, 2:] * U, F[:, ::-1], float(np.clip(1 + g.normal(0, .10), .75, 1.25)))
    return m


def surround(g):
    """贴着拱门框外头一圈的大小石块，还有图上门左上方那块大方石、门顶上压着的两块。"""
    m = M(); H = p.ARCH; f = lambda x, n, z: A(*(p.ARCH_MID + p.ARCH_T * x + p.ARCH_N * n), p.FLOOR + z); R = H['crown'] - H['spring']
    def put(x, n, z, size, spin=0.0, tip=0.0):          # 一块：沿墙、朝外、多高，长宽高，转多少
        w = 6; a = np.sort(g.random(w)) * .5 + np.arange(w); a = a / w * 2 * np.pi; q = np.c_[np.cos(a) * size[0], np.sin(a) * size[1]] * g.uniform(.86, 1.1, (w, 1)) / 1.7; V, F = chunk(g, q, -size[2] / 2, size[2] / 2, .07, .12, .35); c, s = np.cos(spin), np.sin(spin); V = np.c_[V[:, 0] * c - V[:, 2] * s, V[:, 1], V[:, 0] * s + V[:, 2] * c]; c, s = np.cos(tip), np.sin(tip); V = np.c_[V[:, 0], V[:, 1] * c - V[:, 2] * s, V[:, 1] * s + V[:, 2] * c]; o = f(x, n, z); m.add(np.c_[o[:2] + V[:, :1] * p.ARCH_T + V[:, 1:2] * p.ARCH_N, o[2] + V[:, 2]], F[:, ::-1], float(np.clip(1 + g.normal(0, .09), .8, 1.25)))
    for t in np.linspace(-.05, 1.05, 15):          # 顺着门框的外沿，从左脚绕到右脚
        t = t * (2 * H['spring'] + np.pi * (WIDE + R + .66) / 2); up = H['spring']; arc = np.pi * (WIDE + R + .66) / 2
        x, z, a = (-WIDE, t, np.pi) if t < up else (WIDE, 2 * up + arc - t, 0.0) if t > up + arc else (-WIDE * np.cos(np.pi * (t - up) / arc), up + (R + .66) * np.sin(np.pi * (t - up) / arc), np.pi * (1 - (t - up) / arc)); d = g.uniform(.45, .62); put(x + d * np.cos(a), -.55 + g.uniform(-.10, .12), max(z, .2) + d * np.sin(a), (g.uniform(1.2, 1.7), g.uniform(1.5, 2.0), g.uniform(1.3, 2.1)), g.normal(0, .15))
    for q in ((-5.3, -.05, 4.6, (2.7, 2.8, 3.1), .06, .04), (-7.6, -.2, 5.6, (2.3, 2.4, 3.4), -.05, .06), (-6.7, -.2, 1.9, (2.1, 2.4, 2.4), .04, 0), (-1.9, -.35, 9.7, (2.6, 2.8, 2.6), .05, .04), (.9, -.45, 10.4, (2.2, 2.6, 3.2), -.04, .05), (-4.4, -.4, 8.6, (2.1, 2.4, 3.6), -.06, 0), (3.1, -.5, 8.4, (1.8, 2.3, 3.6), .03, 0)): put(*q)
    # 大石块后头一根根竖着的石柱，断得高低不齐，和两边的崖是一样的长法；门洞那一段从门顶上头才起
    for row, n0 in ((0, -1.45), (1, -.95)):
        x = -9.0 + .5 * row
        while x < 5.6:
            r = g.uniform(.62, .98); c = A(*(p.ARCH_MID + p.ARCH_T * x + p.ARCH_N * (n0 + g.normal(0, .14)))); over = abs(x) < WIDE + 1.1; z = p.FLOOR + (H['crown'] + 1.0 + g.uniform(0, .5) if over else -.6); top = p.FLOOR + (g.uniform(11.5, 17.0) if row == 0 else g.uniform(5.5, 10.5) if not over else g.uniform(8.2, 11.0)); w = 6; q = np.array([(np.cos(a), np.sin(a)) for a in (np.arange(w) + g.random(w) * .6) / w * 2 * np.pi]) * r * 1.12
            while z < top - .1:
                h = min(z + g.uniform(1.6, 5.2), top); h = top if top - h < 1.0 else h; V, F = chunk(g, c[:2] + q * g.uniform(.9, 1.06) + g.normal(0, .07, 2), z, h, .06, .16 if h == top else .05, .3); m.add(V, F, float(np.clip(1 + g.normal(0, .10), .75, 1.25))); z = h
            x += r * 1.55
    for a, b in ((-9.2, -WIDE - .35), (WIDE + .35, 5.4)):          # 石柱肚子里再垫一片薄墙，柱子和柱子当中的细缝看不穿
        q = np.array([p.ARCH_MID + p.ARCH_T * x + p.ARCH_N * n for x, n in ((a, -1.38), (b, -1.38), (b, -1.06), (a, -1.06))]); V, F = chunk(g, q, p.FLOOR - .6, p.FLOOR + 5.2, 0, 0); m.add(V, F, .7)
    return m


def props(g):
    """托着上头那段路的两根大石柱，离开崖壁单独立着。"""
    m = M()
    for x, y, r, lean in ((-43.35, 10.3, 1.55, (.018, -.012)), (-45.6, 20.2, 1.15, (.010, -.006))):
        top = float(np.interp(p.where(x, y), p._S, p._C[:, 2])) - .95; q = np.array([(np.cos(a), np.sin(a)) for a in np.sort(g.random(7) * .55 + np.arange(7)) / 7 * 2 * np.pi]) * r; z = -2.0
        while z < top - .1:
            h = min(z + g.uniform(3.0, 7.5), top); h = top if top - h < 1.5 else h; o = A(x, y) + A(*lean) * (z - top) + g.normal(0, .04, 2); V, F = chunk(g, o + q * g.uniform(.94, 1.03), z, h, .09, .04, .2); m.add(V, F, float(np.clip(1 + g.normal(0, .06), .8, 1.2))); z = h
    for s in np.arange(21.2, 84, 1.0):          # 路底下一排顶着路的：不然从路和石头当中的空里看得穿
        c = p.at(s, g.uniform(.05, .45)); top = c[2] - g.uniform(.88, .96); q = np.array([(np.cos(a), np.sin(a)) for a in (np.arange(6) + g.random(6) * .5) / 6 * 2 * np.pi]) * g.uniform(.82, 1.0); z = -2.0
        while z < top - .1: h = min(z + g.uniform(2.0, 5.5), top); h = top if top - h < 1.0 else h; V, F = chunk(g, c[:2] + q * g.uniform(.9, 1.05) + g.normal(0, .05, 2), z, h, .07, .05, .2); m.add(V, F, float(np.clip(1 + g.normal(0, .08), .8, 1.2))); z = h
    return m
def apron():
    """路正底下从头到尾挂一道糙石墙，藏在那排石柱当中：石柱之间的细缝看过去是它，不是湖面的亮光。两面都有。"""
    s, u = np.arange(20.7, 86.5, .8), np.linspace(0, 1, 9); S, U = np.meshgrid(s, u); top = p.at(s)[:, 2] - .75; e = .25 + .22 * k.fbm(np.stack([S / 1.7, U * 9, 0 * S], -1), 171, 3); P = p.at(S, e); P[..., 2] = top * (1 - U) - 2 * U; V, F, C = k.grid(P, .7).tris(); return V, np.vstack([F, F[:, ::-1]]), C
def back(w):
    """墙背后垫一层，石柱当中有缝也看不穿。"""
    wall = Wall(w['curves']); z = np.linspace(wall.Z[0], min(wall.Z[-1], w.get('sheet', 99)), 7); R = wall.up(z)[:, ::8]; T = unit(np.gradient(R, axis=1)); X = R + np.stack([T[..., 1], -T[..., 0]], -1) * -min(w['back'] - .8, 3.2 * w['a']); m = k.grid(np.concatenate([X, np.repeat(z[:, None, None], X.shape[1], 1)], -1), .6)
    if w.get('arch'): V, F, C = m.tris(); c = V[F].mean(1); x, n = beside_arch(c[:, :2]); m = M().add(V, F[~((np.abs(x) < 5) & (n < 0) & (c[:, 2] < p.FLOOR + 10))], .6)          # 门里的洞从这儿穿过去
    return m


def build(only=None):
    out, t = {}, time.time()
    for n, w in WALLS.items():
        if only and n not in only: continue
        m = (crag if n == '右前' else stack)(k.rng(100 + w['no']), w); out[f'崖_{n}'] = (*m.tris(), None)
        if 'ring' not in w: out[f'崖_{n}_背'] = (*back(w).tris(), None)          # 单独一份：打光的时候一片都不扔
        if n == '左上': out['崖_门边'] = (*surround(k.rng(140)).tris(), None)
        if n == '左下': out['崖_托'] = (*props(k.rng(150)).tris(), None); out['崖_托_背'] = (*apron(), None); out['崖_左下_斜'] = (*crag(k.rng(160), w).tris(), None)          # 石柱外头再斜着贴一层长石头，不那么整齐
        print(n, len(out[f'崖_{n}'][1]), '面', round(time.time() - t, 1), 's', flush=True)
    return out


if __name__ == '__main__':
    only = sys.argv[1].split(',') if len(sys.argv) > 1 else None; old = {n: (*v[:3], None) for n, v in k.load(f'{p.WORK}/崖.npz').items()} if only else {}; k.save(f'{p.WORK}/崖.npz', {**old, **build(only)})
