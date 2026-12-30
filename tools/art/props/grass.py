#!/usr/bin/env python3
"""草：grass.py [--out 文件夹]。两丛：甲高的，几根秆子顶着湿透的穗子，一根折了；乙矮的，贴着石头脚、路边用。
每片叶子都是真的窄条，不镂空，所以颜色图照旧是 .jpg。全朝左倒（常年的风从右往左），有长有短、有折的，不摊成扇子。
点色：红 = 这一点让风吹动多少（根上 0，梢上 1），绿 = 每片错开多少，风吹起来才不齐。"""
import argparse
from lib import *

S, WIDE = 1024, 512                                             # 叶子又窄又长：横着的像素别比顺着的密太多，不然远看断成一节一节
# 贴图从左到右一竖条一种，底下是根、上头是梢：名字、多宽
STRIPS = [('叶甲', 56), ('叶乙', 56), ('叶丙', 56), ('叶丁', 56), ('暗叶', 48), ('枯叶', 48), ('秆', 48), ('穗甲', 52), ('穗乙', 52), ('茬', 40)]


def lattice(x, y, seed):
    """平滑的乱数，-1 到 1"""
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

    def h(a, b):
        v = (a * 374761393 + b * 668265263 + seed * 2147483647) & 0xffffffff
        v = ((v ^ (v >> 13)) * 1274126177) & 0xffffffff
        return ((v ^ (v >> 16)) & 0xffff) / 32767.5 - 1.0
    return (h(xi, yi) * (1 - fx) + h(xi + 1, yi) * fx) * (1 - fy) + (h(xi, yi + 1) * (1 - fx) + h(xi + 1, yi + 1) * fx) * fy


def fbm(x, y, seed, n=4):
    a, t = 1.0, 0.0
    for i in range(n):
        t, x, y, a = t + a * lattice(x, y, seed + i * 17), x * 2.03, y * 2.03, a * 0.5
    return t / 1.9


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bell(x, w):
    return np.exp(-(x / w) ** 2)


# ---------------- 贴图 ----------------

def strip(kind, w, seed):
    """一种叶子。x 横着 -1 到 1，s 从根到梢 0 到 1。返回颜色、高低（毫米）、糙、湿、缝暗，还有这一条真的有多宽多长（毫米）"""
    x = (np.arange(w) + 0.5) / w * 2 - 1
    s = 1 - (np.arange(S) + 0.5) / S
    x, s = np.meshgrid(x, s)
    sway = x + 0.05 * lattice(s * 7, s * 0 + 3.3, seed)
    fibre = fbm(sway * 9, s * 9, seed + 1, 3) * 0.7 + fbm(sway * 20, s * 26, seed + 2, 2) * 0.3
    if kind.startswith('叶') or kind in ('枯叶', '暗叶'):
        dead, dim = kind == '枯叶', kind == '暗叶'
        # 中间一道主脉凹下去，两边一根一根平行的细脉；边上往上卷
        vein = 0.5 + 0.5 * np.cos(np.abs(sway) * np.pi * 2 * 3.5 + 0.7 * lattice(s * 5, np.sign(sway) * 2 + 7, seed + 3))
        rib = bell(sway, 0.11)
        h = 0.09 * vein - 0.55 * rib + 0.12 * bell(np.abs(sway) - 0.22, 0.09) + 0.70 * np.abs(x) ** 3 + 0.06 * fibre
        old = step(-0.25, 0.55, fbm(sway * 1.3, s * 3.2, seed + 4) + 1.5 * (s - 0.62) + (0.9 if dead else {'叶甲': -0.10, '叶乙': 0.20, '叶丙': 0.45, '叶丁': 0.05, '暗叶': -0.30}[kind]))      # 黄了几成：从梢往下黄
        h = h + old * (0.10 * lattice(sway * 2.2, s * 95, seed + 5) + 0.16 * lattice(sway * 0.8, s * 30, seed + 6))                       # 干了就皱
        green, dry = np.array([0.080, 0.096, 0.046]), np.array([0.250, 0.217, 0.150])
        c = green * (1 - old[..., None]) + dry * old[..., None]
        t = (1 + 0.30 * fibre + 0.20 * (vein - 0.5)) * (1 - 0.35 * rib) * (1 + 0.25 * step(0.55, 0.95, np.abs(x)) * (1 - old))
        # 斑：顺着脉长的长点子，外头一圈浅
        for k in range(26 if dead else 15):
            r = np.random.default_rng(seed * 97 + k)
            cx, cs, a, b = r.uniform(-0.9, 0.9), r.uniform(0.12, 0.98), r.uniform(0.05, 0.17), r.uniform(0.004, 0.018)
            q = np.sqrt(((sway - cx) / a) ** 2 + ((s - cs) / b) ** 2) + 0.25 * lattice(sway * 9, s * 160, seed + k)
            t = t * (1 - 0.72 * step(1.0, 0.65, q)) * (1 + 0.22 * bell(q - 1.35, 0.25))
        # 根上一团黑，越往梢越亮：远看是黑的里头挑出几笔。只给梢留亮
        foot = step(0.93, 0.38, s + 0.05 * fibre)
        c = c * t[..., None] * (1 - 0.86 * foot)[..., None] * (1 + 0.45 * step(0.70, 0.98, s))[..., None]
        if dead or dim:
            c = c * 0.42
        elif kind in ('叶丙', '叶丁'):                                  # 一半的叶子整片是暗的，另一半才留亮：远看是一团黑，上头挑出几笔
            c = c * (0.40 + 0.25 * step(0.80, 0.98, s))[..., None]
        # 水顺着主脉淌：一段一段的，很滑，亮就亮在这儿
        run = step(0.34, 0.10, np.abs(sway + 0.06 * lattice(s * 12, s * 0 + 1, seed + 9))) * step(-0.15, 0.25, lattice(s * 13, s * 0 + 5, seed + 10))
        rough = 0.62 + 0.14 * old + 0.10 * fibre - 0.34 * run
        damp = 0.35 + 0.45 * run + 0.35 * foot
        # 逆光里湿叶子会一根根反白，整丛就花了：暗的那一半和下半截都不反光，只留梢上几笔
        mute = np.maximum(1.0 if dead or dim or kind in ('叶丙', '叶丁') else 0.0, step(0.80, 0.55, s))
        rough, damp = rough + (0.93 - rough) * mute, damp * (1 - 0.92 * mute)
        ao = (1 - 0.45 * rib) * (1 - 0.65 * foot)
        return c, h, rough, damp, ao, (12.0, 700.0)
    if kind == '秆':                                                  # 圆的，一节一节，节上一圈箍，箍下头发黑
        h = 0.03 * lattice(sway * 3, s * 6, seed + 4)                    # 秆子远看只有一两个像素宽，面上别做花
        c = np.array([0.215, 0.193, 0.140]) * (1 + 0.26 * fibre)[..., None]
        for k in range(6):
            at = 0.10 + 0.155 * k + 0.02 * lattice(np.array(k * 3.7), np.array(1.5), seed)
            g = s - at
            h = h + 0.45 * bell(g, 0.0035) - 0.20 * bell(g - 0.007, 0.004)
            c = c * (1 - 0.60 * bell(g + 0.011, 0.012) - 0.35 * bell(g - 0.006, 0.003))[..., None]
        foot = step(0.42, 0.06, s + 0.04 * fibre)
        c = c * (1 - 0.86 * foot)[..., None]
        return c, h, 0.55 + 0.12 * fibre, 0.35 + 0.4 * foot, 1 - 0.6 * foot, (28.0, 1300.0)
    if kind.startswith('穗'):                                         # 湿透的穗子：一绺一绺黏在一块，绺尖发白
        lock = lattice(sway * 3.4 + 0.8 * lattice(s * 4, s * 0, seed + 1), s * 3.0, seed + 2)
        hair = fbm(sway * 9 + 2.2 * s, s * 13, seed + 3, 3)
        h = 0.55 * lock + 0.38 * hair
        t = 0.125 * (1 + 0.75 * hair + 0.45 * lock) * (0.55 + 0.95 * step(0.15, 1.0, s))
        c = np.array([1.06, 1.0, 0.88]) * np.clip(t, 0.03, 0.5)[..., None]
        return c, h, 0.66 - 0.18 * step(0.1, 0.5, lock), 0.55 + 0.2 * step(0.0, 0.4, -lock), 0.55 + 0.45 * step(-0.5, 0.3, h), (9.0, 80.0)
    # 茬：折断的地方，撕开的纤维，浅
    h = 0.30 * fibre + 0.25 * lattice(sway * 7, s * 2, seed + 1)
    c = np.array([0.32, 0.29, 0.225]) * (1 + 0.45 * fibre)[..., None] * (0.45 + 0.55 * step(0.0, 0.5, s))[..., None]
    return c, h, 0.80 + 0.1 * fibre, 0.3 + 0 * s, 0.7 + 0.3 * step(0, 0.4, s), (12.0, 70.0)


def maps():
    full = np.zeros((S, WIDE, 12), np.float32)
    full[:, :, 3], full[:, :, 4], full[:, :, 8] = 1, 1, 0.8
    x, where = 0, {}
    for i, (kind, w) in enumerate(STRIPS):
        c, h, rough, damp, ao, (mw, ml) = strip(kind, w, 31 + i * 7)
        gx = np.gradient(h, axis=1) / (mw / w)
        gy = -np.gradient(h, axis=0) / (ml / S)                      # 图是从上往下数的，往梢上是正的
        n = np.stack([-gx, -gy, np.ones_like(h)], 2)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        full[:, x:x + w, 1:4] = n
        full[:, x:x + w, 4], full[:, x:x + w, 8], full[:, x:x + w, 9] = np.clip(ao, 0, 1), np.clip(rough, 0.2, 1), np.clip(damp, 0, 1)
        full[:, x:x + w, 5:8] = np.clip(c, 0.012, 0.7)
        where[kind] = ((x + 2.5) / WIDE, (x + w - 2.5) / WIDE)
        x += w
    assert x <= WIDE, x
    full[:, x:] = full[:, x - 1:x]
    return full, where


# ---------------- 一片一片长出来 ----------------

class Clump:
    def __init__(self, seed, where):
        self.r = np.random.default_rng(seed)
        self.where = where
        self.v, self.n, self.uv, self.col, self.f, self.count = [], [], [], [], [], 0

    def path(self, root, long, lean, face, droop, power=1.8, kink=None, steps=48, wob=0.05, flat=False):
        """在一个竖着的面里弯：lean 起头歪几度，droop 一路再弯几度，face 往哪边倒（度，0 正左，90 朝镜头）。kink = (走到几成, 折几度)"""
        r = self.r
        s = np.linspace(0, 1, steps + 1)
        a = lean + droop * s ** power
        if kink:
            a = a + kink[1] * step(kink[0] - 0.012, kink[0] + 0.012, s) - droop * 0.6 * np.clip(s - kink[0], 0, 1)
        k1, k2 = r.uniform(0, 100), r.uniform(0, 100)
        a = np.radians(a + 9 * lattice(s * 3.1 + k1, s * 0, 5))
        fc = np.radians(face + 16 * lattice(s * 2.3 + k2, s * 0, 6))
        d = np.stack([-np.sin(a) * np.cos(fc), np.cos(a), np.sin(a) * np.sin(fc)], 1)
        p = np.concatenate([[root], root + np.cumsum((d[:-1] + d[1:]) * 0.5 * long / steps, 0)])
        low = 0.004 + 0.006 * r.uniform()
        p[1:, 1] = np.where(p[1:, 1] < low, low + 0.25 * np.minimum(p[1:, 1] - low, 0) * 0, p[1:, 1])      # 碰到地就贴着地走
        d = np.gradient(p, axis=0)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        side = np.stack([np.sin(fc), 0 * fc, np.cos(fc)], 1)              # 叶子天生平着弯，宽的那一向横在弯的面外头
        return s, p, d, side

    def pick(self, s, d, rings):
        """弯得急的地方多放几圈"""
        turn = np.r_[0, np.linalg.norm(np.diff(d, axis=0), axis=1)]
        c = np.cumsum(turn * 1.1 + 1.0 / len(s))
        return np.unique(np.searchsorted(c, np.linspace(c[0], c[-1], rings)).clip(0, len(s) - 1))

    def add(self, v, n, uv, col, f):
        self.v.append(v); self.n.append(n); self.uv.append(uv); self.col.append(col); self.f.append(np.asarray(f) + self.count)
        self.count += len(v)

    def blade(self, root, long, wide, lean, face, droop, kind, rings=6, twist=(55, 60), power=1.8, kink=None, soft=1.0, blunt=0.0, s0=0.0, s1=1.0, stiff=None):
        r = self.r
        s, p, d, side = self.path(np.asarray(root, float), long, lean, face, droop, power, kink)
        i = self.pick(s, d, rings)
        s, p, d, side = s[i], p[i], d[i], side[i]
        m = len(s)
        up = np.cross(side, d)
        up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-9)
        t = np.radians(twist[0] + twist[1] * s)[:, None]
        ax = side * np.cos(t) + up * np.sin(t)
        nn = np.cross(ax, d)
        nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        w = wide * (0.62 + 0.38 * step(0, 0.25, s)) * np.maximum(1 - np.clip((s - 0.40) / 0.60, 0, 1) ** 2.1, blunt)
        u0, u1 = self.where[kind]
        v = np.stack([p - ax * w[:, None] / 2, p + ax * w[:, None] / 2], 1).reshape(-1, 3)
        n = np.stack([nn - ax * 0.38, nn + ax * 0.38], 1).reshape(-1, 3)      # 两边各往外歪一点，看着是鼓的
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        vv = 1 - (s0 + (s1 - s0) * s) * 0.996 - 0.002
        uv = np.stack([np.tile([u0, u1], m), np.repeat(vv, 2)], 1)
        base = np.zeros(m) if stiff is None else np.full(m, stiff)
        c = np.stack([np.repeat(np.clip(base + soft * s ** 1.6 * min(long / 0.9, 1.0) ** 0.5, 0, 1), 2), np.full(2 * m, r.uniform()), np.zeros(2 * m), np.ones(2 * m)], 1)
        f = []
        for k in range(m - 1):
            a = 2 * k
            f += [[a, a + 1, a + 3], [a, a + 3, a + 2]]
        if blunt <= 0:                                                 # 梢尖收成一个点
            f = f[:-2] + [[2 * m - 4, 2 * m - 3, 2 * m - 1]]
        self.add(v, n, uv, c, f)
        return p, d

    def stem(self, root, long, thick, lean, face, droop, rings=6, kink=None, power=1.8, soft=0.7, tip=0.55, cut=1.0):
        """秆子：三面的细管"""
        s, p, d, side = self.path(np.asarray(root, float), long, lean, face, droop, power, kink)
        i = self.pick(s, d, rings)
        s, p, d, side = s[i], p[i], d[i], side[i]
        m = len(s)
        up = np.cross(side, d)
        up /= np.linalg.norm(up, axis=1, keepdims=True)
        q = np.arange(4) * 2 * np.pi / 3 + 0.5
        o = np.cos(q)[None, :, None] * side[:, None] + np.sin(q)[None, :, None] * up[:, None]
        rad = thick / 2 * 1.2 * (1 + (tip - 1) * s)
        v = (p[:, None] + o * rad[:, None, None]).reshape(-1, 3)
        u0, u1 = self.where['秆']
        uv = np.stack([np.tile(u0 + (u1 - u0) * np.arange(4) / 3, m), np.repeat(1 - s * cut * 0.996 - 0.002, 4)], 1)
        ph = self.r.uniform()
        c = np.stack([np.repeat(soft * s ** 1.7, 4), np.full(4 * m, ph), np.zeros(4 * m), np.ones(4 * m)], 1)
        f = []
        for k in range(m - 1):
            for j in range(3):
                a = 4 * k + j
                f += [[a, a + 1, a + 5], [a, a + 5, a + 4]]
        n = o.reshape(-1, 3) * 0.35 + np.array([0.0, 0.10, 0.65])           # 朝向往镜头那边收：不然逆光一半白一半黑，远看断成一截一截
        self.add(v, n / np.linalg.norm(n, axis=1, keepdims=True), uv, c, f)
        return p, d, ph, soft

    def head(self, at, d, long, phase, soft, strands=16, wide=0.0115, droop=62):
        """穗子：湿透了，一绺一绺往下坠，全挂在背风那一侧"""
        r = self.r
        lean = np.degrees(np.arccos(np.clip(d[1], -1, 1)))
        s, p, dd, side = self.path(at, long, lean, r.uniform(-12, 12), droop, 1.3, steps=24)
        first = len(self.col)
        self.blade(at, long, wide * 1.1, lean, 0, droop, '穗甲', rings=4, twist=(60, 25), power=1.3, soft=0.0)
        for k in range(strands):
            g = (k + 0.3 + 0.5 * r.uniform()) / strands
            j = int(g * 24 * 0.92)
            here = np.degrees(np.arccos(np.clip(dd[j, 1], -1, 1)))
            l = long * (0.54 - 0.27 * g) * r.uniform(0.55, 1.45)
            first_way = here + r.uniform(16, 60) + 30 * (1 - g)
            self.blade(p[j], l, wide * r.uniform(0.75, 1.20), first_way, r.uniform(-50, 50), max(168 - first_way, 12) * r.uniform(0.6, 1.0), ['穗甲', '穗乙'][k % 2], rings=4 if l > 0.11 else 3, twist=(r.uniform(35, 90), r.uniform(-40, 40)), power=0.8, soft=0.0)
        for k in range(first, len(self.col)):                          # 整个穗子跟着秆子梢一块动，穗尖再多一点
            self.col[k][:, 0] = np.clip(soft + 0.25 * np.linspace(0, 1, len(self.col[k])), 0, 1)
            self.col[k][:, 1] = phase

    def done(self):
        v, n, uv, col, f = [np.concatenate(x) for x in (self.v, self.n, self.uv, self.col, self.f)]
        lo, hi = v.min(0), v.max(0)
        return dict(v=v.astype(np.float32), n=n.astype(np.float32), uv=uv.astype(np.float32), col=col.astype(np.float32), f=f.astype(np.int32),
                    t=tangents(v, f, uv, n))


LEAF = ['叶甲', '叶乙', '叶丙', '叶丁']


def tall(where):
    c = Clump(7, where)
    r = c.r
    # 秆子三根：两根立着，高矮不一；一根从半腰折下去，梢头快挨着地
    for root, long, thick, lean, face, droop, big in [((0.015, 0, 0.00), 1.28, 0.015, 3, 6, 28, 0.31), ((-0.055, 0, 0.035), 1.02, 0.014, 9, -14, 34, 0.26)]:
        p, d, ph, so = c.stem(root, long, thick, lean, face, droop)
        c.head(p[-1], d[-1], big, ph, so)
    p, d, ph, so = c.stem((0.055, 0, -0.025), 1.02, 0.015, 1, 18, 10, rings=8, kink=(0.56, 118), soft=0.45)
    c.head(p[-1], d[-1], 0.20, ph, so, strands=9, droop=15)
    k = np.argmax(p[:, 1])
    c.blade(p[k] - d[0] * 0.012, 0.075, 0.012, 12, -20, 8, '茬', rings=3, twist=(70, 10), soft=0.0, stiff=0.1)
    # 叶子：三小撮，各有各的歪法；长的往左搭下来，右边几片短的立着
    tufts = [((0.0, 0.0), 13, 0.66, 1.00), ((-0.075, 0.04), 10, 0.42, 0.78), ((0.075, -0.02), 7, 0.30, 0.60)]
    for z, (at, many, a, b) in enumerate(tufts):
        for k in range(many):
            g = (k + r.uniform(0.1, 0.9)) / many
            long = a + (b - a) * r.uniform() ** 0.8
            lean = [-14, -6, -20][z] + [40, 48, 34][z] * g + r.uniform(-5, 5)
            droop = r.uniform(40, 105) * (1.15 if g > 0.5 else 0.8)
            kink = (r.uniform(0.48, 0.72), r.uniform(60, 105)) if (k + z) % 5 == 2 else None
            root = (at[0] + r.normal(0, 0.022), 0, at[1] + r.normal(0, 0.022))
            c.blade(root, long, r.uniform(0.0125, 0.0180), lean, r.normal(0, 30), droop * (0.35 if kink else 1), LEAF[r.integers(4)], rings=7 if kink or long > 0.6 else 6,
                    twist=(r.choice([-1, 1]) * r.uniform(40, 85), r.uniform(-70, 70)), power=r.uniform(1.5, 2.4), kink=kink)
    # 里头一团短的、暗的：远看就是根上那团黑
    for k in range(38):
        g = (k + r.uniform()) / 38
        at = (r.normal(0.0, 0.060), 0, r.normal(0.005, 0.034))
        c.blade(at, r.uniform(0.24, 0.62) * (1.0 - 0.25 * abs(g - 0.45)), r.uniform(0.0145, 0.0210), -26 + 66 * g + r.uniform(-6, 6), r.normal(0, 40), r.uniform(20, 75), '暗叶', rings=4,
                twist=(r.choice([-1, 1]) * r.uniform(45, 88), r.uniform(-50, 50)), power=r.uniform(1.4, 2.2), soft=0.7)
    litter(c, 13, 0.16, 0.36)
    skirt(c, 15, 0.095, 0.10, 0.23)
    return c.done()


def low(where):
    c = Clump(23, where)
    r = c.r
    for z, (at, many, a, b) in enumerate([((0.05, 0.0), 13, 0.26, 0.46), ((-0.06, 0.03), 12, 0.20, 0.40), ((0.0, -0.05), 8, 0.30, 0.56)]):
        for k in range(many):
            g = (k + r.uniform(0.1, 0.9)) / many
            long = a + (b - a) * r.uniform()
            lean = [-24, -8, -12][z] + 58 * g + r.uniform(-6, 6)
            kink = (r.uniform(0.5, 0.75), r.uniform(55, 95)) if (k + z) % 6 == 3 else None
            root = (at[0] + r.normal(0, 0.024), 0, at[1] + r.normal(0, 0.024))
            c.blade(root, long, r.uniform(0.0105, 0.0150), lean, r.normal(0, 38), r.uniform(35, 95), LEAF[r.integers(4)], rings=5, twist=(r.choice([-1, 1]) * r.uniform(40, 85), r.uniform(-60, 60)),
                    power=r.uniform(1.4, 2.2), kink=kink, soft=0.8)
    for k in range(34):
        g = (k + r.uniform()) / 34
        at = (r.normal(-0.005, 0.060), 0, r.normal(0.0, 0.036))
        c.blade(at, r.uniform(0.13, 0.34) * (1.0 - 0.25 * abs(g - 0.45)), r.uniform(0.0125, 0.0180), -30 + 78 * g + r.uniform(-7, 7), r.normal(0, 42), r.uniform(20, 70), '暗叶', rings=4,
                twist=(r.choice([-1, 1]) * r.uniform(45, 88), r.uniform(-50, 50)), power=r.uniform(1.4, 2.2), soft=0.6)
    litter(c, 13, 0.12, 0.27)
    skirt(c, 13, 0.080, 0.08, 0.17)
    return c.done()


def litter(c, many, a, b):
    """根上一圈烂叶子：趴在地上，四面都有，往左的多。草是从这堆里长出来的，不是插在地上"""
    r = c.r
    for k in range(many):
        face = r.normal(0, 60) if k % 3 else r.uniform(120, 240)
        root = (r.normal(-0.01, 0.045), r.uniform(0.004, 0.02), r.normal(0.01, 0.04))
        c.blade(root, r.uniform(a, b), r.uniform(0.016, 0.023), r.uniform(44, 74), face, r.uniform(20, 45), '枯叶', rings=4, twist=(r.uniform(-25, 25), r.uniform(-50, 50)), power=0.7, soft=0.10)


def skirt(c, many, wide, a, b):
    """贴着根朝镜头这边搭下来的一排短枯叶，把齐刷刷插在地上的那条线盖住"""
    r = c.r
    for k in range(many):
        g = (k + r.uniform(0.1, 0.9)) / many * 2 - 1                       # -1 最左，1 最右
        root = (-0.004 + g * wide + r.normal(0, 0.008), r.uniform(0.010, 0.040), 0.035 + 0.030 * (1 - g * g) + r.normal(0, 0.010))
        c.blade(root, r.uniform(a, b), r.uniform(0.013, 0.021), r.uniform(48, 82), 90 + g * 74 * -1 + r.normal(0, 16), r.uniform(15, 50), '暗叶' if k % 3 else '枯叶', rings=4,
                twist=(r.uniform(-30, 30), r.uniform(-60, 60)), power=0.8, soft=0.05)


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('--out', default=os.path.join(OUT, 'kit'))
    o = a.parse_args()
    full, where = maps()
    write_maps('zc_grass', os.path.join(o.out, 'tex'), (S, WIDE), 1, [(np.arange(S * WIDE), full.reshape(-1, 12))])
    out = [('zc_grass_a', tall(where)), ('zc_grass_b', low(where))]
    write_glb(os.path.join(o.out, 'models', 'zc_grass.glb'), 'zc_grass', out)
    for name, m in out:
        z = m['v'].max(0) - m['v'].min(0)
        print('%s　%d 个三角　宽 %.2f 高 %.2f 厚 %.2f 米　最左 %.2f 最右 %.2f' % (name, len(m['f']), *z, m['v'][:, 0].min(), m['v'][:, 0].max()))
