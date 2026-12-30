"""一支笔：把棱线追成折线、顺着形体排线（算法来自十三张画风样图那一套），再把线从画面上放回模型表面。"""
import ctypes, os, subprocess, tempfile
import numpy as np
import cv2
import numba as nb
from common import *

HERE = os.path.dirname(os.path.abspath(__file__))
_so = os.path.join(tempfile.gettempdir(), "four_looks_pen.so")
if not os.path.exists(_so) or os.path.getmtime(_so) < os.path.getmtime(HERE + "/pen.c"):
    subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-shared", "-fPIC", HERE + "/pen.c", "-o", _so, "-lm"])
_c = ctypes.CDLL(_so)
_p, _f = lambda a: a.ctypes.data_as(ctypes.c_void_p), ctypes.c_float
B = lambda a, s: cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), s)
dec = lambda x: np.where(np.asarray(x) <= .04045, np.asarray(x) / 12.92, ((np.asarray(x) + .055) / 1.055) ** 2.4).astype(np.float32)
enc = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - .055).astype(np.float32)
hexc = lambda s: dec(np.array([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32))
lum = lambda x: x[..., 0] * .2126 + x[..., 1] * .7152 + x[..., 2] * .0722


def value(y):
    """线性亮度 → docs/08 的 0–10 明暗"""
    y = np.clip(y, 0, 1)
    return (np.where(y > .008856, 116 * np.cbrt(y) - 16, 903.3 * y) / 10).astype(np.float32)


def noise(h, w, s, seed):
    r, k = np.random.default_rng(seed), max(1., s / 3.)
    a = cv2.resize(B(r.standard_normal((int(h / k) + 4, int(w / k) + 4)), s / k), (w, h), interpolation=cv2.INTER_CUBIC)
    return (a - a.mean()) / a.std()


class Lines:
    def __init__(s, X, Y, off):
        s.X, s.Y, s.off, s.n = X, Y, off, len(off) - 1

    def at(s, f):
        return f[np.clip(s.Y.astype(int), 0, f.shape[0] - 1), np.clip(s.X.astype(int), 0, f.shape[1] - 1)]

    def each(s, v):
        """每条线一个值 → 每点一个值"""
        return np.repeat(v, np.diff(s.off))

    def ends(s):
        l = np.diff(s.off)
        i = np.arange(len(s.X)) - np.repeat(s.off[:-1], l)
        return np.minimum(i, np.repeat(l, l) - 1 - i).astype(np.float32), i

    def ang(s):
        return np.arctan2(np.gradient(s.Y), np.gradient(s.X))


def trace(mask, minlen=8, sig=2.):
    from skimage.morphology import skeletonize
    m = np.ascontiguousarray(skeletonize(mask > 0).astype(np.uint8))
    h, w = m.shape
    mp = int(m.sum() * 1.3) + 1000
    X, Y, off = np.zeros(mp, np.float32), np.zeros(mp, np.float32), np.zeros(mp // 3 + 10, np.int32)
    n = _c.trace(_p(m), w, h, int(minlen), _p(X), _p(Y), _p(off), mp, len(off))
    return _done(X, Y, off, n, sig, .5)


def hatch(th, rg, sp, ln, minlen=6, turn=.80, close=.55, seed=1, sig=1.5):
    """顺着方向场 th 排线：间距 sp（≤0 不排）、长 ln；rg 是哪一块，线不出块。"""
    h, w = sp.shape
    a = [np.ascontiguousarray(np.broadcast_to(q, (h, w)).astype(t)) for q, t in ((th, np.float32), (rg, np.int32), (sp, np.float32), (ln, np.float32))]
    mp = int(h * w * 1.2) + 100000
    X, Y, off = np.zeros(mp, np.float32), np.zeros(mp, np.float32), np.zeros(mp // 4, np.int32)
    n = _c.hatch(w, h, *[_p(q) for q in a], _f(minlen), _f(turn), _f(close), ctypes.c_uint32(seed * 2654435 + 17), _p(X), _p(Y), _p(off), mp, mp // 4)
    return _done(X, Y, off, n, sig, 0.)


def _done(X, Y, off, n, sig, d):
    off = off[:n + 1].copy()
    X, Y = X[:off[-1]] + d, Y[:off[-1]] + d
    X, Y = np.ascontiguousarray(X), np.ascontiguousarray(Y)
    if sig > 0 and n > 0:
        _c.smooth(_p(X), _p(Y), _p(off), n, _f(sig))
    return Lines(X, Y, off)


def taper(L, a=10., p=.7, floor=0.):
    return floor + (1 - floor) * np.clip((L.ends()[0] + .5) / a, 0, 1) ** p


def wob(L, amp, lam, seed):
    """手抖。amp 是 1080p 的像素"""
    if L.n == 0:
        return L
    i, ph, a = np.arange(len(L.X)), np.random.default_rng(seed).uniform(0, 6.28, (L.n, 3)), L.ang()
    ph = np.repeat(ph, np.diff(L.off), 0)
    k = amp * (np.sin(i / lam * 6.28 + ph[:, 0]) * .6 + np.sin(i / lam * 5.8 + ph[:, 1]) * .3 + np.sin(i / lam * 13. + ph[:, 2]) * .16)
    return Lines((L.X - np.sin(a) * k).astype(np.float32), (L.Y + np.cos(a) * k).astype(np.float32), L.off)


@nb.njit(cache=True)
def scan(P, N, z, F, ang, occk):
    """凸棱、轮廓（记在靠前那一侧）、凹缝。P、N 按画面坐标：x 右、y 深、z 上"""
    H, W = z.shape
    cvx, sil, ccv = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for y in range(H):
        for x in range(W):
            for d in range(2):
                Y, X = (y, x + 1) if d == 0 else (y + 1, x)
                if Y >= H or X >= W:
                    continue
                v = P[Y, X] - P[y, x]
                a = abs(v[0] * N[y, x, 0] + v[1] * N[y, x, 1] + v[2] * N[y, x, 2])
                b = abs(v[0] * N[Y, X, 0] + v[1] * N[Y, X, 1] + v[2] * N[Y, X, 2])
                f = min(z[y, x], z[Y, X]) / F
                if min(a, b) > occk * f:
                    k = min(1., min(a, b) / (occk * f * 3))
                    if z[y, x] < z[Y, X]:
                        sil[y, x] = max(sil[y, x], k)
                    else:
                        sil[Y, X] = max(sil[Y, X], k)
                    continue
                c = N[y, x, 0] * N[Y, X, 0] + N[y, x, 1] * N[Y, X, 1] + N[y, x, 2] * N[Y, X, 2]
                if c > ang:
                    continue
                s = (N[Y, X, 0] - N[y, x, 0]) * v[0] + (N[Y, X, 1] - N[y, x, 1]) * v[1] + (N[Y, X, 2] - N[y, x, 2]) * v[2]
                k = min(1., (ang - c) / .5 + .3)
                up = N[y, x, 2] - N[y, x, 0] * .3 >= N[Y, X, 2] - N[Y, X, 0] * .3
                if s > 0:
                    j, i = (y, x) if up else (Y, X)
                    cvx[j, i] = max(cvx[j, i], k)
                else:
                    j, i = (Y, X) if up else (y, x)
                    ccv[j, i] = max(ccv[j, i], k)
    return cvx, sil, ccv


def ridge(N, obj, sig=1.0, thr=.10):
    """布褶的脊：朝向往两边张开得最快的地方"""
    def dif(a, ax):
        op, oq = np.roll(obj, -1, ax) == obj, np.roll(obj, 1, ax) == obj
        return np.where(op, np.roll(a, -1, ax) - a, 0) * .5 + np.where(oq, a - np.roll(a, 1, ax), 0) * .5
    gx, gz = dif(N[..., 0], 1), -dif(N[..., 2], 0)
    k = B(gx + gz, sig)
    hor = np.abs(B(gx, sig)) >= np.abs(B(gz, sig))
    l, r, u, d = np.roll(k, 1, 1), np.roll(k, -1, 1), np.roll(k, 1, 0), np.roll(k, -1, 0)
    m = np.where(hor, (k >= l) & (k > r), (k >= u) & (k > d)) & (k > thr)
    return np.where(m, np.clip((k - thr) / .25 + .3, 0, 1), 0).astype(np.float32)


def dirs(N, px, ph, z):
    """形体的两个方向在画面上的角度：lat 绕着横走，mer 顺着往下垂。px、ph 是这点离镜头正前方偏多少（米）"""
    n = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-6)
    t1 = np.stack([-n[..., 1], n[..., 0], np.zeros_like(n[..., 0])], -1)
    l = np.linalg.norm(t1, axis=-1, keepdims=True)
    t1 = np.where(l < .25, np.array([1., 0, 0]), t1 / np.maximum(l, 1e-6))
    t2 = np.cross(n, t1)
    im = lambda t: np.arctan2(-(t[..., 2] - ph / z * t[..., 1]), t[..., 0] - px / z * t[..., 1]).astype(np.float32)
    return im(t1), im(t2)


# ---------------------------------------------------------------- 收笔画，放回三维
class Book:
    """一笔一笔收进来。每点：在哪、那块面朝哪、笔往哪走、种类、走了多远、半宽、随机数、颜色浓淡（、骨头）。"""

    def __init__(s, extra=()):
        s.q, s.extra = {}, extra

    def add(s, name, P, N, off, w, col, al, kind, seed, more=None):
        """P 三维折点（Godot 坐标），off 分段；w 半宽（1080p 像素）；col 线性颜色；al 浓淡"""
        n, c = len(off) - 1, len(P)
        if n < 1:
            return
        br = lambda a, k=None: np.broadcast_to(np.asarray(a, np.float32), (c,) if k is None else (c, k))
        l = np.diff(off)
        D = np.empty_like(P)
        D[1:-1] = P[2:] - P[:-2]
        a, b = off[:-1], off[1:] - 1
        D[a], D[b] = P[a + 1] - P[a], P[b] - P[b - 1]
        g = np.linalg.norm(D, axis=1, keepdims=True)
        D = D / np.maximum(g, 1e-9)
        rnd = np.repeat(np.random.default_rng(seed).uniform(0, 1, n), l)
        s.q.setdefault(name, []).append((P, N, D, np.c_[br(kind), s.run, br(w), rnd].astype("f4"), np.c_[enc(np.clip(br(col, 3), 0, 4)), br(al)].astype("f4"), off, more))

    def save(s, path):
        blob, out, tot = bytearray(), [], [0, 0]

        def put(a, t):
            a = np.ascontiguousarray(a, dtype=t).tobytes()
            blob.extend(a)
            return [len(blob) - len(a), len(a)]
        for name, g in s.q.items():
            off, k = [np.zeros(1, int)], 0
            for q in g:
                off.append(q[5][1:] + k)
                k += len(q[0])
            off = np.concatenate(off)
            cat = lambda i: np.concatenate([q[i] for q in g])
            e = dict(name=name, pos=put(cat(0), "<f4"), nor=put(cat(1), "<f4"), dir=put(cat(2), "<f4"), a=put(cat(3), "<f4"), col=put(cat(4), "<f4"), off=put(off, "<i4"))
            if g[0][6] is not None:
                e["bone"], e["weight"] = put(np.concatenate([q[6][0] for q in g]), "<i4"), put(np.concatenate([q[6][1] for q in g]), "<f4")
            out.append(e)
            tot[0] += len(off) - 1
            tot[1] += k
        import json
        open(path + ".bin", "wb").write(blob)
        json.dump(out, open(path + ".json", "w"), ensure_ascii=False)
        print(os.path.basename(path), "笔", tot[0], "折点", tot[1], "三角面", 2 * (tot[1] - tot[0]))


def thin(L, mid=9.0, err=.35):
    """一条线用不着一个像素一个点：两头密（收笔要变细）、中间稀，弯的地方多留。返回留下的点和新的分段"""
    e, i = L.ends()
    keep = (i == 0) | (e == 0) | np.isin(e, (2, 5, 9)) | ((i % int(mid) == 0) & (e > 9))
    off = np.concatenate([[0], np.cumsum(np.add.reduceat(keep, L.off[:-1]))]) if L.n else np.zeros(1, int)
    return np.nonzero(keep)[0], off
