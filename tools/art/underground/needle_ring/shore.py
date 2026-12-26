"""白针、岸边的石头、两根断柱、远处的旧城残影。
湖两边和对岸是崖脚往水里斜下来的整块岩石（bank）；桥底下近处是一片断石柱的顶，一格格多边形（shelf）。
用法：shore.py      存 WORK/针.npz、WORK/岸.npz、WORK/岸线.npy，和 STAGE/图_岸距.png（俯视，离岸多远，水边那圈白沫用）"""
import math, sys, numpy as np
import plan as p
import kit as k
from kit import M, fbm, ss, unit
from plan import A
import rock, walk

# ---------- 白针：八个面，越往下越细，尖离水一米 ----------
TIP = .95
FACES = np.array([(-172, .97), (-92, 1.0), (-34, .98), (-6, 1.0), (48, .95), (104, 1.0), (158, .97)], float)          # 每条棱朝哪边（度，0 是 +X）、离中轴几成
def girth(z): return .088 * (np.asarray(z, float) - TIP) * (1 + .10 * np.exp(-(np.asarray(z, float) - TIP) / 6))          # 多高处多粗（半径）
def needle(top=52.0):
    g = k.rng(2); z = np.r_[TIP, TIP + .25, TIP + .7, np.arange(2.4, top, 1.15)]; a = np.radians(FACES[:, 0]); V = np.zeros((len(z), len(a), 3))
    for j, (q, r) in enumerate(FACES): w = girth(z) * r * (1 + .030 * k.noise1(z / 5.5 + 11 * j, j) + .012 * k.noise1(z / 1.7 + 7 * j, j + 9)); t = a[j] + .035 * k.noise1(z / 9 + 5 * j, j + 20); V[:, j] = np.stack([w * np.cos(t), w * np.sin(t), z], 1)
    V[0, :, :2] *= 0; E = .045          # 棱上倒一道窄边：接光
    b = np.stack([V + (np.roll(V, 1, 1) - V) * E, V + (np.roll(V, -1, 1) - V) * E], 2).reshape(len(z), -1, 3); b = np.concatenate([b, b[:, :1]], 1); chip = np.clip(fbm(b / A(1.4, 1.4, .8), 5, 3) - .30, 0, 1) * .35 * np.minimum(1, girth(b[..., 2]) / .8); b[..., :2] *= (1 - chip / np.maximum(girth(b[..., 2]), .05))[..., None]; b[:, -1] = b[:, 0]
    return k.grid(b)


# ---------- 岸 ----------
def line():
    """整圈岸线（世界坐标，逆时针）。图上看得见的照图，桥底下和右边看不见的接着编。"""
    q = np.array(p.SHORE, float); v = p.on(q[:, 0], q[:, 1], 0.0)[:, :2]; near = np.array([(37, -13), (36, -22), (29, -30), (19, -35.5), (8, -37), (-2, -36.5), (-9, -33.5), (-16, -30.0), (-21.5, -26.5)]); return rock_smooth(np.vstack([v, near]))
def rock_smooth(P):
    from scipy.interpolate import CubicSpline
    P = np.vstack([P, P[:1]]); t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(P, axis=0), axis=1)) + 1e-6)]; Q = CubicSpline(t, P, bc_type='periodic')(np.linspace(0, t[-1], 900)[:-1]); return Q
def inside(P, L):
    """点在不在圈里头。"""
    x, y = P[..., 0], P[..., 1]; r = np.zeros(x.shape, bool); a, b = L, np.roll(L, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b): r ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-12) + x0)
    return r
def feet():
    """各面崖壁脚下的线。"""
    out = []
    for n, w in rock.WALLS.items(): out.append(rock.Wall(w['curves']).up(0.5)[::4])
    return np.vstack(out)
def shelf():
    """桥底下那片岸：一格格断石柱的顶。"""
    from scipy.spatial import Voronoi, cKDTree
    L, W = line(), feet(); g = k.rng(17); tl, tw = cKDTree(L), cKDTree(W); P = []
    for size, box in ((1.25, (-50, 50, -52, -6)),):
        n = (int((box[1] - box[0]) / size), int((box[3] - box[2]) / size)); q = np.stack(np.meshgrid(np.arange(n[0]), np.arange(n[1])), -1).reshape(-1, 2).astype(float); q[:, 0] += .5 * (q[:, 1] % 2); P.append(np.c_[A(box[0], box[2]) + (q + .5 + g.uniform(-.34, .34, q.shape)) * size, np.full(len(q), size)])
    P = np.vstack(P); P = P[g.random(len(P)) > .26]; d, e = tl.query(P[:, :2])[0], tw.query(P[:, :2])[0]; land = ~inside(P[:, :2], L); d = np.where(land, d, -d); V = Voronoi(P[:, :2]); m, tone = M(), []
    h = np.where(land, .10 + .20 * d ** .9 + .9 * ss(4.0, 0, e) * np.minimum(d / 3, 1), .02 + d * .42); near = P[:, 1] < 14; h += np.where(land, 1.0, .35) * P[:, 2] * (.26 * fbm(np.c_[P[:, :2] / 6, 0 * d], 7, 3) + .24 * g.normal(0, 1, len(P))); h = np.where(land, np.maximum(h, .05), np.minimum(h, .22))
    for i in range(len(P)):
        r = V.regions[V.point_region[i]]; s = P[i, 2]
        if -1 in r or not r or h[i] < -.35 or (land[i] and d[i] > 26) or (e[i] > 9 and d[i] > 12): continue
        q = V.vertices[r]; c = q.mean(0)
        if np.linalg.norm(q - c, axis=1).max() > 2.2 * s: continue
        q = q[np.argsort(np.arctan2(*(q - c).T[::-1]))]; q = walk.tidy(q, .16 * s); n = len(q)
        if n < 3: continue
        t = g.normal(0, .10, 2); f = lambda P_, z: np.c_[P_, z + (P_ - c) @ t]; e_ = s * g.uniform(.05, .13, (n, 1)); a = c + (q - c) * (1 - .02 * s / np.linalg.norm(q - c, axis=1, keepdims=True)); b = c + (q - c) * (1 - e_ / np.linalg.norm(q - c, axis=1, keepdims=True)); top = f(b, h[i]); X = np.vstack([top, f(a, h[i] - e_[:, 0] * .8), np.c_[a + (a - c) * .04, np.full(n, min(h[i] - .9 * s, -.4))]]); u = np.arange(n); v = (u + 1) % n; o = float(np.clip(1 + g.normal(0, .12), .7, 1.35))
        m.add(X, np.vstack([np.stack([u + n, v + n, v, u], 1), np.stack([u + 2 * n, v + 2 * n, v + n, u + n], 1)]), o); m.add(top, np.stack([np.zeros(n - 2, int), np.arange(1, n - 1), np.arange(2, n)], 1), o)
    return m, L


def facets(X, a, g, tilt, drop, crack, thin):
    """一片碎岩面：每块是个歪着的平面，高低错开，块和块当中一道缝。返回每点高多少。"""
    from scipy.spatial import cKDTree
    lo, hi = X.min(0) - 2 * a, X.max(0) + 2 * a; n = np.ceil((hi - lo) / a).astype(int); q = np.stack(np.meshgrid(np.arange(n[0]), np.arange(n[1])), -1).reshape(-1, 2) + g.uniform(-.42, .42, (n[0] * n[1], 2)); q = lo + q * a; q = q[g.random(len(q)) > .22]; d, i = cKDTree(q).query(X, 2); edge = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * np.linalg.norm(q[i[:, 1]] - q[i[:, 0]], axis=1)); return g.normal(0, drop, len(q))[i[:, 0]] + ((X - q[i[:, 0]]) * g.normal(0, tilt, (len(q), 2))[i[:, 0]]).sum(1) - crack * np.exp(-edge / thin)
def bank():
    """湖两边和对岸：崖脚往水里斜下来的整块岩石，水边一道矮坎，顺坡一道道沟，面上碎成一块块。"""
    from scipy.spatial import cKDTree
    L, W = line(), feet(); g = k.rng(19); tl, tw = cKDTree(L), cKDTree(W); m = M(); far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]
    for size, x0, x1, y0, y1 in ((.62, -58, 66, -8, 72), (1.5, -78, 98, 71, 214)):
        x, y = np.arange(x0, x1, size), np.arange(y0, y1, size); X = np.stack(np.meshgrid(x, y), -1); q = X.reshape(-1, 2) + g.uniform(-.28, .28, (X.shape[0] * X.shape[1], 2)) * size; d, i = tl.query(q); e = tw.query(q)[0]; d = np.where(inside(q, L), -d, d); w = np.c_[q, 0 * d]; warp = q + 1.1 * np.stack([fbm(w / 3.4, 41, 2), fbm(w / 3.4, 42, 2)], 1); n1 = fbm(w / 7.5, 43, 3); s = far[i] + 1.6 * n1; flute = np.abs(k.noise1(s / 4.6, 5)) + .35 * np.abs(k.noise1(s / 1.9, 6)); big = 1.0 if y0 < 70 else 1.8
        h = -.9 + big * (1.9 + 1.0 * n1) * ss(-1.0, .8, d) + .26 * np.clip(d, 0, 16) ** .92 + 3.4 * np.exp(-e / 2.3) * ss(.5, 3, d) - .85 * flute * ss(.1, 1.8, d) * ss(16, 4, d) * big + facets(warp, 3.1 * big, g, .15, .42 * big, .40, .22 * big) * ss(-.3, 1.6, d)
        F = np.arange(len(q)).reshape(X.shape[:2]); F = np.stack([F[:-1, :-1], F[:-1, 1:], F[1:, 1:], F[1:, :-1]], -1).reshape(-1, 4); keep = (d > -1.3 * big) & (d < (26 if y0 < 70 else 90)) & ((e < 9) | (d < 12) | (y0 > 70)); F = F[keep[F].all(1)]; m.add(np.c_[q, h], np.vstack([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]), 1.0)
    return m


def boulder(g, size):
    """一块劈开的石头：方盒子的角挪一挪、切掉几个，取外壳。"""
    from scipy.spatial import ConvexHull
    c = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float); q = []
    for v in c:
        v = v * g.uniform(.72, 1.0, 3)
        if g.random() < .45: e = g.uniform(.25, .7, 3); q += [v * (1 - e * o) for o in np.eye(3)]          # 这个角切掉
        else: q.append(v)
    q = np.array(q); h = ConvexHull(q); V = q[h.vertices] * size; ix = np.full(len(q), -1); ix[h.vertices] = np.arange(len(h.vertices)); F = ix[h.simplices]; nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); b = (nrm * V[F].mean(1)).sum(1) < 0; F[b] = F[b][:, ::-1]; return M().add(V, F)
def rubble():
    """滚在崖脚、拱门边上的大石块。位置照图上看得见的几块摆，其余随手撒。返回 (崖脚的, 拱门边上的)。"""
    g = k.rng(23); m = M(); put = lambda x, y, z, s: m.put(boulder(g, A(*s) if np.ndim(s) else A(1, 1, 1) * s * g.uniform(.75, 1.15, 3)), k.move((x, y, z), 1.0, rz=g.random() * 6, rx=g.normal(0, .22), ry=g.normal(0, .22)), float(np.clip(1 + g.normal(0, .1), .75, 1.25)))
    for x, y, z, s in [(-52.6, -23.4, 22.0, 1.5), (-51.4, -21.6, 21.7, 1.1), (-54.6, -27.6, 22.0, 1.7), (-44.0, -12.0, 22.55, .55), (-42.4, -11.2, 22.5, .40), (-50.6, -19.0, 22.5, .7)]: put(x, y, z, s)
    top, m = m, M()          # 拱门边上的几块跟着拱门一起剖
    for x, y, s in [(-15.2, -36.5, 1.15), (-20.5, -31.5, .9), (-9.0, -37.5, .8), (-24.0, -24.0, .9), (-32.6, -7.5, 1.0), (-36.8, 5.5, 1.3), (-38.6, 14.5, 1.0), (-26.8, 53, 1.5), (-33.5, 36.5, 1.2), (36.5, 6, 1.4), (37.5, 18, 1.2), (40.5, 30.5, 1.5), (46, 44, 1.6), (35.5, -5, 1.1), (50, 62, 1.9), (55, 90, 2.4), (-35, 97, 2.4), (-2, 113, 2.6)]: put(x, y, .3 * s, s)
    return m, top
def spire(g, x, y, r, h, lean=(.0, .0)):
    """断柱：几条尖石头挤着往上长，断得一高一低，当中那条最高、收成一个尖。"""
    m = M()
    for i in range(6):
        a = i * 2.4 + g.random(); o = A(math.cos(a), math.sin(a)) * r * (.78 if i else 0); t = h * (1 if i == 0 else g.uniform(.26, .66)); w = r * (.72 if i == 0 else g.uniform(.40, .60)); n = 6; u = (np.arange(n) + g.uniform(-.3, .3, n)) / n * 2 * np.pi; tip = lean if i == 0 else A(*lean) + o / r * -.04; P = []
        for z, s in ((-1.0, 1.35), (.12 * t, 1.12), (.42 * t, .86), (.72 * t, .55), (t, .10 if i == 0 else .26)): P.append(np.c_[A(x, y) + o + np.array(tip) * z + np.c_[np.cos(u), np.sin(u)] * (w * s * g.uniform(.84, 1.16, (n, 1))), np.full(n, z) + g.normal(0, .03 * t, n)])
        for lo, hi in zip(P[:-1], P[1:]): m.add(*rock.hull(np.vstack([lo, hi])), float(np.clip(1.1 + g.normal(0, .08), .9, 1.35)))
    return m
def ruins():
    """远处雾里旧城的两座残塔。"""
    m = M(); f = lambda x, y, s: (lambda V: V * s + [x, y, 0]); T = [(4.2, -1), (4.2, .8), (3.4, 1.0), (3.2, 9), (3.7, 9.3), (3.7, 10.2), (2.7, 10.4), (2.5, 16.0), (3.0, 16.3), (3.0, 17.0), (2.2, 17.2), (.25, 25.5), (0, 26)]
    m.put(k.lathe(T, 6, .3), f(3.5, 126, .78)); m.put(k.lathe([(3.4, -1), (3.0, 1), (2.1, 6), (1.7, 11), (.9, 15), (0, 17)], 5, .5), f(57.0, 141.0, .9))
    for x, y, h in ((-3.5, 121, 6.5), (9.5, 131, 5.0), (47, 143, 4.5), (62, 133, 6.0)): m.put(k.lathe([(1.8, -1), (1.7, h * .8), (1.9, h * .82), (1.9, h), (0, h)], 5, .2 * h), f(x, y, 1))
    return m


MAP = (-64.0, -50.0, 172.0)          # 岸线图盖住哪一块：左、近边、边长
def chart(L, n=1024, reach=6.0):
    """俯视图：每一点离岸多远。0.5 是岸线，水里往 0 走，岸上往 1 走，正负 reach 米到头。"""
    from scipy.spatial import cKDTree
    from PIL import Image
    x, y = np.meshgrid(MAP[0] + (np.arange(n) + .5) / n * MAP[2], MAP[1] + (np.arange(n) + .5) / n * MAP[2]); P = np.stack([x, y], -1); d = cKDTree(L).query(P.reshape(-1, 2), workers=-1)[0].reshape(n, n); d = np.where(inside(P, L), -d, d); Image.fromarray((np.clip(d / reach * .5 + .5, 0, 1) * 255 + .5).astype(np.uint8)[::-1]).save(f'{p.STAGE}/图_岸距.png')
def build():
    g = k.rng(31); s, L = shelf(); V, F, C = s.tris(); low, top = rubble(); r = M().put(low); sp = M().put(spire(g, 34.6, 30.0, 2.1, 11.0, (.05, .02))).put(spire(g, 34.0, 9.4, 1.9, 7.0, (.07, .02))).put(spire(g, 37.6, 37.0, .7, 5.4, (.03, .03))).put(spire(g, 37.6, 20.0, .8, 3.4)); N = needle()
    k.save(f'{p.WORK}/针.npz', {'针': (*N.tris(), None)}); k.save(f'{p.WORK}/岸.npz', {'岸_石格': (V, F, C, None), '岸_坡': (*bank().tris(), None), '岸_石块': (*r.tris(), None), '岸_门边石': (*top.tris(), None), '岸_断柱': (*sp.tris(), None), '岸_残塔': (*ruins().tris(), None)}); np.save(f'{p.WORK}/岸线.npy', L); chart(L); return V, F, L


if __name__ == '__main__': build()
