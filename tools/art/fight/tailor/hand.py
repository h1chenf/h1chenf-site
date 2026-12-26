"""画裁缝戏台用的手：炭笔怎么落、一笔怎么顺着布走。底下用的还是上一层的 chalk.py 和街那边的几样小工具。"""
import os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import numpy as np, cv2, cam, layers
from numba import njit, prange
sys.path.append(os.path.join(HERE, '..', '..', 'street', 'looks')); from common import W, H, ss, mix, rgb, blur, noise, per, lift, strokes, keep, flat, draw, bend, save, border, away, say
from chalk import lay
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); gl = lambda x, y, a, b: np.exp(-(((xx - x) / a) ** 2 + ((yy - y) / b) ** 2)); CREAM, INK = rgb('ebe3d2'), rgb('0c0b0c'); ONE = np.ones(3, np.float32)
paper = keep('纸', lambda: flat(.12 * np.sin(2 * np.pi * (yy + 2.2 * noise(150, 11) + 1.2 * noise(16, 12)) / 6.4) + .85 * noise(2.9, 13) + .75 * noise(1.9, 14) + .42 * noise(6.5, 16) + .32 * noise(46, 15, 2)))          # 纸的毛面：0 最高、最先蹭上粉
smooth = np.full((H, W), .5, np.float32)          # 用手抹开的时候不管纸的毛面


def chalk(a, S, **q):
    """在灰图 a 上画一批笔触。S：每笔 (x0, y0, x1, y1[, 弯多少])；v：多亮；on：纸面。"""
    S = np.atleast_2d(np.asarray(S, np.float32))
    if not len(S): return a
    if S.shape[1] > 4: q.setdefault('bend', S[:, 4])
    v = np.broadcast_to(np.asarray(q.pop('v', 1.0), np.float32), len(S)); on = q.pop('on', paper); mask = q.pop('mask', None); b = np.repeat(a[..., None], 3, -1); lay(b, on, mask, x0=S[:, 0], y0=S[:, 1], x1=S[:, 2], y1=S[:, 3], col=v[:, None] * ONE, **q); return b[..., 0]
def mid(x, y, l, a): return np.c_[x - np.cos(a) * l / 2, y - np.sin(a) * l / 2, x + np.cos(a) * l / 2, y + np.sin(a) * l / 2]          # 中间在哪、多长、朝哪边 → 两头
def cut(P, long, gap, g, loose=0.0):
    """一条折线剪成一笔一笔，长短不齐，中间断开。返回 (每笔两头, 每笔在整条的几成处)。"""
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; S, U, a = [], [], g.uniform(-long, 0)
    while a < s[-1]:
        b = a + long * g.uniform(.5, 1.6); q = np.clip([a, b], 0, s[-1])
        if q[1] - q[0] > 6: S.append(np.r_[[np.interp(q[0], s, P[:, i]) for i in (0, 1)], [np.interp(q[1], s, P[:, i]) for i in (0, 1)]] + g.normal(0, loose, 4)); U.append(q.mean() / s[-1])
        a = b + gap * g.exponential()
    return np.array(S).reshape(-1, 4), np.array(U)


@njit(parallel=True, fastmath=True)
def _trace(D, I, X, Y, L, step):
    n = len(X); h, w = I.shape; o = np.empty((n, 6), np.float32)
    for i in prange(n):
        e = np.zeros((2, 2), np.float32); far = np.zeros(2, np.float32); k = I[int(Y[i]), int(X[i])]
        for s in range(2):
            x, y = X[i], Y[i]; dx, dy = D[int(y), int(x), 0], D[int(y), int(x), 1]
            if s: dx, dy = -dx, -dy
            l = 0.0
            while l < L[i] / 2:
                u, v = x + dx * step, y + dy * step
                if u < 0 or v < 0 or u >= w or v >= h or I[int(v), int(u)] != k: break
                a, b = D[int(v), int(u), 0], D[int(v), int(u), 1]; c = a * dx + b * dy
                if abs(c) < .75: break
                if c < 0: a, b = -a, -b
                dx = .7 * dx + .3 * a; dy = .7 * dy + .3 * b; r = np.sqrt(dx * dx + dy * dy); dx /= r; dy /= r; x, y = u, v; l += step
            e[s, 0], e[s, 1], far[s] = x, y, l
        ex, ey = e[1, 0] - e[0, 0], e[1, 1] - e[0, 1]; r = max(np.sqrt(ex * ex + ey * ey), 1e-3); o[i, 0], o[i, 1], o[i, 2], o[i, 3] = e[0, 0], e[0, 1], e[1, 0], e[1, 1]; t = far[0] / max(far[0] + far[1], 1e-3); q = 4 * t * (1 - t); off = -(X[i] - e[0, 0]) * ey / r + (Y[i] - e[0, 1]) * ex / r; o[i, 4] = off / q if q > .3 else 0.0; o[i, 5] = far[0] + far[1]
    return o
def along(D, ids, w, k, long, g, least=8.0):
    """顺着 D 落 k 笔：w 是每个像素多想要一笔（整幅的数，不想要就 0），long：多长（一个数，或者 (短, 长)）。一笔只在一块东西里头走。
    返回 (每笔的两头和弯多少, 每笔当中那一点 (横, 竖))。"""
    s = 4; p = w[::s, ::s].astype(np.float64).ravel(); t = p.sum()
    if t <= 0: return np.zeros((0, 5), np.float32), np.zeros((0, 2), int)
    i = g.choice(p.size, k, p=p / t); y, x = (i // w[::s, ::s].shape[1]) * s + g.integers(0, s, k), (i % w[::s, ::s].shape[1]) * s + g.integers(0, s, k); y, x = np.minimum(y, H - 1), np.minimum(x, W - 1); l = np.broadcast_to(g.uniform(*long, k) if np.ndim(long) else float(long), k).astype(np.float32); o = _trace(D, ids, x.astype(np.float32), y.astype(np.float32), l, 2.0); m = o[:, 5] > least; return o[m, :5], np.c_[x, y][m]
