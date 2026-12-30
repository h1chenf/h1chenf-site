"""落叶：榆树、山毛榉、杨树的，湿透了。没有银杏、没有枫叶。
zc_litter_a 风和水推到墙根、台阶脚的一溜：摞着，当中厚两头薄，底下烂成黑泥。
zc_litter_b 散在石板上的二十几片，贴得平平的，有的翘着一个角。"""
import sys
from kit import *
import paint


def face(seed, real, tone=0.18, veins=9, slope=0.9, rot=0.2, dry=0.6, dim=False):
    """一片叶子：中脉、一对一对的侧脉直通边上的齿，边上焦，虫眼、霉点；整张叶子铺在一块方的里头，外形由网格剪"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        ax = np.abs(x)
        k = (s - ax * slope * real[0] / 2 / real[1]) * veins * 1.15 + 0.5 * (x > 0) + 0.15 * noise(x * 2, s * 4, seed)
        near = np.abs(k - np.round(k))
        side = bell(near, 0.085) * step(1.05, 0.7, ax) * (0.6 + 0.4 * noise(np.round(k) * 2.3, x * 2, seed + 9))
        rib = bell(x * real[0] / 2, 1.3 * (1 - 0.5 * 0) + 0.3)
        k2 = s * veins * 5 + ax * 2 + noise(x * 5, s * 6, seed + 1)
        net = bell(np.abs(k2 - np.round(k2)), 0.14)
        old = step(-0.15, 0.30, fbm(x * 1.7, s * 3.0, seed + 2, 4) + dry * step(0.35, 1.0, np.maximum(ax, np.abs(s * 2 - 1))) - 0.1)
        dead = step(0.72 - rot * 0.5, 0.84 - rot * 0.5, 0.5 + 0.5 * fbm(x * 3.2 + 11, s * 5, seed + 3, 4))
        t = tone * (0.55 + 0.45 * old) * (1 + 0.6 * rib + 0.24 * side + 0.10 * net) * (1 + 0.28 * fbm(x * 6, s * 9, seed + 4, 3)) * (1 - 0.7 * dead)
        for k_, (a, b, d) in enumerate(np.random.default_rng(seed).uniform([-0.7, 0.15, 0.018], [0.7, 0.88, 0.05], (5, 3))):      # 虫眼：小，边是啃出来的
            q = np.hypot((x - a) * real[0] / 2, (s - b) * real[1]) / (d * real[0]) + 0.75 * noise(x * 7, s * 11, seed + 20 + k_)
            t = t * (1 - 0.75 * step(1.15, 0.7, q)) * (1 + 0.25 * bell(q - 1.5, 0.3))
        puff = 0.5 + 0.5 * np.cos((k - np.round(k)) * 2 * np.pi)
        bead = step(0.36, 0.62, noise(x * real[0] / 12, s * real[1] / 9, seed + 5)) * (1 - dead)
        rough = 0.60 + 0.10 * old - 0.20 * bead - 0.10 * step(0.1, 0.5, fbm(x * 2, s * 3, seed + 6, 3)) + 0.2 * dead
        if dim:
            t, rough = t * 0.42, np.full_like(t, 0.90)
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.BROWN, paint.STRAW, old), h=0.6 * rib + 0.13 * side - 0.05 * (1 - puff) + 0.05 * net + 0.9 * fbm(x * 1.5, s * 2.5, seed + 8, 3), rough=rough, damp=(0.5 + 0.3 * bead) * (0.15 if dim else 1), ao=0.7 + 0.3 * puff, real=real)
    return paint_


def heap(seed, real, many=380):
    """底下的那层：一片压一片的叶子，画在一张图上，越靠底下越黑、越烂。左右、上下都接得上"""
    def paint_(w, h):
        r = np.random.default_rng(seed)
        X, Y = np.meshgrid((np.arange(w) + 0.5) / w * real[0], (np.arange(h) + 0.5) / h * real[1])
        t = np.full((h, w), 0.006)
        z = np.zeros((h, w))
        ao = np.full((h, w), 0.25)
        for k in range(many):
            up = k / many
            cx, cy, a = r.uniform(0, real[0]), r.uniform(0, real[1]), r.uniform(0, 2 * np.pi)
            long = r.uniform(58, 88)
            kind = ['榆', '榉', '杨'][r.integers(3)]
            dx, dy = (X - cx + real[0] / 2) % real[0] - real[0] / 2, (Y - cy + real[1] / 2) % real[1] - real[1] / 2
            s, x = (dx * np.cos(a) + dy * np.sin(a)) / long + 0.5, (-dx * np.sin(a) + dy * np.cos(a)) / (long * RATIO[kind] / 2)
            half = np.interp(s, *SHAPE[kind]) * (1 + 0.05 * np.cos(s * 60))
            on = (s > 0) & (s < 1) & (np.abs(x) < half)
            if not on.any():
                continue
            ax = np.abs(x)
            v = (s - ax * 0.35) * 9 + 0.5 * (x > 0)
            shade = r.uniform(0.35, 1.0) * (0.35 + 0.65 * up) * (1 + 0.45 * bell(x, 0.07) + 0.2 * bell(np.abs(v - np.round(v)), 0.10)) * (0.7 + 0.3 * step(0, 0.25, half - ax)) * (1 + 0.35 * noise(s * 5 + k, x * 3, seed + 1))
            tip = r.normal(0, 5, 2)
            high = 3.5 * up + tip[0] * (s - 0.5) + tip[1] * x * 0.4 + 0.5 * bell(x, 0.08) - 1.2 * ax ** 2
            near = step(0, 0.12, half - ax) * step(0, 0.06, s) * step(1, 0.94, s)
            t = np.where(on, 0.115 * shade, t * np.where((ax < half + 0.22) & (s > -0.08) & (s < 1.08), 0.45, 1.0))       # 压在底下的那圈暗
            z = np.where(on, high, z)
            ao = np.where(on, 0.45 + 0.55 * near * (0.5 + 0.5 * up), ao * np.where((ax < half + 0.2) & (s > -0.06) & (s < 1.06), 0.6, 1.0))
        g = fbm(X / 22, Y / 22, seed + 2, 3)
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.BROWN, paint.STRAW, np.clip(t * 6, 0, 1)), h=z + 0.4 * g, rough=0.70 + 0.12 * g, damp=0.45 + 0.2 * g, ao=np.clip(ao, 0.1, 1), real=real)
    return paint_


# 三种叶子的外形：走到几成、半边多宽（占最宽的几成）
SHAPE = dict(榆=([0, 0.22, 0.52, 0.80, 1.0], [0, 0.82, 1.0, 0.55, 0]), 榉=([0, 0.18, 0.46, 0.76, 1.0], [0, 0.70, 1.0, 0.66, 0]), 杨=([0, 0.10, 0.30, 0.62, 1.0], [0, 0.72, 1.0, 0.62, 0]))
RATIO = dict(榆=0.56, 榉=0.62, 杨=0.94)


def sheet(seed):
    a = Atlas(384, 512)
    for k, (name, how) in enumerate([('榆', dict(tone=0.21, veins=12, slope=1.1, rot=0.12)), ('榉', dict(tone=0.17, veins=8, slope=1.2, rot=0.25)), ('杨', dict(tone=0.24, veins=5, slope=1.5, rot=0.15, dry=0.4)), ('烂', dict(tone=0.20, veins=8, rot=0.5, dim=True))]):
        a.box(name, k * 96, 0, 96, 160, face(seed + 10 * k, (48, 80), **how))
    a.box('摞', 0, 160, 512, 224, heap(seed + 50, (900, 394)))
    a.box('梗', 384, 0, 128, 160, paint.cane(seed + 60, (24, 300), [], tone=0.09, foot=(-0.2, -0.1)))
    return a


def leaf(c, at, ahead, up, long, kind, look, r, cup=0.12, curl=0.0, bent=None, stalk=True):
    """一片叶子。ahead 叶尖朝哪边，up 叶面朝哪边，cup 两边往上兜，curl 尖往上翘（负的往下扣）。返回近处、远处两份的点"""
    up = unit(up)
    d = unit(ahead - up * (ahead @ up))
    w = np.cross(up, d)
    s, b = [np.array(x) for x in SHAPE[kind]]
    half = long * RATIO[kind] / 2
    x0, y0, x1, y1 = c.where[look]
    skew = r.normal(0, 0.10)

    def pt(g, x):
        g_, h = g * long, x * half
        lift = cup * abs(x) * half * 1.4 + curl * long * (g - 0.3) ** 2 * (1 if g > 0.3 else 0.4) + 0.05 * half * np.sin(g * 9 + skew * 40) * abs(x)
        return at + d * (g_ - long * 0.45) + w * (h + skew * long * g * g) + up * lift
    V, UV = [pt(0, 0)], [(0, 0)]
    for g, k in zip(s[1:-1], b[1:-1]):
        for x in (-k, 0, k):
            V.append(pt(g, x)); UV.append((x, g))
    V.append(pt(1, 0)); UV.append((0, 1))
    m = len(s) - 2
    f = [[0, 1, 2], [0, 2, 3]]
    for i in range(m - 1):
        a = 1 + 3 * i
        f += [[a, a + 3, a + 4], [a, a + 4, a + 1], [a + 1, a + 4, a + 5], [a + 1, a + 5, a + 2]]
    a = 1 + 3 * (m - 1)
    f += [[a, a + 3, a + 1], [a + 1, a + 3, a + 2]]
    if stalk:                                                       # 叶柄：一个细尖
        n0 = len(V)
        e = pt(0, 0)
        go = unit(-d + w * r.normal(0, 0.5) + up * 0.15)
        V += [e - w * 0.005, e + w * 0.005, e + go * long * 0.42]
        UV += [(-0.1, 0.05), (0.1, 0.05), (0.0, 0.3)]
        f.append([n0, n0 + 2, n0 + 1])
    V, UV = np.array(V), np.array(UV, float)
    uv = np.stack([(x0 + x1) / 2 + UV[:, 0] * 0.5 * (x1 - x0), y1 + (y0 - y1) * UV[:, 1]], 1)
    n = unit(up + w * (-UV[:, :1] * cup * 1.2) + d * (-curl * np.maximum(UV[:, 1:] - 0.3, 0) * 1.6))
    far = np.array([pt(0, 0), pt(s[2], -b[2]), pt(s[2], b[2]), pt(1, 0)])
    fuv = np.array([(0, 0), (-1, s[2]), (1, s[2]), (0, 1)], float)
    fuv = np.stack([(x0 + x1) / 2 + fuv[:, 0] * 0.5 * (x1 - x0), y1 + (y0 - y1) * fuv[:, 1]], 1)
    return (V, np.array(f), n, uv), (far, np.array([[0, 1, 2], [1, 3, 2]]), np.tile(up, (4, 1)), fuv)


def put(c, leaves, rank, floor=0.003, phase=0.4, flutter=0.0):
    """一批叶子并成一块网格"""
    out = []
    for which in (0, 1):
        v, f, n, uv, k = [], [], [], [], 0
        for q in leaves:
            a = q[which]
            v.append(a[0]); f.append(a[1] + k); n.append(a[2]); uv.append(a[3]); k += len(a[0])
        v = np.concatenate(v)
        v[:, 1] = np.maximum(v[:, 1], floor)
        out.append((v, np.concatenate(f), np.concatenate(n), np.concatenate(uv)))
    c.add(Patch(*out[0], 0.0, far=out[1], shake=0.0), phase=phase, flutter=flutter, rank=rank)


KIND = ['榆', '榉', '杨', '榉', '榆', '榉']


def litter_a():
    c = Clump(113)
    c.where = atlas.where
    r = c.r
    # 这一溜的样子：右边一大堆，左边拖一条尾巴，尾巴当中又鼓一小包；背后（z 负）贴着墙根，前头是坡
    crest = lambda x: 0.125 * step(-0.35, 0.18, x) * step(1.02, 0.52, x) + 0.060 * bell(x + 0.52, 0.16) + 0.020 * step(-1.05, -0.7, x) * step(1.1, 0.95, x)
    deep = lambda x: 0.10 + 1.15 * crest(x)

    def high(x, z):
        w = deep(x)
        return crest(x) * np.clip(1 - np.maximum((z + 0.03) / w, 0) ** 1.3, 0, 1) * (1 + 0.35 * noise(x * 7, z * 9, 5)) * step(-0.20, -0.10, z)
    nx, nz = 19, 5
    x0, y0, x1, y1 = c.where['摞']

    def bed(nx, nz):
        gx = np.linspace(-1.04, 1.04, nx)
        V, UV = [], []
        for x in gx:
            for j in range(nz):
                z = -0.12 + (deep(x) + 0.10) * j / (nz - 1)
                V.append([x, high(x, z) - 0.006, z])
                UV.append([x0 + (x1 - x0) * ((x + 1.04) / 2.08 * 2.3 % 1.0), y1 + (y0 - y1) * j / (nz - 1)])
        V = np.array(V)
        # 贴图横着用两遍多一点：接头那一格从头开始，别把一整张压在一格里
        F, OV, OU = [], [], []
        k = 0
        for i in range(nx - 1):
            a, b = (gx[i] + 1.04) / 2.08 * 2.3, (gx[i + 1] + 1.04) / 2.08 * 2.3
            base = np.floor(a + 1e-6)
            if b - base > 1:
                a, b, base = a - (b - base - 1), base + 1, base
            for u, col in ((a - base, i), (b - base, i + 1)):
                for j in range(nz):
                    OV.append(V[col * nz + j]); OU.append([x0 + (x1 - x0) * np.clip(u, 0, 1), y1 + (y0 - y1) * j / (nz - 1)])
            for j in range(nz - 1):
                p = k + j
                F += [[p, p + 1, p + nz + 1], [p, p + nz + 1, p + nz]]
            k += 2 * nz
        OV, F = np.array(OV), np.array(F)
        e = 0.01
        nn = np.array([[high(p[0] - e, p[2]) - high(p[0] + e, p[2]), 2 * e, high(p[0], p[2] - e) - high(p[0], p[2] + e)] for p in OV])
        return OV, F, unit(nn), np.array(OU)
    c.add(Patch(*bed(nx, nz), 0.0, far=bed(9, 3), shake=0.0), phase=0.3, rank=0)
    todo = []
    for k in range(74):
        while True:                                                 # 厚的地方多摆
            x, z = r.uniform(-1.05, 1.05), r.uniform(-0.12, 0.30)
            if r.uniform() < 0.20 + 6.5 * crest(x) and z < deep(x) + 0.05:
                break
        e = 0.03
        n = unit([high(x - e, z) - high(x + e, z), 2 * e, high(x, z - e) - high(x, z + e)])
        proud = r.uniform() ** 2                                     # 多数服服帖帖，少数支棱着
        up = unit(n + r.normal(0, 0.16 + 0.75 * proud, 3) * [1, 0.4, 1])
        a = r.uniform(0, 2 * np.pi)
        kind = KIND[k % 6]
        long = r.uniform(0.060, 0.090)
        todo.append((r.uniform(), leaf(c, np.array([x, high(x, z) + 0.004 + 0.014 * proud, z]), np.array([np.cos(a), 0, np.sin(a)]), up, long, kind, kind if k % 4 else '烂', r, cup=r.uniform(-0.05, 0.40), curl=r.normal(0.1, 0.4), stalk=k % 3 == 0)))
    for k in range(13):                                             # 溜出来的几片，把前头那条边打碎
        x = -0.95 + 1.95 * (k + r.uniform(0.1, 0.9)) / 13
        kind = KIND[(k * 5) % 6]
        a = r.uniform(0, 2 * np.pi)
        z = deep(x) + r.uniform(-0.03, 0.09)
        todo.append((r.uniform(), leaf(c, np.array([x, 0.010, z]), np.array([np.cos(a), 0, np.sin(a)]), aim(r.uniform(8, 38), r.uniform(20, 160)), r.uniform(0.060, 0.090), kind, kind if k % 3 else '烂', r, cup=r.uniform(0.1, 0.5), curl=r.uniform(0.0, 0.7), stalk=k % 2 == 0)))
    todo.sort(key=lambda q: q[0])
    put(c, [q[1] for q in todo[:30]], 0.1)
    put(c, [q[1] for q in todo[30:]], 0.6)
    # 夹在里头的断枝
    for x, z, long, lean, face in [(0.75, 0.10, 0.52, 84, 12), (0.10, 0.05, 0.36, 97, -20), (-0.40, 0.08, 0.30, 80, 200), (0.55, 0.20, 0.24, 66, 40)]:
        q = grow((x, high(x, z) + 0.012, z), aim(lean, face), long, 1.0, wind=0.05, wob=2.5, rng=r, floor=0.008)
        c.add(Tube(q, r.uniform(0.0060, 0.0085) * (1 - 0.6 * q.s), c.where['梗'], sides=3), ride=(0, 0), phase=0.5, rank=0.3, least=3, heed=1)
    return c


def litter_b():
    """散在石板上的二十几片。眼睛离地不高，平贴着的只剩一道黑印子，所以多数是卷着的：两边往上兜、尖翘起来、侧着支在地上"""
    c = Clump(127)
    c.where = atlas.where
    r = c.r
    at = []
    while len(at) < 25:
        near = len(at) % 3 != 0
        q = np.array([r.normal(0.14, 0.15) if near else r.uniform(-0.80, 0.72), r.normal(0.03, 0.09) if near else r.uniform(-0.38, 0.40)])
        if all(np.hypot(*(q - g)) > (0.045 if near else 0.12) for g in at):
            at.append(q)
    todo = []
    for k, (x, z) in enumerate(at):
        a = np.pi + r.normal(0, 0.9)
        kind = KIND[k % 6]
        way = np.array([np.cos(a), 0, np.sin(a)])
        long = r.uniform(0.058, 0.088)
        if k % 3 == 0:                                              # 平贴着的
            todo.append(leaf(c, np.array([x, 0.007, z]), way, aim(r.uniform(0, 5), r.uniform(0, 360)), long, kind, kind if k % 2 else '烂', r, cup=r.uniform(0.0, 0.12), curl=r.uniform(0, 0.25), stalk=k % 2 == 0))
        elif k % 3 == 1:                                            # 两边兜起来，像一条小船
            todo.append(leaf(c, np.array([x, 0.008, z]), way, aim(r.uniform(4, 22), r.uniform(0, 360)), long, kind, kind, r, cup=r.uniform(0.45, 0.85), curl=r.uniform(0.3, 1.1), stalk=True))
        else:                                                       # 侧着支在地上，或者扣着
            tip = r.uniform(28, 62)
            todo.append(leaf(c, np.array([x, 0.006 + 0.42 * long * RATIO[kind] * np.sin(np.radians(tip)), z]), way, aim(tip, r.choice([60, 90, 125, 240, 300])), long, kind, kind if k % 4 else '烂', r, cup=r.uniform(-0.5, -0.1) if k % 2 else r.uniform(0.2, 0.6), curl=r.uniform(-0.6, 0.5), stalk=k % 2 == 0))
    put(c, todo[:14], 0.1)
    put(c, todo[14:], 0.35)
    return c


# 哪一件：近处几面、远处几面、借谁的贴图
MAKE = {'a': (litter_a, 1300, 360, None), 'b': (litter_b, 330, 60, 'zc_litter_a')}

if __name__ == '__main__':
    atlas = sheet(1700)
    for k in sys.argv[1:] or MAKE:
        make, near, far, tex = MAKE[k]
        c = make()
        save('zc_litter_' + k, atlas, c.mesh(near), c.mesh(far, far=True), tex=tex)
