"""照着样子补图：把一张图里空着的地方，用同一张图里已有的地方补上；给了大样就顺着大样的明暗走。
白岸往右接长的那两屏蜡地、抠掉石柱后的天，都是这么补的。"""
import ctypes as ct
import os
import subprocess

import numpy as np
from scipy import ndimage as ni

_so = None


def _lib():
    global _so
    if _so is None:
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fill.c')
        so = os.path.expanduser('~/.cache/taper_fill.so')
        os.makedirs(os.path.dirname(so), exist_ok=True)
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
            subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', so, src, '-lm'])
        _so = ct.CDLL(so)
    return _so


P = lambda a: a.ctypes.data_as(ct.c_void_p)


def seam(d, head=False, tail=False, edge=2):
    """d 是两张图叠着的那条差多少：从上到下找差得最少的一条竖缝，返回每行在第几列。head、tail：头、尾要不要收到最右边；edge：尾巴离两边至少几列。"""
    H, W = d.shape
    S, back = d[0].copy(), np.zeros((H, W), int)
    if head:
        S[:-1] += 1e6
    for y in range(1, H):
        q = np.stack([np.r_[1e9, S[:-1]], S, np.r_[S[1:], 1e9]])
        back[y] = q.argmin(0) - 1
        S = q.min(0) + d[y]
    j = np.empty(H, int)
    j[-1] = W - 1 if tail else edge + S[edge:-edge].argmin()
    for y in range(H - 1, 0, -1):
        j[y - 1] = j[y] + back[y, j[y]]
    return j


def half(a, m):
    """缩一半，m 是哪些点算数。"""
    h, w = (s // 2 * 2 for s in m.shape)
    m = m[:h, :w]
    b = (a[:h, :w] * m[..., None]).reshape(h // 2, 2, w // 2, 2, -1).sum((1, 3))
    n = m.reshape(h // 2, 2, w // 2, 2).sum((1, 3))
    return (b / np.maximum(n, 1)[..., None]).astype(np.float32), n


def fill(a, hole, ok=None, guide=None, weight=.5, span=None, r=3, levels=4, seed=0, first=None, steps=260):
    """a [H,W,3]；hole：要补的地方；ok：能当样子的地方（默认是不用补的地方）；guide [H,W] 或 [H,W,几路]：大样；weight：听大样几成（一个数，或者每路一个数）；
    span：找样子最多往上下几行（一个数，或者每行一个数）；first：一开始先垫什么颜色；steps：化缝算几遍，窄的缝少算几遍也够。"""
    a = np.asarray(a, np.float32)
    hole = hole.astype(bool)
    ok = ~hole if ok is None else ok & ~hole
    H, W = hole.shape
    span = np.broadcast_to(np.asarray(H if span is None else span), (H,)).astype(np.int32)
    g = np.zeros((H, W, 1), np.float32) if guide is None else np.asarray(guide, np.float32).reshape(H, W, -1)
    C = 3 + g.shape[-1]
    pyr = [(a, hole, ok, g, span, first)]
    for _ in range(levels - 1):
        x, m, o, q, s, f = pyr[-1]
        y, n = half(x, ~m)
        pyr.append((y, n < 2, half(o[..., None], np.ones_like(m))[0][..., 0] > .99, half(q, np.ones_like(m))[0], np.maximum(s[:len(s) // 2 * 2:2] // 2, 2), None if f is None else half(f, np.ones_like(m))[0]))
    N = None
    out = None
    for lv in range(levels - 1, -1, -1):
        x, m, o, q, s, f = pyr[lv]
        h, w = m.shape
        if out is None:
            i = ni.distance_transform_edt(m, return_distances=False, return_indices=True)
            now = x[tuple(i)] if f is None else f
            now = np.where(m[..., None], np.stack([ni.gaussian_filter(now[..., c], 2) for c in range(3)], -1), x)
        else:
            now = x.copy()
        T = np.ascontiguousarray(np.concatenate([now, q], -1), np.float32)
        box = np.ones((2 * r + 1, 2 * r + 1), bool)
        need = np.ascontiguousarray(ni.binary_dilation(m, box), np.uint8)
        good = ni.binary_erosion(o, box)
        good = np.ascontiguousarray(good, np.uint8)
        wc = np.array([1, 1, 1, *np.broadcast_to(3 * np.asarray(weight) if guide is not None else 0, C - 3)], np.float32)
        D = np.full((h, w), 1e30, np.float32)
        s = np.ascontiguousarray(s, np.int32)
        hol = np.ascontiguousarray(m, np.uint8)
        lib = _lib()
        def vote(soft):
            d = D[need > 0]
            d = d[d < 1e29]
            lib.vote(P(T.copy()), ct.c_long(w), ct.c_long(h), C, 3, r, P(need), P(hol), P(N), P(D), ct.c_float(max(float(np.median(d)) * soft, 1e-7)), P(T))
        if N is None:
            N = np.zeros((h, w, 2), np.int32)
            fresh = 1
        else:          # 上一层找到的位置放大一倍接着用
            jj, ii = np.mgrid[0:h, 0:w]
            up = N[np.minimum(jj // 2, N.shape[0] - 1), np.minimum(ii // 2, N.shape[1] - 1)]
            N = np.ascontiguousarray(up * 2 + np.stack([ii % 2, jj % 2], -1), np.int32)
            N[..., 0] = np.clip(N[..., 0], r, w - r - 1)
            N[..., 1] = np.clip(N[..., 1], r, h - r - 1)
            fresh = 0
            T[..., :3] = np.where(m[..., None], np.stack([ni.zoom(out[..., c], (h / out.shape[0], w / out.shape[1]), order=1, mode='nearest', grid_mode=True) for c in range(3)], -1), T[..., :3])
        for it in range([3, 5, 7, 12, 14, 14][min(lv, 5)]):
            lib.match(P(T), ct.c_long(w), ct.c_long(h), C, r, P(wc), P(need), P(good), P(s), P(N), P(D), 4, fresh and it == 0, seed + it * 17 + lv)
            vote(.5 if it < 2 and lv else .12)
        out = T[..., :3].copy()
    return melt(a, out, hole, N, steps=steps)


def melt(a, v, hole, N, keep=.004, steps=260):
    """拼缝化开：只照搬样子里相邻两点的差，再跟四周和投票的颜色对上（解一遍泊松方程）。"""
    H, W = hole.shape
    jj, ii = np.mgrid[0:H, 0:W]
    sx, sy = np.where(hole, N[..., 0], ii), np.where(hole, N[..., 1], jj)
    def step(dy, dx):          # 相邻两点差多少：两头哪头要补，就照哪头搬来的地方算
        y1, x1 = np.minimum(jj + dy, H - 1), np.minimum(ii + dx, W - 1)
        far = ~hole & hole[y1, x1]
        ay, ax = np.where(far, sy[y1, x1] - dy, sy), np.where(far, sx[y1, x1] - dx, sx)
        ay, ax = np.clip(ay, 0, H - 1 - dy), np.clip(ax, 0, W - 1 - dx)
        return a[ay + dy, ax + dx] - a[ay, ax]
    gx, gy = step(0, 1), step(1, 0)
    gx[:, -1] = gy[-1] = 0
    mx = (hole | np.roll(hole, -1, 1))[..., None].astype(np.float32)          # 两头至少一头要补的差才算
    my = (hole | np.roll(hole, -1, 0))[..., None].astype(np.float32)
    mx[:, -1] = my[-1] = 0
    h = hole[..., None].astype(np.float32)
    def div(p, q):
        d = -(p * mx) - (q * my)
        d[:, 1:] += (p * mx)[:, :-1]
        d[1:] += (q * my)[:-1]
        return d
    def lap(u):
        p, q = np.zeros_like(u), np.zeros_like(u)
        p[:, :-1] = u[:, 1:] - u[:, :-1]
        q[:-1] = u[1:] - u[:-1]
        return div(p, q)
    u = np.where(hole[..., None], v, a).astype(np.float32)
    b = (div(gx, gy) + keep * v) * h
    f = lambda z: (lap(z) + keep * z) * h
    r = b - f(u)
    p, rr = r.copy(), (r * r).sum((0, 1))
    for _ in range(steps):
        q = f(p)
        al = rr / np.maximum((p * q).sum((0, 1)), 1e-20)
        u += al * p
        r -= al * q
        n = (r * r).sum((0, 1))
        p = r + n / np.maximum(rr, 1e-20) * p
        rr = n
    return u
