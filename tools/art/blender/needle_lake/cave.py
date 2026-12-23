"""溶洞：针根四周一圈压低的岩檐（离水约 30 米），往外拱到 50 米；倒挂的石钟乳照图上的位置一根根放；远处一圈竖褶的岩幕，几束顶天立地的石柱。
用法：cave.py      存 WORK/洞.npz"""
import numpy as np
import plan as p, kit as k
from kit import M, ss, fbm, noise1, noise3
RX, RY, CY = 122.0, 118.0, 57.0                 # 岩幕是个椭圆：左右、前后多宽，中心在哪
# 石钟乳：（尖在图上 x, y, 根的 x, 根那里半宽几像素, 离镜头多远）
HANG = [(188, 133, 200, 46, 52), (169, 178, 184, 30, 60), (217, 115, 236, 36, 56), (247, 165, 262, 32, 66), (271, 273, 286, 32, 74), (325, 256, 341, 31, 78), (434, 243, 442, 22, 88), (166, 258, 186, 34, 72), (125, 125, 136, 28, 48), (87, 157, 101, 28, 50), (53, 105, 62, 25, 44), (28, 60, 42, 24, 40), (450, 255, 456, 12, 90), (544, 310, 540, 11, 98), (443, 335, 446, 10, 104),
        (1163, 174, 1150, 50, 52), (1101, 223, 1076, 32, 64), (991, 323, 984, 40, 76), (1000, 262, 1001, 28, 72), (892, 274, 888, 26, 84), (812, 281, 806, 22, 90), (1150, 325, 1136, 30, 104), (1238, 150, 1234, 32, 54), (1212, 226, 1210, 22, 62), (1061, 77, 1040, 28, 58), (1336, 104, 1296, 44, 44), (921, 220, 919, 11, 86), (1300, 60, 1262, 36, 46)]
COLUMN = [(398, 34, 128, .9), (424, 20, 122, .8), (372, 18, 134, 1), (1022, 22, 122, .9), (1002, 16, 128, 1), (560, 14, 146, 1), (596, 10, 150, 1), (742, 12, 150, 1), (770, 16, 146, .9), (945, 16, 140, 1), (142, 20, 112, .5), (505, 12, 144, 1)]          # 顶天立地的石柱：图上 x、半宽、离镜头多远、腰收多细


def slabs(x, y, cx, cy, seed, step, tilt):
    """一块块翘着的岩板：每块是一个歪着的平面，块和块之间错开。"""
    P = np.stack([x, y, 0 * x], -1); u, v = x / cx + .35 * fbm(P / cx / 1.5, seed, 2), y / cy + .35 * fbm(P / cx / 1.5 + 9, seed + 1, 2); i, j = np.floor(u), np.floor(v); h = lambda a, b, s: (np.sin(a * 127.1 + b * 311.7 + (s + seed) * 74.7) * 43758.5453) % 1; best = np.full(np.shape(x), 9.0); out = np.zeros(np.shape(x))
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): p0, p1 = i + a + .15 + .7 * h(i + a, j + b, 1), j + b + .15 + .7 * h(i + a, j + b, 2); d = np.hypot(u - p0, v - p1); z = step * (h(i + a, j + b, 3) - .5) + tilt * ((u - p0) * (h(i + a, j + b, 4) - .5) + (v - p1) * (h(i + a, j + b, 5) - .5)); m = d < best; out = np.where(m, z, out); best = np.minimum(best, d)
    return out
def roof(x, y, fine=True):
    """顶有多高。针根往后、往左右平着压低一大片，再往外才拱上去。"""
    dy = y - p.NY - 8; r = np.hypot((x - p.NX) / 1.15, np.where(dy > 0, dy / 2.3, dy)); z = 28.5 + 24 * ss(21, 48, r + 3.5 * noise3(np.stack([x / 9, y / 9, 0 * x], -1), 3)); q = np.hypot(x / RX, (y - CY) / RY); z = z - 26 * ss(.62, 1.02, q) ** 1.4; P = np.stack([x, y, 0 * x], -1); z += 4.2 * fbm(P / 21, 5) * ss(12, 30, r) + 1.5 * fbm(P / 8.5, 6)
    if not fine: return z
    W = P + 1.3 * np.stack([fbm(P / 7, 31, 3), fbm(P / 7 + 9, 32, 3), 0 * x], -1); f = lambda lx, ly, s, o=4: np.abs(fbm(W / [lx, ly, 1], s, o))          # 一层层倒扣的岩板：左右长、前后窄，越细的越扁，棱朝下、像刀口
    lay = z / .8 + 1.6 * fbm(W / [13, 3.4, 1], 41, 4); z = z + .50 * (np.floor(lay) + ss(.0, .30, lay % 1) - lay); return z + slabs(x, y, 11, 2.6, 1, .8, 1.2) - 1.3 * f(9, 3.0, 51, 3) + 1.10 * f(5.2, 1.05, 52, 3) + .62 * f(2.6, .46, 53, 3) + .30 * f(1.2, .22, 54, 3)
def ceiling(n=(560, 900)):
    """从针根往外一圈圈铺，近处密；镜头看不见的那一面稀。"""
    t = np.r_[np.linspace(0, .075, 10)[:-1], .075 + .925 * np.linspace(0, 1, n[0] - 9) ** 1.5]; b = np.linspace(0, 1, n[1] + 1); a = np.interp(b, [0, .06, .94, 1], [-np.pi / 2, -.30, np.pi + .30, 1.5 * np.pi]); ct = np.array([p.NX, p.NY]); E = np.stack([RX * 1.04 * np.cos(a), CY + RY * 1.04 * np.sin(a)], -1); X = ct + (E - ct) * t[:, None, None]; z = roof(X[..., 0], X[..., 1]); X = np.concatenate([X, z[..., None]], -1); X = X + .30 * np.stack([fbm(X / [2.6, .8, .5], 61 + i, 4) for i in range(3)], -1); X[:, -1] = X[:, 0]; V, F, C = k.grid(X).tris(); V, F, _ = k.slim(V, F, 420000); return M().add(V, F)          # 面朝下


def ridge(P, seed, oct=4): return np.clip(1 - 2.2 * np.abs(fbm(P, seed, oct)), -.2, 1)          # 折起来的噪声：棱尖、谷宽
def skin(a, z, H, r, seed, o):
    """石头身上的起伏：几道大棱、竖着的沟、横着一层搭一层的断层（每层下沿翘出来）。乘到半径上。"""
    u = np.stack([np.cos(a), np.sin(a), 0 * a], -1); w = np.stack([0 * a, 0 * a, z], -1); lam = max(H / 11, .8); step = (z / lam + 1.3 * fbm(u * 1.6 + w / 3.5 + o, seed + 3, 3)) % 1; return .55 + .62 * ridge(u * 1.15 + w / (H * .55) + o, seed, 3) + r * (.30 * ridge(u * 3.0 + w / (H * .30) + o, seed + 1, 3) + .15 * ridge(u * 8 + w / (H * .13) + o, seed + 2, 3) - .20 * step), u
def tooth(tip, top, slope, seed, fine=1.0):
    """一根石钟乳：当中一根芯，外头包三层石片，一片片下头削尖、长短不齐，所以边上是一级一级的；根上散开接进顶里。"""
    tip, top = np.asarray(tip, float), np.asarray(top, float); H = top[2] - tip[2]; q = k.rng(seed); W = slope * H; nz, na = int(np.clip(H * 5.0 * fine, 34, 130)), int(np.clip(W * 28 * fine, 44, 110)); a, t = np.meshgrid(np.linspace(0, 2 * np.pi, na + 1), np.linspace(0, 1, nz) ** 1.15); u = np.stack([np.cos(a), np.sin(a), 0 * a], -1); w = np.stack([0 * a, 0 * a, t * H], -1) + q.uniform(0, 90, 3); core = W * (.008 + .40 * t ** .92 + .26 * t ** 4); r = core * (1 + .22 * noise1(t * 7.3, seed))
    for j, (n, big, lo, hi) in enumerate(((5, 1.28, .08, .46), (8, 1.58, .24, .72), (11, 1.92, .46, .90))):
        cut = np.cumsum(q.uniform(.6, 1.4, n)); cut = cut / cut[-1]; x = (a / (2 * np.pi) + .05 * noise1(t * 4.7, seed + j) + j * .37) % 1; i = np.searchsorted(cut, x).clip(0, n - 1); left = np.r_[0, cut[:-1]]; f = np.abs((x - left[i]) / (cut[i] - left[i]) - .5) * 2; end = q.uniform(lo, hi, n)[i] + .13 * f ** 1.3; r = np.where(t > end, np.maximum(r, core * big * q.uniform(.82, 1.16, n)[i] * (1 - .26 * f ** 2) * (1 - .10 * np.clip((t - end) / .5, 0, 1))), r)
    lam = max(H / 12, .8); r = r * (1 + .16 * ridge(u * 7 + w / (H * .16), seed + 2, 3) + .10 * fbm(u * 3 + w / (H * .3), seed + 1, 3) - .10 * ((w[..., 2] / lam + 1.3 * fbm(u * 1.6 + w / 3.5, seed + 3, 3)) % 1)); c = tip + (top - tip) * t[..., None] + np.stack([noise1(t * 2.3, seed + 5), noise1(t * 2.1, seed + 6), 0 * t], -1) * W * .07 * np.sin(np.pi * t ** .7)[..., None]; X = c + u * r[..., None]; X[:, -1] = X[:, 0]; return k.grid(X)


def hanging():
    m = M(); R = k.rng(4)
    for i, (x, y, xr, w, d) in enumerate(HANG):
        t = p.at(x, y, d - p.D); b = p.at(xr, y, d - p.D); top = max(float(roof(np.array([b[0]]), np.array([b[1]]))[0]) + 3, t[2] + 8); H = top - t[2]; s = R.uniform(.19, .26); m.put(tooth(t, (b[0], b[1], top), s, 50 + i))
        for j in range(6): o = R.uniform(-1, 1, 2) * [.62, .5] * H * s * 2.0; hh = H * R.uniform(.35, .86); c = np.array([b[0] + o[0], b[1] + o[1] + .15 * H * s]); tz = max(float(roof(c[None, 0], c[None, 1])[0]) + 3, top - 2); m.put(tooth((c[0] + .1 * o[0], c[1], tz - hh), (c[0], c[1], tz), R.uniform(.12, .21), 200 + i * 7 + j, .8))
    for i in range(70):                         # 其余的随便挂一些小的，别挡在针前头
        a, q = R.uniform(-.35, np.pi + .35), R.uniform(.28, .74); x, y = RX * q * np.cos(a), CY + RY * q * np.sin(a) * (1 if np.sin(a) > 0 else .5); px = p.px([x, y, 30])
        if np.hypot(x - p.NX, y - p.NY) < 24 or (y < p.NY + 6 and abs(x) < 24) or y < 6 or not -160 < px[0] < 1504: continue
        z = float(roof(np.array([x]), np.array([y]))[0]) + 5; h = R.uniform(10, 20); m.put(tooth((x, y, z - h), (x + R.uniform(-1, 1), y, z), R.uniform(.13, .22), 700 + i, .7))
    return m


def curtain(nz=60, na=700):
    """四周的岩幕：竖着的褶，越往上越往里探。只做镜头看得见的一圈。"""
    a = np.linspace(-.42, np.pi + .42, na); u = np.linspace(0, 1, nz); X = []
    for t in u:
        f = 3.4 * np.abs(np.sin(a * 23 + 2.2 * noise1(a * 5, 2) + .5 * t)) + 2.2 * np.abs(np.sin(a * 57 + 3 * noise1(a * 9, 4))) + 5 * noise1(a * 6.5 + .35 * t, 6) + 1.0 * noise1(a * 90 + 2 * t, 7); s = 1 - (f + 14 * ss(.45, 1, t) - 5 * (1 - t) ** 3 * 0) / 120; s = s - .020 * fbm(np.stack([RX * np.cos(a) / 3.2, RY * np.sin(a) / 3.2, 47 * t / 16 + 0 * a], -1), 15, 4); X.append(np.stack([RX * s * np.cos(a), CY + RY * s * np.sin(a), -1 + 47 * t + 0 * a], -1))
    return k.grid(np.array(X)[::-1])          # 面朝里
def columns():
    """石柱：上接穹顶，下踩进水里，腰细两头粗。"""
    m = M(); q = k.rng(12)
    for i, (x, w, d, waist) in enumerate(COLUMN): b = p.at(x, 505, d - p.D); r = w / p.F * d; H = float(roof(np.array([b[0]]), np.array([b[1]]))[0]) + 4; a, t = np.meshgrid(np.linspace(0, 2 * np.pi, 70), np.linspace(0, 1, 110)); s, u = skin(a, t * H, H, 1.0, 60 + i, q.uniform(0, 90, 3)); X = b * [1, 1, 0] + np.stack([0 * t, 0 * t, t * H - 1], -1) + u * (r * (waist * .60 + .55 * np.exp(-t * 7) + .8 * np.exp(-(1 - t) * 5)) * s)[..., None]; X[:, -1] = X[:, 0]; m.put(k.grid(X))
    return m


if __name__ == '__main__': solid = lambda m: (*m.tris(), None); k.save(f'{p.WORK}/洞.npz', {'穹顶': solid(ceiling()), '石钟乳': solid(hanging()), '岩幕': solid(curtain()), '石柱': solid(columns())})          # 都是敞口的皮，正反搭的时候就定好了，不让 save 去翻
