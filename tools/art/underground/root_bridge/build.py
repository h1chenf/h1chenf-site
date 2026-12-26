"""蜡根桥的东西：两边的崖台、裂谷的崖、化成一整块的桥身、两头竖着上去的两大把根、倒挂的蜡棱、右边崖上淌下去的蜡。
根、棱、蜡瀑布都照用户那张图一根根描（lines.py 里是量下来的线），这里把它们变成立体的，再化到一起。
用法：build.py [哪样 …]      存 WORK/桥.npz、WORK/灯.npy（根缝里透出来的光：位置、强弱）。不写哪样就全算，约一分钟；写了只重算那几样：桥 右把 左把 瀑 台 丝 棱 帘 崖 前 门 灯"""
import multiprocessing as mp, math, os, pickle, sys, time, numpy as np
import plan as p, lines as ln
import kit as k
from kit import M, fbm, noise1, ss, unit
from plan import A, at
sys.path.insert(2, os.path.join(p.HERE, '..', 'needle_ring'))
import cliff as rock, roots as r, walk as w
crust = lambda *q: rock.crust(*q, fine=.35)          # 他图上的石头是一道道竖着的大褶子，小碎块不多
GLOW = []          # 根缝里的光：(x, y, z, 强弱, 照多远, 冷不冷)
def glow(q, s=1.0, far=3.0, cold=0.0): GLOW.append((*np.asarray(q, float), s, far, cold))
Y = p.DEEP


# ---------- 崖 ----------
SHELF = {          # 两边的崖台：崖面的轮廓（上头一圈、底下一圈），台面从崖沿平铺到后墙
    '左': dict(no=1, wide=1.5, cell=.15, tris=30000, inner=[(-36, 28.2), (-24, 28.2), (-19.6, 28.2), (-18.8, 28.0), (-18.2, 28.0)], curves=[
        (-17.0, [(-36, 21.0), (-29, 21.0), (-24, 21.1), (-19.8, 21.1), (-15.9, 21.2), (-14.6, 21.7), (-14.5, 22.4), (-15.6, 24.4), (-16.6, 28.5)]),
        (-4.0, [(-36, 21.0), (-29, 21.1), (-24, 21.2), (-20.0, 21.2), (-16.3, 21.2), (-14.9, 21.6), (-14.6, 22.3), (-15.6, 24.2), (-16.6, 28.6)]),
        (3.0, [(-36, 21.2), (-29, 21.3), (-24, 21.4), (-20.4, 21.3), (-17.9, 21.2), (-16.5, 21.5), (-16.35, 22.1), (-17.2, 24.0), (-18.0, 28.6)]),
        (9.0, [(-36, 21.8), (-29, 21.9), (-24, 21.9), (-20.8, 21.9), (-18.7, 21.9), (-17.6, 22.2), (-17.2, 22.8), (-17.4, 24.0), (-18.2, 28.6)])]),
    '右': dict(no=2, wide=1.5, cell=.15, tris=34000, inner=[(14.6, 31.0), (15.6, 28.6), (18, 28.2), (24, 28.2), (36, 28.2)], curves=[
        (-17.0, [(9.4, 31.6), (10.9, 29.2), (12.6, 26.6), (14.0, 24.0), (15.4, 22.0), (18.0, 21.4), (24, 21.4), (30, 21.4), (36, 21.4)]),
        (-4.0, [(10.6, 31.2), (11.9, 29.0), (13.1, 26.8), (14.1, 24.2), (15.2, 22.3), (17.6, 21.6), (24, 21.7), (30, 21.7), (36, 21.7)]),
        (2.6, [(12.6, 31.2), (13.6, 29.0), (14.1, 26.8), (15.0, 25.0), (15.9, 23.9), (17.4, 22.9), (24, 22.6), (30, 22.6), (36, 22.6)]),          # 崖沿底下往里收，桥身的根从它前头过
        (5.0, [(12.2, 31.2), (13.0, 29.0), (13.3, 26.8), (13.8, 24.5), (14.5, 22.75), (16.7, 21.95), (24, 21.9), (30, 21.9), (36, 21.9)]),
        (9.0, [(12.4, 31.2), (13.1, 29.0), (13.4, 26.8), (13.8, 24.6), (14.6, 22.8), (16.8, 22.0), (24, 22.0), (30, 22.0), (36, 22.0)])]),
}
LEDGE = {          # 崖脚往外多出来的一截，顶上是斜的。top：(沿墙第几成, 顶多高)
    '右前': dict(no=10, wide=1.25, cell=.16, tris=15000, back=2.2, top=[(0, -2.6), (.10, -3.2), (.18, -3.2), (.24, -1.3), (.30, .2), (.36, 2.9), (.43, 3.7), (.57, 4.0), (1, 4.1)], curves=[
        (-17.0, [(15.2, 23.2), (13.9, 21.6), (12.95, 20.2), (13.9, 19.4), (16.4, 19.1), (21, 19.2), (30, 19.6)]),
        (-4.0, [(15.3, 23.2), (14.0, 21.7), (13.05, 20.3), (14.1, 19.6), (16.6, 19.3), (21, 19.4), (30, 19.8)]),
        (3.0, [(15.7, 23.2), (14.5, 21.9), (13.6, 20.8), (14.8, 20.0), (17.2, 19.7), (21, 19.8), (30, 20.0)])]),
}
LUMPS = [('碎_底左', (-13.1, 21.0, -11.2), (1.65, 1.2, 3.6), 21), ('碎_底右', (12.5, 20.6, -12.4), (1.05, .95, 2.6), 22),          # 画面底边探上来的两块石头：(叫什么, 在哪, 多大, 第几号)
         ('碎_沿1', (-18.95, 21.75, 6.7), (1.6, .66, 2.3), 23), ('碎_沿2', (-17.75, 21.8, 5.9), (1.15, .62, 1.75), 24), ('碎_沿3', (-17.05, 21.75, 5.0), (1.15, .62, 1.65), 25), ('碎_沿4', (-20.6, 21.7, 6.8), (1.5, .62, 2.0), 26)]          # 左边崖沿上立着的几块，挡在石阶前头，人走到跟前就淡掉
BACK = {          # 后头的崖
    '左后': dict(no=3, wide=2.7, cell=.21, tris=26000, curves=[
        (-30.0, [(-37, 28.0), (-28, 27.6), (-21, 27.8), (-16.4, 28.4), (-12.9, 30.4), (-9.8, 32.6), (-8.0, 36), (-8.8, 41), (-11, 47), (-18, 53)]),
        (5.0, [(-37, 28.2), (-28, 27.8), (-21, 27.9), (-17.0, 28.6), (-14.0, 30.8), (-11.0, 33.0), (-9.5, 36.4), (-10.0, 41), (-12, 47), (-18, 53)]),
        (22.0, [(-37, 26.0), (-28, 25.8), (-21, 26.4), (-16.8, 27.6), (-13.6, 30.2), (-11.0, 32.6), (-9.8, 36.0), (-10.4, 41), (-12, 47), (-18, 53)])]),
    '右后': dict(no=4, wide=2.7, cell=.21, tris=26000, curves=[
        (-30.0, [(17, 54), (11, 48), (8.4, 42), (8.0, 36.6), (8.8, 32.8), (10.6, 30.6), (13.6, 28.8), (18, 28.0), (26, 27.8), (37, 27.8)]),
        (5.0, [(18, 54), (12, 48), (9.0, 42), (7.2, 37.2), (9.0, 33.4), (11.8, 30.8), (14.6, 28.8), (18.6, 28.1), (26, 28.0), (37, 28.0)]),
        (22.0, [(18, 54), (12.4, 48), (9.4, 42), (7.8, 36.8), (9.8, 32.8), (12.4, 30.0), (15.0, 28.0), (18.6, 26.8), (26, 26.0), (37, 25.8)])]),
    '右后下': dict(no=11, wide=2.9, cell=.30, tris=12000, curves=[
        (-46.0, [(9, 58), (2.0, 48), (-1.6, 42), (-.6, 38.6), (3.2, 36.8), (9, 36.4), (16, 37)]),
        (-11.0, [(9, 58), (3.4, 48), (1.6, 42.4), (2.0, 39.2), (4.8, 37.4), (9, 36.8), (16, 37)]),
        (-2.0, [(9, 58), (4.4, 48), (2.6, 43), (3.2, 40.0), (5.6, 38.2), (9, 37.2), (16, 37)])]),
}
FAR = {          # 裂谷那头
    '远左': dict(no=5, wide=2.6, cell=.55, tris=7000, curves=[(-66.0, [(-42, 50), (-26, 56), (-16, 60), (-10.5, 63), (-8.6, 68), (-10, 76)]), (44.0, [(-44, 50), (-28, 56), (-18, 60), (-12.0, 63), (-10.2, 68), (-11, 76)])]),
    '远右': dict(no=6, wide=2.6, cell=.55, tris=7000, curves=[(-66.0, [(2, 78), (1.0, 70), (2.8, 63), (8, 58), (18, 54), (40, 50)]), (44.0, [(1, 78), (.2, 70), (2.0, 63), (8, 58), (18, 54), (40, 50)])]),
    '远': dict(no=7, wide=3.4, cell=.9, tris=6000, curves=[(-96.0, [(-40, 92), (-18, 94), (-7, 98), (4, 96), (18, 92), (44, 88)]), (44.0, [(-40, 92), (-18, 94), (-7, 98), (4, 96), (18, 92), (44, 88)])]),
}
def lookup(wall, t, z):
    """墙上任意 (沿墙几米, 多高) 的 (XY, 往外的方向)。"""
    q = np.linspace(wall.Z[0], wall.Z[-1], 60); R = wall.up(q); i = np.clip((np.clip(z, q[0], q[-1]) - q[0]) / (q[1] - q[0]), 0, 58.999); a = i.astype(int); f = (i - a)[..., None]; j = np.clip(np.interp(t, wall.s, np.arange(len(wall.s))), 0, len(wall.s) - 1.001); b = j.astype(int); e = (j - b)[..., None]; g = lambda u, v: R[u, np.clip(v, 0, R.shape[1] - 1)]; X = (g(a, b) * (1 - e) + g(a, b + 1) * e) * (1 - f) + (g(a + 1, b) * (1 - e) + g(a + 1, b + 1) * e) * f; T = unit(g(a, b + 4) - g(a, b - 4)); return X, np.stack([T[..., 1], -T[..., 0]], -1)
def edge(wall, s):
    """崖沿：每一列在多高的地方翻到台面上。"""
    z = np.full(len(s), 5.5)
    for _ in range(4): X, _n = lookup(wall, s, z); z = p.walk(X[:, 0]) - .16
    return z
LIP = {}          # 两边崖沿的线
def shelves():
    out = {}; LIP.clear()
    for n, c in SHELF.items():
        wall = rock.Wall(c['curves']); a = c['cell']; s = np.linspace(0, wall.long, int(wall.long / a) + 1); zt = edge(wall, s); m = int((zt.max() + 17) / a / 1.1); q = np.linspace(0, 1, m) ** .92; S = np.broadcast_to(s, (m, len(s))); Z = -17 + (zt + 17)[None] * q[:, None]; X, N = lookup(wall, S, Z); h = crust(S, Z, c['wide'], 700 + c['no']) * (1 - .55 * ss(-1.6, 0, Z - zt[None])); B = X + N * h[..., None]; E = B[-1]; LIP[n] = np.c_[E, zt, s]; I = k.spline(np.array(c['inner'], float), 60); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(I, axis=0), axis=1))]; v = np.linspace(0, 1, len(s)); C = np.stack([np.interp(v * u[-1], u, I[:, i]) for i in (0, 1)], -1)
        # 台面：崖沿到后墙，走的那一条平一点，两边高低不平。走的一条另存一份，和旁边叠着一条边，减面以后不裂缝
        f = np.linspace(0, 1, 40)[1:, None, None] ** 1.15; T = E[None] + (C[None] - E[None]) * f; d = np.abs(T[..., 1] - p.lane(T[..., 0])); P = np.stack([T[..., 0], T[..., 1], 0 * d], -1); z = p.tread(T[..., 0]) * (1 - ss(1.15, 1.5, d)) + p.walk(T[..., 0]) * ss(1.15, 1.5, d); z = z + .035 * fbm(P * 1.9, 31, 3) + ss(.9, 2.6, d) * (.34 * np.clip(fbm(P * .62, 33, 3) + .1, -.35, 1) + .10 * rock.facet(T[..., 0], T[..., 1], .5, .5, 35)) + .42 * ss(1.25, 2.1, p.lane(T[..., 0]) - T[..., 1]) * np.clip(.45 + fbm(P * .8, 37, 3), 0, 1) - .10 * (1 - ss(0, .10, f[..., 0]))
        V = np.concatenate([np.concatenate([B, Z[..., None]], -1), np.concatenate([T, z[..., None]], -1)]); V, F, C_ = k.grid(V).tris(); q3 = V[F].mean(1); off = np.abs(q3[:, 1] - p.lane(q3[:, 0])); high = q3[:, 2] - p.walk(q3[:, 0]); lane = (off < 1.6) & (high > -.5); A1 = k.slim(V, F[lane], int(lane.sum() * .5), agg=2); A2 = k.slim(V - A(0, 0, .02), F[~((off < 1.3) & (high > -.3))], c['tris'] - int(lane.sum() * .5), agg=4); out['道_' + n] = (A1[0], A1[1], np.ones(len(A1[0]))); out['台_' + n] = (A2[0], A2[1], np.ones(len(A2[0])))
    return out
def ledge(c):
    wall = rock.Wall(c['curves']); a = c['cell']; s = np.linspace(0, wall.long, int(wall.long / a) + 1); z0 = wall.Z[0]; zt = np.interp(s / wall.long, *np.array(c['top'], float).T) + .5 * noise1(s / 1.7, 760 + c['no']) + .2 * noise1(s / .5, 761 + c['no']); m = int((zt.max() - z0) / a / 1.1); q = np.linspace(0, 1, m); S = np.broadcast_to(s, (m, len(s))); Z = z0 + (zt - z0)[None] * q[:, None]; X, N = lookup(wall, S, Z); B = np.concatenate([X + N * crust(S, Z, c['wide'], 700 + c['no'])[..., None], Z[..., None]], -1); f = np.linspace(0, 1, 16)[1:, None]; P = np.concatenate([B[-1][None, :, :2] - N[-1][None] * (c['back'] * f)[..., None], (zt + .9 * f ** 1.4)[..., None]], -1); P[..., 2] += .30 * fbm(P * [.9, .9, 0], 770 + c['no'], 3) * np.minimum(f * 4, 1); V, F, _ = k.grid(np.concatenate([B, P])).tris(); return (*k.slim(V, F, c['tris'], agg=4)[:2],)
GATES = {'左': dict(mid=A(-28.3, 24.4), T=unit(A(.05, 1.0)), z=float(p.walk(-28.3))), '右': dict(mid=A(28.6, 24.45), T=unit(A(.05, -1.0)), z=float(p.walk(28.6)))}
for _g in GATES.values(): _g.update(half=.98, spring=1.8, crown=2.95, N=A(_g['T'][1], -_g['T'][0]))
ENDS = {          # 两头封路的崖，当中开着拱门
    '左头': dict(no=8, wide=1.0, cell=.16, tris=9000, gate='左', curves=[(3.0, [(-24.8, 14.0), (-27.4, 17.0), (-28.6, 20.6), (-28.4, 24.4), (-28.3, 27.4), (-26.4, 30.4)]), (13.0, [(-25.4, 14.0), (-27.8, 17.0), (-28.8, 20.6), (-28.5, 24.4), (-28.1, 27.4), (-25.6, 30.4)]), (22.0, [(-22.4, 14.0), (-24.6, 17.0), (-25.6, 20.6), (-25.6, 24.4), (-25.0, 27.4), (-22.8, 30.4)])]),
    '右头': dict(no=9, wide=1.0, cell=.16, tris=9000, gate='右', curves=[(3.0, [(26.6, 30.4), (28.4, 27.4), (28.5, 24.4), (28.7, 20.6), (27.6, 17.0), (25.0, 14.0)]), (13.0, [(25.8, 30.4), (28.2, 27.4), (28.6, 24.4), (28.9, 20.6), (28.0, 17.0), (25.6, 14.0)]), (22.0, [(23.0, 30.4), (25.2, 27.4), (25.8, 24.4), (25.8, 20.6), (24.8, 17.0), (22.6, 14.0)])]),
}
ENDS['左头']['curves'] = [(z, c[::1]) for z, c in ENDS['左头']['curves']]
def gate_dist(G, X, Z): q = X - G['mid']; x, y, h = np.abs(q @ G['T']), q @ G['N'], Z - G['z']; a, c = G['half'] + .32, G['crown'] + .32; d = np.where(h < G['spring'], x - a, np.hypot(x, (h - G['spring']) * a / (c - G['spring'])) - a); return np.where(np.abs(y) < 4, d, 9.0)
def wallsheet(n, c, flip=False):
    wall = rock.Wall(c['curves']); a = c['cell']; z0, z1 = wall.Z[0], wall.Z[-1]; s = np.linspace(0, wall.long, int(wall.long / a) + 1); z = np.linspace(z0, z1, int((z1 - z0) / a / 1.15) + 1); S, Z = np.meshgrid(s, z); X, N = lookup(wall, S, Z); g = k.rng(800 + c['no']); h = rock.relief(g, S, Z, c['wide'], (5, 20), 1.0, 800 + c['no']) * .55 if n.startswith('远') else crust(S, Z, c['wide'], 800 + c['no']); G = GATES.get(c.get('gate'))
    if G: d = gate_dist(G, X, Z); h = np.minimum(h, .22) * ss(-.1, 1.6, d) - .10 * (1 - ss(0, .6, d))
    V, F, _ = k.grid(np.concatenate([X + N * h[..., None], Z[..., None]], -1)).tris()
    if G: q = V[F].mean(1); F = F[~(gate_dist(G, q[:, :2], q[:, 2]) < -.16)]
    V, F, _ = k.slim(V, F, c['tris'], agg=4); return V, F, np.ones(len(V))

# ---------- 照图描的根 ----------
Q = {n: np.array(q, float).T for n, q in ln.EDGE.items()}; Q['前'] = np.c_[[[-20, 20, 42], [74, 100, 128]], Q['前']]; LANE = p.px(p.mid(np.linspace(p.s_at(-20.4), p.s_at(18.5), 400))).T
def skin(u, v):
    """图上一点落在桥身外皮上的话，离中线多远（负的朝镜头）：后沿 1.1，脚下 0，前沿 -1.15，桥肚子最鼓的地方 -1.35，底 -0.7。"""
    a, c, b, e = (np.interp(u, *q) for q in (Q['后'], LANE, Q['前'], Q['底'])); a = np.minimum(a, c - 2); b = np.maximum(b, c + 4); h = (b + e) / 2; f = lambda x, y, p_, q: p_ + (q - p_) * np.clip((v - x) / np.maximum(y - x, 1), 0, 1); return np.where(v < c, f(a, c, 1.1, 0), np.where(v < b, f(c, b, 0, -1.15), np.where(v < h, f(b, h, -1.15, -1.35), f(h, e, -1.35, -.7))))
def draw(L, deep, step=.10):
    """图上描的一根 → 世界里的中心线和半径。L：[(u, v, 粗几像素, …)]；deep(控制点插出来的每一点, 半径) → 离中线几米。"""
    K = np.array(L, float); w_ = np.r_[1, 1, .5, np.full(K.shape[1] - 3, 40)]; n = max(8, int(np.linalg.norm(np.diff(K[:, :2], axis=0), axis=1).sum() / p.F * Y / step)); K = r.bend(K * w_, n) / w_; R = .5 * K[:, 2] / p.F * Y; y = Y + deep(K, R); return np.c_[(K[:, 0] - p.W / 2) / p.F * y, y, p.CAM[2] - (K[:, 1] - p.HORIZON) / p.F * y], R
def on(L, step=.10): """贴着桥身外皮摆的一根。第四个数：往镜头这边多抬几米。右头从蜡瀑布前头过去，搭到崖沿上。"""; return draw([(*q, 0.0)[:4] for q in L], lambda K, R: fore(K[:, 0], skin(K[:, 0], K[:, 1])) + .75 * R - K[:, 3], step)
def fore(u, d): f = ss(1070, 1130, u); return d * (1 - f) + np.minimum(d, -1.15 - .65 * ss(1080, 1190, u)) * f
UP = lambda L: [(L[0][0] + .4 * (L[0][0] - L[1][0]), -280, *L[0][2:]), *L]          # 再往上接一截：人走到右头，镜头抬得高，看得见它从哪儿下来
def hang(L, layer, seed, thin=1.0, loose=.12):
    """从高处挂下来、搭到桥面上的一根：上头离中线多远照 layer 走，到了桥面就贴着桥身；桥后头那几层一直伸到桥面后沿里去。thin：比图上量的收细几成；loose：前后错开几米。"""
    v, d, stick = layer; back = not stick and L[-1][1] > 150 and L[-1][0] < 1030; L = [(a, b, c * thin) for a, b, c in (UP(L) if L[0][1] == -190 else L)]; a, b, c = L[-1]; L = L + [(a - 7, max(b + 9, float(np.interp(a - 7, *Q['后'])) + 6), c * .85)] if back else L; low = L[-1][1]; (a, b, c), (a2, b2, _) = L[0], L[1]; L = [(a + .5 * (a - a2), b - 13, c * .8)] + L if b > -100 else L; top = L[0][1]
    def deep(K, R): w_ = ss(v[-1] - 14, v[-1] + 6, K[:, 1]) * stick; q = np.interp(K[:, 1], v, d) + loose * noise1(K[:, 1] / 55 + 3 * seed, 880 + seed) * ss(v[-1] + 5, v[-1] - 40, K[:, 1]); q = q * (1 - w_) + (skin(K[:, 0], K[:, 1]) + .02) * w_; e = ss(low - 34, low, K[:, 1]) * back; return q * (1 - e) + .88 * e + .30 * ss(top + 16, top, K[:, 1]) * (top > -100)
    return on_shelf(*draw(L, deep, .11))
def taper(P, long=1.6, tip=.10, right=None):
    """两头收细，免得露出切口。right：右头收多长。"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return tip + (1 - tip) * np.minimum(ss(0, long, s), ss(0, right or long, s[-1] - s))
def tread(P, R, top=.02):
    """脚要踩的那一条（中线前后半米）压平：最高的地方正好是脚下，两边慢慢放开。"""
    d = P[:, 1] - p.lane(P[:, 0]); x = P[:, 0]; f = ss(-1.0, -.5, d) * ss(.95, .55, d) * ss(p.LEFT - 1.2, p.LEFT + .2, x) * ss(p.RIGHT + 1.2, p.RIGHT - .2, x); fl = p.walk(x); f = f * ss(fl - .75, fl - .35, P[:, 2]); P = P.copy(); P[:, 2] = P[:, 2] * (1 - f) + np.clip(P[:, 2], fl - .13 - R, fl + top - R) * f; return P
def over_steps(P, R):
    """桥面的根铺到左边石阶上：压着阶沿走，往两边摊宽一点，把石阶盖住。"""
    f = ss(p.LEFT + .5, p.LEFT - .3, P[:, 0]); P = P.copy(); P[:, 1] = Y + (P[:, 1] - Y) * (1 + .35 * f); P[:, 2] = P[:, 2] * (1 - f) + (p.walk(P[:, 0]) + .15 - .15 * R) * f; return P          # 阶沿比走的那条线高不到二十厘米
def on_shelf(P, R):
    """到了右边崖台上，别钻进地里。"""
    f = P[:, 0] > p.RIGHT - .3; P = P.copy(); P[f, 2] = np.maximum(P[f, 2], p.walk(P[f, 0]) - .15 * R[f]); return P, R
def along(P): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]


# ---------- 桥身 ----------
def ropes():
    """前头的几大股。左头伸进崖里，右头几根一直伸到崖沿上那把根里去，不然露一截断头。"""
    out = []
    for i, L in enumerate(ln.ROPE): u, v, c = L[-1][:3]; L = [(L[0][0] - 42, L[0][1] - 4, L[0][2])] + L if L[0][0] < 125 else L; P, R = on([q for q in L if q[0] < 1172 or u < 1130] + [(1186, 158 - 5 * (i % 3), c), (1204, 134 - 3 * (i % 3), c * .9), (1222, 116 - (i % 3), c * .7, .15)] if u > 1130 else L); P = r.wander(P, .025, 60 + i, .5); out.append((tread(P, R), R * taper(P, .8, .35)))
    return out
def around(u, v):
    """桥面左头开着两个窗：从那儿过的根往两边绕开。"""
    for a, b, wide, tall, *_ in ln.WINDOW[:2]: f = np.sqrt(np.clip(1 - ((u - a) / (1.35 * wide)) ** 2, 0, 1)) * tall * .85; v = np.where(v < b, np.minimum(v, b - f), np.maximum(v, b + f))
    return v
def bridge(g):
    """整座桥化成一块蜡：前头的几大股照图描，桥面是一片顺着桥织来织去的根，后沿拱起一串圈。"""
    T = []
    def take(P, R, seed, k_, **q): s = along(P); T.append(dict(P=P, R=R * (1 + .20 * noise1(s / .6 + seed, seed + 1) + .11 * noise1(s / .22 + seed, seed + 2)), seed=seed, k=k_, **{**dict(lump=.13, flute=.15, twist=.3, ring=.022), **q}))
    for i, (P, R) in enumerate(ropes()): take(r.wander(P, .022, 90 + i, .28), R * 1.04, 80 + 3 * i, .045)
    # 桥面朝前的一半：从脚下到前沿一根挨一根，忽粗忽细，当中留得出黑缝；上头再斜着爬几根细的。左头一直铺到石阶上去
    u = np.linspace(-6, 1240, 450); a, b = np.interp(u, *LANE), np.interp(u, *Q['前']); n = 8; swim = lambda j, over, g_: np.clip(.5 + .56 * np.sin(g_.uniform(.008, .017) * u + g_.uniform(0, 6.3)) + .16 * noise1(u / 45 + 3 * j, 150 + j), 0, 1) if over else np.clip(.10 * noise1(u / 95 + 5 * j, 110 + j) + .045 * noise1(u / 30 + 5 * j, 111 + j), -1, 1)
    for j in range(n + 8): over = j >= n; f = np.clip(swim(j, over, g) + (0 if over else (j + .5) / n), 0, 1); w_ = (g.uniform(2.8, 4.6) if over else g.uniform(4.2, 7.0)) * (1 + .34 * noise1(u / 34 + 7 * j, 100 + j)) * (1 - .25 * ss(1030, 1120, u)); P, R = draw(np.c_[u, around(u, a - 1 + (b - a + 1) * f), w_, np.full(len(u), .05 * over)][::7], lambda K, R: skin(K[:, 0], K[:, 1]) + .75 * R - K[:, 3], .11); take(over_steps(tread(P, R, .05 if over else .015), R), R * taper(P, 1.2, .3), 4100 + j, .014, lump=.12)
    # 朝后的一半：图上只看得见一条沿，人走起来镜头高一点就看得见了
    x = np.linspace(p.LEFT - 3.4, p.RIGHT + 1.6, len(u)); q = p.W / 2 + x / (Y + 1.1) * p.F; back = np.clip(p.CAM[2] - (np.interp(q, *Q['后']) - p.HORIZON) / p.F * (Y + 1.1), p.walk(x) - .42, p.walk(x) - .05); m = 6
    for j in range(m + 5): over = j >= m; f = np.clip(swim(40 + j, over, g) + (0 if over else (j + .6) / m), 0, 1); d = .06 + 1.06 * f; e = ss(.35, 1.1, d); R = (g.uniform(.042, .068) if over else g.uniform(.066, .105)) * (1 + .32 * noise1(x / 1.0 + 7 * j, 140 + j)); P = np.c_[x, p.lane(x) + d, p.walk(x) * (1 - e) + back * e + (.05 if over else .01) - R][::7]; P, R = r.bend(P, 340), np.interp(np.linspace(0, 1, 340), np.linspace(0, 1, len(R)), R); take(over_steps(P, R), R * taper(P, 1.2, .3), 4200 + j, .014, lump=.12)
    x = np.arange(p.LEFT - 1.6, p.RIGHT + 1.6, .11); down = 1.2 * ss(p.LEFT - .1, p.LEFT - 1.6, x) + .6 * ss(p.RIGHT + .6, p.RIGHT + 1.6, x); T.append(dict(P=np.c_[x, p.lane(x) + .18, p.walk(x) - .30 - down], R=np.full(len(x), .5), seed=4000, lump=.05, flute=.04, flat=np.stack([np.full(len(x), 1.75), np.full(len(x), .24)], -1), k=.03))          # 底下垫的一片，缝里看下去是它，不会漏空
    for i, L in enumerate(ln.RING): (a, b, c, d), (a2, b2, c2, d2) = L[0], L[-1]; low = np.mean([q[3] for q in L]) < 0; P, R = draw([(a - 3, b + (-15 if low else 9), c, -.78 if low else d - .3), *L, (a2 + 3, b2 + (-27 if low and a2 > 1040 else -15 if low else 9), c2, -1.42 if low and a2 > 1040 else -.78 if low else d2 - .3)], lambda K, R: K[:, 3], .07); f = ss(.1, -.5, P[:, 1] - Y) * (P[:, 0] > p.LEFT - .8) * (P[:, 0] < p.RIGHT + 1.5); P[:, 2] -= f * np.maximum(P[:, 2] - p.walk(P[:, 0]) + .03 + R, 0); take(r.wander(P, .045, 505 + i, .30), R * (.74 if low else .86) * taper(P, .3, .7), 510 + 3 * i, .07)
    return r.fuse(T, cell=.030, tris=300000, blur=.5, rub=3)
def fibres(m, g):
    """窗里的细根：一窗的都顺着差不多的方向，从上头那根的背后弯到下头那根的背后，一根挨一根。"""
    for i, (u, v, a, b, c, lean) in enumerate(ln.WINDOW):
        side = g.choice([-1, 1]) * g.uniform(.10, .30)
        for j in range(int(c * 1.45)):
            t = np.linspace(0, 1, 13); q = (j + g.random()) / int(c * 1.45) * 2 - 1; U_ = u + a * 1.05 * q + lean * b * 1.6 * (t - .5) + (side + .20 * noise1(q * 2.2 + i, 430 + i) + g.normal(0, .15)) * a * np.sin(np.pi * t) + 2.6 * noise1(t * 2.4 + 7 * j, 440 + 31 * i + j); V_ = v + b * 1.35 * (2 * t - 1); d = skin(U_, V_) + .10 + .26 * np.sin(np.pi * t) * g.uniform(.3, 1.2); y = Y + d; P = np.c_[(U_ - p.W / 2) / p.F * y, y, p.CAM[2] - (V_ - p.HORIZON) / p.F * y]
            r.put(m, P, (g.uniform(.020, .042) if g.random() < .86 else g.uniform(.046, .070)) * (1 + .3 * noise1(t * 4 + j, 480 + j)) * (.75 + .5 * np.abs(2 * t - 1)), 5000 + 60 * i + j, 5, g.uniform(.85, 1.1), lump=.05, flute=.0)
def sheet(u, top, low, deep, lean, seed, rows=12, fold=.09):
    """一片竖着打褶的蜡：密密的丝化成的帘子。u：图上从左到右；top、low：每一列从图上哪儿垂到哪儿；deep(u, v) → 离中线几米；lean：往下走一个像素歪几个像素。"""
    t = np.linspace(0, 1, rows)[:, None]; v = top + (low - top) * t; q = u[None] + 0 * t - lean * (v - (top + low) / 2); d = deep(u[None] + 0 * t, v) + fold * noise1(q / 5.2, seed) + .5 * fold * noise1(q / 2.1, seed + 1); y = Y + d; V = np.stack([(u - p.W / 2) / p.F * y, y, p.CAM[2] - (v - p.HORIZON) / p.F * y], -1); m = k.grid(V[::-1], (1 + .25 * noise1(q / 2.1, seed + 1))[::-1].ravel()); m.uv = np.stack([-V[..., 2] / r.GRAIN[0], q / p.F * Y / r.GRAIN[1]], -1)[::-1].reshape(-1, 2); return m
def lining(m, g):
    """桥身里头、右边那一大把后头衬着的帘子：灯在它前头，从窗里、根缝里看进去是一片亮的丝，不是一个黑洞。"""
    u = np.arange(84, 1206, 1.5); c, b, e = (np.interp(u, *q) for q in (LANE, Q['前'], Q['底'])); m.put(sheet(u, c + .55 * (b - c), np.maximum(e - 4 + 18 * ss(548, 575, u) * ss(648, 628, u) + 30 * ss(1056, 1068, u) * ss(1116, 1104, u), b + 6), lambda x, v: skin(x, v) + .74, .25 * np.sin(u / 90), 7100))
    u = np.arange(1070, 1240, 1.6); m.put(sheet(u, np.full(len(u), -280.0), np.interp(u, [1070, 1100, 1180, 1240], [134, 128, 116, 92]), lambda x, v: np.interp(v, *ln.LAYER[5][:2]) + .55 - 1.5 * ss(50, 130, v), -.10, 7110, 22, .16))
    u = np.arange(50, 104, 1.6); m.put(sheet(u, np.full(len(u), -280.0), np.full(len(u), 108.0), lambda x, v: np.interp(v, *ln.LAYER['L'][:2]) + .75, -.25, 7120, 18, .12))


# ---------- 两头竖着上去的两大把 ----------
def bundle(L, g, box, tris, seed):
    """一大把化到一起。L：[(中心线, 半径)]。"""
    T = []
    for i, (P, R) in enumerate(L): s = along(P); P = r.wander(r.wander(P, .03, seed + i, .6), .018, seed + 40 + i, .25); T.append(dict(P=P, R=R * 1.04 * taper(P, .3, .55, .9) * (1 + .20 * noise1(s / .5 + i, seed + 90 + i) + .11 * noise1(s / .2 + i, seed + 130 + i)), seed=seed + 3 * i, k=.030, lump=.14, flute=.15, twist=.35, ring=.022))
    return r.fuse(T, *box, cell=.034, tris=tris, blur=.5, rub=3)
def lefts(): return [hang(L, ln.LAYER['L'], i, .70, .22) for i, L in enumerate(ln.LEFT)]
def between(A_, B_, f, thin):
    """描下来的两根当中再补一根：各走各的几成。"""
    X, Y_ = (r.bend(np.array(L, float) * [1, 1, 20], 16) / [1, 1, 20] for L in (A_, B_)); K = X * (1 - f) + Y_ * f; K[:, 2] *= thin; return [tuple(q) for q in K]
def rights():
    long = [(L, b) for L, b in ln.RIGHT if L[0][1] == -190 and b < 3]; near = lambda A_, B_: abs(A_[2][0] - B_[2][0]) < 14; more = [(between(A_, B_, (.42, .56, .48)[i % 3], .62), b, i) for i, ((A_, b), (B_, c)) in enumerate(zip(long, long[1:])) if b == c and near(A_, B_)]
    return [hang(L, ln.LAYER[b], 20 + i, .82, .12) for i, (L, b) in enumerate(ln.RIGHT)] + [hang(L, ln.LAYER[b], 70 + i, 1.0, .22) for L, b, i in more] + [draw(L, lambda q, R: q[:, 3]) for L in ln.RIM]
def left(g): return bundle(lefts(), g, ((-20.5, 23.0, -.2), (-11.0, 27.2, 16.6)), 70000, 6000)
def right(g): return bundle(rights(), g, ((6.6, 21.2, .6), (19.5, 27.8, 16.6)), 150000, 6400)
def threads(m, g):
    """粗根面上贴着的细丝：一根粗的就不是一根光管子。"""
    for i, (P, R) in enumerate(ropes()): r.threads(m, P, R, 4 if len(P) > 60 else 3, 5200 + 10 * i, g, p.CAM)
    for i, (P, R) in enumerate(lefts() + rights()): r.threads(m, P, R, 3 if R.max() > .12 else 2, 5600 + 10 * i, g, p.CAM)
RIM_, RIMD = (np.array([[q[0], q[a]] for q in ln.RIM[0]], float).T for a in (1, 3))          # 右边崖沿那根：图上多高、离中线几米
def hair(m, g):
    """两大把后头的细根：顺着往下披，灯在它们后头。"""
    U = lambda K: np.array([at(u, v, Y + d) for u, v, d in K])
    r.fan(m, [U(((1050, -280, 3.6), (1046, 0, 3.4), (1034, 60, 3.0), (1010, 112, 2.4), (985, 160, 1.8), (950, 200, 1.4))), U(((1100, -280, 3.3), (1096, 0, 3.0), (1086, 60, 2.7), (1064, 112, 2.1), (1040, 140, 1.5), (1020, 158, 1.1))), U(((1146, -280, 3.1), (1142, 0, 2.8), (1146, 60, 2.4), (1140, 100, 1.8), (1118, 124, 1.3), (1090, 142, .9))), U(((1190, -280, 3.3), (1186, 0, 3.0), (1186, 50, 2.8), (1192, 80, 2.4), (1186, 104, 1.8), (1172, 122, 1.2))), U(((1250, -280, 3.5), (1246, 0, 3.3), (1242, 40, 3.0), (1236, 66, 2.8), (1228, 90, 2.4), (1222, 112, 1.9)))], 70, .026, 3600, g, 5, .9, .5, .20, 54, .95, 1.0, lambda P, R: on_shelf(P, R)[0])
    r.fan(m, [U(((40, -280, 3.0), (44, 0, 2.8), (52, 60, 2.4), (76, 100, 1.9), (100, 112, 1.5))), U(((100, -280, 3.0), (98, 0, 2.7), (106, 60, 2.2), (128, 100, 1.7), (160, 126, 1.3)))], 24, .026, 3800, g, 5, .9, .5, .20, 50, .95, 1.0)
    for i in range(26): u = g.uniform(1246, 1330); v = g.uniform(6, 60); a = g.uniform(-26, 6); K = [(u, v, 2.2), (u + a * .4, v + 14, 2.1), (u + a, v + 30, 1.9), (u + a * 1.3 + g.normal(0, 5), min(v + g.uniform(34, 60), float(np.interp(u + a * 1.3, *RIM_)) - 5), 1.7)]; P, _ = on_shelf(r.bend(U(K), 16), np.full(16, .02)); r.put(m, r.wander(P, .05, 3900 + i, .4), g.uniform(.010, .022) * np.linspace(1, .4, 16), 3900 + i, 5, .62)


# ---------- 倒挂的蜡棱 ----------
def ice(m, g):
    """照图一根根挂：头是圆的，陷在桥肚子那几根里，往下收得很尖。最后补几根图上看不清的小的。"""
    for i, (u, v, w_, a, b, *d) in enumerate(ln.TIPS + ln.DRIPS):
        rim = u > 1168 and v < 165; r0 = .5 * w_ / p.F * Y; low = v > float(np.interp(u, *Q['底'])) + 5; y = Y + (float(np.interp(u, *RIMD)) - .02 if rim else d[0] + .22 + .4 * r0 if d else -.52 + .5 * r0 if low else float(skin(u, v - 9)) + .28 + .8 * r0 + g.normal(0, .05)); up = 7 if d else 4 if rim else 1 if low else 10 + .45 * w_; P0, P1 = at(u, v - up, y), at(a, b, y if rim or d or low else Y - .74); h = P0[2] - P1[2]; q = np.r_[0, .12, .4, .9, np.linspace(1.6, max(h / r0, 3), max(7, min(20, int(h / .14))))] * r0; q = np.minimum(q, h) / h; e = 6000 + i; R = r0 * ((1 - q) ** 1.05 * .86 + .14 * (1 - q) ** 5) * (1 + .07 * noise1(q * h / .28 + i, e)) * np.sqrt(np.clip(1 - np.clip(1 - q * h / (1.1 * r0), 0, 1) ** 2, .004, 1)) + .002
        P = P0 + (P1 - P0) * q[:, None]; P[:, :2] += (.018 * h * np.sin(np.pi * q))[:, None] * np.stack([noise1(q * 1.7 + i, e + 1), noise1(q * 1.7 + 5 + i, e + 2)], -1); r.put(m, P, R, e, 9 if w_ > 10 else 7, g.uniform(.9, 1.06), lump=.0, flute=.16)
    for i in range(60): x = g.uniform(p.LEFT + 1, p.RIGHT - 1); u = p.W / 2 + x / Y * p.F; r.icicle(m, at(u, float(np.interp(u, *Q['底'])) - 6, Y + g.uniform(-.8, .7)), g.uniform(.25, .9) * (1.3 if g.random() < .2 else 1), g.uniform(.035, .075), 1600 + i, 6)


# ---------- 右边崖上一层层淌下去的蜡 ----------
SHINE = [(1142, 262, 1.0), (1124, 306, .85), (1160, 300, .8), (1140, 372, .6)]          # 桥底下那一片最亮，光从蜡前头照进去：(u, v, 强弱)
def falls():
    wall = rock.Wall(SHELF['右']['curves']); tt = np.linspace(0, 12, 320); lip = edge(wall, tt); rough = lambda t, z: crust(t, z, SHELF['右']['wide'], 702) * (1 - .55 * ss(-1.6, 0, z - np.interp(t, tt, lip))); high = lambda v, y: p.CAM[2] - (v - p.HORIZON) * y / p.F
    near, far = r.face(wall, 0.0), r.face(wall, 1.0); mid = float(np.median([high(v, 24.0) for _, v, *_ in ln.FALL])); R0 = near(tt, 0 * tt + mid); N0 = far(tt, 0 * tt + mid) - R0
    def spot(u, v, wide=0.0):          # 图上一点 → 沿墙几米、多远（cascade 里是贴着 mid 那么高的一圈往外量的，这儿照样量）
        y = 25.0
        for _ in range(4): z = 0 * tt + high(v, y); o = ((near(tt, z) - R0) * N0).sum(1) + rough(tt, z) + .16 * wide + .20; P = R0 + N0 * o[:, None]; t = float(np.interp(u, np.maximum.accumulate(p.px(P)[:, 0]), tt)); y = float(np.interp(t, tt, P[:, 1]))
        return t, y
    D = [(t, high(v, y), wide * y / p.F, high(low, y)) for u, v, wide, low in ln.FALL for t, y in [spot(u, v, wide / 33)]]; L = [(t, high(v, y), high(low, y), q) for u, v, low, q in ln.THIN for t, y in [spot(u, v)]]
    mesh, front = r.cascade(wall, rough, D, L, 2001, 120000, sheet=.45, mid=mid, bury=.4, blur=.6, strand=.14, gap=.22, proud=.32, aprons=[(t, high(v, y), wide * y / p.F, high(low, y)) for u, v, wide, low in ln.APRON for t, y in [spot(u, v)]]); mesh[2][:, 0] *= .66 + .34 * ss(-12.5, -3.0, mesh[0][:, 2])          # 越往下越暗
    for u, v, s in SHINE: t, y = spot(u, v); glow(front(t, high(v, y), .80), s * 2.4, 4.6)
    for z, s in ((1.2, 2.0), (-2.2, 1.9), (-6.2, 1.05), (-10.2, .55)): glow(r.face(wall, .05, rough)(np.array([6.4]), np.array([z]))[0] + A(-1.7, -2.1, 0), s * 1.3, 9.0, 1.0)          # 裂谷里漫下来的冷光，照蜡瀑布的肩膀
    m = r.Strands(); g = k.rng(2101)
    for i, (t, h, W, low) in enumerate(D):          # 每一坨的下沿挂几根直着下来的小棱，长的一直垂到下一坨前头
        for j in range(int(3 + 5 * W)): e = g.uniform(-.96, .96); a = t + .50 * W * e; top = h - W * (.30 + .42 * e * e) - .10 * g.random(); size = g.uniform(.045, .095); r.icicle(m, front(a, top, -.6 * size), (top - low + .3 * W) * g.uniform(.25, 1.0) ** 1.3 + .25, size, 2120 + 20 * i + j, 6, g.uniform(.95, 1.10))
    return {'根_瀑': mesh, '根_瀑丝': m.tris()}
def curtain(m, g):
    """右头拱门前那一帘根：人从它后头钻过去；左头拱门边上也挂几股。"""
    G = GATES['右']; b = A(*G['mid'], G['z'])
    for i, (x, y) in enumerate(((23.6, 26.3), (25.9, 26.1), (27.9, 23.0))):
        P = r.bend([(x + .9, y - .1, 5.72), (x + .45, y, 5.95), (x + .15, y, 6.7), (x - .1, y + .1, 9.0), (x - .5, y + .4, 12), (x - 1.0, y + .9, 17), (x - 1.2, y + 1.6, 21)], 70); r.rope(m, P, np.interp(np.linspace(0, 1, 70), [0, .06, .14, .4, 1], [.55, .42, .30, .36, .7]), 16, .064, 2500 + 30 * i, g, 7, .06, .8, .6, vary=.5, head=.8); r.fringe(m, P[2:7], A(.3, -.5 if i == 2 else -.8, 0), 12, .9, .032, 2560 + 20 * i, g, 5, .8, .6, floor=5.72)
    for i in range(26): x = g.uniform(19.5, 27.5); z = g.uniform(9.6, 11.0); r.icicle(m, A(x, g.uniform(26.0, 27.0), 12.5), 12.5 - z, g.uniform(.05, .10), 2620 + i, 7)
    skin = r.face(rock.Wall(BACK['右后']['curves']), .12, lambda t, z: crust(t, z, BACK['右后']['wide'], 804))
    for i, (t, wd, c) in enumerate(((33.6, 1.2, 30), (38.6, 1.4, 34), (43.6, 1.1, 26))): r.veil(m, skin, t, wd, c, 18, 5.6, .085, 2700 + 60 * i, g, 5, .40, .3, 1.0, 1); q = skin(np.array([t]), np.array([8.0]))[0]; glow(q + A(0, -.55, 0), (.8, .7, .35)[i], 2.6)
    skin = r.face(rock.Wall(BACK['左后']['curves']), .12, lambda t, z: crust(t, z, BACK['左后']['wide'], 803))
    for i, (t, wd, c) in enumerate(((11.6, 1.0, 24), (17.0, 1.2, 28))): r.veil(m, skin, t, wd, c, 18, 7.6, .08, 2900 + 60 * i, g, 5, .40, .3, 1.0, 1); q = skin(np.array([t]), np.array([10.0]))[0]; glow(q + A(0, -.45, 0), .9, 2.6)
    for n in ('左', '右'): G = GATES[n]; b = A(*G['mid'], G['z']); glow(b + A(*(G['N'] * -1.6), 1.4), 3.0, 6.0)


def lights():
    for u, v, s, far, *d in ln.LAMPS: glow(at(u, v, Y + (d[0] if d else float(skin(u, v)) + .44)), s, far)


def strands(**q):
    """{名字: 往里放管子的函数} → {名字: 网格}。"""
    out = {}
    for n, f in q.items(): m = r.Strands(); f(m, k.rng(sum(map(ord, n)))); out[n] = m.tris()
    return out
def doors(): return {a + n: v for n, G in GATES.items() for b in [A(*G['mid'], G['z'])] for a, v in (('门_', w.gate(b, G['T'], G['N'], G['half'], G['spring'], G['crown'], frame=.34, seed=9 + (n == '右')).tris()), ('洞_', w.tube(b, G['T'], G['N'], G['half'] + .04, G['spring'], G['crown'] + .08, [(-.02, 0, 0, 1), (1.5, 0, 0, 1), (3.2, -.3, 0, .95), (6, -1.4, 0, .9)], 33)))}
def lumps(): return {a: (c.tris()[0] + A(*q), *c.tris()[1:]) for a, q, z, n in LUMPS for c in [k.crag(n, z, 900)]}
JOBS = {          # 一样样分开算，四个一起；改哪样就只重算哪样
    '桥': lambda: {'根_桥': bridge(k.rng(7))}, '右把': lambda: {'根_把右': right(k.rng(12))}, '左把': lambda: {'根_把左': left(k.rng(11))}, '瀑': falls, '台': shelves, '丝': lambda: strands(根_丝=fibres, 根_须=hair, 根_线=threads, 根_衬=lining), '棱': lambda: strands(根_棱=ice), '帘': lambda: strands(根_帘=curtain),
    '崖': lambda: {'崖_' + n: wallsheet(n, c) for n, c in {**BACK, **ENDS, **FAR}.items()}, '前': lambda: {**{'崖_' + n: ledge(c) for n, c in LEDGE.items()}, **lumps()}, '门': doors, '灯': lambda: lights() or {}}
def job(n): t = time.time(); GLOW.clear(); o = JOBS[n](); return n, {a: (v[0], v[1], v[2] if len(v) > 2 else np.ones(len(v[0])), None) for a, v in o.items()}, np.array(GLOW, float).reshape(-1, 6), time.time() - t
def build(only=None):
    f, h = f'{p.WORK}/桥.npz', f'{p.WORK}/灯.pkl'; old = pickle.load(open(h, 'rb')) if only and os.path.exists(h) else {}; O = k.load(f) if old else {}
    with mp.get_context('fork').Pool(4) as pool:
        for n, o, g, t in pool.imap_unordered(job, only if old else JOBS): O = {a: v for a, v in O.items() if a not in old.get(n, ((),))[0]}; O.update(o); old[n] = list(o), g; print(n, {a: len(v[1]) for a, v in o.items()}, round(t, 1), 's', flush=True)
    k.save(f, O); pickle.dump(old, open(h, 'wb')); np.save(f'{p.WORK}/灯.npy', np.vstack([g for _, g in old.values()])); print('共', sum(len(v[1]) for v in O.values()), '面，光', sum(len(g) for _, g in old.values()))


if __name__ == '__main__': build([n for n in JOBS if n in sys.argv[1:]])
