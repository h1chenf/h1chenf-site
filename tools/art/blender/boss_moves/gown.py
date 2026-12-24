"""戏台上的十四件裙子：读网格、撑开裙摆（公式照 gown.gdshader 的 shape / place）。"""
import gzip, json, numpy as np, where
from functools import lru_cache
D = where.DATA + 'stage/'
@lru_cache(None)
def raw():
    j = json.load(open(D + 'gowns.json')); b = gzip.open(D + 'gowns.bin.gz').read(); g = lambda k, t, c: np.frombuffer(b, t, j['parts'][k][1] // np.dtype(t).itemsize, j['parts'][k][0]).reshape(-1, c)
    return j['gowns'], g('pos', '<f4', 3), g('col', 'u1', 4), g('idx', '<u4', 3)
def gown(n, at, size=1., yaw=0., flare=0., twist=.9, lag=(0, 0, 0), wave=0., seed=0., lift=0.):
    """at = 颈口在哪；返回 (点, 面, 点的颜色 0..1 线性)。lag = 裙底落后多少米。"""
    G, P, C, I = raw(); a, m, i0, k = G[n]; V = P[a:a + m].astype(float); F = I[i0:i0 + k].astype(int); F = F - (a if F.min() >= a and a else 0)
    h = -V[:, 2]; r = np.hypot(V[:, 0], V[:, 1]); t = np.arctan2(V[:, 1], V[:, 0]); u = np.clip((h - .85) / 1.75, 0, 1); e = np.maximum(h - 2.6, 0); core = np.minimum(h, 2.6)
    ph = np.sin(t * 3 + seed) * .5 + np.sin(t * 5 + seed * 2.1) * .5; op = min(1., flare * 1.3)
    R = r * (1 + .25 * flare * u) + flare * u ** 1.25 * (.78 + .13 * ph) + e * .85 * op; Z = -(core - flare * u ** 1.6 * (.62 + .10 * ph)) - e * (1 - .85 * op)
    t = t - twist * flare * u ** 1.2; Z = Z + flare * u * .05 * np.sin(t * 4 + wave * 2)
    q = np.stack([R * np.cos(t), R * np.sin(t), Z], 1) * size; c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw)); q = np.stack([q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c, q[:, 2]], 1) + np.asarray(at, float)
    uu = np.clip((h - .35) / 2.4, 0, 1.6)[:, None] ** 2; q = q + np.asarray(lag, float) * uu; q[:, 0] += .035 * uu[:, 0] * np.sin(wave + seed + q[:, 2] * 1.3)
    low = np.maximum(.02 - q[:, 2], 0); d = q[:, :2] - np.asarray(at, float)[:2]; d /= np.maximum(np.linalg.norm(d, axis=1), 1e-4)[:, None]; L = low > 0; q[L, :2] += d[L] * low[L, None] * .45; q[L, 2] = .02 + .02 * np.abs(np.sin(V[L, 0] * 19 + V[L, 1] * 13))
    col = C[a:a + m].astype(float) / 255; return q, F, np.c_[(col[:, :3] ** 2), col[:, 3]]
if __name__ == '__main__':
    from flat import view, sheet; ims = []
    for k, n in enumerate('ABCDEFGHIJKLMN'): V, F, c = gown(n, (-1.1, 0, 2.55)); V2, F2, c2 = gown(n, (1.4, 0, 2.55), flare=.9, wave=k); ims.append(view([(V, F, c[F].mean(1)[:, :3] ** .45), (V2, F2, c2[F2].mean(1)[:, :3] ** .45)], 480, 300, 90, -2.6, -.2, note=n))
    sheet(ims, 5, where.OUT + 'pose/gowns.jpg')
    import tstage as T
    a = T.crop('back', 0, 20.9, 1400, 800, 652); a.alpha_composite(T.crop('front', 0, 20.9, 1400, 800, 652)); b = T.crop('back', 0, 9, 1400, 788, 660); b.alpha_composite(T.crop('front', 0, 9, 1400, 788, 660)); k = T.crop('k', 0, 20.9, 1400, 800, 652); k.alpha_composite(T.crop('kfront', 0, 20.9, 1400, 800, 652))
    from PIL import Image; s = Image.new('RGB', (1400, 2388)); s.paste(a.convert('RGB'), (0, 0)); s.paste(b.convert('RGB'), (0, 800)); s.paste(k.convert('RGB'), (0, 1588)); s.save(where.OUT + 'pose/tstage.jpg', quality=85)
