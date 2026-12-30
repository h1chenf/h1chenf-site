"""草木的底子：怎么弯、怎么出网格、怎么记点色。每一丛长什么样写在各自的文件里（reed.py、lotus.py 这些），这里不管样子。

- 杆子、叶子、穗子都是按受力弯的：自己的重量、一直往左吹的风、泡软了的那一节。软的地方自己会折下去，不用手摆。
- 叶子是真的窄条，不镂空。面数花在弯得急的地方：先记下每一笔细细的走向，出网格时再按总面数挑几圈。
- 点色四路：红 = 跟着风走多少（根 0，梢 1），绿 = 随机数（高四位是哪一根杆子，低四位是哪一片叶子），蓝 = 叶子自己抖多少，
  透明那一路 = 根上和里头有多暗（1 不暗）。怎么用看 stage/shade/surface_plant.gdshader。
单位米，y 朝上，z 朝镜头，风从右往左（-x）。y = 0 是水面或者地面，水里的往下多长一截。"""
import os, sys
import numpy as np
import numba as nb
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lib import OUT, tangents, write_glb, write_maps, srgb        # noqa: E402,F401

N = 48                                  # 每一笔先算这么多段
UP = np.array([0.0, 1.0, 0.0])
LEFT = np.array([-1.0, 0.0, 0.0])
CAM = np.array([0.0, 0.0, 1.0])         # 镜头在这边


# ---------------- 乱数 ----------------

@nb.vectorize([nb.float64(nb.float64, nb.float64, nb.int64)], cache=True)
def noise(x, y, seed):
    """平滑的乱数，-1 到 1"""
    xi, yi = np.floor(x), np.floor(y)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = np.int64(xi), np.int64(yi)

    def h(i, j):
        v = (i * 374761393 + j * 668265263 + seed * 1442695041) & 0xffffffff
        v = ((v ^ (v >> 13)) * 1274126177) & 0xffffffff
        return ((v ^ (v >> 16)) & 0xffff) / 32767.5 - 1.0
    return (h(a, b) * (1 - fx) + h(a + 1, b) * fx) * (1 - fy) + (h(a, b + 1) * (1 - fx) + h(a + 1, b + 1) * fx) * fy


def fbm(x, y, seed, n=4, gain=0.5):
    a, t, w = 1.0, 0.0, 0.0
    for i in range(n):
        t = t + a * noise(x, y, seed + i * 17)
        w += a
        x, y, a = x * 2.03 + 3.1, y * 2.03 + 1.7, a * gain
    return t / w


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bell(x, w):
    return np.exp(-(x / w) ** 2)


def unit(x):
    x = np.asarray(x, float)
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def aim(lean, face=0.0):
    """起头朝哪儿：lean 离开竖直几度，face 往哪边（0 正左，90 朝镜头，180 正右，-90 往里）"""
    a, f = np.radians(lean), np.radians(face)
    return np.array([-np.sin(a) * np.cos(f), np.cos(a), np.sin(a) * np.sin(f)])


# ---------------- 弯 ----------------

@nb.njit(cache=True)
def _cross(a, b):
    return np.array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]])


@nb.njit(cache=True)
def _turn(d, k):
    """把 d 绕着 k 转 |k| 弧度"""
    a = np.sqrt(k[0] ** 2 + k[1] ** 2 + k[2] ** 2)
    if a < 1e-9:
        return d
    u = k / a
    c, s = np.cos(a), np.sin(a)
    r = d * c + _cross(u, d) * s + u * (u[0] * d[0] + u[1] * d[1] + u[2] * d[2]) * (1 - c)
    return r / np.sqrt(r[0] ** 2 + r[1] ** 2 + r[2] ** 2)


@nb.njit(cache=True)
def _bend(d0, soft, ei, load, sail, wind, curl, rounds):
    """一根软杆子自己找平衡。长度算 1。ei 每段多硬（根上 1），load 每段多重（平均 1），sail 每段多招风，curl 天生就弯的（每段一个转轴）。
    返回每段朝哪儿、每段弯了多少（带方向）。"""
    n = len(ei)
    ds = 1.0 / n
    q = np.zeros((n, 3))                                   # 每一段接下一段转了多少
    d = np.zeros((n + 1, 3))
    p = np.zeros((n + 1, 3))
    rest = np.zeros(n)
    acc = 0.0
    for i in range(n - 1, -1, -1):
        acc += (load[i] + np.sqrt(wind[0] ** 2 + wind[1] ** 2 + wind[2] ** 2) * sail[i]) * ds
        rest[i] = acc * (n - i) * ds                       # 这一点外头还挂着多少：越多越要慢慢来，不然来回甩
    for it in range(rounds):
        S = soft * min(1.0, (it + 1) / (rounds * 0.5))
        d[0] = d0
        for i in range(n):
            d[i + 1] = _turn(d[i], q[i])
            p[i + 1] = p[i] + (d[i] + d[i + 1]) * 0.5 * ds
        F = np.zeros(3)
        T = np.zeros(3)
        for i in range(n - 1, -1, -1):
            c = (p[i] + p[i + 1]) * 0.5
            e = d[i + 1]
            along = wind[0] * e[0] + wind[1] * e[1] + wind[2] * e[2]
            f = (wind - e * along * 0.85) * sail[i] * ds
            f[1] -= load[i] * ds
            F += f
            T += _cross(c, f)
            M = T - _cross(p[i], F)
            want = (S * M / ei[i] + curl[i]) * ds
            a = np.sqrt(want[0] ** 2 + want[1] ** 2 + want[2] ** 2)
            if a > 1.5:
                want *= 1.5 / a
            q[i] += (want - q[i]) / (1.0 + S * rest[i] * ds / ei[i] + S / 5.0)
    return d, q


class Path:
    """一笔的走向：点、朝哪儿、宽的那一向、已经走了几成"""
    def __init__(self, s, p, d, side, long):
        self.s, self.p, self.d, self.side, self.long = s, p, d, side, long

    def at(self, t):
        """走到 t 成的地方：点、朝向、宽的那一向"""
        f = lambda a: np.array([np.interp(t, self.s, a[:, k]) for k in range(3)])
        return f(self.p), unit(f(self.d)), unit(f(self.side))

    def cut(self, a, b):
        """只留 a 到 b 这一截"""
        t = np.linspace(a, b, N + 1)
        f = lambda x: np.stack([np.interp(t, self.s, x[:, k]) for k in range(3)], 1)
        return Path(np.linspace(0, 1, N + 1), f(self.p), unit(f(self.d)), unit(f(self.side)), self.long * (b - a))


def grow(root, d0, long, soft, wind=1.0, taper=0.35, power=3.0, head=0.0, weak=(), curl=0.0, wob=0.0, rng=None, floor=None, lee=LEFT, rounds=260):
    """长一笔。soft 多软（1 几乎直的，10 弯成弓，40 挂下来），wind 风有自己重量的几倍，taper 梢上剩几成粗，head 梢上挂多重的东西（自己重量的几倍），
    weak = [(走到几成, 软成几成)…] 泡软、压折的地方，curl 天生往背面卷多少，wob 小的歪扭，floor 碰到这个高度就贴着走"""
    s = (np.arange(N) + 0.5) / N
    ei = np.maximum(1 - (1 - taper) * s, 0.04) ** power
    for at, k in weak:
        i = min(int(at * N), N - 2)
        ei[i], ei[i + 1] = ei[i] * k, ei[i + 1] * k * 2.5
    load = np.maximum(1 - 0.75 * s, 0.05)
    load = load / load.mean()
    sail = np.ones(N)
    if head:
        tip = step(0.86, 1.0, s)
        load = load + head * tip / tip.mean()
        sail = sail + head * 0.9 * tip / tip.mean()
    d0 = unit(d0)
    side0 = np.cross(d0, UP) if abs(d0[1]) < 0.985 else np.cross(d0, LEFT + 0.2 * CAM)
    side0 = unit(side0)
    k0 = np.zeros((N, 3))
    k0 += side0 * (-curl) * (0.4 + 1.2 * s)[:, None]
    if wob and rng is not None:
        a, b = rng.uniform(0, 100, 2)
        k0 += np.stack([noise(s * 5 + a, s * 0 + 1.5, 3), noise(s * 4 + b, s * 0 + 7.5, 4), noise(s * 5 + a, s * 0 + 4.5, 5)], 1) * wob
    d, q = _bend(d0, float(soft), ei, load, sail, np.asarray(lee, float) * float(wind), k0, rounds)
    p = np.zeros((N + 1, 3))
    p[1:] = np.cumsum((d[:-1] + d[1:]) * 0.5, 0) * long / N
    p += np.asarray(root, float)
    if floor is not None:                                 # 碰着地：往下的那一份不要，顺着地面出去。从水底下长上来的，先出了水才算
        above = p[0, 1] >= floor - 0.02
        for i in range(N):
            v = p[i + 1] - p[i]
            low = floor + 0.004
            above = above or p[i + 1, 1] > low + 0.01
            if above and p[i + 1, 1] < low:
                v[1] = low - p[i, 1]
                hor = np.hypot(v[0], v[2])
                want = np.sqrt(max((long / N) ** 2 - v[1] ** 2, 1e-12))
                if hor > 1e-9:
                    v[0], v[2] = v[0] * want / hor, v[2] * want / hor
                p[i + 1:] += p[i] + v - p[i + 1]
        d = unit(np.gradient(p, axis=0))
    # 叶子只会顺着薄的那一向弯：宽的那一向就是转轴
    ax = np.concatenate([q, q[-1:]])
    big = np.linalg.norm(ax, axis=1)
    ref = side0.copy()
    out = np.zeros((N + 1, 3))
    for i in range(N + 1):
        a = ax[i] if np.dot(ax[i], ref) >= 0 else -ax[i]
        out[i] = a * min(1.0, big[i] / 0.01) + ref * 0.02
        ref = unit(out[i] * 0.25 + ref * 0.75)
        out[i] = ref
    k = np.ones(9) / 9
    out = np.stack([np.convolve(np.pad(out[:, j], 4, mode='edge'), k, 'valid') for j in range(3)], 1)
    out = unit(out - d * np.einsum('ij,ij->i', out, d)[:, None])
    return Path(np.linspace(0, 1, N + 1), p, d, out, long)


def twisted(path, turn, show=0.55):
    """宽的那一向绕着走向拧 turn 度（每个点一个数）。侧着对镜头的地方只剩一条线，所以至少转到露出 show 成宽"""
    d, side = path.d, path.side
    up = np.cross(side, d)
    t = np.radians(np.broadcast_to(turn, len(d)))[:, None]
    ax = side * np.cos(t) + up * np.sin(t)
    if show > 0:
        flat = unit(np.cross(d, CAM))                      # 整片正对镜头时宽的那一向
        got = np.einsum('ij,ij->i', ax, flat)
        sg = np.where(got >= 0, 1.0, -1.0)
        for i in range(1, len(sg)):                        # 中途不翻面
            if abs(got[i]) < show and abs(got[i - 1]) < 1.01:
                sg[i] = sg[i - 1]
        need = np.clip((show - got * sg) / show, 0, 1)
        need = np.convolve(np.pad(need, 4, mode='edge'), np.ones(9) / 9, 'valid')
        ax = unit(ax * (1 - need[:, None]) + flat * (sg * need)[:, None])
    ax = unit(ax - d * np.einsum('ij,ij->i', ax, d)[:, None])
    return ax


# ---------------- 一笔一笔记下来，最后一起出网格 ----------------

class Ribbon:
    """窄条。cols = 2 两边各一点，3 中间多一道折"""
    def __init__(self, path, wide, tile, turn, cols=2, fold=0.0, round_=0.35, show=0.55, lean_uv=(0.0, 1.0), v0=0.0, v1=1.0):
        self.path, self.wide, self.cols, self.fold, self.round = path, wide, cols, fold, round_
        self.ax = twisted(path, turn, show)
        self.nn = unit(np.cross(self.ax, path.d))
        self.tile, self.across, self.v0, self.v1 = tile, lean_uv, v0, v1
        w = wide[:, None] / 2
        self.edges = np.concatenate([path.p - self.ax * w, path.p + self.ax * w], 1)
        self.point = wide[-1] < 1e-4                       # 梢上收成一个尖

    def tris(self, k):
        return (k - 1) * 2 * (self.cols - 1) - (self.cols - 1 if self.point else 0)

    def emit(self, idx, fat=1.0):
        P, ax, nn, w = self.path.p[idx], self.ax[idx], self.nn[idx], self.wide[idx] * fat
        s, m, c = self.path.s[idx], len(idx), self.cols
        g = np.linspace(-1, 1, c)
        off = ax[:, None] * (g[None, :, None] * w[:, None, None] / 2)
        if c == 3:
            off[:, 1] -= nn * (self.fold * w)[:, None]
        v = (P[:, None] + off).reshape(-1, 3)
        n = unit(nn[:, None] + ax[:, None] * (g * self.round)[None, :, None]).reshape(-1, 3)
        x0, y0, x1, y1 = self.tile
        a, b = self.across
        u = np.tile(x0 + (x1 - x0) * (a + (b - a) * (g + 1) / 2), m)
        vv = np.repeat(y1 + (y0 - y1) * (self.v0 + (self.v1 - self.v0) * s), c)
        f = []
        for i in range(m - 1):
            for j in range(c - 1):
                q = i * c + j
                if self.point and i == m - 2:
                    f.append([q, q + 1, q + c + (1 if c == 3 else j)])
                else:
                    f += [[q, q + 1, q + c + 1], [q, q + c + 1, q + c]]
        return v, n, np.stack([u, vv], 1), np.array(f), np.repeat(s, c)


class Tube:
    """圆杆"""
    def __init__(self, path, rad, tile, sides=4, flat=None, v0=0.0, v1=1.0, cap=False):
        self.path, self.rad, self.tile, self.sides, self.v0, self.v1, self.cap = path, rad, tile, sides, v0, v1, cap
        self.now = sides                                             # 这一回出几个棱：远处那份少两个
        self.flat = np.ones(len(path.s)) if flat is None else flat       # 压扁了的地方
        self.side = path.side
        self.up = unit(np.cross(path.side, path.d))
        self.edges = np.concatenate([path.p - self.side * rad[:, None], path.p + self.up * rad[:, None]], 1)

    def tris(self, k):
        return (k - 1) * 2 * self.now + (self.now - 2 if self.cap else 0)

    def emit(self, idx, fat=1.0):
        P, r, s, m, c = self.path.p[idx], self.rad[idx] * fat, self.path.s[idx], len(idx), self.now
        q = np.arange(c + 1) * 2 * np.pi / c + 0.4
        puff = np.pi / (c * np.sin(np.pi / c))             # 棱柱比圆瘦，补回来
        o = np.cos(q)[None, :, None] * self.side[idx][:, None] + (np.sin(q)[None, :] * self.flat[idx][:, None])[:, :, None] * self.up[idx][:, None]
        v = (P[:, None] + o * (r * puff)[:, None, None]).reshape(-1, 3)
        n = unit(o.reshape(-1, 3))
        x0, y0, x1, y1 = self.tile
        u = np.tile(x0 + (x1 - x0) * np.arange(c + 1) / c, m)
        vv = np.repeat(y1 + (y0 - y1) * (self.v0 + (self.v1 - self.v0) * s), c + 1)
        f = []
        for i in range(m - 1):
            for j in range(c):
                a = i * (c + 1) + j
                f += [[a, a + 1, a + c + 2], [a, a + c + 2, a + c + 1]]
        if self.cap:
            a = (m - 1) * (c + 1)
            f += [[a, a + j, a + j + 1] for j in range(1, c - 1)]
        return v, n, np.stack([u, vv], 1), np.array(f), np.repeat(s, c + 1)


class Patch:
    """现成的一块网格：荷叶、莲蓬、苔、一把尖。far 是给远处那份用的；ride、shake 每个点一个数"""
    def __init__(self, v, f, n, uv, ride, far=None, shake=1.0):
        self.m, self.ride, self.far, self.shake = (v, f, n, uv), ride, far, shake

    def tris(self, k):
        return len(self.m[1])


def spikes(roots, ways, wide, tile, ride, rng):
    """一把单个三角的尖：穗毛、撕开的纤维、苔的须。roots 根，ways 从根到尖，wide 根上多宽。一个尖一个三角"""
    roots, ways = np.asarray(roots, float), np.asarray(ways, float)
    m = len(roots)
    wide = np.broadcast_to(wide, m)
    flat = np.cross(unit(ways), CAM)
    flat = unit(np.where(np.linalg.norm(flat, axis=1, keepdims=True) > 0.2, flat, LEFT))
    flat = unit(flat + CAM * rng.uniform(-0.6, 0.6, (m, 1)))
    v = np.stack([roots - flat * wide[:, None] / 2, roots + flat * wide[:, None] / 2, roots + ways], 1).reshape(-1, 3)
    n = unit(np.cross(flat, ways) * rng.choice([-1.0, 1.0], (m, 1)))
    x0, y0, x1, y1 = tile
    a = rng.uniform(0, 0.55, m)
    b = a + rng.uniform(0.30, 0.45, m)
    uv = np.stack([np.stack([x0 + (x1 - x0) * a, np.full(m, y1)], 1), np.stack([x0 + (x1 - x0) * b, np.full(m, y1)], 1), np.stack([x0 + (x1 - x0) * (a + b) / 2, np.full(m, y0)], 1)], 1).reshape(-1, 2)
    f = np.arange(3 * m).reshape(-1, 3)
    r = np.asarray(ride, float)
    ride = np.repeat(np.broadcast_to(r, m), 3) if r.ndim < 2 else r.reshape(-1)
    return Patch(v, f, np.repeat(n, 3, 0), uv, ride, shake=np.tile([0.3, 0.3, 1.0], m))


def order(stroke):
    """这一笔放几圈、放在哪儿：每回把差得最多的那一段劈开。返回劈的先后和劈完还差多少（米）"""
    e = stroke.edges
    s = stroke.path.s
    n = len(s)

    def worst(a, b):
        if b - a < 2:
            return 0.0, a
        t = ((s[a + 1:b] - s[a]) / (s[b] - s[a]))[:, None]
        g = e[a + 1:b] - (e[a] * (1 - t) + e[b] * t)
        r = np.maximum(np.linalg.norm(g[:, :3], axis=1), np.linalg.norm(g[:, 3:], axis=1))
        k = int(np.argmax(r))
        return float(r[k]), a + 1 + k
    segs = [(worst(0, n - 1), 0, n - 1)]
    out, left = [0, n - 1], [segs[0][0][0]]
    for _ in range(18):
        segs.sort(key=lambda z: -z[0][0])
        (r, k), a, b = segs.pop(0)
        if r <= 1e-5:
            break
        out.append(k)
        segs += [(worst(a, k), a, k), (worst(k, b), k, b)]
        left.append(max(z[0][0] for z in segs))
    return out, left


class Clump:
    """一丛。往里加笔画，最后 mesh(面数) 出网格"""
    def __init__(self, seed):
        self.r = np.random.default_rng(seed)
        self.strokes = []

    def add(self, stroke, ride=(0.0, 1.0), phase=0.0, flutter=0.0, rank=None, dark=1.0, least=1, heed=1.0):
        """ride = 根上、梢上各跟着风走多少（两头都搭着的就给一个函数：走到几成，跟风走多少）；flutter 梢上自己抖多少；rank 远处那份留不留（0 一定留，越大越先扔）；
        least 至少分几截；heed 有多在意它圆不圆（根上那团黑的里头不用圆）"""
        if not isinstance(stroke, Patch):                          # 现成的网格自己带着每个点跟风走多少，别盖掉
            stroke.ride = ride
        stroke.flutter = flutter
        stroke.phase = (int(phase * 15.999) * 16 + int(self.r.integers(16))) / 255.0      # 高四位是哪一根，低四位是哪一片
        stroke.rank = self.r.uniform(0.05, 1) if rank is None else rank
        stroke.dark, stroke.least = dark, least
        if not isinstance(stroke, Patch):
            stroke.order, stroke.left = order(stroke)
            stroke.left = [x * heed for x in stroke.left]
        self.strokes.append(stroke)
        return stroke

    def pick(self, target, fat, keep):
        """差多少算看不出来：二分着找，找到总面数正好"""
        todo = [x for x in self.strokes if x.rank <= keep]
        fixed = sum((len(x.far[1]) if fat > 1.01 and x.far is not None else len(x.m[1])) for x in todo if isinstance(x, Patch))
        lines = [x for x in todo if not isinstance(x, Patch)]

        def rings(eps):
            out = []
            for x in lines:
                k = next((i for i, l in enumerate(x.left) if l <= eps), len(x.left) - 1)
                k = min(max(k, x.least - (2 if fat > 1.01 else 1)), len(x.order) - 2)
                out.append(np.sort(np.array(x.order[:max(k, 0) + 2])))
            return out
        lo, hi = 1e-4, 0.4
        for _ in range(26):
            mid = np.sqrt(lo * hi)
            got = fixed + sum(x.tris(len(i)) for x, i in zip(lines, rings(mid)))
            lo, hi = (mid, hi) if got > target else (lo, mid)
        return todo, dict(zip([id(x) for x in lines], rings(hi))), hi

    def mesh(self, target, far=False, fat=None, keep=None, ao=(0.55, 1.0), deep=0.35, ground=0.0):
        """target 多少面；far = 远处那一份：细碎的扔掉，剩下的宽一点"""
        fat = fat or (1.35 if far else 1.0)
        keep = keep or (0.42 if far else 1.0)
        for x in self.strokes:
            if isinstance(x, Tube):
                x.now = max(3, x.sides - 2) if far else x.sides
        todo, rings, eps = self.pick(target, fat, keep)
        V, Nn, U, C, F, count = [], [], [], [], [], 0
        for x in todo:
            if isinstance(x, Patch):
                v, f, n, uv = x.far if far and x.far is not None else x.m
                distant = far and x.far is not None
                ride, shake = [np.broadcast_to(np.asarray(getattr(x, 'far_' + k, getattr(x, k)) if distant else getattr(x, k), float), len(v)) for k in ('ride', 'shake')]
                tone = getattr(x, 'far_tone' if distant else 'tone', 1.0)
                c = np.stack([ride, np.full(len(v), x.phase), shake * x.flutter, np.full(len(v), x.dark) * tone], 1)
            else:
                v, n, uv, f, s = x.emit(rings[id(x)], fat if isinstance(x, Ribbon) else 1 + (fat - 1) * 0.5)
                go = x.ride(s) if callable(x.ride) else x.ride[0] + (x.ride[1] - x.ride[0]) * s ** 1.5
                c = np.stack([go, np.full(len(v), x.phase), x.flutter * s ** 1.3, np.full(len(v), x.dark)], 1)
            V.append(v); Nn.append(n); U.append(uv); C.append(c); F.append(np.asarray(f, np.int64) + count)
            count += len(v)
        v, n, uv, c, f = [np.concatenate(x) for x in (V, Nn, U, C, F)]
        f = keep_real(v, f)
        shade = occlusion(v, f, ground)
        c[:, 3] *= np.clip(ao[0] + (ao[1] - ao[0]) * shade, 0, 1) * (1 - deep * step(0.35, 0.0, v[:, 1] - ground))
        c = np.clip(c, 0, 1)
        m = dict(v=v.astype(np.float32), n=n.astype(np.float32), uv=uv.astype(np.float32), col=c.astype(np.float32), f=f.astype(np.int32))
        m['t'] = tangents(m['v'], m['f'], m['uv'], m['n'])
        m['eps'] = eps
        return m


def keep_real(v, f):
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    return f[a > 1e-10]


# ---------------- 里头有多暗 ----------------

@nb.njit(cache=True, parallel=True)
def _march(at, grid, lo, cell, dirs, wt, far, thick):
    out = np.zeros(len(at))
    nx, ny, nz = grid.shape
    for i in nb.prange(len(at)):
        t = 0.0
        for k in range(len(dirs)):
            sm = 0.0
            for j in range(1, far + 1):
                q = at[i] + dirs[k] * cell * (j + 0.35)
                a, b, c = int((q[0] - lo[0]) / cell), int((q[1] - lo[1]) / cell), int((q[2] - lo[2]) / cell)
                if a < 0 or b < 0 or c < 0 or a >= nx or b >= ny or c >= nz:
                    break
                sm += grid[a, b, c]
            t += wt[k] * np.exp(-thick * sm)
        out[i] = t
    return out


def occlusion(v, f, ground=0.0, cell=0.03, reach=0.75, thick=0.55):
    """把整丛撒进格子，从每个点往天上看，叶子叠得越多越暗。1 = 全敞着"""
    lo, hi = v.min(0) - cell, v.max(0) + cell
    dim = np.ceil((hi - lo) / cell).astype(int) + 1
    g = np.zeros(int(np.prod(dim)))
    p = v[f]
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
    k = np.clip((area / (cell * cell) * 4).astype(int) + 1, 1, 60)
    tri = np.repeat(np.arange(len(f)), k)
    r = np.random.default_rng(1)
    a, b = r.uniform(size=len(tri)), r.uniform(size=len(tri))
    a, b = np.where(a + b > 1, 1 - a, a), np.where(a + b > 1, 1 - b, b)
    q = p[tri, 0] + (p[tri, 1] - p[tri, 0]) * a[:, None] + (p[tri, 2] - p[tri, 0]) * b[:, None]
    ix = np.floor((q - lo) / cell).astype(int)
    np.add.at(g, ix[:, 0] * dim[1] * dim[2] + ix[:, 1] * dim[2] + ix[:, 2], (area / k)[tri] / (cell * cell))
    g = g.reshape(dim)
    j = np.arange(22) + 0.5
    ph, y = j * 2.399963, 1 - j / 22 * 1.15                # 往上半边看，稍微看一点平的
    rr = np.sqrt(np.maximum(1 - y * y, 0))
    dirs = np.stack([np.cos(ph) * rr, y, np.sin(ph) * rr], 1)
    wt = np.clip(0.35 + dirs[:, 1], 0.05, None)
    return _march(v.astype(float), g, lo, cell, dirs, wt / wt.sum(), int(reach / cell), thick)


# ---------------- 贴图 ----------------

class Atlas:
    """一张图上一竖条一种叶子：底下是根，上头是梢。竖条里也能上下叠几块短的"""
    def __init__(self, high, wide):
        self.full = np.zeros((high, wide, 12), np.float32)
        self.full[:, :, 3], self.full[:, :, 4], self.full[:, :, 8] = 1, 1, 0.8
        self.H, self.W, self.x, self.where = high, wide, 0, {}

    def box(self, name, x, y, wide, high, paint, gap=2):
        """在 (x, y) 这一块画一样。画的函数收 (宽, 高)，返回 dict(c 颜色, h 高低毫米, rough, damp, ao, real=(真的宽, 真的长) 毫米)"""
        t = paint(wide, high)
        assert y + high <= self.H and x + wide <= self.W, '贴图放不下：' + name
        mw, ml = t['real']
        h = t['h']
        gx = np.gradient(h, axis=1) / (mw / wide)
        gy = -np.gradient(h, axis=0) / (ml / high)              # 图从上往下数，往梢上是正的
        o = self.full[y:y + high, x:x + wide]
        o[:, :, 1:4] = unit(np.stack([-gx, -gy, np.ones_like(h)], 2))
        c = np.asarray(t['c'])
        o[:, :, 5:8] = np.clip(c if c.ndim == 3 else c[:, :, None], 0.006, 0.75)
        o[:, :, 4], o[:, :, 8], o[:, :, 9] = np.clip(t['ao'], 0, 1), np.clip(t['rough'], 0.22, 1), np.clip(t['damp'], 0, 1)
        self.where[name] = ((x + gap) / self.W, (y + gap) / self.H, (x + wide - gap) / self.W, (y + high - gap) / self.H)

    def column(self, wide, *parts, gap=2):
        """一竖条，parts = (名字, 高几个像素, 画的函数)…"""
        y, x0 = 0, self.x
        for name, high, paint in parts:
            self.box(name, x0, y, wide, high, paint, gap)
            y += high
        if y < self.H:
            self.full[y:, x0:x0 + wide] = self.full[y - 1:y, x0:x0 + wide]
        self.x += wide

    def write(self, name, folder):
        if 0 < self.x < self.W:
            self.full[:, self.x:] = self.full[:, self.x - 1:self.x]
        write_maps(name, folder, (self.H, self.W), 1, [(np.arange(self.H * self.W), self.full.reshape(-1, 12))])
        return self.full


def save(name, atlas, near, far=None, out=None, tex=None):
    """出一件：贴图、近处那份、远处那份（另一个文件，材质名一样）。tex 借别件的贴图，就只出网格"""
    out = out or os.path.join(OUT, 'kit')
    if tex is None:
        atlas.write(name, os.path.join(out, 'tex'))
    write_glb(os.path.join(out, 'models', name + '.glb'), tex or name, [(name, near)])
    if far is not None:
        write_glb(os.path.join(out, 'models', name + '_far.glb'), tex or name, [(name + '_far', far)])
    z = near['v'].max(0) - near['v'].min(0)
    print('%s　%d 面%s　宽 %.2f 高 %.2f（水面、地面往上 %.2f） 厚 %.2f 米　左 %.2f 右 %.2f　面上差 %.1f 毫米' % (
        name, len(near['f']), '，远处那份 %d' % len(far['f']) if far is not None else '', z[0], z[1], near['v'][:, 1].max(), z[2], near['v'][:, 0].min(), near['v'][:, 0].max(), near['eps'] * 1000))
