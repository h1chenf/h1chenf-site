"""青苔。一种料子（zc_moss，一张能接着铺的贴图），两种用法：
  moss.py a            自己的几件：a 搭在石沿上往下挂的一条
  moss.py on 石头.glb 出的名字 [--piece 哪一块] [--low 0.3] [--top 1] [--seed 5] [--tris 600] [--thick 0.018]
                       给别人的石头长一层：照着那块石头的面长，朝天的、背阴的缝里、脚下先长，长出来严丝合缝。出 出的名字.glb，材质名 zc_moss
苔是一层有厚薄的垫子：边上薄得贴住石头，当中鼓成一个个小包；挂下来的地方拖成须，须是一个个单三角。
边不靠面数：垫子往外多铺三厘米，点色红的一路从 1 降到 0（1 = 长满，0 = 没有），surface_moss.gdshader 照贴图里一棵一棵苔的高低去露，边就是散的、毛的。"""
import argparse, json, struct, sys
import numba as nb
from kit import *
from lib import smooth_normals

TILE = 0.60            # 贴图铺一遍多少米


# ---------------- 料子 ----------------

@nb.njit(cache=True)
def _sprouts(H, T, D, cx, cy, r, high, turn, leaves, tone, dry):
    """一棵一棵盖章：每棵苔是三层尖叶子的小星星，高的压住低的。绕回来接，所以能铺"""
    n = H.shape[0]
    for k in range(len(cx)):
        R = int(r[k]) + 2
        ix, iy = int(cx[k]), int(cy[k])
        for j in range(-R, R + 1):
            for i in range(-R, R + 1):
                x, y = ix + i - cx[k], iy + j - cy[k]
                d = np.sqrt(x * x + y * y) / r[k]
                if d >= 1:
                    continue
                a = (np.arctan2(y, x) + turn[k]) / (2 * np.pi) * leaves[k]
                for lay in range(3):
                    q = d / (1.0 - 0.27 * lay)
                    if q >= 1:
                        continue
                    b = a + 0.37 * lay
                    w = abs((b - np.floor(b)) - 0.5) * 2
                    hw = (1 - q) ** 0.65
                    if w > hw:
                        continue
                    z = high[k] + 0.9 * lay + 1.5 * (1 - q) - 1.1 * q * q + 0.7 * (1 - (w / max(hw, 1e-3)) ** 2)
                    u, v = (iy + j) % n, (ix + i) % n
                    if z > H[u, v]:
                        H[u, v] = z
                        T[u, v] = tone[k] * (0.55 + 0.75 * q) * (0.80 + 0.35 * (1 - w / max(hw, 1e-3)))
                        D[u, v] = dry[k]


def wrap_blur(x, s):
    k = np.fft.fftfreq(x.shape[0])[:, None] ** 2 + np.fft.rfftfreq(x.shape[1])[None] ** 2
    return np.fft.irfft2(np.fft.rfft2(x) * np.exp(-2 * (np.pi * s) ** 2 * k), s=x.shape)


@nb.njit(cache=True, parallel=True)
def _balls(n, cx, cy, squash):
    """能接着铺的一团一团：离最近的一个和第二近的一个差多少。1 = 团当中，0 = 两团中间的沟"""
    out = np.zeros((n, n))
    for i in nb.prange(n):
        for j in range(n):
            a, b = 1e9, 1e9
            for k in range(len(cx)):
                x, y = abs(j - cx[k]), abs(i - cy[k])
                x, y = min(x, n - x), min(y, n - y)
                d = np.sqrt(x * x + y * y) * squash[k]
                if d < a:
                    a, b = d, a
                elif d < b:
                    b = d
            out[i, j] = b - a
    return out


def felt(seed, size=1024):
    """绒的一层：能接着铺的一张。返回 12 个数一像素。红那一路（缝里的暗）兼当高低用：边上先露高的，见 surface_moss.gdshader"""
    r = np.random.default_rng(seed)
    px = size / (TILE * 1000)                                         # 一毫米几个像素
    m = 330
    ball = np.clip(_balls(size, r.uniform(0, size, m), r.uniform(0, size, m), r.uniform(0.8, 1.25, m)) / (13 * px), 0, 1) ** 0.6      # 三厘米上下一团
    rough_ = lambda s: (lambda z: z / z.std())(wrap_blur(r.normal(size=(size, size)), s * px))
    hump, mott, damp_ = rough_(26), rough_(45), rough_(16)
    H, T, D = np.full((size, size), -6.0), np.full((size, size), 0.020), np.zeros((size, size))
    m = 15000
    x, y = r.uniform(0, size, m), r.uniform(0, size, m)
    at = lambda z: z[y.astype(int) % size, x.astype(int) % size]
    high = 1.7 * at(hump) + 4.0 * at(ball) + r.normal(0, 0.9, m)
    o = np.argsort(high)
    big = np.clip(r.lognormal(np.log(5.6), 0.30, m), 3.2, 11) * px
    dry = (r.uniform(size=m) < np.clip(0.07 + 0.10 * at(mott), 0, 0.4)).astype(float)
    tone = 0.20 * np.exp(0.30 * r.normal(size=m) + 0.22 * at(mott)) * (1 + 1.3 * dry)
    _sprouts(H, T, D, x[o], y[o], big[o], high[o], r.uniform(0, 6.28, m)[o], r.integers(7, 12, m)[o].astype(float), tone[o], dry[o])
    low = wrap_blur(H, 5 * px)
    ao = np.clip(0.62 + (H - low) / 5.0, 0.10, 1.0) * (0.42 + 0.58 * ball)
    T = T * np.clip(0.55 + (H - low) / 5.5, 0.18, 1.5) * (0.62 + 0.38 * ball)
    gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2 * px
    gy = -(np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2 * px
    full = np.zeros((size, size, 12), np.float32)
    full[:, :, 3] = 1
    full[:, :, 1:4] = unit(np.stack([-gx * 0.75, -gy * 0.75, np.ones_like(H)], 2))
    col = np.array([0.90, 1.12, 0.55]) * (1 - D[..., None]) + np.array([1.22, 1.02, 0.60]) * D[..., None]
    full[:, :, 5:8] = np.clip(T[..., None] * col, 0.008, 0.6)
    bead = step(0.9, 1.9, damp_) * step(0.3, 0.8, ao)                    # 叶尖上挂着的水珠子：一撮一撮的，别处都是绒的，不反光
    full[:, :, 4], full[:, :, 8], full[:, :, 9] = ao, 0.93 - 0.42 * bead, 0.15 + 0.6 * bead
    return full


# ---------------- 垫子 ----------------

def finer(v, f, extra, limit):
    """边太长就从当中劈，一直劈到都短于 limit（一个数，或者 extra 的最后一列就是每个点自己的）；extra 是跟着点走的别的数"""
    for _ in range(12):
        e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
        long_ = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1) > (limit if limit is not None else (extra[e[:, 0], -1] + extra[e[:, 1], -1]) / 2)
        if not long_.any():
            break
        key = e[:, 0].astype(np.int64) * len(v) + e[:, 1]
        cut, inv = np.unique(key[long_], return_inverse=True)
        a, b = cut // len(v), cut % len(v)
        base = len(v)
        v = np.concatenate([v, (v[a] + v[b]) / 2])
        extra = np.concatenate([extra, (extra[a] + extra[b]) / 2])
        mid = np.full(len(key), -1)
        mid[long_] = base + inv
        mid = mid.reshape(3, -1).T                                       # 每个三角三条边：01、12、20
        out = []
        k = (mid >= 0).sum(1)
        out.append(f[k == 0])
        for c in range(3):                                              # 只有一条边劈开
            s = (k == 1) & (mid[:, c] >= 0)
            p, q, o, m = f[s, c], f[s, (c + 1) % 3], f[s, (c + 2) % 3], mid[s, c]
            out += [np.stack([p, m, o], 1), np.stack([m, q, o], 1)]
            s = (k == 2) & (mid[:, c] < 0)                                # 两条劈开，c 那条没劈
            p, q, o, m, n = f[s, c], f[s, (c + 1) % 3], f[s, (c + 2) % 3], mid[s, (c + 1) % 3], mid[s, (c + 2) % 3]
            out += [np.stack([o, n, m], 1), np.stack([p, q, m], 1), np.stack([p, m, n], 1)]
        s = k == 3
        out += [np.stack([f[s, 0], mid[s, 0], mid[s, 2]], 1), np.stack([mid[s, 0], f[s, 1], mid[s, 1]], 1), np.stack([mid[s, 2], mid[s, 1], f[s, 2]], 1), mid[s]]
        f = np.concatenate(out)
    return v, f, extra


def clip(v, f, extra, g):
    """照 g = 0 剪，留 g > 0 的。返回新的点、三角、extra、g"""
    v, extra, g = list(v), list(extra), list(g)
    made, out = {}, []

    def mid(a, b):
        k = (min(a, b), max(a, b))
        if k not in made:
            t = min(max(g[a] / (g[a] - g[b]), 0.08), 0.92)
            v.append(v[a] + (v[b] - v[a]) * t)
            extra.append(extra[a] + (extra[b] - extra[a]) * t)
            g.append(0.0)
            made[k] = len(v) - 1
        return made[k]
    for t in f.tolist():
        ins = [g[k] > 0 for k in t]
        if all(ins):
            out.append(t)
        elif any(ins):
            k = ins.index(True) if sum(ins) == 1 else ins.index(False)
            a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            if sum(ins) == 1:
                out.append((a, mid(a, b), mid(a, c)))
            else:
                e, h = mid(b, a), mid(c, a)
                out += [(b, c, h), (b, h, e)]
    v, extra, g, f = np.array(v), np.array(extra), np.array(g), np.array(out)
    used, inv = np.unique(f, return_inverse=True)
    return v[used], inv.reshape(-1, 3), extra[used], g[used]


def rim(v, f):
    """边上的那些边（只有一个三角用着），和它往外的方向"""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    o = np.concatenate([f[:, 2], f[:, 0], f[:, 1]])
    s = np.sort(e, 1)
    key = s[:, 0].astype(np.int64) * len(v) + s[:, 1]
    _, first, count = np.unique(key, return_index=True, return_counts=True)
    k = first[count == 1]
    a, b, c = v[e[k, 0]], v[e[k, 1]], v[o[k]]
    d = unit(b - a)
    out = unit((a - c) - d * np.einsum('ij,ij->i', a - c, d)[:, None])
    return a, b, out, e[k]


EDGE = 0.030             # 边上这么宽的一圈是散的：里头长满，外头只剩零星几撮


def cushion(v, f, n, uv, cover, thick, cell):
    """v f n 石头的面，cover(p, n) 离边多少米（正的长苔），thick(p, n, c) 多厚。返回垫子的网格和每个点长满几成"""
    v, f, e = finer(v, f, np.concatenate([n, uv], 1) if uv is not None else n, cell)
    c = cover(v, unit(e[:, :3]))
    v, f, e, c = clip(v, f, e, c + EDGE)
    n = unit(e[:, :3])
    p = v + n * (0.0015 + thick(v, n, c - EDGE))[:, None]
    m = smooth_normals(p, f)
    m = unit(m * 0.75 + n * 0.25)
    full = np.clip(c / (2 * EDGE), 0, 1)
    if uv is not None:
        return p, f, m, e[:, 3:] / TILE, full
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    ax = np.argmax(np.abs(unit(fn)) * [1, 1.15, 1], 1)                 # 哪一向最平就从哪一向铺
    key, inv = np.unique(np.stack([f.reshape(-1), np.repeat(ax, 3)], 1), axis=0, return_inverse=True)
    k, a = key[:, 0], key[:, 1]
    q = v[k]
    st = np.where((a == 0)[:, None], np.stack([q[:, 2], -q[:, 1]], 1), np.where((a == 1)[:, None], np.stack([q[:, 0], q[:, 2]], 1), np.stack([q[:, 0], -q[:, 1]], 1)))
    return p[k], inv.reshape(-1, 3), m[k], st / TILE, full[k]


def somewhere(v, f, n, many, r, weight=None):
    """面上随便挑几个点"""
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    if weight is not None:
        a = a * weight[f].mean(1)
    k = r.choice(len(f), many, p=a / a.sum())
    b = r.dirichlet([1, 1, 1], many)[:, :, None]
    return (v[f[k]] * b).sum(1), unit((n[f[k]] * b).sum(1))


def beard(c, v, f, n, many, long, wide=0.007, rank=0.3, pull=0.05, least=0.35):
    """沿着往下那条边挂的须：湿透了一撮一撮并在一起，长短不齐。long(p) 这儿挂多长"""
    a, b, out, e = rim(v, f)
    w = np.linalg.norm(b - a, axis=1) * np.clip(-out[:, 1] - least, 0, None) * (1 - np.clip(n[e].mean(1)[:, 1], 0, 1))
    if w.sum() <= 0:
        return
    knots = c.r.choice(len(a), many // 4 + 1, p=w / w.sum())
    t = c.r.uniform(size=len(knots))[:, None]
    at = a[knots] + (b[knots] - a[knots]) * t
    root, way = [], []
    for q in at:
        l = long(q) * c.r.lognormal(0, 0.30)
        tip = q + [pull * -l * c.r.uniform(0, 2), -l, 0]
        for _ in range(4):
            s = q + c.r.normal(0, 0.012, 3) * [1, 0.6, 0.3] + [0, 0.012, 0]
            root.append(s)
            way.append((tip + c.r.normal(0, 0.006, 3) - s) * c.r.uniform(0.45, 1.05))
    c.add(spikes(root, way, wide * c.r.uniform(0.7, 1.5, len(root)), (0.1, 0.1, 0.9, 0.2), 1.0, c.r), phase=c.r.uniform(), flutter=0.0, rank=rank)


def solid_part(v, f, n, full, k=0.5):
    """长满了的那一块，去掉外头散的一圈：须从这儿的边上挂"""
    f = f[(full[f] > k).all(1)]
    used, inv = np.unique(f, return_inverse=True)
    return v[used], inv.reshape(-1, 3), n[used]


# ---------------- 自己的几件 ----------------

def ledge(wide, back, down, round_=0.035, cell=0.05, top=lambda x, z: 0 * x, face=lambda x, y: 0 * x):
    """一条石沿：上头平、拐角磨圆、前脸直着下去。原点在沿上。uv 顺着走，拐角不断"""
    s = np.arange(-back, down + cell / 2, cell * 0.8)
    x = np.arange(-wide / 2, wide / 2 + cell / 2, cell)
    S, X = np.meshgrid(s, x, indexing='ij')
    X = X + (np.arange(len(s)) % 2)[:, None] * cell / 2
    q = np.pi / 2 * round_
    a = np.clip((S + q / 2) / round_, 0, np.pi / 2)
    z = np.where(S < -q / 2, S + q / 2 - round_, -round_ + round_ * np.sin(a))
    y = np.where(S > q / 2, -(S - q / 2) - round_, -round_ + round_ * np.cos(a))
    n = np.stack([0 * a, np.cos(a), np.sin(a)], 2)
    v = np.stack([X, y, z], 2).reshape(-1, 3)
    w = len(x)
    f = []
    for i in range(len(s) - 1):
        for j in range(w - 1):
            k = i * w + j
            f += [(k, k + w, k + 1), (k + 1, k + w, k + w + 1)] if i % 2 else [(k, k + w, k + w + 1), (k, k + w + 1, k + 1)]
    return v, np.array(f), n.reshape(-1, 3), np.stack([X, S], 2).reshape(-1, 2), S.reshape(-1)


def lumps(p, seed, size=0.055):
    """一个个小包：垫子苔是一团一团鼓的，两团中间一道沟"""
    q = p / size
    i = np.floor(q).astype(int)
    d1, d2 = np.full(len(p), 9.0), np.full(len(p), 9.0)
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                j = i + [a, b, c]
                h = (j[:, 0] * 73856093 ^ j[:, 1] * 19349663 ^ j[:, 2] * 83492791 ^ seed * 2654435761) & 0xffffffff
                u = np.stack([((h * m) & 0xffffff) / 0xffffff for m in (1103515245, 22695477, 134775813)], 1)
                d = np.linalg.norm(j + 0.5 + (u - 0.5) * 0.9 - q, axis=1)
                d2 = np.where(d < d1, d1, np.minimum(d2, d))
                d1 = np.minimum(d1, d)
    return np.clip((d2 - d1) * 1.6, 0, 1) ** 0.6


def moss_a():
    """石板沿、台阶沿、桥沿上搭着的一条：当中蹭掉一块露着石头，两边厚薄不一样，左边拖下来一长缕、一短片"""
    c = Clump(21)
    r = c.r
    tongues = [(-0.37, 0.115, 0.15), (-0.215, 0.030, 0.40), (-0.165, 0.050, 0.23), (0.27, 0.085, 0.10), (0.405, 0.040, 0.29), (0.45, 0.028, 0.17)]      # 哪儿、多宽、挂多长

    def cover(v, n):
        x, y, z = v.T
        s = np.where(z < -0.036, z, np.where(y < -0.036, -y, 0.0))      # 离沿多远：往后是负的，往下是正的
        back = 0.15 + 0.11 * noise(x * 3.4 + 3, 0 * x, 5) + 0.05 * noise(x * 12, 0 * x, 6)
        reach = 0.045 + 0.035 * noise(x * 7, 0 * x + 4, 7) + 0.02 * noise(x * 19, 0 * x + 4, 17)
        for a, w, l in tongues:
            u = (x - a) / w + 0.35 * noise(s * 11, 0 * s + a * 30, 12)
            reach = np.maximum(reach, l * np.exp(-u * u * (1 + 2.0 * np.clip(s / l, 0, 1))))
        g = np.where(s < 0, back + s, reach - s)
        ends = np.minimum(x + 0.50 + 0.08 * noise(s * 9, 0 * s, 8), 0.50 - x + 0.08 * noise(s * 9, 0 * s + 9, 9))
        bare = np.hypot((x - 0.070) / 0.085, (s + 0.02) / 0.13) - 1 + 0.45 * noise(x * 14, s * 14, 10)      # 当中蹭掉一块，露着石头的棱
        return np.minimum(np.minimum(g, ends), bare * 0.07) + 0.030 * (lumps(v + [3, 3, 3], 4, 0.062) - 0.55)

    def thick(v, n, g):
        up = np.clip(n[:, 1], 0, 1)
        return step(0, 0.05, g) * (0.006 + (0.012 + 0.024 * up) * lumps(v + [3, 3, 3], 4, 0.062) + 0.012 * step(0.10, 0.30, -v[:, 1]) * step(-0.1, 0.4, noise(v[:, 0] * 9, v[:, 1] * 6, 13)))

    def build(cell):
        v, f, n, uv, s = ledge(1.16, 0.34, 0.52, cell=cell)
        q = cushion(v, f, n, uv, cover, thick, cell * 1.6)
        return q, 0.40 + 0.60 * lumps(q[0] + [3, 3, 3], 4, 0.062)
    (v, f, n, uv, full), tone = build(0.036)
    far, far_tone = build(0.080)
    s = Patch(v, f, n, uv, full, far=far[:4], shake=0.0)
    s.far_ride = far[4]
    s.tone, s.far_tone = tone, far_tone
    c.add(s, phase=0.2, rank=0)
    beard(c, *solid_part(v, f, n, full), 110, lambda q: 0.016 + 0.090 * step(0.05, 0.40, -q[1]) * r.uniform(0.4, 1.2), rank=0.35)
    # 冒出来的孢子杆，三小撮，全让风压向左边
    for x, z, m in [(-0.30, -0.03, 11), (0.30, -0.05, 9), (-0.06, -0.08, 6)]:
        p, q = somewhere(v, f, n, 500, r)
        near = np.argsort(np.hypot(p[:, 0] - x, (p[:, 2] - z) * 1.5) + 9 * (p[:, 1] < -0.03))[:m]
        way = unit(q[near] * 0.3 + UP + r.normal(0, 0.16, (m, 3)) + [-0.35, 0, 0]) * r.uniform(0.022, 0.046, m)[:, None]
        c.add(spikes(p[near] - [0, 0.004, 0], way, 0.0050, (0.1, 0.5, 0.9, 0.55), 1.0, r), phase=r.uniform(), flutter=0.0, rank=0.9)
    return c


# ---------------- 给别人的石头长 ----------------

def solid(path, piece=''):
    """把一个 .glb 里的面都读出来，重在一起的点并掉。piece 只要名字里带这个的那一块"""
    from peek import load
    V, F, k = [], [], 0
    for m in load(path):
        if piece and piece not in m['name']:
            continue
        V.append(m['v']); F.append(m['f'] + k); k += len(m['v'])
    v, f = np.concatenate(V).astype(float), np.concatenate(F)
    _, first, inv = np.unique(np.round(v, 4), axis=0, return_index=True, return_inverse=True)
    v, f = v[first], inv.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    return v, f


def fewer(v, f, target):
    """面收到这么多：平的地方先并，弯的地方和边上留着"""
    if len(f) <= target:
        return v, f
    import bpy
    m = bpy.data.meshes.new('苔')
    m.from_pydata(v.tolist(), [], f.tolist())
    o = bpy.data.objects.new('苔', m)
    bpy.context.scene.collection.objects.link(o)
    d = o.modifiers.new('少', 'DECIMATE')
    d.ratio = target / len(f)
    d.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles()
    x, t = np.zeros(len(e.vertices) * 3), np.zeros(len(e.loop_triangles) * 3, int)
    e.vertices.foreach_get('co', x)
    e.loop_triangles.foreach_get('vertices', t)
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(m)
    return x.reshape(-1, 3), t.reshape(-1, 3)


def paper(p, f, n):
    """照朝向从三面铺贴图：点按（点，从哪一向铺）拆开"""
    fn = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    ax = np.argmax(np.abs(unit(fn)) * [1, 1.15, 1], 1)
    key, inv = np.unique(np.stack([f.reshape(-1), np.repeat(ax, 3)], 1), axis=0, return_inverse=True)
    k, a = key[:, 0], key[:, 1]
    q = p[k]
    st = np.where((a == 0)[:, None], np.stack([q[:, 2], -q[:, 1]], 1), np.where((a == 1)[:, None], np.stack([q[:, 0], q[:, 2]], 1), np.stack([q[:, 0], -q[:, 1]], 1)))
    return q, inv.reshape(-1, 3), n[k], st / TILE, k


def seen(v, f, n):
    """镜头看得见的点：横版的镜头只在前头左右挪一点，看不见的背面不长"""
    import bpy  # noqa: F401  先有它才有 mathutils
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromPolygons(v.tolist(), f.tolist())
    out = np.zeros(len(v), bool)
    for side in (-38, -14, 14, 38):
        for high in (3, 14):
            d = aim(90 - high, 90 + side)
            face = np.nonzero(~out & (n @ d > -0.15))[0]
            for k in face:
                if t.ray_cast(v[k] + n[k] * 0.02, d)[0] is None:
                    out[k] = True
    return out


def grow_on(path, piece='', seed=5, low=0.25, top=1.0, tris=600, thick=0.018, lee=0.25, shy=0.0, drip=0.16, bare=(), round_=False):
    """low 从脚下往上长多高（米），top 朝天的面长多少（0 到 1.5），lee 背光那边多长一点，shy 哪儿也少长一点（0 到 1，越大越秃），
    drip 从沿上往下挂多长（米，一缕长一缕短），bare = [(x, y, z, 多大)…] 蹭掉的地方，round_ 背面也长（石头要转着用的时候）"""
    v0, f0 = solid(path, piece)
    n0 = smooth_normals(v0, f0)
    foot, size = v0[:, 1].min(), np.ptp(v0, axis=0).max()
    dark0 = 1 - np.clip(occlusion(np.concatenate([v0 + n0 * 0.02, v0]), f0 + len(v0), foot, cell=max(size / 60, 0.02), reach=size * 0.3)[:len(v0)], 0, 1)
    if not round_:
        ok = seen(v0, f0, n0)
        f0 = f0[ok[f0].any(1)]

    def field(v, n, dark):
        x, y, z = v.T
        big = 0.65 * fbm(x * 2.3 + 7, z * 2.3 + y * 1.7, seed, 3) + 0.40 * noise(x * 8, z * 8 + y * 7, seed + 1)
        ball = lumps(v + 9, seed, 0.050 + 0.012 * min(size, 3))          # 一个个小包：边也是照着小包一弯一弯的
        up = top * step(0.45, 0.92, n[:, 1])
        foot_ = step(low, low * 0.15, y - foot + 0.4 * low * noise(x * 6, z * 6, seed + 3)) * (0.4 + 0.6 * step(-0.5, 0.3, n[:, 1])) if low > 0 else 0
        c = np.maximum(up, foot_) + 0.5 * dark * step(-0.3, 0.4, n[:, 1]) + lee * step(0.1, 0.8, n @ unit([-0.45, 0.1, 0.6])) + 0.9 * big + 0.35 * (ball - 0.6) - 0.62 - shy
        for bx, by, bz, br in bare:
            c = np.minimum(c, (np.linalg.norm(v - [bx, by, bz], axis=1) / br - 1) * 2 + 0.5 * noise(x * 14, z * 14 + y * 13, seed + 9))
        return np.minimum(c, 0.45), ball

    def pull(v, f, n, c):
        """从沿上往下挂：长着的地方把苔往下带，走多远看这一缕"""
        if drip <= 0:
            return c
        x, y, z = v.T
        reach = drip * np.exp(1.6 * noise(x * 6.5 + 3, z * 6.5, seed + 5) + 1.1 * noise(x * 16, z * 16 + 5, seed + 6)) + 0.012
        q = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
        a, b = q[:, 0], q[:, 1]
        a, b = np.where(y[a] >= y[b], a, b), np.where(y[a] >= y[b], b, a)  # a 在上
        d = v[b] - v[a]
        down = np.abs(d[:, 1]) + 2.5 * np.hypot(d[:, 0], d[:, 2])
        down = np.where(n[b][:, 1] > 0.6, 99.0, down)                  # 只往立面上挂
        for _ in range(80):
            new = c.copy()
            np.maximum.at(new, b, c[a] - 0.45 * down / reach[a])
            if np.abs(new - c).max() < 1e-4:
                break
            c = new
        return c

    def walk(v, f, c):
        """长不长的数（正的长）换成离边多少米：沿着面上的边一格一格走过去量"""
        q = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
        a, b = q[:, 0], q[:, 1]
        long_ = np.linalg.norm(v[a] - v[b], axis=1)
        d = np.full(len(v), 9.0)
        x = (c[a] > 0) != (c[b] > 0)
        t = np.abs(c[a]) / (np.abs(c[a]) + np.abs(c[b]) + 1e-9)
        np.minimum.at(d, a[x], (long_ * t)[x])
        np.minimum.at(d, b[x], (long_ * (1 - t))[x])
        for _ in range(60):
            new = d.copy()
            np.minimum.at(new, a, d[b] + long_)
            np.minimum.at(new, b, d[a] + long_)
            if np.abs(new - d).max() < 1e-5:
                break
            d = new
        return np.minimum(d, 0.2) * np.where(c > 0, 1, -1)

    import bpy  # noqa: F401
    from mathutils.bvhtree import BVHTree
    tree0 = BVHTree.FromPolygons(v0.tolist(), f0.tolist())
    all0 = np.concatenate([n0, dark0[:, None]], 1)
    area0 = np.linalg.norm(np.cross(v0[f0[:, 1]] - v0[f0[:, 0]], v0[f0[:, 2]] - v0[f0[:, 0]]), axis=1).sum() / 2

    def snap(v):
        """按回石头面上，顺便问那儿朝哪、多背阴"""
        hit = [tree0.find_nearest(q) for q in v.tolist()]
        at = np.array([h[0][:] for h in hit])
        t = f0[[h[2] for h in hit]]
        a, b, c = v0[t[:, 0]], v0[t[:, 1]], v0[t[:, 2]]
        big = np.linalg.norm(np.cross(b - a, c - a), axis=1) + 1e-12
        w = np.stack([np.linalg.norm(np.cross(b - at, c - at), axis=1), np.linalg.norm(np.cross(c - at, a - at), axis=1), np.linalg.norm(np.cross(a - at, b - at), axis=1)], 1) / big[:, None]
        e = np.einsum('ij,ijk->ik', w / w.sum(1, keepdims=True), all0[t])
        return at, unit(e[:, :3]), e[:, 3]

    def shell(cell):
        used, inv = np.unique(f0, return_inverse=True)
        v, f = fewer(v0[used], inv.reshape(-1, 3), int(area0 / (0.43 * (cell * 1.6) ** 2)) + 60)      # 石头自己碎的面先并掉，苔盖得住
        v, f, _ = finer(v, f, np.zeros((len(v), 1)), cell * 1.5)
        v, n, dark = snap(v)
        e = np.concatenate([n, dark[:, None]], 1)
        c = pull(v, f, n, field(v, n, e[:, 3])[0])
        lim = cell * (0.70 + 0.80 * np.clip(np.abs(c) / 0.35, 0, 1))      # 边上细，当中粗
        lim = lim * (1 + 1.3 * step(0.70, 0.95, n[:, 1]) * step(0.10, 0.30, np.abs(c)))      # 平躺着的顶面，镜头里只剩一条缝，不用细
        lim = np.where(c < -0.6, 9.0, lim)
        v, f, _ = finer(v, f, lim[:, None], None)
        v, n, dark = snap(v)
        c, ball = field(v, n, dark)
        c = walk(v, f, pull(v, f, n, c))
        v, f, e, c = clip(v, f, np.concatenate([n, ball[:, None]], 1), c + EDGE)
        n, ball = unit(e[:, :3]), e[:, 3]
        t = 0.0015 + step(0, 0.035, c - EDGE) * thick * (0.28 + (0.50 + 0.75 * np.clip(n[:, 1], 0, 1)) * ball)
        p = v + n * t[:, None]
        own = np.arange(len(p))                                        # 太小的一星半点不要
        for _ in range(200):
            m, old = own[f].min(1), own.copy()
            for k in range(3):
                np.minimum.at(own, f[:, k], m)
            if (own == old).all():
                break
        area = np.linalg.norm(np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), axis=1) / 2
        much = np.bincount(own[f[:, 0]], area, len(p))
        f = f[much[own[f[:, 0]]] > 0.006 * min(size, 2)]
        used, inv = np.unique(f, return_inverse=True)
        return p[used], inv.reshape(-1, 3), n[used], ball[used], np.clip(c[used] / (2 * EDGE), 0, 1)
    lo, hi = 0.025, 0.40
    for _ in range(6):                                              # 找多细的格子正好这么多面
        cell = np.sqrt(lo * hi)
        lo, hi = (cell, hi) if len(shell(cell)[1]) > tris * 0.90 else (lo, cell)
    p, f, n, ball, full = shell(hi)
    print('　格子 %.1f 厘米，垫子 %d 面' % (hi * 100, len(f)))
    from scipy.spatial import cKDTree
    tree = cKDTree(p)
    clump = Clump(seed)

    def dress(q, g):
        k = tree.query(q)[1]
        a, b, c_, d_, k2 = paper(q, g, unit(smooth_normals(q, g) * 0.8 + n[k] * 0.2))
        return (a, b, c_, d_), 0.40 + 0.60 * ball[k][k2], full[k][k2]     # 两个小包中间的沟暗下去
    near, tone, much = dress(p, f)
    far, far_tone, far_much = dress(*fewer(p, f, int(tris * 0.32)))
    s = Patch(*near, much, far=far, shake=0.0)
    s.tone, s.far_tone, s.far_ride = tone, far_tone, far_much
    clump.add(s, phase=0.2, rank=0)
    beard(clump, *solid_part(p, f, n, full), int(tris * 0.10), lambda q: 0.020 + 0.055 * clump.r.uniform() ** 2, rank=0.5)
    return clump, foot


def put(name, near, far, out=None):
    out = os.path.join(out or os.path.join(OUT, 'kit'), 'models')
    os.makedirs(out, exist_ok=True)
    write_glb(os.path.join(out, name + '.glb'), 'zc_moss', [(name, near)])
    write_glb(os.path.join(out, name + '_far.glb'), 'zc_moss', [(name + '_far', far)])
    z = np.ptp(near['v'], axis=0)
    print('%s　%d 面，远处那份 %d　宽 %.2f 高 %.2f 厚 %.2f 米' % (name, len(near['f']), len(far['f']), *z))


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'a'
    if what == 'on':
        a = argparse.ArgumentParser()
        a.add_argument('_'); a.add_argument('stone'); a.add_argument('name')
        for k, d in dict(low=0.25, top=1.0, seed=5, tris=600, thick=0.018, lee=0.25, shy=0.0, drip=0.16).items():
            a.add_argument('--' + k, type=type(d), default=d)
        a.add_argument('--out'); a.add_argument('--piece', default=''); a.add_argument('--round', action='store_true')
        o = a.parse_args()
        c, foot = grow_on(o.stone, o.piece, o.seed, o.low, o.top, o.tris, o.thick, o.lee, o.shy, o.drip, round_=o.round)
        put(o.name, c.mesh(9999, ground=foot - 1), c.mesh(9999, far=True, ground=foot - 1), o.out)
    else:
        if 'tex' in what or not os.path.exists(os.path.join(OUT, 'kit', 'tex', 'zc_moss_alb.jpg')):
            write_maps('zc_moss', os.path.join(OUT, 'kit', 'tex'), 1024, 1, [(np.arange(1024 * 1024), felt(70).reshape(-1, 12))])
        if 'a' in what.replace('tex', ''):
            c = moss_a()
            put('zc_moss_a', c.mesh(9999, ground=-9), c.mesh(9999, far=True, ground=-9))
