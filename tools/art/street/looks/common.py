"""几种画法共用的：取那条街拆好的数、把光放大到 4K 不串边、噪声、抹圆块和块之间的边、离边多远。
画都在 3840×2160 上画，存的时候缩一半。每种画法一个脚本，出到 STREET_WORK/画/。"""
import os, sys, time, numpy as np, cv2
from numba import njit, prange
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import cam, layers
W, H = 3840, 2160; WORK = layers.WORK; OUT = f'{WORK}/画'
T0 = time.time()
def say(*a): print(f'{time.time() - T0:6.1f}', *a, flush=True)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, t: a + (b - a) * (t[..., None] if np.shape(t) == (H, W) else t)
rgb = lambda h: (np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255) ** 2.2          # 'c8a050' → 线性
def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s) if s < 12 else cv2.resize(cv2.GaussianBlur(cv2.resize(a, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), s / 4), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR)


def noise(cell, seed, octaves=1, h=H, w=W, stretch=1.0, gain=.5):
    """平滑的随机起伏，大约 -1 到 1。cell：一个起伏有多少像素；stretch：横着拉长几倍。"""
    out = np.zeros((h, w), np.float32); a = 1.0; t = 0.0
    for o in range(octaves):
        c = max(cell / 2 ** o, 1.0); n = np.random.default_rng(seed + o * 97).standard_normal((int(h / c) + 4, int(w / (c * stretch)) + 4)).astype(np.float32); M = np.float32([[c * stretch, 0, -1.5 * c * stretch], [0, c, -1.5 * c]]); out += a * cv2.warpAffine(n, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); t += a * a; a *= gain
    return out * float(.9 / t ** .5)
def per(ids, seed, k=1):
    """每一块一组固定的随机数（0 到 1）。"""
    x = ids.astype(np.uint64); out = []
    for j in range(k): z = (x + np.uint64(seed * 1000003 + j * 7919 + 1)) * np.uint64(0x9E3779B97F4A7C15); z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9); z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB); z ^= z >> np.uint64(31); out.append((z >> np.uint64(40)).astype(np.float32) / 2 ** 24)
    return out[0] if k == 1 else np.stack(out, -1)


@njit(parallel=True, fastmath=True)
def _lift(L, I, K):
    h, w = K.shape; out = np.zeros((h, w, L.shape[2]), np.float32); lh, lw = I.shape
    for y in prange(h):
        fy = (y + .5) / 2 - .5; y0 = int(np.floor(fy)); ty = fy - y0
        for x in range(w):
            fx = (x + .5) / 2 - .5; x0 = int(np.floor(fx)); tx = fx - x0; s = 0.0
            for dy in range(2):
                for dx in range(2):
                    yy = min(max(y0 + dy, 0), lh - 1); xx = min(max(x0 + dx, 0), lw - 1); g = (ty if dy else 1 - ty) * (tx if dx else 1 - tx); g = g * (1.0 if I[yy, xx] == K[y, x] else 1e-4); s += g
                    for c in range(L.shape[2]): out[y, x, c] += g * L[yy, xx, c]
            for c in range(L.shape[2]): out[y, x, c] /= s
    return out
def lift(L, ids): return _lift(L if L.ndim == 3 else L[..., None], ids[::2, ::2].copy(), ids)


@njit(cache=False)
def _boxes(I, n):
    b = np.empty((n, 4), np.int32); b[:, 0] = 1 << 30; b[:, 1] = 1 << 30; b[:, 2] = -1; b[:, 3] = -1
    for y in range(I.shape[0]):
        for x in range(I.shape[1]):
            i = I[y, x]
            if x < b[i, 0]: b[i, 0] = x
            if y < b[i, 1]: b[i, 1] = y
            if x > b[i, 2]: b[i, 2] = x
            if y > b[i, 3]: b[i, 3] = y
    return b
def relabel(I):
    """编号换成 0、1、2……；返回 (新图, 原来的号)。"""
    u, v = np.unique(I, return_inverse=True); return v.reshape(I.shape).astype(np.int32), u
def smooth(I, s):
    """把块和块之间的边抹圆：每一块的形状各自糊一下，每个像素归最浓的那一块。"""
    L, u = relabel(I); b = _boxes(L, len(u)); best = np.zeros(L.shape, np.float32); out = L.copy(); p = int(3 * s) + 1
    for i in range(len(u)):
        x0, y0, x1, y1 = max(b[i, 0] - p, 0), max(b[i, 1] - p, 0), min(b[i, 2] + p + 1, L.shape[1]), min(b[i, 3] + p + 1, L.shape[0]); m = blur((L[y0:y1, x0:x1] == i).astype(np.float32), s); q = best[y0:y1, x0:x1]; k = m > q; q[k] = m[k]; out[y0:y1, x0:x1][k] = i
    return u[out]
@njit(parallel=True, fastmath=True)
def _cells(X, Y, sx, sy):
    h, w = X.shape; I = np.empty((h, w), np.int32); E = np.empty((h, w), np.float32); n, m = sx.shape
    for y in prange(h):
        for x in range(w):
            u, v = X[y, x], Y[y, x]; a, b = int(np.floor(u)), int(np.floor(v)); d1 = d2 = 1e9; k = 0
            for j in range(b - 1, b + 2):
                for i in range(a - 1, a + 2):
                    p, q = i % m, j % n; r = np.hypot(u - i - sx[q, p], v - j - sy[q, p])
                    if r < d1: d2 = d1; d1 = r; k = q * m + p
                    elif r < d2: d2 = r
            I[y, x] = k; E[y, x] = d2 - d1
    return I, E
def cells(X, Y, seed):
    """裂开的格子：X、Y 是按格子数的坐标。返回 (第几格, 离裂缝多远，按格子数)。"""
    r = np.random.default_rng(seed); return _cells(np.asarray(X, np.float32), np.asarray(Y, np.float32), r.random((256, 256)).astype(np.float32), r.random((256, 256)).astype(np.float32))
def border(I):
    """不同的块挨着的地方。"""
    e = np.zeros(I.shape, bool); a = I[:, 1:] != I[:, :-1]; e[:, 1:] |= a; e[:, :-1] |= a; a = I[1:] != I[:-1]; e[1:] |= a; e[:-1] |= a; return e
def away(mask): return cv2.distanceTransform((~mask).astype(np.uint8), cv2.DIST_L2, 5)          # 离 mask 多少像素


class Street:
    """取好的数，全是 4K。water：积水那几块；水里的东西已经换成倒着的那份。"""
    def __init__(s, light=True):
        A = layers.load(light); a, b = A['正'], A['倒']; s.names = [str(n) for n in a['名']]; pool = np.isin(a['样'], [i for i, n in enumerate(s.names) if n.split('_')[0] == '水']) & a['有']; s.pool = pool; s.pool_id = np.where(pool, a['块'], 0)
        for k, v in dict(hit='有', id='块', kind='样', tone='深浅', n='朝', p='在', t='顺', uv='量').items(): q = a[v].copy(); q[pool] = b[v][pool]; setattr(s, k, q.astype(np.float32) if q.dtype == np.float16 else q)
        s.id = np.where(s.hit, s.id + 1, 0); s.mat = np.array([n.split('_')[0] for n in s.names]); d = s.p - np.float32(cam.EYE); d[pool, 2] = s.p[pool][:, 2] * -1 - .028 - cam.EYE[2]; s.far = np.where(s.hit, np.linalg.norm(d, axis=-1), 1e4)
        if light: s.light = {k: lift(v, np.where(pool, s.id + 5_000_000, s.id)) for k, v in A['光'].items()}
        say('取好了', len(s.names), '样')
    def of(s, *mats): return s.hit & np.isin(s.kind, [i for i, m in enumerate(s.mat) if m in mats])
    def named(s, *keys): return s.hit & np.isin(s.kind, [i for i, n in enumerate(s.names) if any(k in n for k in keys)])
    def ppm(s): return 2 * cam.F / np.maximum(s.far, .5)          # 一米大约多少像素
    def flow(s, t=None):
        """每个像素上，那块东西的长轴（或者给定的方向 t）在画面上朝哪边。返回 (横, 纵)，长度 1；天是横的。"""
        p = s.p.astype(np.float64); p = np.where(s.hit[..., None], p, [0, 50, 10]); a = cam.view(p)[..., :2]; b = cam.view(p + (s.t if t is None else t) * 1e-3)[..., :2]; d = (b - a).astype(np.float32); d[s.pool, 1] *= -1; d[~s.hit] = (1, 0); return d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)


def flat_uv(uv, m, seed=0):
    """一片斜面上的量，按透视摊平：瓦一片片翘着，直接拿来画图案会歪，先拟合出那片斜面本身。返回整幅的 (横, 纵)，只在 m 里有意义。"""
    yy, xx = np.nonzero(m); k = np.random.default_rng(seed).choice(len(yy), min(len(yy), 5000), replace=False); x, y = xx[k] / W, yy[k] / W; u, v = uv[yy[k], xx[k]].T.astype(float); o = 0 * x + 1; z = 0 * x; A = np.vstack([np.c_[x, y, o, z, z, z, -u * x, -u * y, -u], np.c_[z, z, z, x, y, o, -v * x, -v * y, -v]]); h = np.linalg.svd(A, full_matrices=False)[2][-1].reshape(3, 3); X, Y = np.meshgrid(np.arange(W) / W, np.arange(H) / W); q = [h[i, 0] * X + h[i, 1] * Y + h[i, 2] for i in range(3)]; return (q[0] / q[2]).astype(np.float32), (q[1] / q[2]).astype(np.float32)
@njit(parallel=True, fastmath=True)
def _lic(N, D, n):
    h, w = N.shape; o = np.empty((h, w), np.float32)
    for y in prange(h):
        for x in range(w):
            s = N[y, x]; c = 1.0
            for q in (-1.0, 1.0):
                fx, fy = float(x), float(y); dx, dy = D[y, x, 0] * q, D[y, x, 1] * q
                for i in range(n):
                    fx += dx; fy += dy; u, v = int(fx + .5), int(fy + .5)
                    if u < 0 or v < 0 or u >= w or v >= h: break
                    ex, ey = D[v, u, 0], D[v, u, 1]; k = ex * dx + ey * dy
                    if abs(k) < .6: break
                    if k < 0: ex, ey = -ex, -ey
                    dx, dy = ex, ey; s += N[v, u]; c += 1
            o[y, x] = s / c ** .5
    return o
def strokes(D, n, seed, cell=2.0):
    """顺着方向 D 拉出来的一道道笔痕，大约 -1 到 1。n：往两头各拉多少像素；cell：多粗。"""
    return _lic(noise(cell, seed), D.astype(np.float32), n) * .8
def keep(name, make, kind=np.float16):
    """算一次存着，下回直接取。街改了就把 STREET_WORK/画/存/ 删掉。"""
    p = f'{OUT}/存/{name}.npy'
    if not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); np.save(p, np.asarray(make(), kind))
    a = np.load(p); return a.astype(np.float32) if kind == np.float16 else a
def flat(h):          # 把起伏换成 0 到 1 里均匀的数，拿来当门槛：多深的调子就正好露多少
    q = np.quantile(h[::7, ::7], np.linspace(0, 1, 513)); return np.interp(h, q, np.linspace(0, 1, 513)).astype(np.float32)
def ground(z=-.014):
    """每个像素看过去，落在高 z 的平面上是哪一点：(横, 纵, 离镜头多深)。画水纹用。"""
    X, Y = np.meshgrid((np.arange(W) + .5) / 2, (np.arange(H) + .5) / 2); k = np.minimum((540 + cam.SHIFT[1] * 1920 - Y) / cam.F, -1e-4); d = (z - cam.EYE[2]) / k; x = (X - 960 + cam.SHIFT[0] * 1920) / cam.F * d; c, s = np.cos(np.radians(cam.YAW)), np.sin(np.radians(cam.YAW)); return (x * c + d * s).astype(np.float32), (-x * s + d * c).astype(np.float32), d.astype(np.float32)
def head():
    """头上的点（person.py 里的坐标，米）→ 4K 画面上的 (横, 竖)。画脸用。"""
    import math, build
    a = lambda q, t: np.stack([q[..., 0] * math.cos(t) - q[..., 1] * math.sin(t), q[..., 0] * math.sin(t) + q[..., 1] * math.cos(t), q[..., 2]], -1); t = math.radians(build.turn_of(build.L2)); o = np.array([*build.L2[0], 0.0])
    return lambda P: 2 * cam.view(a(a(a(np.asarray(P, float), -.34), -.52) + [1.56, -.24, .28], t) + o)[..., :2]
def face():
    """眉、眼、鼻、嘴，一笔一笔的，给 draw 用。"""
    f = head(); E = []
    for q in (-1, 1): E += [(bend(f([(q * .013, -.0965, 1.6425), (q * .030, -.0945, 1.6500), (q * .050, -.078, 1.6430)])), 1.5), (bend(f([(q * .015, -.0940, 1.6225), (q * .031, -.0955, 1.6275), (q * .049, -.0820, 1.6235)])), 1.5), (f([(q * .031, -.0945, 1.6245), (q * .031, -.0945, 1.6215)]), 2.0)]
    return E + [(bend(f([(.010, -.1050, 1.6200), (.013, -.1120, 1.5975), (.002, -.1130, 1.5935), (-.010, -.1080, 1.5965)])), .9), (bend(f([(-.020, -.0980, 1.5690), (0, -.1035, 1.5670), (.020, -.0980, 1.5690)])), 1.0)]
def draw(lines, w=W, h=H):
    """一笔一笔画线，返回 0 到 1 的图。lines：[(一串点, 一串粗细), …]，4K 像素。"""
    a = np.zeros((h, w), np.uint8)
    for P, R in lines:
        P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), len(P)); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(int(k[-1] / 1.0), 2); u = np.linspace(0, k[-1], n); X = np.stack([np.interp(u, k, P[:, 0]), np.interp(u, k, P[:, 1])], 1); r = np.interp(u, k, R)
        for (x, y), q in zip(X, r): cv2.circle(a, (int(x * 16), int(y * 16)), max(int(q * 8), 4), 255, -1, cv2.LINE_AA, 4)
    return a.astype(np.float32) / 255
def bend(P, n=14):          # 几个点之间走一条圆滑的弯
    from scipy.interpolate import CubicSpline
    P = np.asarray(P, float); return CubicSpline(np.arange(len(P)), P)(np.linspace(0, len(P) - 1, n * (len(P) - 1) + 1)) if len(P) > 2 else P


class On:
    """只在一样东西身上算：把它的像素抽出来排成一列，算完再放回去，比整幅算快得多。On(遮罩, 名字=整幅的数…)，用 o.名字 取。"""
    def __init__(o, m, **q): o.at = np.flatnonzero(m); [setattr(o, n, v.reshape(m.size, -1)[o.at].squeeze(-1) if v.ndim == 2 else v.reshape(m.size, -1)[o.at]) for n, v in q.items()]
    def paint(o, img, col, a=1.0): f = img.reshape(-1, img.shape[-1]); a = np.clip(np.broadcast_to(np.asarray(a, np.float32), o.at.shape), 0, 1)[:, None]; f[o.at] += (np.asarray(col, np.float32) - f[o.at]) * a
    def top(o, img, a): f = img.reshape(-1); f[o.at] = np.maximum(f[o.at], np.clip(a, 0, 1))


def save(img, name, half=True, q=None):
    """img：线性 0–1。缩一半存成 1920×1080。"""
    os.makedirs(OUT, exist_ok=True); a = np.clip(img, 0, 1).astype(np.float32); full = a; a = cv2.resize(a, (a.shape[1] // 2, a.shape[0] // 2), interpolation=cv2.INTER_AREA) if half else a
    for v, p in ((a, name), (full, name + '_4K'))[:2 if half else 1]: v = (np.clip(v, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8); cv2.imwrite(f'{OUT}/{p}.jpg' if p.endswith('4K') else f'{OUT}/{p}.png', v[..., ::-1] if v.ndim == 3 else v, [cv2.IMWRITE_JPEG_QUALITY, 93] if p.endswith('4K') else [])
    say('存了', name)
