"""篷塌到一边的船：后半截的竹席篷还弯弯地立着，前半截这边的绳子断了，连架子带席子一路拧着翻到那边水里去。"""
from mats import *

SIZE = 2048
TWIST = dict(x0=-1.95, x1=1.80)


def vault(h, W=0.70, H=0.80):
    """篷的样子。at(x, 走到几成, 往外多少, down)：down = 0 是还立着的后半截；1 是塌了的前半截，越往船头翻得越过去、坐得越低"""
    f, A = arch(W, H, 2.15)
    ts = np.linspace(0, 1, 801); ln = h.side(ts, 1.0)
    def at(x, s, out=0.0, down=0, roll=0.0):
        x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float))
        u = np.clip((x + 1.25) / 1.55, 0, 1) * down; u = u * u * (3 - 2 * u)
        ph = np.radians(57.0 * u + roll)
        gy, gz = np.interp(x, ln[:, 0], ln[:, 1]), np.interp(x, ln[:, 0], ln[:, 2])
        y, z = f(s); e = 1e-3; y2, z2 = f(s + e); y1, z1 = f(s - e); ty, tz = y2 - y1, z2 - z1; l = np.hypot(ty, tz)
        y, z = y - tz / l * out, z + ty / l * out
        k = (gz + 0.01) / W; dz = (z + W) * k                                                            # 船越往头上越窄；那边脚是转轴
        Y, Z = y * np.cos(ph) + dz * np.sin(ph), dz * np.cos(ph) - y * np.sin(ph)
        lean = np.sin(np.pi * np.clip(s, 0, 1))
        return np.stack([x + (0.16 * u - 0.05 * (1 - down)) * lean, gy - 0.03 - down * (0.30 + 0.42 * u ** 1.1) + Y, -W * k - down * (0.12 + 0.26 * u) + Z], -1)
    return at, A


def build(draft=False):
    k = Kit('zc_boat_slump', 31)
    k.moss = 0.6; k.thrift = 1.2; k.deep = -0.45
    rng = k.rng
    h = Hull([(-2.62, 0.14, 0.40), (-1.9, 0.015, 0.52), (-0.1, 0.0, 0.58), (1.7, 0.02, 0.50), (2.72, 0.20, 0.30)],
             [(-3.15, 0.60, 0.46), (-1.9, 0.50, 0.64), (-0.1, 0.47, 0.70), (1.7, 0.53, 0.61), (3.30, 0.82, 0.31)], thick=0.030)
    one, zero = (lambda t: 1.0), (lambda t: 0.0)
    g1, g2 = (lambda t: 0.35 + 0.03 * np.sin(t * 5 + 2)), (lambda t: 0.69 - 0.03 * np.sin(t * 4))
    for z in (1, -1):
        for a, b in ((zero, g1), (g1, g2), (g2, one)):
            h.strake(k, a, b, z, lift=rng.uniform(0, 0.004), flags=3, putty=0.7, oil=0.4)
        h.rail(k, z, r=0.050, past=(0.10, 0.12), oil=0.3, crack=2.0, round=0.009, chip=0.014)
    for i in range(4):
        t = np.linspace(0, 1, 60); q = h.side(t, 0.0); w0, w1 = -1 + i / 2, -1 + (i + 1) / 2
        k.board(np.stack([q[:, 0], q[:, 1] + 0.015, q[:, 2] * (w0 + w1) / 2], 1), [0, -1, 0], (q[:, 2] / 4 + 0.002, q[:, 2] / 4 + 0.002), 0.03, oil=0.3, dens=0.45, crack=0.5)
    for end_, t in ((1, 1.0), (-1, 0.0)):
        lo, hi = h.side(t, 0.0), h.side(t, 1.0)
        for i in range(3):
            c0, c1 = lo + (hi - lo) * i / 3, lo + (hi - lo) * (i + 1) / 3
            m, half = (c0 + c1) / 2, np.linalg.norm((c1 - c0)[:2]) / 2; up = unit(np.array([*(c1 - c0)[:2], 0])); face = np.array([up[1], -up[0], 0]) * end_; m = m - face * 0.012
            k.board([[m[0], m[1], -m[2]], [m[0], m[1], m[2]]], face, half + 0.002, 0.03, flags=3, putty=0.6)
    h.deck(k, 1.95, 3.24, 8, thick=0.028, up=0.018, crack=1.8, chip=0.012, round=0.007)
    h.deck(k, -3.12, -2.05, 6, thick=0.028, up=0.016, crack=1.7, chip=0.012, round=0.007)
    for x in (-2.05, 1.95):
        h.cross(k, x, 0.30, 0.17, 0.03, [1.0, 0, 0], oil=0.7, dens=0.6)
    P, A = vault(h)
    def hoop(x, down, s0=-0.03, s1=1.03, ends=None, roll=0.0, lie=0.0, **kw):
        s = np.linspace(s0, s1, 26); xx = x + lie * s
        kw = dict(dict(tone=1.0, dens=0.8), **kw)
        return k.half(P(xx, s, -0.022, down, roll), P(xx, s, -0.2, down, roll) - P(xx, s, 0.0, down, roll), 0.021, 0.004, ends=ends or (rot(0.01, 0.02, bev=0.006), rot(0.01, 0.02, bev=0.006)), **kw)
    X0, X1 = [-1.93, -1.36, -0.76], [-0.42, 0.12, 0.70, 1.26, 1.80]
    for x in X0: hoop(x, 0)
    for x, s0, e, lie in zip(X1, (0.02, -0.02, 0.14, -0.03, 0.20), (1, 0, 1, 0, 1), (0.0, 0.03, -0.02, 0.05, 0.0)):
        hoop(x, 1, s0, ends=(snap(0.10, 0.012), rot(0.01, 0.02)) if e else None, lie=lie)
    def sheet(x0, x1, off, seed, down, roll=0.0, holes=(), ends=(0.03, 0.03), feet=(0.05, 0.05), **kw):
        w2, xx = noise2(seed + 60), np.array(X1 if down else X0)
        def S(a, l):
            a, l = np.broadcast_arrays(np.asarray(a, float), np.asarray(l, float)); x = x0 + l; s = a / A
            j = np.clip(np.searchsorted(xx, x) - 1, 0, len(xx) - 2); f = np.clip((x - xx[j]) / (xx[j + 1] - xx[j]), 0, 1)
            sag = -0.042 * np.sin(np.pi * f) ** 2 * np.sin(np.pi * np.clip(s, 0, 1)) ** 0.8 + 0.010 * w2(a * 3.0, l * 3.5)
            return P(x, s, off + sag, down, roll)
        return mat(k, S, A, x1 - x0, holes=holes, ends=ends, feet=feet, seed=seed, flags=3, **kw)
    sheet(-2.02, -0.66, 0.010, 1, 0, holes=[(0.66, 0.92, 0.16, 0.20)], ends=(0.05, 0.03))
    sheet(-0.50, 0.76, 0.020, 2, 1, holes=[(1.10, 0.74, 0.20, 0.22), (0.62, 0.30, 0.16, 0.14)], ends=(0.12, 0.04), feet=([(0, 0.05), (0.35, 0.08), (0.8, 0.22), (1, 0.36)], 0.05))
    sheet(0.50, 1.90, 0.010, 3, 1, roll=2.0, holes=[(1.02, 0.72, 0.22, 0.26), (1.50, 0.45, 0.16, 0.16), (0.95, 1.28, 0.26, 0.20)], ends=(0.03, 0.10), feet=([(0, 0.20), (0.35, 0.42), (0.7, 0.52), (1, 0.75)], 0.05))
    return k, h, P


def make():
    k, h, P = build()
    k.pose(yaw=42, pitch=1.6, roll=-3.0, shift=(0, -0.24, 0))
    k.water(0.0, scum=0.85, slime=1.0, wob=0.010, tide=0.04, stain=0.32)
    return k
