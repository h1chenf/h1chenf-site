"""把打架那一格画出来：背景是黑纸上擦出来的炭笔，人和鹤是干净的整块，颜色只有刀架住那一下的火星给。
用法：paint.py      画没打的时候，屋里是黑白灰（静.png）。先跑 layers.py；架住那一格接着跑 figures.py"""
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import numpy as np, cv2, cam, layers, room
sys.path.append(os.path.join(HERE, '..', 'street', 'looks')); from common import W, H, ss, mix, rgb, blur, noise, per, lift, strokes, keep, flat, draw, bend, save, border, away, say
from chalk import lay
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); gl = lambda x, y, a, b: np.exp(-(((xx - x) / a) ** 2 + ((yy - y) / b) ** 2)); at = lambda *p: cam.view(np.array(p, float))[:2]
CREAM, INK = rgb('ebe3d2'), rgb('0c0b0c'); ONE = np.ones(3, np.float32)
A = dict(np.load(f'{layers.OUT}/房.npz', allow_pickle=False)); hit, kind, ids, n, p, tone, uv, names = (A[k] for k in ('有', '样', '块', '朝', '在', '深浅', '量', '名')); names = [str(q) for q in names]
of = lambda *k: hit & np.isin(kind, [i for i, q in enumerate(names) if any(q.startswith(j) for j in k)])
hit = hit & ~of('土'); lit = lambda x, y, z: np.clip(n @ (np.float32([x, y, z]) / np.linalg.norm([x, y, z])).astype(np.float32), 0, 1)
SKY = lift(np.load(f'{layers.OUT}/天.npy'), ids)[..., 0]; say('取好了')
paper = keep('纸', lambda: flat(.12 * np.sin(2 * np.pi * (yy + 2.2 * noise(150, 11) + 1.2 * noise(16, 12)) / 6.4) + .85 * noise(2.9, 13) + .75 * noise(1.9, 14) + .42 * noise(6.5, 16) + .32 * noise(46, 15, 2)))          # 纸的毛面：0 最高、最先蹭上粉
smooth = np.full((H, W), .5, np.float32)          # 用手抹开的时候不管纸的毛面
def chalk(a, S, **q):
    """在灰图 a 上画一批笔触。S：每笔 (x0, y0, x1, y1)；v：多亮。"""
    S = np.atleast_2d(np.asarray(S, np.float32)); v = np.broadcast_to(np.asarray(q.pop('v', 1.0), np.float32), len(S)); on = q.pop('on', paper); mask = q.pop('mask', None); b = np.repeat(a[..., None], 3, -1); lay(b, on, mask, x0=S[:, 0], y0=S[:, 1], x1=S[:, 2], y1=S[:, 3], col=v[:, None] * ONE, **q); return b[..., 0]
def mid(x, y, l, a): return np.c_[x - np.cos(a) * l / 2, y - np.sin(a) * l / 2, x + np.cos(a) * l / 2, y + np.sin(a) * l / 2]          # 中间在哪、多长、朝哪边 → 两头
def cut(P, long, gap, g, loose=0.0):
    """一条折线剪成一笔一笔，长短不齐，中间断开。返回 (每笔两头, 每笔在整条的几成处)。"""
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; S, U, a = [], [], g.uniform(-long, 0)
    while a < s[-1]:
        b = a + long * g.uniform(.5, 1.6); q = np.clip([a, b], 0, s[-1])
        if q[1] - q[0] > 6: S.append(np.r_[[np.interp(q[0], s, P[:, i]) for i in (0, 1)], [np.interp(q[1], s, P[:, i]) for i in (0, 1)]] + g.normal(0, loose, 4)); U.append(q.mean() / s[-1])
        a = b + gap * g.exponential()
    return np.array(S).reshape(-1, 4), np.array(U)
def rough1(c, s): return cv2.resize(np.random.default_rng(s).standard_normal((1, int(W / c) + 3)).astype(np.float32), (W, 1), interpolation=cv2.INTER_CUBIC)[0]


# ---------- 一、远处：雾、峰、针塔、破顶漏下来的光 ----------
def crest(P, base, seed):
    """一排喀斯特的峰。P：(中间在哪, 半宽, 峰顶多高)；每座由几块并起来，肩膀一级一级的。返回每一列山顶在哪儿。"""
    x = np.arange(W, dtype=np.float32); y = np.full(W, base, np.float32); g = np.random.default_rng(seed); x = x + 9 * rough1(64, seed + 5)
    for c, a, top in P:
        for k in range(6): q = 0 if k == 0 else g.uniform(.10, .62); s = 0 if k == 0 else g.uniform(-.85, .85); w = a * (g.uniform(.34, .46) if k == 0 else g.uniform(.24, .55)); t = np.clip(np.abs(x - c - s * a) / w, 0, 1); y = np.minimum(y, base - (base - top) * (1 - q) * (1 - t ** g.uniform(1.7, 3.4)) ** g.uniform(.55, .95))
    return y + (8 * rough1(60, seed) + 5 * rough1(24, seed + 1) + 3.5 * rough1(10, seed + 2) + 2 * rough1(5, seed + 3)) * (y < base - 5)
def backdrop():
    g = np.random.default_rng(8); m = .024 + .190 * gl(1860, 1180, 1100, 400) + .100 * gl(1900, 1300, 2600, 220) + .050 * gl(3060, 480, 900, 560) + .055 * gl(600, 480, 420, 720); air = m.copy()
    for P, base, dark, seed in (([(1390, 190, 890), (2200, 230, 870), (2560, 170, 700), (3020, 330, 250), (800, 190, 640)], 1300, .30, 21), ([(1090, 170, 560), (900, 120, 800), (2700, 190, 470), (2900, 130, 730), (3290, 260, 400), (400, 220, 430)], 1340, .50, 31), ([(1190, 100, 960), (2640, 100, 980), (3100, 180, 800), (370, 220, 800)], 1345, .64, 41)):
        top = crest(P, base, seed); c = ss(-3.5, 3.5, yy - top[None] + 2 * noise(9, seed + 3)); melt = 1 - .96 * ss(0, 1, (yy - top[None]) / np.maximum(base - 60 - top[None], 60)) ** .8; k = 150; x = g.uniform(300, 3500, k); t = top[x.astype(int)]; o = t < base - 60; x, t = x[o], t[o]; k = len(x); u = g.uniform(0, .7, k); l = g.uniform(40, 190, k); rock = chalk(np.full((H, W), .5, np.float32), mid(x, t + u * (base - t), l, np.radians(90 + g.normal(0, 9, k))), v=np.where(g.random(k) < .55, .25, .85), on=smooth, wide=g.uniform(4, 16, k), press=.6, soft=.45, alpha=.55, head=.2, tail=.6, streak=.4, cell=3.0); m = m + (air * (1 - dark * melt * (1.32 - .64 * rock)) - m) * c
    # 雾：大笔横着抹，越往下越厚
    k = 150; x, y = g.uniform(150, 3700, k), np.sort(g.beta(2.4, 1.2, k)) * 660 + 700; l = g.uniform(420, 1300, k); v = np.interp(np.hypot((x - 1840) / 1500, (y - 1250) / 430), (0, .45, 1, 2), (.36, .27, .130, .042)) * g.uniform(.60, 1.30, k); m = chalk(m, mid(x, y, l, np.radians(g.normal(-5, 7, k))), v=v, on=smooth, bend=g.uniform(-70, 10, k), wide=g.uniform(24, 84, k), press=.55, soft=.55, alpha=.42, head=.4, tail=.45, streak=.42, cell=g.uniform(5, 11, k), seed=3.0)
    m = tower(m); B = shaft(); return m + (np.maximum(m * 1.10, .58) - m) * B, B
def shaft():
    """破顶上漏下来的光，斜着落在打架那块地上。0 到 1。"""
    x = np.float32([2330, 2392, 2452, 2540, 2600, 2690, 2775]); y = np.float32([400, 420, 438, 462, 480, 505, 530]); l = 1340; d = np.float32([-.64, .77]); w = np.float32([17, 40, 15, 56, 22, 44, 18]); v = np.float32([.55, .95, .50, 1.0, .62, .80, .45]); a = np.zeros((H, W), np.float32)
    for t, al in ((1.9, .22), (1.0, .62)): a = chalk(a, np.c_[x, y, x + d[0] * l, y + d[1] * l], v=v, on=smooth, wide=w * t, press=.80, soft=.55, alpha=al, head=.05, tail=.22, streak=.26, cell=7.0, seed=5.0)
    return blur(a, 3.5) * ss(560, 1000, yy)
def tower(m):
    """针塔：一根白石头针斜插着，针眼里一点不动的火，三道断环，腰上横着一道云。远，淡。"""
    P0, P1 = np.float32([548, 1180]), np.float32([668, 92]); d = (P1 - P0) / np.linalg.norm(P1 - P0); L = float(np.linalg.norm(P1 - P0)); q = np.stack([xx - P0[0], yy - P0[1]], -1); u = (q @ d) / L; s = np.float32([-d[1], d[0]]); v = q @ s; w = np.interp(u, (0, .1, .30, .60, .82, .90, .955, 1.0), (54, 40, 30, 23, 21, 20, 11, 1)) + 1.3 * noise(26, 71); body = ss(2.5, -2.5, np.abs(v) - w) * (u > 0) * (u < 1.0); eye = np.hypot(v / 7.5, (u - .868) * L / 34); body = body * ss(.88, 1.12, eye); side = .5 - .5 * np.clip(v / np.maximum(w, 1), -1, 1)
    val = .085 + .22 * side ** 1.4; g = np.random.default_rng(4); t = g.uniform(.12, .95, 60); o = g.uniform(-.9, .9, 60) * np.interp(t, (0, .3, .8, .95), (40, 30, 21, 11)); c = P0 + t[:, None] * L * d + o[:, None] * s; l = g.uniform(30, 130, 60)[:, None]; val = chalk(val.astype(np.float32), np.c_[c - d * l, c + d * l], v=np.where(g.random(60) < .5, .07, .30), on=smooth, wide=g.uniform(2, 5, 60), press=.5, soft=.4, alpha=.5, seed=6.0); R = np.zeros((H, W), np.float32)
    for h, r, a, b, z in ((.745, 54, -.1, 2.35, 2.8), (.60, 66, .30, 9, 9), (.455, 78, -.1, .25, .75)): k = np.linspace(a, np.pi + .2, 60); k = k[(k < b) | (k > z)]; R = np.maximum(R, draw([((P0 + d * h * L + np.outer(np.cos(k) * r, s) - np.outer(np.sin(k) * r * .16, d))[f], 3.6 + 1.2 * np.sin(k[f])) for f in (k < (b + z) / 2, k >= (b + z) / 2) if f.sum() > 1]))          # 三道断环
    m = m + (np.maximum(val, m * 1.06) - m) * body * ss(.12, .62, u); m = m + (np.where(np.abs(v) < w, m * .45, .20) - m) * R * .85
    g = np.random.default_rng(9); x, y = g.uniform(420, 860, 20), g.normal(660, 30, 20); l = g.uniform(160, 420, 20); m = chalk(m, np.c_[x - l / 2, y + 8, x + l / 2, y - 8], v=.080, on=smooth, wide=g.uniform(10, 28, 20), press=.6, soft=.5, alpha=.55, head=.45, tail=.45, streak=.3, cell=5.0)
    return m + .55 * np.exp(-((v / 3.0) ** 2 + ((u - .862) * L / 9) ** 2)) + .030 * np.exp(-((v / 60) ** 2 + ((u - .862) * L / 70) ** 2))


# ---------- 二、亭子、地、崖 ----------
def flow():          # 每样东西的长轴在画面上朝哪边
    q = np.where(hit[..., None], p, [0, 50, 10]).astype(np.float64); d = (cam.view(q + A['顺'] * 1e-3)[..., :2] - cam.view(q)[..., :2]).astype(np.float32); d[~hit] = (1, 0); return d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
def thing(m, B):
    """每样东西擦多亮：0 是什么也没画的黑纸，1 是粉盖满。m：背后的雾；B：破顶漏下来的光。"""
    g = np.random.default_rng(21); w = np.where(yy > 1545, .0035, m); up, left = lit(-.35, .30, .88), lit(-.85, -.35, .30); d1 = away(border(ids)); g1 = noise(38, 51, 2); S = np.clip(SKY / .75, 0, 1.2); X = lambda P: cam.view(np.asarray(P, float))[..., :2]; hand = keep('顺笔', lambda: strokes(flow(), 40, 22, 3.4))
    # 顶：一整块黑。左边几下粉笔横着扫过瓦垄，只有鼓起来的瓦背蹭上粉。脊上不画亮边：亮边只留给能踩的地方
    roof = of('瓦', '脊', '木_椽', '木_檩', '木_檐板', '木_斜梁', '木_断茬'); w = np.where(roof, .0030, w); k = 15; x = np.r_[g.normal(1130, 190, 10), g.normal(2010, 150, 5)]; y = np.r_[g.normal(590, 62, 10), g.normal(640, 40, 5)]; z = np.zeros((H, W), np.float32); z = chalk(z, mid(x, y, np.r_[g.uniform(260, 560, 10), g.uniform(200, 340, 5)], np.radians(g.normal(-20, 6, k))), v=np.r_[g.uniform(.6, 1.0, 10), g.uniform(.25, .5, 5)], on=smooth, wide=g.uniform(26, 62, k), press=.8, soft=.4, alpha=.65, head=.3, tail=.4, streak=.5, cell=5.0)
    relief = np.clip(lit(-.66, -.34, .67) * 1.9 - .72, 0, 1) * (.6 + .4 * S); c = ss(-.10, .10, z * 1.35 * relief - .14 - paper * .56); w = np.where(of('瓦_前坡'), .0035 + (.10 + .26 * z) * c, w)
    # 后排的柱、枋、挂落，塌了的石墙：泡在雾里，比人淡得多
    haze = np.clip(1 - np.exp(-np.clip(p[..., 1] - 1.5, 0, None) * .075), 0, 1); m_ = blur(m, 40); back = lambda v, k: v * (1 - haze) + m_ * haze * k + .11 * B * haze; post = of('朱', '青', '石_础'); w = np.where(post, back(.012 + .13 * left ** 1.5 + .05 * S * up, .62) * (1 + .20 * hand), w)
    wall = of('石_断墙'); r = per(ids, 6); w = np.where(wall, back((.006 + .17 * S * up ** 2 + .05 * left) * (.4 + 1.2 * r), .50) * (1 + .10 * hand + .16 * g1) * (1 - .40 * np.exp(-(d1 / 2.2) ** 2)), w)
    # 湿石板：天映在上头，横着一道道，缝是暗的，柱子的影子竖着落下来
    slab = of('石_板'); top = slab & (n[..., 2] > .6); r = per(ids, 5, 2); w = np.where(top, (.040 + .190 * gl(1860, 1440, 1150, 220) + .028 * gl(1900, 1440, 2600, 260) + .30 * gl(1900, 1440, 640, 100) + .10 * gl(1500, 1540, 900, 60)) * (1 + .36 * (r[..., 0] - .5)), w); w = np.where(slab & ~top, .008, w); k = 460; x, y = g.normal(1830, 840, k), 1338 + 208 * g.beta(1.3, 1.0, k); l = g.uniform(60, 420, k) * np.interp(y, (1338, 1546), (.45, 1.1)); v = np.interp(np.hypot((x - 1810) / 900, (y - 1450) / 170), (0, .6, 1.2, 2.4), (.52, .33, .16, .07)); w = chalk(w, np.c_[x - l / 2, y, x + l / 2, y + g.normal(0, 1.5, k)], v=np.where(g.random(k) < .40, v * .34, v * g.uniform(.8, 1.30, k)), mask=top, wide=np.interp(y, (1338, 1546), (1.6, 6.5)) * g.uniform(.5, 1.6, k), press=g.uniform(.28, .75, k), soft=.24, alpha=.72, head=.4, tail=.45, streak=.35, cell=2.4)
    w = np.where(top, w * (1 - .55 * np.exp(-(d1 / 1.7) ** 2) * np.clip(.65 + .8 * g1, .05, 1)), w)
    for x, a in ((-4.1, .16), (-.4, .14), (3.3, .16)): c = X([x, 9.0, 0.])[0]; w = np.where(top, w * (1 - .40 * np.exp(-np.abs((xx - c - 5 * noise(18, 54)) / (a * 175)) ** 3) * ss(1470, 1336, yy)), w)
    w = np.where(of('石_沿'), back(.02 + .04 * S * up, .80), w); w = np.where(of('石_碎'), .012 + .16 * S * up ** 2, w)
    k = 46; x = g.uniform(300, 3500, k); l = g.uniform(260, 700, k); w = chalk(w, mid(x, g.normal(1312, 12, k), l, np.radians(g.normal(0, 1.5, k))), v=np.interp(np.abs(x - 1840) / 1500, (0, .5, 1), (.33, .22, .10)) * g.uniform(.8, 1.15, k), on=smooth, mask=(~hit | of('石_沿', '石_板')) & (yy < 1366), wide=g.uniform(10, 26, k), press=.6, soft=.5, alpha=.45, head=.45, tail=.45, streak=.4, cell=4.0)          # 雾漫过后沿
    # 地的前沿：一条亮边，脚能踩到哪儿就到哪儿。底下的石头只在上头蹭几下
    lip = slab & (p[..., 1] < -1.30); base = of('石_台'); w = np.where(base | of('崖_底'), .0035, w); e = X(np.c_[np.linspace(-11, 11, 40), np.full(40, room.FRONT - .06), np.zeros(40)]); q, u = cut(e, 210, 9, g, .6); c = (q[:, 0] + q[:, 2]) / 2; w = chalk(w, q + [0, 3, 0, 3], v=.17 + .32 * np.exp(-((c - 1820) / 1250) ** 2), mask=lip, wide=g.uniform(4.5, 7.5, len(q)), press=g.uniform(.62, .95, len(q)), soft=.16, head=.06, tail=.10, streak=.22, cell=2.2)
    E = np.argwhere(border(ids) & base & (np.roll(ids, 3, 0) != ids) & (yy < 1840)); E = E[g.choice(len(E), min(600, len(E)), replace=False)]; f = np.exp(-((E[:, 1] - 1850) / 1250) ** 2) * ss(1800, 1585, E[:, 0].astype(float)); o = g.random(len(E)) < f * .55; E, f = E[o], f[o]; l = g.uniform(30, 190, len(E)); w = chalk(w, np.c_[E[:, 1] - l / 2, E[:, 0] + 8, E[:, 1] + l / 2, E[:, 0] + 8 + g.normal(0, 2, len(E))], v=.03 + .075 * f, mask=base, wide=g.uniform(4, 18, len(E)), press=g.uniform(.10, .40, len(E)), soft=.12, streak=.3, cell=3.0)
    # 崖：黑的，几片大面和棱上竖着拖几道
    cl = of('崖_左', '崖_右'); inner = np.where(xx < W / 2, lit(.80, .50, .35), lit(-.80, .50, .35)); near = np.where(xx < W / 2, ss(40, 330, xx), ss(3800, 3510, xx)); w = np.where(cl, .0030, w); rock = np.clip(blur(inner, 1.5) * 1.5 - .55, 0, 1) ** 1.3 * (.6 + .4 * np.clip(noise(120, 88, 3, stretch=.45) + .4, 0, 1.6)); z = np.zeros((H, W), np.float32); k = 26; x = np.where(np.arange(k) % 2, g.uniform(120, 420, k), g.uniform(3440, 3740, k)); y = g.uniform(260, 1420, k); z = chalk(z, mid(x, y, g.uniform(260, 620, k), np.radians(90 + np.where(x < W / 2, -1, 1) * g.normal(8, 7, k))), v=g.uniform(.45, 1.0, k), on=smooth, wide=g.uniform(24, 70, k), press=.8, soft=.45, alpha=.6, head=.3, tail=.4, streak=.5, cell=5.0)
    w = np.where(cl, w + (.030 + .16 * z) * near * ss(-.11, .11, z * (.05 + 1.0 * rock) - .05 - paper * .85), w); pr = (rock * near * cl)[::4, ::4]; q = pr.ravel() / pr.sum(); k = 90; I = g.choice(q.size, k, p=q); y, x = (I // pr.shape[1]) * 4., (I % pr.shape[1]) * 4.; w = chalk(w, mid(x, y, g.uniform(60, 260, k), np.radians(90 + np.where(x < W / 2, -1, 1) * g.normal(6, 9, k))), v=g.uniform(.04, .17, k), mask=cl, bend=g.normal(0, 6, k), wide=g.uniform(3, 9, k), press=g.uniform(.16, .42, k), soft=.12, streak=.34, cell=2.8, head=.2, tail=.5)
    w = np.where(of('纸'), (.10 + .16 * left) * (1 + .2 * hand), w); w = np.where(of('木_灯笼'), .006, w); return reeds(np.clip(w, 0, 1), g)
def reeds(w, g):
    """后沿外头的野苇：秆子暗，穗子浅，都朝左倒。人和鹤背后不长。"""
    free = (~hit | of('石_沿', '石_断墙')).astype(np.float32); L, T, V = [], [], []
    for x0, k, h in ((430, 8, 190), (560, 6, 250), (720, 5, 170), (985, 9, 215), (1105, 5, 150), (2530, 7, 200), (2660, 9, 260), (2790, 5, 170), (3420, 8, 230)):
        for _ in range(k):
            x = x0 + g.normal(0, 34); q = h * g.uniform(.55, 1.15); lean = -q * g.uniform(.10, .42); P = bend([(x, 1338), (x + lean * .22, 1338 - q * .5), (x + lean, 1338 - q)]); L.append((P, np.linspace(3.2, 1.3, len(P))))
            if g.random() < .72: t = P[-1]; m = g.integers(7, 13); s = np.linspace(0, 1, m); c = t + np.c_[-s * q * .20, s ** 2 * q * .16 - q * .05]; T.append(np.c_[c, c + np.c_[-g.uniform(9, 26, m), g.uniform(3, 20, m)]]); V.append(np.full(m, g.uniform(.12, .27)))
    a = draw(L) * free; w = w * (1 - .72 * a); T, V = np.concatenate(T), np.concatenate(V); return chalk(w, T, v=V, mask=free, wide=g.uniform(2.5, 5.5, len(T)), press=.62, soft=.20, alpha=.85, head=.1, tail=.7, streak=.3, cell=1.8)
def quiet():
    m, B = backdrop(); say('雾和山'); w = thing(m, B); say('东西'); w = w + (blur(w, 1.1) - w) * ss(3, 0, away(border(ids * hit)))
    j = 1 - .8 * np.exp(-((yy - 1530) / 60) ** 2); w = cv2.remap(w, xx + 2.4 * noise(210, 81) + .9 * noise(34, 82), yy + j * (2.4 * noise(210, 83) + .9 * noise(34, 84)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)          # 手画的直线不会笔直
    return np.clip(w * (1 + .13 * (.5 - paper)) + .10 * (w - blur(w, 60)), 0, 1)
def tint(w): return INK + (CREAM * (1 + .03 * noise(260, 32))[..., None] - INK) * w[..., None]


if __name__ == '__main__': q = quiet(); np.save(f'{layers.OUT}/静.npy', q.astype(np.float16)); save(tint(q), '静')
