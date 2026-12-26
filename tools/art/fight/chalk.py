"""一笔一笔的炭笔、粉笔、色粉：每一笔是一条带弯的带子，压得重的地方盖满，轻的地方只蹭到纸的尖上，所以边和两头是毛的。
笔触先后有序，后画的盖在先画的上面。"""
import numpy as np, cv2
from numba import njit, prange
FIELDS = ('x0', 'y0', 'x1', 'y1', 'bend', 'wide', 'press', 'soft', 'alpha', 'head', 'tail', 'streak', 'cell', 'seed', 'r', 'g', 'b')
_G = np.random.default_rng(5).standard_normal((257, 1025)).astype(np.float32); _G = cv2.GaussianBlur(_G, (0, 0), sigmaX=2.0, sigmaY=.75); _G = (_G / _G.std()).astype(np.float32)          # 一笔里头顺着走的丝


@njit(parallel=True, fastmath=True)
def _lay(img, S, paper, tex, mask):
    h, w = paper.shape; nb = 24; nv, nu = tex.shape[0] - 1, tex.shape[1] - 1
    for b in prange(nb):
        ya, yb = h * b // nb, h * (b + 1) // nb
        for i in range(S.shape[0]):
            x0, y0, x1, y1, bend, wide, press, soft, alpha, head, tail, streak, cell, seed, r, g, bl = S[i]; ex, ey = x1 - x0, y1 - y0; L = np.sqrt(ex * ex + ey * ey)
            if L < 1: continue
            ex /= L; ey /= L; pad = wide + abs(bend) + 2; top, bot = max(int(min(y0, y1) - pad), ya), min(int(max(y0, y1) + pad) + 1, yb); lef, rig = max(int(min(x0, x1) - pad), 0), min(int(max(x0, x1) + pad) + 1, w); sv, su = (seed * 37.7) % nv, (seed * 91.3) % nu
            for y in range(top, bot):
                for x in range(lef, rig):
                    if mask[y, x] == 0: continue
                    dx, dy = x + .5 - x0, y + .5 - y0; u = (dx * ex + dy * ey) / L
                    if u <= 0 or u >= 1: continue
                    v = -dx * ey + dy * ex - 4 * bend * u * (1 - u); t = min(1.0, u / head if head > 0 else 1.0) * min(1.0, (1 - u) / tail if tail > 0 else 1.0); ww = wide * (.25 + .75 * t ** .5); q = abs(v) / ww
                    if q >= 1: continue
                    a, c = v / cell + sv, u * L / (cell * 26) + su; a -= np.floor(a / nv) * nv; c -= np.floor(c / nu) * nu; ia, ic = int(a), int(c); fa, fc = a - ia, c - ic; ia %= nv; ic %= nu; n = (tex[ia, ic] * (1 - fa) + tex[ia + 1, ic] * fa) * (1 - fc) + (tex[ia, ic + 1] * (1 - fa) + tex[ia + 1, ic + 1] * fa) * fc
                    p = press * (1 - q ** 3) * t ** .6 + streak * n * (1 - .5 * press); k = (p - paper[y, x] + soft) / (2 * soft)
                    if k <= 0: continue
                    k = 1.0 if k >= 1 else k * k * (3 - 2 * k); k *= alpha * mask[y, x]; img[y, x, 0] += (r - img[y, x, 0]) * k; img[y, x, 1] += (g - img[y, x, 1]) * k; img[y, x, 2] += (bl - img[y, x, 2]) * k


def lay(img, paper, mask=None, **q):
    """一口气画一批。q：FIELDS 里的名字 → 数或者一串数；col 是颜色（线性）。img 直接改。"""
    q = {**dict(bend=0, wide=20, press=.8, soft=.15, alpha=1, head=.15, tail=.25, streak=.18, cell=3.0, seed=0), **q}; col = np.asarray(q.pop('col'), np.float32); n = max(len(np.atleast_1d(v)) for v in (*q.values(), col[..., 0])); q.update(r=col[..., 0], g=col[..., 1], b=col[..., 2])
    if np.ndim(q['seed']) == 0: q['seed'] = np.arange(n) * 1.618 + q['seed']
    S = np.stack([np.broadcast_to(np.asarray(q[f], np.float32), n) for f in FIELDS], 1).astype(np.float32); _lay(img, S, paper, _G, np.ones(paper.shape, np.float32) if mask is None else mask.astype(np.float32)); return img
