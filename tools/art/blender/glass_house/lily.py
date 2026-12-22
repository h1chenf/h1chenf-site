"""幽灵百合：花、半开的花、花苞、花梗。瓣有厚薄，有中脉和侧脉，边上起褶，尖上往后勾。
花开在哪照概念图上量（FLOWERS）；每朵大的身后再挤几朵小的和几只花苞，成一团一团。瓣边的线留给 melt.py，蜡从那里往下滴。
一朵花的局部坐标：花轴 +z，花心在原点。"""
import functools, math, numpy as np
import plan as p, kit as k
from plan import A, Part
from kit import M, ss, rng, unit, curve, noise1, tube, lathe

# 图上的花：(x, y, 直径像素, 离树心多远（负是朝镜头）, 朝向：往右偏几度、往上抬几度, 开了几成)
FLOWERS = {'中': [(672, 385, 78, -3.6, 8, 14, 1), (598, 412, 66, -4.0, -14, 6, 1), (546, 398, 60, -3.4, -24, 22, 1), (512, 374, 46, -3.0, -34, 36, .9), (692, 284, 58, -1.8, 10, 18, 1), (560, 288, 46, -1.6, -20, -46, .8), (750, 414, 54, -3.4, 24, 18, 1), (574, 500, 62, -5.0, -16, 38, 1), (704, 470, 44, -4.4, 30, 8, .9), (628, 470, 40, -4.6, -4, -8, .8), (640, 330, 44, 2.6, 160, 20, 1), (560, 380, 60, 3.2, 200, 24, 1), (735, 400, 62, 3.4, 150, 20, 1), (655, 440, 70, 3.8, 180, 8, 1)],
           '右': [(1095, 418, 104, -1.75, -4, 6, 1), (1146, 184, 74, -.55, 16, 30, 1), (1036, 214, 66, -.75, -22, 30, 1), (980, 290, 62, -.95, -20, 36, 1), (926, 344, 52, -1.25, -34, 26, 1), (1186, 468, 68, -1.35, 30, 12, 1), (1044, 474, 58, -1.45, -30, 14, 1), (1192, 418, 54, -.8, 36, 32, 1), (1014, 530, 56, -1.9, -38, 34, 1), (1126, 248, 34, -.5, 10, -30, .55), (1140, 330, 62, 1.0, 150, 25, 1), (1060, 400, 80, 1.5, 190, 15, 1), (1150, 470, 60, 1.7, 160, 20, 1)]}


# ---------- 一片瓣 ----------
def petal(L, W, b0, b1, cup, seed=0, nu=30, nv=21, hook=26, thick=.012):
    """从花心出去，角度从 b0（贴着花轴）弯到 b1（往后翻），尖上再勾 hook 度；两边兜起来，边上起褶。瓣朝 +x。返回 (网格, 瓣边的折线)。"""
    g = rng(seed); u = np.linspace(0, 1, nu); b = np.radians(b0 + (b1 - b0) * u ** 1.25 + hook * ss(.72, 1, u) + 5 * np.sin(u * 7 + g.uniform(0, 6))); d = L / (nu - 1); x = np.r_[0, np.cumsum(np.sin((b[1:] + b[:-1]) / 2) * d)] + L * .03; z = np.r_[0, np.cumsum(np.cos((b[1:] + b[:-1]) / 2) * d)]
    w = W * 1.62 * (u + .02) ** .66 * np.clip(1 - u, 0, 1) ** .62 * (1 - .15 * u) + .010 * L * (1 - u); v = np.linspace(-1, 1, nv); a = np.abs(v); N = np.c_[-np.cos(b), np.sin(b)]; f0, f1, p0, p1 = g.uniform(3.0, 4.4), g.uniform(3.0, 4.4), g.uniform(0, 6), g.uniform(0, 6)
    side = np.where(v[None] < 0, np.sin(u[:, None] * f0 * math.tau + p0), np.sin(u[:, None] * f1 * math.tau + p1)); ruf = .105 * W * side * a[None] ** 3.2 * ss(.12, .35, u)[:, None] * ss(1.0, .84, u)[:, None]
    mid = np.exp(-(v / .13) ** 2)[None] * np.sin(np.pi * np.clip(u * 1.02, 0, 1))[:, None]; vein = sum(np.exp(-((a - q) / .055) ** 2) for q in (.30, .56, .80))[None] * np.sin(np.pi * u ** .8)[:, None]
    off = cup * v[None] ** 2 * w[:, None] * (1 - .55 * u[:, None]) - .075 * W * mid + .014 * W * vein + ruf; ex = w[:, None] * v[None] * (1 + .035 * noise1(u * 9 + p0, seed)[:, None] * a[None]); X = np.stack([x[:, None] + N[:, 0:1] * off, ex, z[:, None] + N[:, 1:2] * off], -1)
    n = np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1)); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); t = thick * L * (1 - .72 * a[None] ** 3) * (1 - .55 * u[:, None]); c = 1 - .20 * np.exp(-u / .13)[:, None] - .075 * mid - .050 * vein + .02 * a[None] ** 4
    m = M(); m.put(k.grid((X + n * t[..., None] / 2)[:, ::-1], c[:, ::-1].ravel())); m.put(k.grid((X - n * t[..., None] / 2), (c * .97).ravel())); rim = np.vstack([X[:, 0], X[::-1, -1]])
    T, B = X + n * t[..., None] / 2, X - n * t[..., None] / 2; loop = lambda Q: np.concatenate([Q[:, 0], Q[::-1, -1]]); m.put(k.grid(np.stack([loop(T), loop(B)]), 1.0)); return m, X, n, rim


def papillae(X, n, L, seed):
    """瓣根里侧一粒粒细突，近看才有。"""
    g = rng(seed); m = M(); nu, nv = X.shape[:2]
    for _ in range(16): i, j = int(g.uniform(.10, .40) * nu), int(nv / 2 + g.normal(0, .17) * nv); j = min(nv - 1, max(0, j)); q = X[i, j]; d = n[i, j]; e = unit(np.cross(d, (.3, .2, .9))); f = np.cross(d, e); r = L * g.uniform(.006, .011); h = r * g.uniform(1.6, 3.0); a = np.arange(5) * math.tau / 5; ring = q + r * (np.cos(a)[:, None] * e + np.sin(a)[:, None] * f); V = np.vstack([ring, (q + d * h)[None]]); m.add(V, [[s, (s + 1) % 5, 5] for s in range(5)])
    return m


@functools.lru_cache(None)
def lily(D, open_=1.0, seed=0, lod=1):
    """一朵：外三片窄、里三片宽，六根花丝顶着花药，中间一根花柱。返回 (瓣, 蕊, 六片瓣边的折线)。D 花盘直径（米）。lod 1 细，2 省。"""
    g = rng(seed); m, s = M(), M(); L = D * .60; nu, nv = {1: (34, 27), 2: (20, 15), 3: (13, 9)}[lod]; rims = []; shut = 1 - open_
    for i in range(6):
        wide = i % 2 == 0; a = math.tau * i / 6 + g.normal(0, .07); q, X, n, rim = petal(L * (1.0 if wide else .97) * g.uniform(.93, 1.06), L * (.47 if wide else .345), 24 - 14 * shut, (110 if wide else 121) * open_ + 34 * shut + g.normal(0, 8), .30 + .25 * shut, seed * 6 + i, nu, nv, 26 * open_ + g.normal(0, 8))
        T = k.move((0, 0, 0 if wide else -.012 * D), 1, a); m.put(q, T); rims.append(T(rim)); m.put(papillae(X, n, L, seed * 6 + i), T) if lod == 1 and wide else None
    if open_ > .4:
        for i in range(6): a = math.tau * (i + .5) / 6 + g.normal(0, .12); e = A(math.cos(a), math.sin(a), 0); h = g.uniform(.92, 1.08); X = curve(np.stack([[0, 0, .0], e * L * .08 + [0, 0, L * .24], e * L * .19 + [0, 0, L * .44], e * L * .33 * h + [0, 0, L * .58 * h]]), 12 if lod < 3 else 6); s.put(tube(X, D * np.linspace(.0085, .0045, len(X)), 6 if lod < 3 else 4, up=(e[1], -e[0], .01))); pr = [(0, -.044 * D), (.010 * D, -.036 * D), (.0150 * D, -.012 * D), (.0135 * D, .012 * D), (.009 * D, .034 * D), (0, .043 * D)]; s.put(lathe(pr, 7 if lod < 3 else 5), k.move(X[-1], 1, a + g.normal(0, .4), 1.25 + g.normal(0, .2)))
        X = curve(A((0, 0, 0), (.02 * D, 0, .20 * D), (.05 * D, .01 * D, .41 * D)), 12); s.put(tube(X, D * np.linspace(.012, .008, 12), 7, up=(0, 1, 0))); s.put(lathe([(0, -.004 * D), (.020 * D, .002 * D), (.027 * D, .014 * D), (.022 * D, .024 * D), (0, .027 * D)], 9), k.move(X[-1])); [s.put(lathe([(0, 0), (.012 * D, .004 * D), (.012 * D, .012 * D), (0, .016 * D)], 6), k.move(X[-1] + A(.015 * D * math.cos(b), .015 * D * math.sin(b), .020 * D))) for b in np.arange(3) * math.tau / 3]
    m.put(lathe([(.012 * D, -.34 * D), (.024 * D, -.26 * D), (.034 * D, -.17 * D), (.060 * D, -.05 * D), (.078 * D, .03 * D)], 14 if lod < 3 else 8)); return m, s, rims


@functools.lru_cache(None)
def bud(L, seed=0, n=18):
    """花苞：六片合着，三道棱三道沟，尖上微微张开。原点在苞根，朝 +z。返回 (瓣, 尖上)。"""
    g = rng(seed); t = np.linspace(0, 1, n); r = L * .155 * np.sin(np.pi * np.clip(t * .93 + .04, 0, 1)) ** .72 * (1 - .30 * t); a = np.linspace(0, math.tau, 37); lean = g.uniform(-.10, .10, 2) * L; tw = .5 * t; rr = r[:, None] * (1 + .13 * np.cos(3 * (a[None] - tw[:, None])) - .06 * np.abs(np.sin(3 * (a[None] - tw[:, None]))) ** .5); X = np.stack([rr * np.cos(a) + (lean[0] * t ** 2)[:, None], rr * np.sin(a) + (lean[1] * t ** 2)[:, None], np.broadcast_to((L * t)[:, None], rr.shape)], -1); c = 1 - .16 * np.exp(-t / .15)[:, None] - .10 * np.abs(np.sin(3 * (a[None] - tw[:, None]))) ** 6
    return k.grid(X[:, ::1], np.broadcast_to(c, rr.shape).ravel()), X[-1].mean(0)


# ---------- 摆在哪 ----------
def basis(yaw, pit): a, b = math.radians(yaw), math.radians(pit); f = A(math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)); return along(f)
def along(f): f = unit(np.asarray(f, float)); ex = unit(np.cross((0, 0, 1), f)) if abs(f[2]) < .98 else A(1, 0, 0); return np.stack([ex, np.cross(f, ex), f])


@functools.lru_cache(None)
def flowers(name, Y0):
    """每朵的位置、朝向、大小（世界坐标）：[(中心, 朝向基 3×3 行向量, 直径, 开几成, 细到哪档)]。前面是图上那些大的，后面是挤在身后的小的。Y0 树在多深。"""
    out = []; g = rng(23 if name == '中' else 29)
    for i, (x, y, d, dy, yaw, pit, o) in enumerate(FLOWERS[name]): out.append((p.world(x, y, Y0 + dy), basis(yaw, pit), 1.12 * d * (Y0 + dy + p.D) / p.F, o, 1 if name == '右' and i < 10 or i < 3 else 2))
    for c, E, D, o, _ in list(out):
        if o < .85: continue
        n = 3 if D > (1.9 if name == '中' else 1.1) else 2; a0 = g.uniform(0, math.tau)
        for j in range(n): a = a0 + math.tau * j / n + g.normal(0, .35); e = E[0] * math.cos(a) + E[1] * math.sin(a); s = g.uniform(.34, .56); q = c + e * D * g.uniform(.44, .62) - E[2] * D * g.uniform(.20, .40); f = unit(E[2] * g.uniform(.35, .9) + e * g.uniform(.5, 1.1) - A(0, 0, g.uniform(0, .35))); out.append((q, along(f), D * s, float(g.choice([1, 1, .8, .62])), 2 if name == '右' else 3))
    return out


@functools.lru_cache(None)
def buds(name, Y0):
    """花苞：[(根, 朝向, 长)]，低着头，挤在大花边上。"""
    g = rng(41 if name == '中' else 43); out = []
    for c, E, D, o, _ in flowers(name, Y0)[:len(FLOWERS[name])]:
        for j in range(g.integers(1, 4)): a = g.uniform(0, math.tau); e = E[0] * math.cos(a) + E[1] * math.sin(a); out.append((c + e * D * g.uniform(.34, .56) - E[2] * D * g.uniform(.16, .40), unit(e * g.uniform(.6, 1.2) + E[2] * g.uniform(-.1, .6) - A(0, 0, g.uniform(.1, .8))), D * g.uniform(.26, .42)))
    return out


def place(i, c, E, D, o, lod):
    """第 i 朵：返回 (瓣, 蕊, 摆放的 4×4, 世界坐标里的瓣边折线们)。每朵绕花轴转一个随机的角。"""
    g = rng(i * 13 + 5); u, v, rims = lily(round(D, 3), o, i, lod); sp = g.uniform(0, 1.0); cs, sn = math.cos(sp), math.sin(sp); X = np.stack([E[0] * cs + E[1] * sn, -E[0] * sn + E[1] * cs, E[2]]); f = k.frame(c, *X); T = np.eye(4); T[:3, :3] = X.T; T[:3, 3] = c; return u, v, T, [f(r) for r in rims]


def rims(name, Y0): """给 melt.py：每朵花的瓣边（世界坐标）。"""; return [place(i + (0 if name == '中' else 50), *q)[3] for i, q in enumerate(flowers(name, Y0))]
