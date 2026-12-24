"""花窗：每一间先在平面上画（横 x 米、竖 z 米），一根根石条化到一起，再裁成网格贴到灯罩面上。
前头一层粗的（肋上分出来、一层套一层的尖拱），后头一层细的（圆窗、花瓣、叶子一样的格子），最里头还有一片更细的，画成一张透明的图。
用法：lace.py 看 第几间 出图.png      只看平面上的花样"""
import math, sys, numpy as np
import plan as p, kit as k
from kit import ss, unit, fbm
A = p.A; TAU = 2 * math.pi


# ---------- 画线 ----------
def arc(x0, z0, x1, z1, turn=74, n=22):
    """尖拱的一边：从 (x0, z0) 直着往上走，弯到 (x1, z1)。"""
    t = np.radians(turn) * np.linspace(0, 1, n); e = np.radians(turn); return np.c_[x0 + (x1 - x0) * (1 - np.cos(t)) / (1 - math.cos(e)), z0 + (z1 - z0) * np.sin(t) / math.sin(e)]
def sway(x0, z0, x1, z1, n=20): t = np.linspace(0, 1, n); return np.c_[x0 + (x1 - x0) * ss(0, 1, t), z0 + (z1 - z0) * t]          # 两头都直着走的 S 弯
def stem(x, z0, z1, n=6): return np.c_[np.full(n, x), np.linspace(z0, z1, n)]
def ring(x, z, R, n=40): a = np.linspace(0, TAU, n + 1); return np.c_[x + R * np.cos(a), z + R * np.sin(a)]
def foils(x, z, R, m, turn=0.0, a=.50, f=.40, n=14):
    """圆里头的 m 瓣：瓣和瓣碰头的地方是一个往里的尖。"""
    q = math.pi / m; d = a * math.cos(q) + math.sqrt(max(f * f - (a * math.sin(q)) ** 2, 1e-4)); w = math.atan2(d * math.sin(q), d * math.cos(q) - a); return [np.c_[x + R * (a * math.cos(b) + f * np.cos(b + np.linspace(-w, w, n))), z + R * (a * math.sin(b) + f * np.sin(b + np.linspace(-w, w, n)))] for b in turn + TAU * np.arange(m) / m]
def drop(a, b, w, bend=0.0, n=30):
    """一滴水、一片叶：a 那头圆，b 那头尖。bend：往旁边弯多少。"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); d /= L; s = A(-d[1], d[0]); t = np.linspace(0, 1, n // 2 + 1); h = w * np.sqrt(np.clip(t, 0, 1)) * (1 - t) ** .75 * 1.72; c = a + d * (t * L)[:, None] + s * (bend * L * np.sin(np.pi * t))[:, None]; return np.vstack([c + s * h[:, None], (c - s * h[:, None])[::-1]])
def net(l, r, z0, z1, cols, cell, cross=1.12, phase=0.0, n=None):
    """一排排叶子形的格子：几根线左摇右摆，挨着的两根一碰就化在一起。l、r：左右两边在哪（高 → x）。"""
    z = np.linspace(z0, z1, n or max(12, int((z1 - z0) / cell * 14))); a, b = l(z), r(z); return [np.c_[a + (b - a) * np.clip((j + .5 * cross * np.cos(np.pi * ((z - z0) / cell + j) + phase)) / cols, 0, 1), z] for j in range(cols + 1)]
def lancets(l, r, z0, z1, cols, h, span=2, turn=66, half=0):
    """交织的尖拱：一排排点上往左右各抛一根弧，跨 span 格，互相穿过去，当中就是一扇扇大小套着的尖窗。l、r：左右两边在哪（高 → x）。"""
    o = []; lv = int((z1 - z0) / h)
    for a in range(-span + 1, lv + 1):
        for j in range(cols + 1):
            for t in (-1, 1):
                u0 = j + .5 * ((a + half) % 2); C = arc(u0, z0 + a * h, u0 + t * span * .5, z0 + (a + span) * h, turn, 14); C = C[(C[:, 0] > -.02) & (C[:, 0] < cols + .02) & (C[:, 1] >= z0 - .05) & (C[:, 1] <= z1 + .05)]
                if len(C) > 2: q = C[:, 0] / cols; o.append(np.c_[l(C[:, 1]) * (1 - q) + r(C[:, 1]) * q, C[:, 1]])
    return o
def teeth(P, side, long, r, at):
    """从一根线上往里伸的小尖：格子就成了三叶形。at：在线上几成的地方。"""
    o = []
    for t in at: i = int(t * (len(P) - 1)); d = unit(P[min(i + 2, len(P) - 1)] - P[max(i - 2, 0)]); s = A(d[1], -d[0]) * side; q = np.linspace(0, 1, 6)[:, None]; o.append((P[i] + s * long * q + d * long * .45 * q ** 2, np.linspace(r, .012, 6)))
    return o


def spare(L, circles=(), room=None):
    """线从圆窗里头穿过去的那一段、挤得太窄的那一段不要，断成几截。circles：[(x, z, 半径)]；room(高) → 一格多宽，窄过半米就不画。"""
    o = []
    for P in L:
        ok = np.ones(len(P), bool)
        for x, z, R in circles: ok &= np.hypot(P[:, 0] - x, P[:, 1] - z) > R - .05
        if room is not None: ok &= room(P[:, 1]) > .5
        for q in np.split(np.arange(len(P)), np.nonzero(~ok)[0]): q = q[ok[q]]; len(q) > 2 and o.append(P[q])
    return o


def tidy(L, others=()):
    """线头悬在半空的剪回到碰着别的线的地方；一头都没碰着、只碰着一处的整根不要。L、others：[(线, 粗, …)]。"""
    from scipy.spatial import cKDTree
    Q = [k.even(np.c_[P, np.broadcast_to(np.asarray(r, float), (len(P),))], .06)[0] for P, r, *_ in [*L, *others]]; X = np.vstack(Q); I = np.concatenate([np.full(len(q), j) for j, q in enumerate(Q)]); T = cKDTree(X[:, :2]); o = []
    for j, (P, r, *m) in enumerate(L):
        q = Q[j]
        if np.hypot(*(q[0, :2] - q[-1, :2])) < .05: o.append((P, r, *m)); continue          # 闭着的圈
        d, i = T.query(q[:, :2], 40, distance_upper_bound=.6); hit = np.isfinite(d); i = np.where(hit, i, 0); t = np.nonzero((hit & (I[i] != j) & (d < q[:, 2:3] * .5 + X[i, 2])).any(1))[0]
        if len(t) and t[-1] - t[0] >= 4: q = q[max(t[0] - 1, 0):t[-1] + 2]; q = k.even(q, .12)[0]; o.append((q[:, :2], q[:, 2], *m))
    return o


# ---------- 平面上的一间 ----------
class Sheet:
    """横 x、竖 z，h 米一格。D：离石条的边多远（里头是负的）；K：中线上的点，那儿是石条鼓得最高的脊。"""
    def __init__(s, wide, z0, z1, h, pad=.35): s.h, s.o = h, A(-pad, z0 - pad); s.n = (int((wide + 2 * pad) / h) + 1, int((z1 - z0 + 2 * pad) / h) + 1); s.D = np.full(s.n, 9.0, np.float32); s.K = []
    def bar(s, P, r, melt=.16, rough=0.0, seed=0):
        P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),)).copy()
        if rough: q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; r *= 1 + rough * k.noise1(q / .55 + seed * 3.7, seed)
        m = r.max() + melt + 2 * s.h; lo = np.clip(np.floor((P.min(0) - m - s.o) / s.h).astype(int), 0, s.n); hi = np.clip(np.ceil((P.max(0) + m - s.o) / s.h).astype(int) + 1, 0, s.n)
        if (hi <= lo).any(): return s
        X, Z = (np.float32(s.o[i] + s.h * np.arange(lo[i], hi[i])) for i in (0, 1)); d = np.full((len(X), len(Z)), 9.0, np.float32)
        for a, b, ra, rb in zip(P[:-1], P[1:], r[:-1], r[1:]):          # 一小段一小段，只算挨着它的那一块
            e = b - a; L = e @ e
            if L < 1e-10: continue
            q = max(ra, rb) + melt + 2 * s.h; i0, i1 = np.searchsorted(X, [min(a[0], b[0]) - q, max(a[0], b[0]) + q]); j0, j1 = np.searchsorted(Z, [min(a[1], b[1]) - q, max(a[1], b[1]) + q]); x, z = X[i0:i1, None] - np.float32(a[0]), Z[None, j0:j1] - np.float32(a[1]); t = np.clip((x * np.float32(e[0]) + z * np.float32(e[1])) / np.float32(L), 0, 1); w = d[i0:i1, j0:j1]; np.minimum(w, np.hypot(x - t * np.float32(e[0]), z - t * np.float32(e[1])) - np.float32(ra) - t * np.float32(rb - ra), out=w)
        k.melt(s.D, (slice(lo[0], hi[0]), slice(lo[1], hi[1])), d, melt); s.K.append((P, r)); return s
    def at(s, B, q):
        from scipy.ndimage import map_coordinates
        return map_coordinates(B, ((np.asarray(q) - s.o) / s.h).T, order=1, mode='nearest')
    def cut(s, tol=.012, long=.34, step=.22, small=.03):
        """裁成三角。返回 (点 (x, z), 鼓多高, 往边外的方向, 三角)。"""
        import cv2, triangle
        from scipy.ndimage import label
        from scipy.spatial import cKDTree
        M = s.D < 0
        for flip in (False, True): l, n = label(M ^ flip); c = np.bincount(l.ravel()); bad = (c < small / s.h ** 2)[l] & (l > 0); M[bad] ^= True
        D = np.where(M & (s.D >= 0), -.2 * s.h, np.where(~M & (s.D < 0), .2 * s.h, s.D)).astype(np.float32); D[[0, -1]] = np.maximum(D[[0, -1]], .3 * s.h); D[:, [0, -1]] = np.maximum(D[:, [0, -1]], .3 * s.h); gx, gz = np.gradient(D, s.h); M = D < 0
        C, _ = cv2.findContours(M.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); V, S, n = [], [], 0
        for c in C:
            q = s.o + c[:, 0, ::-1] * s.h
            for _ in range(3): d, u, v = s.at(D, q), s.at(gx, q), s.at(gz, q); w = np.clip(d / np.maximum(u * u + v * v, .2), -.6 * s.h, .6 * s.h); q = q - np.c_[u, v] * w[:, None]
            q = cv2.approxPolyDP(q.astype(np.float32)[:, None], tol, True)[:, 0].astype(float)
            if len(q) < 3: continue
            e = np.roll(q, -1, 0) - q; m = np.maximum(np.ceil(np.linalg.norm(e, axis=1) / long), 1).astype(int); q = np.concatenate([a + b * (np.arange(j) / j)[:, None] for a, b, j in zip(q, e, m)]); i = np.arange(len(q)); V.append(q); S.append(np.stack([i, (i + 1) % len(q)], 1) + n); n += len(q)
        rim = np.vstack(V); T = cKDTree(rim); have = np.zeros((0, 2)); top = []
        for P, r in sorted(s.K, key=lambda a: -a[1].max()):          # 中线上的脊：粗的先放，挨得太近的不要
            q, _ = k.even(np.c_[P, r], max(step, 1.6 * r.max())); d = s.at(D, q[:, :2]); q = q[(d < -.45 * q[:, 2]) & (T.query(q[:, :2])[0] > .5 * q[:, 2])]
            if len(q) and len(have): q = q[cKDTree(have).query(q[:, :2])[0] > .8 * q[:, 2]]
            have = np.vstack([have, q[:, :2]])
        V = np.vstack([rim, have])          # 重复的点、重复的边会让 triangle 崩掉，先并掉
        _, ix, inv = np.unique(np.round(V / 2e-3).astype(np.int64), axis=0, return_index=True, return_inverse=True); V, S = V[ix], np.sort(inv.ravel()[np.vstack(S)], 1); S = np.unique(S[S[:, 0] != S[:, 1]], axis=0); t = triangle.triangulate(dict(vertices=V, segments=S), 'pj'); F = t['triangles']; V2 = t['vertices']; F = F[s.at(D, V2[F].mean(1)) < .002]; a, b, c = (V2[F[:, i]] for i in range(3)); F = np.where((((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]) < 0)[:, None], F[:, ::-1], F); d = -s.at(D, V2); edge = np.zeros(len(V2), bool); E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, c = np.unique(E, axis=0, return_counts=True); edge[u[c == 1].ravel()] = True
        G = np.c_[s.at(gx, V2), s.at(gz, V2)]; return V2, np.where(edge, 0, np.maximum(d, .02)), np.where(edge[:, None], unit(G + 1e-9), 0), F


# ---------- 一间的花样 ----------
E = .80          # 肋占去两边各多宽
def warp(P, i, much=.10):
    """整间的线一起轻轻揉一揉：没有一根是拿尺子画的。"""
    q = np.asarray(P, float); return q + much * np.c_[fbm(np.c_[q / 2.6, np.full(len(q), 3.1 * i)], 11 + i, 2), fbm(np.c_[q / 2.6, np.full(len(q), 3.1 * i + 50)], 12 + i, 2)] * 1.6


def bay(i):
    """第 i 间后头那层石花格：[(线, 粗, 化开多少)]。两张叶子形的网叠在一起，格子就大大小小；尖拱的拱头上嵌圆窗，圆窗里是花瓣。前头分叉的细柱在 ribs.shoots。"""
    g = k.rng(700 + i); W = p.wide(i); Z = float(p.top(i + .5)); e, c = E, W / 2; o = []; u = lambda s: g.uniform(-s, s); flat = lambda x: (lambda z: x + 0 * z); mir = lambda P: np.c_[W - P[:, 0], P[:, 1]]; top = Z + .4; eyes = []
    def rose(x, z, R, m, r, turn=math.pi / 2): eyes.append((x, z, R)); o.append((ring(x, z, R, 26 + int(18 * R)), r, .10)); [o.append((q, r * .66, .09)) for q in foils(x, z, R, m, turn)]
    rose(c, 10.55 + u(.2), min(.98, W * .14), 4, .085, math.pi / 4); [rose(x, 7.55, .40, 3, .055) for x in (c - W * .185, c + W * .185)]; z, j = 21.6 + u(.6), 0
    while z < Z - 2.5: rose(c + u(.1), z, min(1.45, W * .2) - .12 * (j > 1), 6 - j % 2, .095); [rose(c + t * W * .30, z - 5.6 + u(.2), .52, 3 + j % 2, .06, t) for t in (-1, 1)]; z += 13.0 + u(.8); j += 1
    # 网状花格：一根根线左摇右摆，挨着的两根一碰一分，当中就是一只只竖着的眼睛；眼睛上半截嵌一朵三瓣，下半截空着
    def reed(z0, z1, n, cell, r, cross=1.10, sag=0.0):
        l, w = e - .16, W - 2 * e + .32; ph = u(.6); big = lambda q: 1 + .22 * np.sin(2.1 * q + i); edge = np.r_[0, np.cumsum([big(q) for q in range(n)])]; edge = edge / edge[-1]; mid = lambda q: np.interp(q, np.arange(n + 1), edge)          # 列有宽有窄
        way = lambda q, z: np.pi * ((z - z0) / cell + .30 * np.sin((z - z0) / cell * .9 + i) + .012 * (z - z0) / cell * np.clip((z - z0) / cell, 0, 14) + q) + ph; at = lambda q, z: l + w * np.clip(mid(q) + .5 * cross * np.cos(way(q, z)) * (mid(min(q + .5, n)) - mid(max(q - .5, 0))), 0, 1); z = np.linspace(z0, z1, int((z1 - z0) / .16)); L = [np.c_[at(q, z), z] for q in range(n + 1)]; o.extend((P, r * (1.25 if q % 3 == 0 else 1), .14) for q, Q in enumerate(L) for P in spare([Q], eyes))
        for q in range(n):
            d = L[q + 1][:, 0] - L[q][:, 0]; top_ = np.nonzero((d[1:-1] > d[:-2]) & (d[1:-1] >= d[2:]) & (d[1:-1] > .75))[0] + 1
            for m in top_:
                x, y, R = (L[q][m, 0] + L[q + 1][m, 0]) / 2, z[m], d[m] / 2 - r * .6
                if NEAR[i] < .45 or not z0 + .8 < y < z1 - .8 or any(np.hypot(x - x_, y - y_) < R + R_ for x_, y_, R_ in eyes): continue
                o.extend((P, r * .60, .07) for P in foils(x, y + cell * .10, R, 3, math.pi / 2))
    reed(p.SILL - .4, top, 6 if W > 6.4 else 5, 1.85, .056); return [(warp(P, i, .16), r, m) for P, r, m in o]


NEAR = {0: .55, 1: .75, 2: 1.0, 3: 1.0, 4: 1.0, 5: .95, 6: .85, 7: .62, 8: .5, 9: .42, 10: .38, 11: .34, 12: .34}          # 每间离镜头最近的时候有多近：远的少用点面
def wallpaper(i): q = NEAR[i]; return panel(i, bay(i), -.08, .13, .6, .028 if q > .6 else .035, tol=.012 / q, long=.40 / q, step=.28 / q)          # 第 i 间后头那层
def panel(i, L, o, thick, crown, h, **kw):
    """平面上的花样 → 灯罩面上的石条。o：靠外多少米，thick：往后厚多少，crown：鼓多高（几倍粗）。
    返回 (点, 三角, 朝向, 纹)；纹：横着是离边几米（0 边，负的是侧面和背后），竖着是高。"""
    W, Z = p.wide(i), float(p.top(i + .5)); s = Sheet(W, p.SILL, Z, h); [s.bar(P, r, m, .05, j) for j, (P, r, m) in enumerate(L)]; Q, up, G, F = s.cut(**kw); u, z = i + Q[:, 0] / W, Q[:, 1]; n, t, a = p.facing(u, z); side = a * G[:, :1] + t * G[:, 1:]; edge = up == 0; V = p.wall(u, z, o + crown * up); N = unit(np.where(edge[:, None], side + .45 * n, n)); tex = np.c_[up, z]
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); key = np.sort(E, 1); _, ix, c = np.unique(key, axis=0, return_index=True, return_counts=True); E = E[ix[c == 1]]; b, inv = np.unique(E, return_inverse=True); inv = inv.reshape(-1, 2); m = len(V); B = np.vstack([V[b], p.wall(u[b], z[b], o - thick)]); q, r = m + inv, m + len(b) + inv          # 侧面的点另存一份：正面的棱是硬的
    F = np.vstack([F, np.stack([q[:, 1], q[:, 0], r[:, 0]], 1), np.stack([q[:, 1], r[:, 0], r[:, 1]], 1)]); return np.vstack([V, B]), F, np.vstack([N, unit(side[b] + .10 * n[b]), unit(side[b] - .25 * n[b])]), np.vstack([tex, np.c_[np.full(2 * len(b), -1.0), np.r_[z[b], z[b]]]])


def fine(wide=7.0, tall=14.0):
    """最里头那一片细格子，一铺 7×14 米，上下接得上。大格子是一片片竖着的叶子，叶子肚里换着放圆窗、分叉的枝、尖拱。"""
    o = []; n = 9; cell = tall / 10; bend = lambda z, j: .16 * np.sin(TAU * z / tall + 1.7 * j); at = lambda j, z: wide * (j + .56 * np.cos(np.pi * (z / cell + j))) / n + bend(z, j); z = np.linspace(-1, tall + 1, 240)
    for j in range(n + 1): o.append((np.c_[at(j, z), z], .034 + .012 * (j % 3 == 0)))
    for j in range(n):
        for m in range(-1, 11):
            if (m + j) % 2 == 0: continue
            h = m * cell; x = (at(j, h) + at(j + 1, h)) / 2; w = (at(j + 1, h) - at(j, h)) / 2; kind = int(k.rng(1000 * j + m % 10).integers(0, 3)); put = lambda P, r: o.append((P, r))
            if kind == 0: R = w - .02; put(ring(x, h, R, 34), .028); [put(q, .019) for q in foils(x, h, R, 3 + (j + m % 10) % 3, math.pi / 2)]
            elif kind == 1: y = h - .55; put(stem(x, h - cell * .98, y, 5), .026); [put(arc(x, y, x + t * w * .92, h + .35, 60, 10), .022) for t in (-1, 1)]; put(ring(x, h + .42, .20, 18), .018); put(stem(x, h + .62, h + cell * .95, 4), .018)
            else: [put(arc(x + t * w * .62, h - .72, x, h + .78, 70, 12), .024) for t in (-1, 1)]; [put(q, .018) for q in foils(x, h + .05, w * .60, 3, math.pi / 2)]; [put(sway(x + t * w * .62, h - .72, x, h - cell * .95, 8), .022) for t in (-1, 1)]
    return o


if __name__ == '__main__' and sys.argv[1:2] == ['看']:
    from PIL import Image
    i = int(sys.argv[2]); s = Sheet(p.wide(i), p.SILL, float(p.top(i + .5)), .03); [s.bar(P, r, m) for P, r, m in bay(i)]; img = np.where(s.D.T[::-1] < 0, 235, 60).astype(np.uint8); Image.fromarray(img).save(sys.argv[3]); print(img.shape)
