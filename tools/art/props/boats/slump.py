"""篷塌到一边的船：后半截的竹席篷还弯弯地立着；前半截那边脚上的绳子断了，连架子带席子往这边滑下去，斜着栽进水里，把船也压歪了。
_a 船和篷，_b 断了的绳子。出文件时水面是 y = 0。"""
from mats import *

SIZE = 2048
# 塌下去的那截，从断口到船头：(x, 往这边倒几度, 往下, 往这边, 顶压扁到几成, 两脚撑开到几成)
FALL = np.array([(-0.70, 11, -0.10, 0.17, 0.99, 1.00), (0.10, 21, -0.22, 0.38, 0.95, 1.02), (0.90, 31, -0.37, 0.60, 0.87, 1.07), (1.60, 37, -0.52, 0.75, 0.77, 1.13), (2.40, 41, -0.64, 0.84, 0.69, 1.18)], float)
X0, LEAN0, X1 = [-1.93, -1.36, -0.76], [-0.10, -0.03, 0.05], [-0.38, 0.34, 1.02, 1.72]           # 立着的三根架子、各往哪边斜；跟着席子滑下去的四根


def vault(h, W=0.70, H=0.80):
    """篷的样子。at(x, 走到几成, 往外多少, 姿势)：姿势是上头那样一张表，或者一根架子自己的五个数，不给就是好好立着的"""
    f, A = arch(W, H, 2.15)
    ts = np.linspace(0, 1, 801); ln = h.side(ts, 1.0)
    def at(x, s, out=0.0, pose=None, lean=0.0):
        x, s = np.broadcast_arrays(np.asarray(x, float), np.asarray(s, float))
        if pose is None: ph, dy, dz, hf, wf = 0.0, 0.0, 0.0, 1.0, 1.0
        elif np.ndim(pose) == 1: ph, dy, dz, hf, wf = pose
        else: ph, dy, dz, hf, wf = [np.interp(x, pose[:, 0], pose[:, j]) for j in range(1, 6)]
        ph = np.radians(ph)
        gy, gz = np.interp(x, ln[:, 0], ln[:, 1]), np.interp(x, ln[:, 0], ln[:, 2])
        e = 1e-3; y, z = f(s); y2, z2 = f(s + e); y1, z1 = f(s - e)
        y, y1, y2 = y * hf, y1 * hf, y2 * hf; q = wf * (gz + 0.01) / W; z, z1, z2 = z * q, z1 * q, z2 * q
        ty, tz = y2 - y1, z2 - z1; l = np.hypot(ty, tz)
        y, z = y - tz / l * out, z + ty / l * out
        up = np.sin(np.pi * np.clip(s, 0, 1))
        return np.stack([x + lean * up, gy - 0.03 + dy + y * np.cos(ph) - z * np.sin(ph), dz + y * np.sin(ph) + z * np.cos(ph)], -1)
    return at, A


def build():
    k = Kit('zc_boat_slump', 31)
    k.moss = 0.55; k.thrift = 1.27; k.deep = -0.13; k.lift, k.airy = 2.0, 0.35
    rng = k.rng
    h = Hull([(-2.62, 0.14, 0.40), (-1.9, 0.015, 0.52), (-0.1, 0.0, 0.58), (1.7, 0.02, 0.50), (2.72, 0.20, 0.30)],
             [(-3.15, 0.60, 0.46), (-1.9, 0.50, 0.64), (-0.1, 0.47, 0.70), (1.7, 0.53, 0.61), (3.30, 0.82, 0.31)], thick=0.030)
    one, zero = (lambda t: 1.0), (lambda t: 0.0)
    g1 = lambda t: 0.47 + 0.04 * np.sin(t * 5 + 2)
    top = {}
    for z in (1, -1):
        for a, b in ((zero, g1), (g1, one)):
            s = h.strake(k, a, b, z, lift=rng.uniform(0, 0.004), flags=3, putty=0.7, oil=0.42, crack=1.2, tol=0.0042)
            top[z, b is one] = s
        top[z, 'rail'] = h.rail(k, z, r=0.050, past=(0.10, 0.12), oil=0.3, crack=2.0, round=0.009, chip=0.014, tol=0.0042, ends=(rot(0.015, 0.05, bev=0.012), rot(0.012, 0.05, bev=0.012)), cols=6)
    for i in range(4):
        t = np.linspace(0, 1, 60); q = h.side(t, 0.0); w0, w1 = -1 + i / 2, -1 + (i + 1) / 2
        k.board(np.stack([q[:, 0], q[:, 1] + 0.015, q[:, 2] * (w0 + w1) / 2], 1), [0, -1, 0], (q[:, 2] / 4 + 0.002, q[:, 2] / 4 + 0.002), 0.03, oil=0.3, dens=0.4, crack=0.5, tol=0.006, cols=0)
    for end_, t in ((1, 1.0), (-1, 0.0)):
        lo, hi = h.side(t, 0.0), h.side(t, 1.0)
        for i in range(3):
            c0, c1 = lo + (hi - lo) * i / 3, lo + (hi - lo) * (i + 1) / 3
            m, half = (c0 + c1) / 2, np.linalg.norm((c1 - c0)[:2]) / 2; up = unit(np.array([*(c1 - c0)[:2], 0])); face = np.array([up[1], -up[0], 0]) * end_; m = m - face * 0.012
            k.board([[m[0], m[1], -m[2]], [m[0], m[1], m[2]]], face, half + 0.002, 0.03, flags=3, putty=0.6, tol=0.003)
    fore = h.deck(k, 1.95, 3.24, 7, thick=0.028, up=0.018, crack=1.8, chip=0.012, round=0.007, relief=0.0024, tol=0.0032, skip=(2,))
    aft = h.deck(k, -3.12, -2.05, 5, thick=0.028, up=0.016, crack=1.7, chip=0.012, round=0.007, relief=0.0024, tol=0.0032)
    for p in [x for x in fore + aft if x]:
        for u in (-0.55, 0.5):
            for s in (0.045, p['L'] - 0.045): k.nail(p, s + rng.uniform(-0.008, 0.008), u * p['nodes']['e1'][0] + rng.uniform(-0.006, 0.006), r=0.0060, run=0.0, rust=0.55)
    for x in (-2.05, 1.95):
        h.cross(k, x, 0.30, 0.17, 0.03, [1.0, 0, 0], oil=0.7, dens=0.6, tol=0.004)
    # 舱里的铺板，乱了
    for i, (z, w, x0, x1) in enumerate(((-0.40, 0.10, -1.98, 1.86), (-0.17, 0.115, -1.90, 1.70), (0.10, 0.10, -1.98, 1.9), (0.34, 0.11, -1.95, 1.80))):
        k.board([[x0, 0.19, z], [0, 0.185 + rng.uniform(-0.01, 0.01), z + rng.uniform(-0.01, 0.01)], [x1, 0.202, z]], [0, 1, 0], w, 0.024, oil=0.85, tone=0.55, dens=0.5, cols=0, tol=0.005)
    P, A = vault(h)
    def hoop(x, pose=None, s0=-0.03, s1=1.03, ends=None, lean=0.0, out=-0.024, r=0.022, **kw):
        s = np.linspace(s0, s1, 26)
        kw = dict(dict(tone=1.0, dens=0.8, tol=0.0068, cols=6), **kw)
        return k.half(P(x, s, out, pose, lean), P(x, s, -0.2, pose, lean) - P(x, s, 0.0, pose, lean), r, 0.004, ends=ends or (rot(0.01, 0.02, bev=0.006), rot(0.01, 0.02, bev=0.006)), **kw)
    for x, l in zip(X0, LEAN0): hoop(x, lean=l)
    for x, s1, e in zip(X1, (0.93, 1.02, 0.80, 0.96), (1, 0, 1, 1)):
        hoop(x, FALL, s1=s1, ends=(rot(0.01, 0.02), snap(0.10, 0.012)) if e else None)
    lean_at = lambda x: np.interp(x, X0, LEAN0)
    # 船尾口上外头再压一根，把席子边夹住
    mouth = hoop(-1.985, lean=-0.105, out=0.022, s0=0.0, s1=1.0, tone=1.12, r=0.020)
    # 压席子的长篾：顶上那根折在断口上，头翘出来；腰上那根还在
    def lath(x0, x1, s, pose=None, out=0.022, ends=None, bend=0.0, n=14, **kw):
        x = np.linspace(x0, x1, n); u = (x - x0) / (x1 - x0)
        q = P(x, s, out, pose, lean_at(x) if pose is None else 0.0) + np.array([0, 1.0, 0]) * (bend * np.maximum(u - 0.76, 0) ** 1.5)[:, None]
        return k.half(q, P(x, s, 0.0, pose) - P(x, s, 0.1, pose), 0.0175, 0.004, ends=ends or (rot(0.01, 0.02), rot(0.01, 0.02)), **dict(dict(dens=0.9, tol=0.0045, cols=6), **kw))
    L_top = lath(-2.20, -0.16, 0.505, bend=0.95, ends=(rot(0.01, 0.02), snap(0.16, 0.012)))
    L_side = lath(-2.13, -0.70, 0.20, ends=(rot(0.01, 0.02), rot(0.02, 0.02)))
    L_foot = lath(-2.08, -0.74, 0.030, ends=(rot(0.01, 0.02), rot(0.02, 0.02)))
    L_fall = lath(-0.52, 1.50, 0.47, FALL, ends=(snap(0.14, 0.012), rot(0.01, 0.02)), out=0.026)
    # 席子滑走了、光着留在船上的
    hoop(0.02, (5, 0, 0.02, 0.97, 1.0), lean=0.12)
    hoop(0.98, (-7, 0, -0.02, 0.98, 1.0), s0=0.46, lean=0.20, ends=(snap(0.14, 0.013), rot(0.01, 0.02)))
    def sheet(x0, x1, off, seed, pose, holes=(), ends=(0.03, 0.03), feet=(0.05, 0.05), patch=None, **kw):
        w2, w3, xx = noise2(seed + 60), noise2(seed + 80), np.array(X0 if pose is None else X1)
        def S(a, l, more=0.0):
            a, l = np.broadcast_arrays(np.asarray(a, float), np.asarray(l, float)); x = x0 + l; s = a / A
            j = np.clip(np.searchsorted(xx, x) - 1, 0, len(xx) - 2); f = np.clip((x - xx[j]) / (xx[j + 1] - xx[j]), 0, 1)
            sag = -0.022 * np.sin(np.pi * f) ** 1.3 * np.sin(np.pi * np.clip(s, 0, 1)) ** 0.8 * (1 + 0.8 * w3(j * 7.3, s * 2.0)) + 0.012 * w2(a * 2.6, l * 3.1) * np.sin(np.pi * f)
            return P(x, s, off + sag + more, pose, lean_at(x) if pose is None else 0.0)
        if patch is not None:                                       # 补丁：斜着压上去的一小片，四角拿绳子穿过去拴住
            a0, l0, wa_, wl_, tilt = patch; c, d = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
            Q = lambda a, l: S(a0 + (a - wa_ / 2) * c - (l - wl_ / 2) * d, l0 + (a - wa_ / 2) * d + (l - wl_ / 2) * c, 0.0125 + 0.004 * np.sin(np.asarray(a) * 9 + 1) * np.cos(np.asarray(l) * 8))
            m = mat(k, Q, wa_, wl_, w=0.026, block=(6, 9), feet=([(0, 0.0), (0.7, 0.02), (1, 0.09)], 0.012), ends=(0.012, [(0, 0.05), (0.4, 0.012), (1, 0.0)]), seed=seed + 40, stub=0.05, tone=1.35, limp=0.8)
            for a, l in ((0.035, 0.05), (wa_ - 0.04, 0.045), (wa_ - 0.035, wl_ - 0.05), (0.05, wl_ - 0.10)):
                q0, q1, q2 = Q(a, l), Q(a, l + 0.05), Q(a + 0.05, l); n = unit(np.cross(q1 - q0, q2 - q0)); t = unit(q2 - q0) * 0.8 + unit(q1 - q0) * rng.uniform(-0.5, 0.5)
                k.rope([q0 - t * 0.024 - n * 0.006, q0 - t * 0.014 + n * 0.012, q0 + n * 0.017, q0 + t * 0.014 + n * 0.012, q0 + t * 0.024 - n * 0.006], 0.0060, cols=4, tol=0.004, ends=(hid(), hid()), dens=0.8)
        return mat(k, S, A, x1 - x0, w=0.026, block=(6, 9), stub=0.10, limp=1.4, holes=holes, ends=ends, feet=feet, seed=seed, **kw)
    M = [sheet(-2.02, -0.62, 0.006, 1, None, holes=[(1.36, 0.86, 0.20, 0.20)], ends=(0.02, [(0, 0.05), (0.3, 0.07), (0.5, 0.22), (0.62, 0.30), (0.8, 0.10), (1, 0.05)]), flags=1, patch=(0.80, 0.86, 0.46, 0.52, 9.0)),
         sheet(-0.52, 0.78, 0.016, 2, FALL, holes=[(1.00, 0.36, 0.17, 0.15), (0.55, 0.92, 0.17, 0.15)], ends=([(0, 0.05), (0.25, 0.10), (0.45, 0.26), (0.6, 0.20), (1, 0.30)], 0.04), feet=(0.05, [(0, 0.10), (0.5, 0.24), (1, 0.42)])),
         sheet(0.56, 1.96, 0.006, 3, FALL, holes=[(0.92, 0.62, 0.24, 0.26), (0.40, 1.10, 0.17, 0.20)], ends=(0.03, 0.12), feet=(0.05, [(0, 0.40), (0.35, 0.52), (0.7, 0.36), (1, 0.70)]))]
    return k, h, P, dict(top=top, laths=(L_top, L_side, L_fall), foot=L_foot, mats=M, mouth=mouth)


def finish(k, h, P, q):
    rng = k.rng
    # 船帮：缝上一排铲钉眼，舱板那儿一竖排钉子淌锈
    for z in (1, -1):
        p = q['top'][z, True]; w = p['nodes']
        seam_plugs(k, p, (w['s'], -w['e0'] + 0.034), start=0.14, full=0.62)
        for x in (-2.05, -0.9, 0.5, 1.95):
            n = p['nodes']; o = np.argsort(n['c'][:, 0]); s = float(np.interp(x, n['c'][o, 0], n['s'][o]))
            for u in (-0.42, 0.42): k.nail(p, s + rng.uniform(-0.012, 0.012), u * float(np.interp(s, n['s'], n['e1'])), r=0.0060, run=rng.uniform(0.05, 0.12), rust=rng.uniform(0.6, 1.0))
        r = q['top'][z, 'rail']
        for s, u, l in ((0.05, -0.9, 0.6), (2.4, -0.5, 0.7), (4.9, -0.8, 0.55)): k.feat(r, SPLIT, s, u, 0, l, 0.0050, 0.016)
        for s in np.arange(0.35, r['L'] - 0.2, 0.62): k.nail(r, s + rng.uniform(-0.05, 0.05), -np.pi / 2 + rng.uniform(-0.15, 0.25), r=0.0085, up=0.003, run=0.05, rust=0.9)
    # 压条拿绳子穿过席子扎着：扎一道，头翘着
    for p, at in ((q['laths'][0], (0.18, 0.80, 1.42)), (q['laths'][1], (0.12, 0.66, 1.25)), (q['laths'][2], (0.34, 1.05, 1.80))):
        for s in at:
            X, n = k.spot(p, s, 0, 0), p['nodes']; i = int(np.argmin(np.abs(n['s'] - s))); t, b, a = n['t'][i], n['b'][i], n['a'][i]
            g = np.linspace(-0.62 * np.pi, 0.62 * np.pi, 9)
            for o in (-0.007, 0.0065):
                Q = [X + t * (o + 0.004 * np.sin(x)) + a * np.sin(x) * 0.0235 - b * (0.004 - np.cos(x) * 0.0205) * -1.0 for x in g]
                k.rope(Q, 0.0062, cols=4, tol=0.005, ends=(hid(), hid()), dens=0.8)
            e = X + b * 0.024 + a * 0.004
            k.rope([e - b * 0.006, e + a * 0.018 + b * 0.006, e + a * 0.045 + t * 0.012 - [0, 0.012, 0], e + a * 0.062 + t * 0.02 - [0, 0.045, 0]], 0.0058, cols=4, tol=0.005, ends=(hid(), sawn(bev=0.001)), dens=0.8)
    # 篷脚：一道道麻绳连着脚上那根长篾和船舷的大木头捆死
    r, f = q['top'][1, 'rail'], q['foot']
    for x, turns in ((-1.90, 2.3), (-1.36, 2.6), (-0.82, 2.2)):
        n = r['nodes']; i = int(np.argmin(np.abs(n['c'][:, 0] - x))); m = f['nodes']; j = int(np.argmin(np.abs(m['c'][:, 0] - x)))
        k.rope(lash(k, [r, f], (n['c'][i] + m['c'][j]) / 2, [1.0, 0.05, 0.03 * rng.uniform(-1, 1)], turns, 0.0165, 0.0075, start=rng.uniform(0, 6)), 0.0075, cols=5, tol=0.0035)
    # 断了的一根：还缠在船舷上，断头垂到水面上头
    i = int(np.argmin(np.abs(r['nodes']['c'][:, 0] + 0.60))); s = float(r['nodes']['s'][i])
    G, _ = girdle(k, r, s, 1.9, 0.016, 0.0075, start=2.2)
    e, o = G[-1], np.array([0.02, 0.0, 0.045])
    T = np.array([e + o * 0.35 + [0.004, 0.010, 0.006], e + o + [0.010, -0.030, 0.004], e + o + [0.018, -0.095, -0.004], e + o + [0.012, -0.150, -0.006]])
    k.rope(np.concatenate([G, T]), 0.0075, cols=5, tol=0.0035, piece='_b')
    fray(k, T[-1], T[-1] - T[-2], 0.0075, l=0.06, piece='_b', spread=0.35)
    return k


def make():
    k, h, P, q = build(); finish(k, h, P, q)
    k.pose(yaw=-36, pitch=1.6, roll=5.5, shift=(0, -0.23, 0))
    k.water(0.0, scum=0.85, slime=1.0, wob=0.010, tide=0.04, stain=0.32)
    return k
