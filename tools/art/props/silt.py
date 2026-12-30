"""船陷着的那片泥：先有一张高低的函数，再挑点铺成三角——平的地方点稀，水边上、小坎上点密，轮廓才圆得起来。
外沿是水退一点停一停留下来的：斜坡切成一级一级两三厘米高的小坎，每一级跟着坡上的坑洼拐弯，不会一圈一圈平行。"""
import numpy as np


def _noise(rng, wave, n=3):
    """几层平滑的起伏，wave 是最大一层多宽（米）"""
    q = []
    for i in range(n):
        w = wave * 0.5 ** i
        for _ in range(5):
            a = rng.uniform(0, 2 * np.pi); f = 2 * np.pi / (w * rng.uniform(0.8, 1.35))
            q.append((np.cos(a) * f, np.sin(a) * f, rng.uniform(0, 2 * np.pi), 0.55 ** i))
    s = np.sqrt(sum(a * a for *_, a in q) / 2)
    return lambda x, z: sum(a * np.sin(fx * x + fz * z + p) for fx, fz, p, a in q) / s


def clods(seed, sizes=((0.120, 0.017), (0.054, 0.0085), (0.027, 0.0042)), gravel=0.10):
    """塌下来的土不是一张布：大坨、小坨、碎粒三层，坨跟坨当中有缝；再撒几颗豆子大的石子。返回一个加在高低上的函数"""
    def rnd(i, j, k):
        h = (i.astype(np.int64) * 73856093 ^ j.astype(np.int64) * 19349663 ^ (k * 83492791 + seed * 7919)) & 0x7fffffff
        h = (h ^ (h >> 13)) * 1274126177 & 0x7fffffff
        return ((h ^ (h >> 16)) & 0xffff) / 65535.0

    def near(X, Z, k):
        """最近的、第二近的坨心有多远，最近那坨是哪一坨"""
        i, j = np.floor(X), np.floor(Z)
        f1, f2, who = np.full(X.shape, 9.0), np.full(X.shape, 9.0), np.zeros(X.shape)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                a, b = i + di, j + dj
                d = np.hypot(a + 0.15 + 0.7 * rnd(a, b, k) - X, b + 0.15 + 0.7 * rnd(a, b, k + 1) - Z)
                new = d < f1
                f2 = np.where(new, f1, np.minimum(f2, d)); who = np.where(new, rnd(a, b, k + 2), who); f1 = np.where(new, d, f1)
        return f1, f2, who

    def f(x, z):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        shape = x.shape; x, z = np.atleast_1d(x), np.atleast_1d(z)
        out = np.zeros(x.shape)
        for n, (s, a) in enumerate(sizes):
            w = 0.22 * np.sin(x / s * 2.3 + z / s * 1.1 + n), 0.22 * np.sin(z / s * 2.7 - x / s * 1.4 + 2 * n)      # 别长成蜂窝
            f1, f2, who = near(x / s + w[0], z / s + w[1], n * 5 + 1)
            crack = np.clip((f2 - f1) / 0.22, 0, 1)
            out += a * ((0.25 + 0.95 * who) * (0.45 + 0.55 * crack * (2 - crack)) + 0.35 * (0.5 - f1 * f1) - 0.35)
        if gravel > 0:
            f1, _, who = near(x / 0.050, z / 0.050, 41)
            r = 0.16 + 0.20 * rnd(np.floor(who * 65535), np.zeros(x.shape), 43)
            out += (who < gravel) * 0.013 * np.sqrt(np.clip(1 - (f1 / r) ** 2, 0, 1))
        return out.reshape(shape)
    return f


def bank(seed, body, far, step=0.019, drop=0.20, rough=0.013, soft=0.16):
    """外沿的泥：body(x, z) 是里头的高低；far(x, z) 从 0（里头）到 1（最外）；出来一个高低函数，外沿一级一级下到水里"""
    rng = np.random.default_rng(seed)
    n1, n2, n3 = _noise(rng, 1.5), _noise(rng, 0.42, 2), _noise(rng, 3.0, 2)

    def H(x, z):
        x, z = np.asarray(x, float), np.asarray(z, float)
        t = np.clip(far(x, z) + 0.055 * n1(x, z), 0, 1.3)
        y = body(x, z) * (1 - 0.6 * np.clip(t, 0, 1)) - drop * t ** 0.95 + rough * (0.75 * n1(x, z) + 0.45 * n2(x, z)) * np.clip(t * 3, 0.25, 1)
        w = y / step + 0.55 * n3(x, z)                                # 切成小坎：坎面陡，坎顶平
        f = w - np.floor(w)
        k = (np.floor(w) + np.clip((f - 0.5) / soft + 0.5, 0, 1) ** 2 * (3 - 2 * np.clip((f - 0.5) / soft + 0.5, 0, 1)) - 0.55 * n3(x, z)) * step
        on = np.clip((t - 0.04) / 0.12, 0, 1) * (0.55 + 0.45 * np.tanh(2 * n3(z, x)))      # 有的地方坎深，有的地方抹平了
        return y * (1 - on) + k * on
    return H


def lay(H, xlim, zlim, n=1300, grid=0.028, floor=-0.075, eye=1.0):
    """挑点：哪儿离现在的三角面最远就往哪儿加一点，分批加。floor 是水面，水底下看不见的不管。返回 点、三角"""
    from scipy.spatial import Delaunay
    from scipy.interpolate import LinearNDInterpolator
    nx, nz = [int((b - a) / grid) + 1 for a, b in (xlim, zlim)]
    X, Z = np.meshgrid(np.linspace(*xlim, nx), np.linspace(*zlim, nz), indexing='ij')
    Y = H(X, Z)
    low = floor - 0.055
    Yc = np.maximum(Y, low)
    w = np.where(Y < floor - 0.03, 0.15, 1.0) * np.where(np.abs(Y - floor) < 0.012, 1.8, 1.0) * (1 + 0.5 * eye * (Z - zlim[0]) / (zlim[1] - zlim[0]))
    P = np.stack([X.ravel(), Z.ravel()], 1); yy = Yc.ravel(); ww = w.ravel()
    ci, cj = np.meshgrid(np.linspace(0, nx - 1, 8).astype(int), np.linspace(0, nz - 1, 5).astype(int), indexing='ij')
    keep = set((ci * nz + cj).ravel().tolist())
    batch = max(n // 14, 40)
    while len(keep) < n:
        idx = np.array(sorted(keep))
        e = np.abs(LinearNDInterpolator(Delaunay(P[idx]), yy[idx])(P) - yy) * ww
        e = np.nan_to_num(e).reshape(nx, nz)
        b = 5                                                          # 每一小块里只挑最差的一个，免得挤成一堆
        m = e[:nx // b * b, :nz // b * b].reshape(nx // b, b, nz // b, b).transpose(0, 2, 1, 3).reshape(nx // b, nz // b, b * b)
        k, v = m.argmax(2), m.max(2)
        o = np.argsort(-v.ravel())[:min(batch, n - len(keep))]
        i, j = np.unravel_index(o, v.shape); q = k[i, j]
        new = set(((i * b + q // b) * nz + j * b + q % b).tolist()) - keep
        if not new: break
        keep |= new
    idx = np.array(sorted(keep))
    f = Delaunay(P[idx]).simplices
    f = f[(Y.ravel()[idx][f] > low + 0.004).any(1)]                       # 整个在水底下的不要
    u, inv = np.unique(f, return_inverse=True)
    g = idx[u]
    return np.stack([P[g, 0], Y.ravel()[g], P[g, 1]], 1), inv.reshape(-1, 3)
