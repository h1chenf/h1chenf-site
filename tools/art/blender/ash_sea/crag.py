"""石头类的件，用距离场切出来再变成网格：烧结的焦渣、灰山脚下的半座门。"""
import functools, os, sys, numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tailor_stage'))
import plan as p
import kit as k
from kit import M, ss
from skin import noise


def mc(f, lo, hi, h, keep=None):
    """把距离场 f(P)（里头是负的）变成网格。lo、hi 是盒子的两角，h 是一格多大，keep 留几成面。"""
    from skimage.measure import marching_cubes
    lo = np.array(lo, float); n = np.ceil((np.array(hi, float) - lo) / h).astype(int) + 1; P = np.stack(np.meshgrid(*[lo[i] + h * np.arange(n[i]) for i in range(3)], indexing='ij'), -1); d = np.pad(f(P).astype(np.float32), 1, constant_values=h)
    V, F, _, _ = marching_cubes(d, 0.0, spacing=(h,) * 3, gradient_direction='ascent'); g = M().add(V + lo - h, F); return k.simplify(g, keep) if keep else g


# ---------- 焦渣 ----------
@functools.lru_cache(None)
def crag(seed, h=.035, faces=5000, tall=1.0, parts=7):
    """一块烧结的焦渣：几块尖的多面体咬在一起，断面是平的，边上崩掉些小角。半径约 1，底在 −.25，顶约在 tall。"""
    q = p.rng(seed); S = []
    for i in range(parts):
        a, R = q.uniform(0, 6.3), 0 if i == 0 else q.uniform(.28, .72); c = np.array([R * np.cos(a), R * np.sin(a) * .8, 0]); hh = tall * (1 if i == 0 else q.uniform(.22, .80) * (1 - .4 * R)); w = q.uniform(.40, .58) if i == 0 else q.uniform(.20, .40); n = q.integers(5, 8); az = (np.arange(n) + q.uniform(-.3, .3, n)) / n * 2 * np.pi + a; e = np.arctan(q.uniform(.15, 1.05, n) * w / hh); N = np.stack([np.cos(az) * np.cos(e), np.sin(az) * np.cos(e), np.sin(e)], 1); o = w * q.uniform(.8, 1.1, n) * np.cos(e)
        for _ in range(2): b, t = q.uniform(0, 6.3), np.radians(q.uniform(18, 58)); m = np.array([np.cos(b) * np.sin(t), np.sin(b) * np.sin(t), np.cos(t)]); N = np.vstack([N, m]); o = np.r_[o, m[2] * hh * q.uniform(.82, 1.0)]
        S.append((N, o + N @ c))
    def f(P):
        W = P + .07 * np.stack([noise(P, 1.9, seed + j, 2) for j in range(3)], -1); d = np.min([np.max(W @ N.T - o, axis=-1) for N, o in S], axis=0); chip = np.abs(noise(P, 3.1, seed + 5, 3)); return d + .05 * noise(P, 2.0, seed + 6, 2) + .05 * ss(.08, 0, chip) - .06 * (1 - 2.6 * np.abs(noise(P, 2.1, seed + 7, 2))) + .03          # 减去几道尖脊；再细的坑洼交给材质
    g = mc(f, (-1.25, -1.2, -.25), (1.25, 1.2, tall * 1.1), h); n = sum(map(len, g.T)); return k.simplify(g, min(1, faces / n)) if n > faces else g
def big(i): return crag(900 + i % 7, .034, 2600, (.95, 1.35, .75, 1.1, .85, 1.5, .65)[i % 7])
def bit(i, small=False): return crag(930 + i % 14, .115, 34 if small else 72, (.7, 1.0, .55, .85)[i % 4], 4)


# ---------- 半座门 ----------
def gate(at, u):
    """灰山脚下剩的半座城门：一个完整的门洞，门洞是火苗形；上头一层层收上去，顶上的石灯座断了。左边那段墙塌成一级一级。at 是左下角，u 是图上一个像素合几米；里头的数都是像素。"""
    R = lambda x, z, x0, x1, z0, z1: np.maximum(np.abs(x - (x0 + x1) / 2) - (x1 - x0) / 2, np.abs(z - (z0 + z1) / 2) - (z1 - z0) / 2)
    def f(P):
        s = P + .10 * np.stack([noise(P, .8, 40 + j, 3) for j in range(3)], -1); x, y, z = s[..., 0] / u, s[..., 1], s[..., 2] / u; D = lambda q, e: np.maximum(q * u, np.abs(y) - e); d = D(R(x, z, 28, 68, -9, 45), 1.30)                    # 门身
        for a, b, z0, z1, e in ((26, 70, 0, 3.2, 1.50), (26, 70, 44, 46, 1.48), (24, 72, 46, 49, 1.66), (31, 65, 49, 55.5, 1.20), (29.5, 66.5, 55.5, 57.5, 1.36), (36, 60, 57.5, 62, .95), (34.5, 61.5, 62, 63.6, 1.08), (41, 55, 63.6, 68, .66), (39.5, 56.5, 68, 69.4, .80), (43.5, 52.5, 69.4, 75, .42)): d = np.minimum(d, D(R(x, z, a, b, z0, z1), e))
        for a in (28.5, 67.5): d = np.minimum(d, D(R(x, z, a - 2.6, a + 2.6, -9, 45), 1.46))                              # 两边的壁柱
        w = lambda r, zt: np.maximum(np.abs(x - 48) - r * np.where(z > 17, np.clip(1 - (z - 17) / (zt - 17), 0, 1) ** .62, 1), z - zt); ring = np.maximum(w(15.0, 42.5), -w(11.0, 37.5)); d = np.minimum(d, np.maximum(np.maximum(ring, -z) * u, np.abs(y) - 1.42)); d = np.maximum(d, -np.maximum(w(11.0, 37.5) * u, y - .75))          # 门洞和一圈凸起来的边
        top = np.interp(x, [-20, -2, 5, 5.01, 12, 12.01, 19, 19.01, 30], [2, 7, 9, 17, 19, 27, 29, 36, 37]) + 1.6 * noise(P, 1.1, 47, 2); d = np.minimum(d, np.maximum(np.maximum(R(x, z, -16, 30, -9, 60), z - top) * u, np.abs(y + .15) - 1.0))          # 左边塌剩的墙
        brk = 66 + 5 * noise(P, .9, 48, 3) + .55 * (52 - x); d = np.maximum(d, (z - brk) * u * .8)                                                                              # 顶上斜着断掉
        for zz in (11.5, 23, 34.5): d = np.maximum(d, -np.maximum(np.abs(z - zz) * u - .034, 1.36 - np.abs(y) - .10 * (np.abs(x - 48) > 17)))          # 三道石缝
        return d + .035 * noise(P, 1.7, 44, 4) + .05 * ss(.10, 0, np.abs(noise(P, 1.3, 45, 3)))
    g = mc(f, (-17 * u, -1.8, -9 * u), (74 * u, 1.8, 77 * u), .045); n = sum(map(len, g.T)); g = k.simplify(g, min(1, 40000 / n)); V = np.vstack(g.V); dark = (np.abs(V[:, 0] / u - 48) < 12.5) & (V[:, 2] / u < 39) & (V[:, 1] > -1.12); g.C = [np.where(dark, .30, 1.0)]; g.V = [V + at]; return g


if __name__ == '__main__':
    import time
    t = time.time(); g = [big(i) for i in range(7)]; print('焦渣', [sum(map(len, a.T)) for a in g], round(time.time() - t, 1), 's'); t = time.time(); g = [bit(i) for i in range(14)]; print('碎的', [sum(map(len, a.T)) for a in g], round(time.time() - t, 1), 's'); t = time.time(); g = gate(np.zeros(3), .068); print('门', sum(map(len, g.T)), round(time.time() - t, 1), 's')
