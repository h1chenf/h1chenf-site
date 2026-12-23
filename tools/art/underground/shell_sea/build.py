"""空壳静海的东西：石塔、空壳、洞顶和倒挂的石头、乱石滩、右头的崖和石拱门。
用法：build.py      存 WORK/海.npz、WORK/灯.npy（空壳里的火）、WORK/岸线.npy"""
import math, os, sys, time, numpy as np
import plan as p
import kit as k
from kit import M, block, fbm, ss, unit
from plan import A
sys.path.insert(2, os.path.join(p.HERE, '..', 'needle_ring'))
FIRES = []


# ---------- 石塔 ----------
def ogive(x, h, w, top): """尖拱里头是 1：x 离中线、h 多高、w 半宽、top 拱顶。"""; s = top * .62; return ((np.abs(x) < w) & (h > 0) & (h < s)) | ((h >= s) & (np.abs(x) < w * np.sqrt(np.clip(1 - np.clip((h - s) / (top - s), 0, 1) ** 1.6, 0, 1))))
def tower(seed, R, H, kind, rows=90, cols=64, detail=1.0):
    """一座风化的石塔，脚在原点。底下是八角的石座，八面有拱龛；往上收成一束竖棱，断得一高一低；顶上一圈挑出来的檐，再往上看样式。"""
    g = k.rng(seed); fine = np.r_[np.linspace(0, .20, int(rows * .34)), np.linspace(.20, .86, int(rows * .40))[1:], np.linspace(.86, 1, int(rows * .28))[1:]]; z = np.unique(np.round(np.r_[fine, .118, .122, .176, .180, .872, .876, .905, .909], 5)); a = np.linspace(0, 2 * np.pi, cols + 1); Z, T = np.meshgrid(z, a, indexing='ij')
    n = 8; f = (T / (2 * np.pi) * n) % 1 - .5; octa = np.cos(np.pi / n) / np.cos(f * 2 * np.pi / n)          # 八角
    prof = np.interp(Z, [0, .012, .03, .118, .121, .150, .176, .180, .24, .34, .60, .86, .873, .905, .909, .935, 1.0], [1.16, 1.12, 1.0, .97, 1.05, 1.03, .92, .78, .65, .575, .47, .385, .44, .53, .56, .52, .49])
    r = prof * R * np.where(Z < .18, octa * 1.04, 1.0)
    # 石座八面的拱龛和两边的扶壁
    x = f * 2 * np.pi / n * R; zz = Z * H; deep = ogive(x, zz - .008 * H, .17 * R, .088 * H) * (Z < .118); r -= .20 * R * deep; r += .07 * R * ((np.abs(f) > .40) & (Z < .112)); r += .05 * R * (ogive(x, zz - .004 * H, .23 * R, .100 * H) * (Z < .118) * (~deep.astype(bool)))
    # 竖棱：一根根，各断在各的高度
    m = 14; q = T / (2 * np.pi) * m + .5; i = np.floor(q).astype(int) % m; u = q % 1 - .5; up = ss(.15, .22, Z) * (Z < .872); cut = np.sort(g.uniform(.2, .88, (m, 4)), 1); lv = (Z[..., None] > cut[i]).sum(-1); amp = (1.0 + g.uniform(-.5, .9, (m, 5)))[i, lv]; r += up * R * .095 * amp * np.sqrt(np.clip(1 - (u / .46) ** 2, 0, 1)); r -= up * R * .075 * (np.abs(u) > .42)
    big = np.floor(q / 2).astype(int) % 8; cut2 = np.sort(g.uniform(.24, .92, (8, 2)), 1); lv2 = (Z[..., None] > cut2[big]).sum(-1); r += up * R * (np.array([.085, .0, -.075])[lv2])          # 两根一组，越往上越收
    for h in np.sort(g.uniform(.3, .84, 3)): r += .06 * R * (np.abs(Z - h) < .008)          # 几道箍
    # 顶
    if kind == 1: d = np.clip((Z - .935) / .065, 0, 1); r = np.where(Z > .935, R * .49 * np.sqrt(np.clip(1 - d ** 2.2, 0, 1)) * (1 + .12 * np.cos(T * 8)), r)
    elif kind == 0: d = np.clip((Z - .80) / .20, 0, 1); r = np.where(Z > .80, R * (.41 * (1 - d) ** 1.1 + .015) * (1 + .10 * np.cos(T * 8) * (1 - d)), r); r += .06 * R * (np.abs(Z - .80) < .006)
    zt = Z * H
    if kind == 2: teeth = .5 + .5 * np.sign(np.sin(T * 8 + .4)) * (g.random(cols + 1)[None] > .18); zt = np.where(Z > .935, .935 * H + (Z - .935) * H * (.25 + .75 * teeth * (.5 + .5 * k.noise1(a * 2.2, seed))[None]), zt); r = np.where(Z > .985, r * .72, r)
    e = np.stack([r * np.cos(T), r * np.sin(T), zt], -1); S = R * .5; w = fbm(e / A(S, S, S * 2.6), seed, 4); chip = np.floor(4 * (.5 + .5 * fbm(e / A(S * .45, S * .45, S * 1.5), seed + 1, 3))) / 4 - .5          # 石头一块块崩掉，边是直的
    r += detail * R * (.030 * w + .085 * chip * ss(.0, .02, Z)) - detail * R * .16 * (fbm(e / A(S * .8, S * .8, S * 2.8), seed + 2, 3) > .33); V = np.stack([r * np.cos(T), r * np.sin(T), zt], -1); V[:, -1] = V[:, 0]; g_ = k.grid(V)
    top = V[-1, :-1]; c = top.mean(0) - [0, 0, .10 * R if kind == 2 else 0]; b = len(top); g_.add(np.vstack([top, c]), np.stack([np.arange(b), (np.arange(b) + 1) % b, np.full(b, b)], 1)); return g_
def pinnacle(R, h): return k.lathe([(R, 0), (R * .9, h * .1), (R * 1.15, h * .12), (R * .75, h * .3), (R * .3, h * .75), (0, h)], 5)
def spike(seed, R, h):
    """塔脚下立着的一片尖石头。"""
    g = k.rng(seed); n = 7; u = np.linspace(0, 1, 9); a = np.arange(n + 1) * 2 * np.pi / n; rr = 1 + .35 * g.normal(0, 1, n + 1).clip(-1, 1); rr[-1] = rr[0]; w = R * (1.25 * (1 - u) ** 1.25 + .03) * (1 + .12 * g.normal(0, 1, 9)); V = np.stack([w[:, None] * rr * np.cos(a) + R * .5 * u[:, None] ** 2 * g.normal(), w[:, None] * rr * np.sin(a), np.repeat((h * u)[:, None], n + 1, 1)], -1); return k.grid(V)
def tall(seed, x, y, R, H, kind, tris, turn=0.0):
    """塔摆好：石座四角立几根小尖塔。"""
    big = tris > 3500; m = tower(seed, R, H, kind, *((104, 96) if big else (60, 48) if tris > 1000 else (30, 24)))
    if big: [m.put(pinnacle(R * .10, H * (.045 + .02 * (i % 3 == 0))), lambda V, i=i: V + [R * 1.0 * math.cos((i + .5) * math.pi / 4), R * 1.0 * math.sin((i + .5) * math.pi / 4), .176 * H]) for i in range(8)]
    V, F, C = m.tris(); V, F, _ = k.slim(V, F, tris, agg=4) if len(F) > tris else (V, F, 0); return k.move((x, y, -.4), 1.0, rz=turn)(V), F, np.ones(len(V))


# ---------- 空壳 ----------
def shell(seed, wide, face, rows=30, cols=26, fire=True):
    """一只空壳：一层套一层的拱篷，从口往后越套越大，后头收圆。口是一朵火苗的样子，里头空着，点着一支火。
    wide：多宽（米）；face：口朝哪（弧度）。返回 (点, 面, 深浅, 亮)，脚在原点。"""
    g = k.rng(seed); w = wide / 2; f = np.linspace(-.42, np.pi + .42, cols + 1); t0 = .40; steps = np.cumsum(np.r_[t0 + g.uniform(.20, .30), g.uniform(.42, .62, 3)])[:3 + (wide > 1.5)]
    t = np.unique(np.r_[np.linspace(t0, 3.12, rows), steps - .012, steps + .012, t0 + .05]); T, P = np.meshgrid(t, f, indexing='ij'); n = (T[..., None] > steps).sum(-1); lean = .10 * np.sin(P)          # 拱篷往后仰一点
    rho = 1.0 - .050 * (len(steps) - n) + .040 * np.sin(np.pi * np.clip((T - np.r_[t0, steps][n]) / np.diff(np.r_[t0, steps, np.pi + .3])[n], 0, 1)) ** .7 + .012 * fbm(np.stack([P * 2.5, T * 9, 0 * T], -1), seed, 2) + .035 * fbm(np.stack([P * .8, T * .8, 0 * T], -1), seed + 1, 2); tip = 1 + .20 * np.exp(-((P - np.pi / 2) / .42) ** 2) * ss(1.9, .3, T)          # 顶上略尖
    s = np.sin(T) * tip; V = np.stack([np.cos(T) * rho * 1.02 - lean * np.sin(T) * .5, -np.cos(P) * s * rho + .30 * ss(1.75, .25, T) * np.sin(T) ** .5, .36 + np.sin(P) * s * rho * 1.10], -1); m = k.grid(V)
    a = np.linspace(0, 1, 9)[:, None]; rim = V[0]; q = np.r_[[(0, 1.0), (.04, .93), (.06, .84)], [(.06 + .78 * x, (.84 + .62 * math.sin(x * 2.4) - .95 * x ** 3) * (1 if x < .99 else 0) + .02) for x in np.linspace(.08, 1, 9)]]; c0 = rim[:, 1].mean(); I = np.stack([np.stack([rim[:, 0] - d * 1.5, c0 + (rim[:, 1] - c0) * r, rim[:, 2] * (r if d < .1 else r * .97)], -1) for d, r in q]); m2 = k.grid(I[::-1] if False else I); V1, F1, _ = m.tris(); V2, F2, _ = m2.tris(); F2 = F2[:, ::-1]
    fl = np.stack([np.stack([.86 - 1.1 * X_, c0 + Y_ * (rim[:, 1].max() - c0) * (1 + .5 * X_ * (1 - X_)), .035 + 0 * X_], -1) for X_, Y_ in [np.meshgrid(np.linspace(0, .75, 6), np.linspace(-1.02, 1.02, 7), indexing='ij')]][0:1])[0]; m3 = k.grid(fl); V3, F3, _ = m3.tris(); F3 = F3 if np.cross(V3[F3[0, 1]] - V3[F3[0, 0]], V3[F3[0, 2]] - V3[F3[0, 0]])[2] > 0 else F3[:, ::-1]; F2 = np.vstack([F2, F3 + len(V2)]); V2 = np.vstack([V2, V3])
    lit = np.r_[.10 * np.exp(-np.linalg.norm(V1 - [.75, c0, .25], axis=1) / .45), np.exp(-np.linalg.norm(V2 - [.55, c0, .22], axis=1) / .26) * .95 + .07] * (1 if fire else .16); shade = lambda V: .62 + .38 * ss(-.05, .75, V[:, 2]); tone = np.r_[shade(V1) - .42 * np.exp(-((T - np.r_[t0, steps][n]) / .030) ** 2).ravel() * (n.ravel() > 0) - .10 * np.exp(-((T - np.r_[t0, steps][n]) / .16) ** 2).ravel() * (n.ravel() > 0) + .16 * fbm(np.stack([P * .9, T * 11, 0 * T], -1), seed + 3, 2).ravel() + .10 * fbm(np.stack([P * 1.6, T * 1.6, 0 * T], -1), seed + 4, 2).ravel(), np.full(len(V2), .8)]
    V = np.vstack([V1, V2]) * w * 1.02; F = np.vstack([F1, F2 + len(V1)]); c, s_ = math.cos(face), math.sin(face); X = np.c_[V[:, 0] * c - V[:, 1] * s_, V[:, 0] * s_ + V[:, 1] * c, V[:, 2]]; return X, F, tone, np.clip(lit, 0, 1), A((.66 * c - c0 * s_) * w, (.66 * s_ + c0 * c) * w, .03)
def pearl(seed, r, n=10):
    """没有口的小圆壳。"""
    a = np.linspace(-.5, np.pi / 2, n); m = k.lathe(np.c_[np.cos(a) * (1 + 0 * a), np.sin(a) * 1.1 + .1], n + 4, seed); V, F, C = m.tris(); V = V * (1 + .05 * fbm(V * 1.4, seed, 2))[:, None] * r; return V, F, C


# ---------- 洞顶 ----------
def roof(x, y):
    """洞顶多高：近处低，往里越来越高，两边压下来。"""
    P = np.stack([x / 40, y / 40, 0 * x], -1); return np.interp(y, [-30, 5, 40, 90, 170, 280], [17, 20, 36, 60, 82, 70]) * (1 - .30 * np.clip(np.abs(x - 12) / 190, 0, 1) ** 1.6) + 9 * fbm(P, 5, 3) + 3.2 * fbm(P * 4, 6, 3) - 7 * np.abs(fbm(P * 1.7, 7, 2))
def vault():
    x = np.linspace(-190, 230, 170); y = np.r_[np.linspace(-26, 70, 64), np.linspace(70, 290, 66)[1:]]; X, Y = np.meshgrid(x, y); Z = roof(X, Y); m = k.grid(np.stack([X, Y, Z], -1)); V, F, _ = m.tris(); V, F, _ = k.slim(V, F[:, ::-1], 17000, agg=4); return V, F, np.ones(len(V))
def hang(seed, x, y, r, tip, n=7):
    """一挂倒悬的石头：三五根并着，长短不一，越往下越细，边上毛糙。"""
    g = k.rng(seed); m = M(); z0 = float(roof(np.array(x), np.array(y))) + 2.5
    for i in range(int(g.integers(9, 15))):
        o = g.normal(0, 1.0, 2) * r * (i > 0) * A(1.25, .7); q = r * (1 if i == 0 else g.uniform(.16, .52)); e = tip if i == 0 else z0 - (z0 - tip) * g.uniform(.40, .97) * math.exp(-.10 * (o[0] / r) ** 2); u = np.linspace(0, 1, 12) ** 1.15; w = q * (1.5 * (1 - u) ** 2.4 + .66 * (1 - u) ** .8) * (1 + .30 * g.normal(0, 1, 12).clip(-1, 1) * (u > .1)); a = np.arange(n + 1) * 2 * np.pi / n; rr = 1 + .30 * np.cos(a * 3 + g.random() * 6) + .18 * g.normal(0, 1, n + 1); rr[-1] = rr[0]; V = np.stack([x + o[0] + w[:, None] * rr * np.cos(a), y + o[1] + w[:, None] * rr * np.sin(a), np.repeat((z0 - (z0 - e) * u)[:, None], n + 1, 1)], -1); d = .75 * q * np.stack([fbm(V / (q * A(.9, .9, 2.5)), seed + i, 3), fbm(V / (q * A(.9, .9, 2.5)) + 5, seed + i, 3)], -1) * (1 - .6 * u[:, None, None]); V[..., :2] += d; V[:, -1] = V[:, 0]; m.put(k.grid(V[::-1]))
    return m


def thin(m): V, F, C = m.tris(); V, F, _ = k.slim(V, F, len(F) * 6 // 10, agg=4); return V, F, np.ones(len(V))


# ---------- 乱石滩 ----------
def shore(P):
    """水面附近的地有多高：左边一片石滩，右边一溜，塔脚下各一圈，中间一条水路空着。"""
    x, y = P[..., 0], P[..., 1]; Q = np.stack([x, y, 0 * x], -1); n = fbm(Q / 6.5, 11, 4); n2 = fbm(Q / 1.7, 12, 3); left = ss(-3.4, -8.5, x + .10 * np.maximum(y - 9, 0) + 1.6 * n); left *= ss(46, 20, y); h = -.55 + left * (.95 + .55 * n + .22 * n2) + .5 * ss(-14, -30, x) + .9 * ss(17, 40, y) * ss(-9, -26, x)
    r = ss(15.0, 19.5, x - .0 * y + 1.5 * n) * ss(17.5, 21.0, y + 2.0 * n) * ss(46, 30, y); h = np.maximum(h, -.55 + r * (1.05 + .5 * n + .25 * n2)); e = ss(33.5, 38, x + 1.2 * n); h = np.maximum(h, -.55 + e * (1.2 + .5 * n + .25 * n2)); return h
def flat(P, h):
    """路两边一米多以内压平，顺着路的高低走。"""
    from scipy.spatial import cKDTree
    d, i = cKDTree(p._P[::4, :2]).query(P[..., :2]); z = p._P[::4, 2][i]; back = P[..., 1] - p._P[::4, 1][i]; h = np.where((back > 0) & (back < 11), np.minimum(h, z + .06 + .085 * np.maximum(back - 1, 0) + .9 * ss(8, 11, back)), h); return np.where(z > -.02, h + (z - .05 - h) * ss(2.3, 1.0, d), np.minimum(h, h + (-.42 - h) * ss(2.6, 1.5, d)))
def ground(box, cell, tris, seed):
    """一片乱石地：高低场上叠碎块。水底下的不留。"""
    x = np.arange(box[0], box[1] + cell, cell); y = np.arange(box[2], box[3] + cell, cell); X, Y = np.meshgrid(x, y); P = np.stack([X, Y], -1); h = shore(P); import rock; a = rock.facet(X, Y, .70, .70, seed) * .46 + rock.facet(X, Y, .30, .30, seed + 1) * .20 + .05 * fbm(np.stack([X, Y, 0 * X], -1) / .5, seed + 2, 3); h = flat(P, h + a * ss(-.35, .3, h) * 1.15); m = k.grid(np.stack([X, Y, h], -1)); V, F, _ = m.tris(); F = F[(V[F][..., 2] > -.12).any(1)]; V, F, _ = k.slim(V, F, tris, agg=4); return V, F, np.ones(len(V))
def isles(seed=31):
    """远处一溜溜贴着水的石滩，当中留一条亮的水路。"""
    x = np.arange(-210, 250, 1.7); y = np.r_[np.arange(44, 130, 1.5), np.arange(130, 300, 3.2)]; X, Y = np.meshgrid(x, y); Q = np.stack([X, Y * 1.9, 0 * X], -1); lane = np.abs(X - .012 * Y) / (.105 * Y + 4); h = -.75 + 1.5 * (fbm(Q / 17, seed, 4) + .18) + .7 * ss(.9, 2.4, lane) - 2.2 * ss(1.15, .75, lane) + .5 * np.abs(fbm(Q / 5, seed + 1, 3))
    for u, v, t, w, _ in p.TOWERS + [q for q in p.MIDS if q[3] > 40]: c = p.at(u, v); r = w / p.F * c[1] / 2; h = np.maximum(h, -.3 + 1.5 * np.exp(-((X - c[0]) ** 2 + (Y - c[1]) ** 2) / (r * 1.45) ** 2) + .5 * fbm(Q / 3.1, seed + 3, 3) - .25)
    m = k.grid(np.stack([X, Y, np.where(h > -.2, h, -.6)], -1)); V, F, _ = m.tris(); F = F[(V[F][..., 2] > -.18).any(1)]; V, F, _ = k.slim(V, F, 26000, agg=4); return V, F, np.ones(len(V)), lambda P: _pick(x, y, h, P)
def _pick(x, y, h, P): from scipy.interpolate import RegularGridInterpolator; return RegularGridInterpolator((y, x), h, bounds_error=False, fill_value=-1)(np.c_[P[:, 1], P[:, 0]])
def rocks():
    """立在滩上、水边的大石头：照图左右两堆，外加路上几处近景。"""
    g = k.rng(41); m = M(); put = lambda x, y, z, s: m.put(k.crag(int(g.integers(1 << 20)), A(*s) * 1.12, 420 if y < 9 else 240), k.move((x, y, z), 1.0, rz=g.random() * 6, rx=g.normal(0, .15), ry=g.normal(0, .15)), float(np.clip(1 + g.normal(0, .12), .7, 1.3)))
    for x, y, z, s in [(-6.9, 7.3, .20, (.75, .6, .55)), (-6.0, 6.6, .05, (.55, .5, .35)), (-7.9, 7.9, .3, (.8, .6, .7)), (-6.9, 8.6, .0, (.42, .35, .25)), (-7.2, 5.6, .05, (1.0, .6, .28)), (-6.1, 5.5, -.05, (.7, .5, .22)), (-4.9, 5.55, -.1, (.5, .35, .16)), (-9.9, 13.0, .5, (.9, .7, 1.0)), (-8.6, 13.9, .3, (.8, .7, .6)), (-10.8, 15.8, .6, (1.2, .9, 1.4)), (-12.4, 14.4, .8, (1.4, 1.0, 1.6)), (-7.4, 17.0, .3, (.9, .7, .6)), (-4.35, 10.7, -.05, (.40, .34, .24)), (-4.3, 11.7, .0, (.45, .4, .3)), (-4.9, 11.1, .05, (.5, .5, .3)), (-2.9, 12.3, -.05, (.4, .3, .18)), (-6.7, 20.2, .2, (.9, .6, .5)), (-8.0, 21.0, .3, (1.1, .7, .7)),
                       (16.0, 20.9, .1, (.7, .5, .8)), (17.6, 21.4, .3, (.9, .7, .8)), (18.9, 20.6, .4, (1.2, .9, .9)), (20.3, 21.2, .6, (1.4, 1.0, 1.4)), (21.9, 20.2, .5, (1.5, 1.0, 1.0)), (14.7, 20.4, .0, (.6, .4, .3)), (23.6, 21.6, .7, (1.6, 1.1, 1.5)), (13.1, 21.2, -.05, (.7, .4, .2)),
                       (33.6, 5.0, .0, (1.0, .7, .4)), (35.2, 5.6, .1, (1.2, .8, .6)), (-15.6, 5.6, .3, (1.1, .8, .5)), (-20.4, 6.0, .4, (1.3, .9, .7)), (-12.2, 5.4, .1, (.8, .6, .35)), (37.6, 8.2, .4, (1.1, .9, .8)), (36.0, 16.2, .3, (1.2, .9, 1.0)), (38.4, 17.6, .5, (1.5, 1.2, 1.6))]: put(x, y, z, s)
    return m
def causeway():
    """水底下那条石街：大石板刚没在水里，边上歪着的几块露出水面。岸上的一段铺着旧石板。"""
    from scipy.spatial import cKDTree
    import walk as w
    g = k.rng(51); m = M(); s = 0.0
    while s < p.LONG - .4:
        d = g.uniform(.55, .95); n = int(g.integers(2, 4)); x = -1.05 + np.r_[0, np.cumsum(np.exp(g.normal(0, .3, n)))]; x = -1.05 + (x + 1.05) / (x[-1] + 1.05) * 2.1; c = p.way(s + d / 2); wet = c[2] < 0
        for l, r in zip(x[:-1], x[1:]):
            if g.random() < (.10 if not wet else .05): continue
            q = np.array([(s, l), (s + d, l), (s + d, r), (s, r)]) + g.normal(0, .02, (4, 2)); z = 0.0 if not wet else g.normal(-.02, .012); t = w.stone(q, 0.0, g, gap=.022, e=.03, deep=.16); m.put(t, lambda V: np.c_[bend(V[:, 0], V[:, 1]), np.interp(V[:, 0], p._S, p._P[:, 2]) + z + V[:, 2]])
        if wet and (c[0] < -4.2 or c[0] > 29) and g.random() < .5:          # 街边翘出水面的一块
            e = g.choice([-1, 1]); q = np.array([(0, 0), (.9, 0), (.9, .5), (0, .5)]) * g.uniform(.6, 1.1) + g.normal(0, .05, (4, 2)); t = w.stone(q, 0, g, gap=.01, e=.03, deep=.3); m.put(t, lambda V: np.c_[bend(V[:, 0] + s, V[:, 1] + (1.3 if e > 0 else -1.9)), .02 + .05 * g.random() + V[:, 2] + (V[:, 1] - .25) * g.normal(0, .22)])
        s += d
    return m
def bend(s, side): T = np.stack([np.interp(s, p._S, np.gradient(p._P[:, i], p._S)) for i in (0, 1)], -1); T = unit(T); c = p.way(s); return c[:, :2] + np.c_[-T[:, 1] * side, T[:, 0] * side]


# ---------- 两头 ----------
def cliffs():
    """右头的崖，路从石拱门里进去；左头挨着塌塔的崖。"""
    import rock
    R = dict(wide=1.7, cell=.24, tris=20000, seg=(1.5, 5.0), rough=.8, fine=1.6, curves=[(-1.0, [(37.0, 26.0), (39.6, 20.6), (42.6, 17.4), (45.6, 14.4), (48.8, 10.6), (51.0, 4), (52, -6)]), (26.0, [(39.0, 28.0), (40.6, 22.0), (43.6, 18.2), (46.2, 15.2), (48.8, 11.0), (50.4, 4), (51, -6)])]); L = dict(wide=2.0, cell=.34, tris=13000, seg=(2.5, 9), rough=1.0, fine=1.4, curves=[(-1.0, [(-36, -4), (-34.5, 6), (-33.0, 14), (-31.0, 21), (-33, 30), (-42, 40), (-58, 46)]), (30.0, [(-35, -4), (-33.5, 6), (-32.0, 14), (-30.5, 22), (-33.5, 32), (-43, 42), (-60, 48)])])
    out = {}
    for n, w, i in (('右', R, 201), ('左', L, 202)):
        g = k.rng(i); wall = rock.Wall(w['curves']); z0, z1, a = wall.Z[0], wall.Z[-1], w['cell']; s = np.linspace(0, wall.long, int(wall.long / a) + 1); z = np.linspace(z0, z1, int((z1 - z0) / a / 1.15) + 1); S, Z = np.meshgrid(s, z); X, N = wall.at(np.interp(s, wall.s, wall.t), z); h = rock.relief(g, S, Z, w['wide'], w['seg'], w['rough'], i, (), w['fine'])
        if n == '右': d = gate_dist(X, Z); h = h * ss(-.1, 2.4, d) - .12 * (1 - ss(0, .8, d))
        q = k.grid(np.concatenate([X + N * h[..., None], Z[..., None]], -1)); V, F, _ = q.tris(); c = V[F].mean(1)
        if n == '右': F = F[~(gate_dist(c[:, :2], c[:, 2]) < -.22)]
        V, F, _ = k.slim(V, F, w['tris'], agg=4); V, F = (V, F) if n == '左' else (V, F); out['崖_' + n] = (V, F, np.ones(len(V)))
    return out
GATE = dict(mid=A(44.15, 15.9), T=unit(A(3.0, -3.0)), half=1.75, spring=3.1, crown=4.6, z=.55); GATE['N'] = A(GATE['T'][1], -GATE['T'][0])
def gate_dist(X, Z): q = X - GATE['mid']; x, y, h = np.abs(q @ GATE['T']), q @ GATE['N'], Z - GATE['z']; a, c = GATE['half'] + .5, GATE['crown'] + .5; d = np.where(h < GATE['spring'], x - a, np.hypot(x, (h - GATE['spring']) * a / (c - GATE['spring'])) - a); return np.where(np.abs(y) < 6, d, 9.0)


def build():
    import walk as w
    t = time.time(); g = k.rng(1); o = {n: [] for n in ('塔', '远塔', '壳', '小壳', '顶', '挂', '滩', '石', '街', '城', '幕', '门', '洞')}; lit = {n: [] for n in o}
    def put(n, q, e=0.0): o[n].append(q[:3]); lit[n].append(np.broadcast_to(e, (len(q[0]),)))
    for i, (u, v, top, wd, kind) in enumerate(p.TOWERS): c = p.at(u, v); R = wd / p.F * c[1] / 2 / 1.12; put('塔', tall(300 + i, c[0], c[1], R, (v - top) / p.F * c[1], kind, 14000, .3 + i))
    for u, v, h, wd in ((385, 484, 34, 22), (404, 487, 22, 14), (512, 490, 26, 16), (524, 486, 34, 16), (368, 487, 20, 16), (790, 494, 28, 18), (806, 492, 44, 18), (944, 492, 40, 20), (958, 495, 26, 16), (1000, 490, 34, 18), (178, 480, 30, 16), (1200, 478, 78, 26), (1247, 478, 96, 30), (1222, 480, 52, 22), (1262, 480, 60, 24)): c = p.at(u, v); q = c[1] / p.F; V, F, C = spike(int(u), wd * q / 2, h * q + .3).tris(); put('塔', (V + [c[0], c[1], -.3], F, C))
    c = p.at(450, 393, 91.0); V, F, C = pearl(619, .62, 8); put('壳', (V + c, F, C), .5); FIRES.append((*(p.at(450, 484, 88.0)), 4.0))          # 左边那座塔门里的光、台上一只小壳
    for i, (u, v, top, wd, kind) in enumerate(p.MIDS): y = min(p.F * 2.6 / max(v - 470, 1), 210) if v > 474 else {474: 150, 473: 185, 472: 235}[v]; c = p.at(u, 0, y); R = wd / p.F * y / 2 / 1.1; put('塔', tall(330 + i, c[0], y, R, (470 - top) / p.F * y + 2.6, kind, 3400 if wd > 40 else 1300, i * .7))
    put('塔', tall(320, 38.6, 43.0, 3.9, 27.5, 2, 6000, .2)); put('塔', tall(321, -27.6, 15.4, 4.6, 26.0, 2, 8000, math.radians(-67.5 + 22.5)))          # 图右边那座；左头塌了的坠井
    for i in range(150):          # 更远的一片影子
        y = g.uniform(150, 290); x = g.uniform(-1.05, 1.15) * y + 10
        if abs(x - .012 * y) < .10 * y: continue
        h = g.uniform(.10, .34) * y * (1 if g.random() < .8 else 1.5); m = tower(400 + i, g.uniform(.010, .020) * y, h, int(g.integers(3)), 9, 7, .8); V, F, C = m.tris(); put('远塔', (V + [x, y, -.5], F, C))
    print('塔', round(time.time() - t, 1), flush=True)
    def cocoon(seed, x, y, wd, face, fire, z=None, far=False):
        V, F, C, e, f = shell(seed, wd, face, *((30, 28) if wd * p.F / y > 70 else (22, 20) if wd * p.F / y > 30 else (12, 12)), fire); z = -.06 if z is None else z; put('壳' if not far else '小壳', (V + [x, y, z], F, C), e)
        if fire: FIRES.append((x + f[0], y + f[1], z + f[2] + .03 * (wd > 1), wd / 1.9))
    lay = lambda x, y: float(np.clip(flat(A(x, y)[None], shore(A(x, y)[None]))[0], -.12, .8)) - .05
    for i, (u, v, wd, face, fire) in enumerate(p.SHELLS): c = p.at(u, v); R = wd / p.F * c[1]; cocoon(500 + i, c[0], c[1] + R * .42, R, math.radians(face), bool(fire), lay(c[0], c[1] + R * .4) if v > 540 else -.05)
    for i, (x, y, wd) in enumerate(p.QUEUE): cocoon(540 + i, x, y, wd, math.radians(-14 + 6 * math.sin(i * 2.1)), i % 3 != 1)
    for i, (x, y, wd, face) in enumerate([(-13.6, 12.4, 1.6, -70), (-17.8, 13.2, 1.9, -50), (-19.6, 8.0, 1.3, -30), (-12.4, 7.0, 1.2, -60), (35.6, 13.9, 1.5, 10), (31.0, 7.4, 1.25, -30), (11.6, 7.0, .95, -20)]): cocoon(560 + i, x, y, wd, math.radians(face), i % 4 != 3, lay(x, y))
    for i, (u, v, wd) in enumerate(p.PEARLS): c = p.at(u, v); r = wd / p.F * c[1] / 2; V, F, C = pearl(600 + i, r); put('壳', (V + [c[0], c[1], max(lay(c[0], c[1]), -.05)], F, C), .16)
    V, F, C, height = isles(); put('滩', (V, F, C)); P = np.c_[g.uniform(-190, 230, 6000), 46 + 214 * g.random(6000) ** 1.5]; h = height(P); P = P[(h > -.10) & (h < .9) & (np.abs(P[:, 0]) < .95 * P[:, 1] + 45)][:760]; h = height(P)
    for i, (x, y) in enumerate(P):
        r = g.uniform(.55, 1.1) if i % 4 == 0 else g.uniform(.25, .6); V, F, C = pearl(700 + i, r, 4); e = np.exp(-np.linalg.norm(V - A(g.normal(0, .4), -.75, .25) * r, axis=1) / (.55 * r)) * (1.0 if i % 3 == 0 else .3) + .10; put('小壳', (V + [x, y, h[i] - .1], F, C), e)
    print('壳', round(time.time() - t, 1), flush=True); put('顶', vault())
    H = [(130, 150, 24, 1.5), (95, 172, 21, .9), (188, 98, 30, 1.2), (232, 130, 34, 1.0), (300, 205, 28, 1.3), (326, 214, 27, .8), (372, 120, 36, 1.2), (500, 252, 46, 1.6), (455, 150, 44, 1.3), (520, 120, 40, 1.0), (700, 190, 70, 1.9), (775, 272, 34, 1.5), (742, 150, 32, .9), (820, 110, 40, 1.1), (930, 132, 33, 1.3), (905, 80, 30, .9), (1040, 298, 31, 1.7), (1010, 190, 31, 1.1), (1085, 160, 34, 1.0), (1190, 178, 38, 1.4), (1240, 90, 33, 1.0), (1290, 120, 29, 1.0), (610, 130, 80, 2.2), (560, 90, 60, 1.6), (650, 60, 66, 1.6), (30, 70, 27, 1.2), (400, 60, 33, 1.0), (1140, 230, 60, 1.6), (720, 330, 120, 2.4), (420, 270, 90, 2.0)]
    for i, (u, v, y, r) in enumerate(H): c = p.at(u, v, y); put('挂', thin(hang(800 + i, c[0], y, r, c[2])))
    for i in range(64):          # 图外头两边、头顶上接着长
        y = g.uniform(16, 90); x = 10 + g.choice([-1, 1]) * (.95 * y + g.uniform(0, 55)); x = x if g.random() < .6 else 10 + g.choice([-1, 1]) * g.uniform(18, 60); z = float(roof(np.array(x), np.array(y))); put('挂', thin(hang(840 + i, x, y, g.uniform(.8, 1.9), max(z - g.uniform(4, 17), 9.5), 6)))
    print('顶', round(time.time() - t, 1), flush=True); put('滩', ground((-34, -1, .6, 44), .17, 26000, 61)); put('滩', ground((12, 50, .6, 44), .2, 24000, 62)); put('石', rocks().tris()); put('街', causeway().tris())
    c = p.at(p.CITY[0], p.CITY[1], p.CITY[2])
    for i, (dx, hh, r) in enumerate([(0, 62, 3.6), (-7, 44, 3.0), (7, 47, 3.0), (-13, 32, 3.4), (13, 35, 3.2), (-19, 22, 3.4), (20, 24, 3.6), (3.4, 52, 2.0), (-3.6, 50, 2.0)]): m = tower(900 + i, r * .62, hh * (1.0 if dx == 0 else .80), 0, 24, 14, .5); V, F, C = m.tris(); put('城', (V + [c[0] + dx * .62, c[1] + abs(dx) * .3, 0], F, C), ss(9, 40, V[:, 2]) * (1 - .5 * abs(dx) / 20) * (1.0 if dx == 0 else .7))
    for i in range(26): y = g.uniform(215, 300); dx = g.normal(0, 26); h = g.uniform(10, 26) * (1 if abs(dx) > 6 else .55); V, F, C = tower(960 + i, h * .10, h, 0, 9, 7, .8).tris(); put('远塔', (V + [p.at(681, 0, y)[0] + dx, y, -.5], F, C))
    x = np.linspace(-420, 440, 70); z = np.linspace(-6, 150, 26); X, Z = np.meshgrid(x, z); q = (X - 4) / 345, (Z - 2.6) / 345; put('幕', k.grid(np.stack([X, 345 - .0006 * (X - 10) ** 2, Z], -1)).tris(), (.40 * np.exp(-np.maximum(q[1], 0) / .30) + .42 * np.exp(-(np.abs(q[0]) / .13) ** 1.5 - (np.maximum(q[1], 0) / .30) ** 2) + .18 * np.exp(-(q[0] / .5) ** 2)).ravel())          # 最远处的一面雾
    G = GATE; b = A(*G['mid'], G['z']); put('门', w.gate(b, G['T'], G['N'], G['half'], G['spring'], G['crown'], frame=.5, seed=9).tris()); put('洞', w.tube(b, G['T'], G['N'], G['half'] + .05, G['spring'], G['crown'] + .1, [(-.02, 0, 0, 1), (1.5, 0, 0, 1), (3.5, .2, 0, .95), (6, .9, 0, .9)], 33)); [o.setdefault(n, []).append(v) for n, v in cliffs().items()]
    for x, y, z in ((-1.35, -.9, .0), (1.4, -1.6, .0)): q = G['mid'] + G['T'] * x + G['N'] * y; FIRES.append((*q, G['z'] + z + .25, .9))
    out = {}
    for n, L in o.items(): V, F, C = k.join(L); out[n] = (V, F, C, None); np.save(f'{p.WORK}/亮_{n}.npy', np.concatenate(lit[n]).astype(np.float32)) if n in lit else None
    np.save(f'{p.WORK}/灯.npy', np.array(FIRES)); k.save(f'{p.WORK}/海.npz', out); print('共', round(time.time() - t, 1), 's', len(FIRES), '朵火')


if __name__ == '__main__': build()
