"""木料、麻绳拼东西：吊桥、栈道、梯子、栏杆都用它。别路要一根老木板、一截绳子也可以直接拿。

    from joinery import *
    k = Kit('zc_某某')                                                     # 一套一张贴图
    k.cord('粗', R=0.045)                                                   # 这一套里用几种绳子，先说好粗细
    p = k.wood((0, 0, -.7), (0, 0, .7), up=(0, 1, 0), w=.26, h=.055, piece='b')   # 从哪到哪、哪面朝上、多宽多厚
    p.knot(.4, 90, .018).split(80, -.1, .5, .008, .04).nail(90, .2, .05)       # 往上加节疤、干裂、钉子
    k.rope([(x, y, z), …], '粗', piece='b')                                  # 照一串点走的绳子
    k.make(size=2048)                                                       # 出 .glb 和三张贴图

一根料自己的坐标：t 顺着长，a 是宽，b 是厚（up 那面是 +b）。朝哪边用度数：0 = +a，90 = 上面，180 = -a，270 = 底下。"""
import argparse, threading, time
from lib import *

THIN = threading.Lock()                                                 # 减面那个库里头只有一份账，几根料一起减会串：一次只许一根

FIELDS = ('Ox Oy Oz Tx Ty Tz Ax Ay Az Bx By Bz L ha hb sa sb edge kind seed bowa bowb wava wavb twist cup wane facet pitha pithb ringw relief '
          'e0 e1 x0 x1 la0 la1 lb0 lb1 rot tone moss soak soak0 soak0l soak1 soak1l calm warm fine flare f0 fn').split()
PLAIN = dict(sa=1, sb=1, edge=.012, kind=0, seed=0, bowa=0, bowb=0, wava=.004, wavb=.003, twist=0, cup=0, wane=.012, facet=.0032, pitha=.0, pithb=-.07, ringw=.021, relief=.0056,
             e0=0, e1=0, x0=0, x1=0, la0=0, la1=0, lb0=0, lb1=0, rot=0, tone=1, moss=1, soak=0, soak0=.5, soak0l=.12, soak1=.5, soak1l=.12, calm=0, warm=0, fine=1, flare=0)
SAWN, AXED, ROTTEN, SNAPPED, TENON, STAKE = range(6)
BOARD, ROUND, HALF, HEWN, ROCK = range(5)
HEMP, VINE, IRON = range(3)
KNOT, SPLIT, HOLE, GROOVE, CHOP, BITE, NAIL, SHINE, HOUSE, STAIN, SLICE = range(1, 12)
f_, i_ = C.c_float, C.c_int


def engine():
    import fcntl
    os.makedirs(OUT, exist_ok=True)
    so = os.path.join(OUT, 'joinery.so')
    with open(so + '.lock', 'w') as lock:                               # 几件一起做的时候，只让一个去编
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not os.path.exists(so) or os.path.getmtime(so) < max(os.path.getmtime(os.path.join(HERE, x)) for x in ('joinery.cpp', 'joinery.hpp', 'core.hpp', 'kernels.hpp')):
            subprocess.run([os.path.join(HERE, 'build.sh'), 'joinery'], check=True)
    L = C.CDLL(so)
    L.widths.argtypes, L.hair.argtypes = [I], [f_]
    L.parts.argtypes = [i_, F, i_, F]
    L.part_grid.argtypes = [i_, F, F, I, F]
    for k in ('part_out', 'part_in', 'part_ask'):
        getattr(L, k).argtypes = [i_, i_, F, F]
    L.gather.argtypes = [F, F, f_, f_, i_, F]
    L.sky.argtypes = [i_, F, F, f_, i_, f_, F]
    L.inside.argtypes = [i_, F, F]
    L.part_bake.argtypes = [i_, I, F, F, f_, f_, i_, f_, C.c_void_p, C.c_void_p, F]
    L.cord_strip.argtypes = [i_, i_, F, F]
    L.raster.argtypes = [i_, F, i_, i_, f_, I, F]
    L.look.argtypes = [i_, i_, f_, f_, f_, f_, f_, f_, i_, i_, F]
    n = np.zeros(3, np.int32)
    L.widths(n)
    assert n[0] == len(FIELDS) and n[1] == 10, (n, len(FIELDS))
    return L


def fl(x):
    return np.ascontiguousarray(x, np.float32)


def unit(x):
    x = np.asarray(x, float)
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


# ---------------- 一根木料 ----------------

class Wood:
    def __init__(self, a, b, up, w, h, piece, faces, dense, **kw):
        a, b = np.asarray(a, float), np.asarray(b, float)
        T = unit(b - a)
        A = unit(np.cross(np.asarray(up, float), T))
        B = np.cross(T, A)
        bad = set(kw) - set(PLAIN)
        assert not bad, bad
        self.q = dict(PLAIN, **kw)
        self.q.update(L=float(np.linalg.norm(b - a)), ha=w / 2, hb=(h or w) / 2)
        for k, v in zip('OTAB', (a, T, A, B)):
            for c, x in zip('xyz', v):
                self.q[k + c] = float(x)
        self.f, self.piece, self.faces, self.dense, self.kit, self.bone = [], piece, faces, dense, None, None

    def __getattr__(self, k):
        q = self.__dict__.get('q', {})
        if k in q:
            return q[k]
        raise AttributeError(k)

    def add(self, *k):
        self.f.append(list(k) + [0.0] * (10 - len(k)))
        return self

    def knot(self, t, ang, size): return self.add(KNOT, t, ang, size)
    def split(self, ang, t0, t1, wide=.008, deep=.05, seed=0): return self.add(SPLIT, ang, t0, t1, wide, deep, seed or len(self.f) + 3 * self.q['seed'])
    def hole(self, t, c, r, through_width=False): return self.add(HOLE, float(through_width), t, c, r, r, 1.0)
    def mortise(self, t, c, ht, hc, through_width=False, deep=0.0): return self.add(HOLE, float(through_width), t, c, ht, hc, 0.0, deep)
    def groove(self, t, wide, deep, side=-1, slant=0): return self.add(GROOVE, side, t, wide, deep, slant)
    def house(self, side, t, half, deep, slant=0): return self.add(HOUSE, side, t, half, deep, slant)
    def chop(self, ang, t, deep, rise, slope=.15): return self.add(CHOP, ang, t, deep, rise, slope)

    def slice(self, ang, t, run, skew=0.0):
        """头上斜着劈掉一片：ang = 从哪一面下刀，t = 那一面上从哪儿开始，run = 每深一米往前走几米，skew = 横着斜多少"""
        return self.add(SLICE, ang, t, run, skew)

    def bite(self, ang, t, half, deep, wide, seed=1): return self.add(BITE, ang, t, half, deep, wide, seed)
    def nail(self, side, t, c, r=.011, proud=.004): return self.add(NAIL, side, t, c, r, proud)
    def shine(self, side, t, half, much=1.0, wide=.2): return self.add(SHINE, side, t, half, much, wide)
    def stain(self, side, t0, t1, c, wide=.02, much=.9): return self.add(STAIN, side, t0, t1, c, wide, much)

    def row(self, f0):
        return [self.q.get(k, 0.0) for k in FIELDS[:-2]] + [float(f0), float(len(self.f))]

    def at(self, t, a=0.0, b=0.0):
        """这根料上的一点在外头是哪儿"""
        n = np.broadcast_arrays(np.atleast_1d(np.asarray(t, float)), a, b)
        p = fl(np.stack(n, 1))
        out = np.zeros_like(p)
        self.kit.sync()
        self.kit.L.part_out(self.i, len(p), p, out)
        return out.astype(float) if np.ndim(t) else out[0].astype(float)

    def reach(self, p, d, far=.6):
        """从外头的 p（可以一串）顺着 d 往里走，碰到这根料的面在哪儿"""
        self.kit.sync()
        p, d = np.array(np.atleast_2d(p), float), unit(np.atleast_2d(d))
        s, h = np.zeros(len(p)), np.zeros(len(p), np.float32)
        for _ in range(60):
            self.kit.L.part_ask(self.i, len(p), fl(p + d * s[:, None]), h)
            s = np.minimum(s + np.maximum(h, 0) * 0.8, far)
        return p + d * s[:, None]

    def loop(self, t, r, n=24, slack=0.0, turns=1.0, start=0.0, pitch=0.0, tip=0.0):
        """绕着这根料转 turns 圈（负的就反着转）：每一步在 t + pitch × 圈数，离面 r 米；绳子绷直了走，凹的地方跨过去。tip = 这一圈斜着绕，前后高低差几米"""
        m = max(int(n * abs(turns)), 2)
        ph = start + np.linspace(0, turns, m + 1) * 2 * np.pi
        tt = t + pitch * np.abs(ph - start) / (2 * np.pi) + tip * np.sin(ph + .7 * np.abs(ph - start) / (2 * np.pi))
        far = 1.6 * max(self.ha * max(1, self.sa), self.hb * max(1, self.sb)) + r + .05
        rr = np.zeros(m + 1)
        for j in range(0, m + 1, n):                               # 一圈一圈：这一圈的截面求个外包
            tm = float(np.clip(tt[j:j + n].mean(), 0.02, self.L - 0.02))
            g = np.linspace(0, 2 * np.pi, 48, endpoint=False)
            c = self.at(np.full(48, tm))
            A = self.at(np.full(48, tm), np.cos(g) * far, np.sin(g) * far)
            hit = self.reach(A, c - A, far)
            e = hit - c
            x, y = e @ np.array([self.Ax, self.Ay, self.Az]), e @ np.array([self.Bx, self.By, self.Bz])
            h = hull2(np.stack([x, y], 1))
            h = hull2((h[:, None] + r * np.stack([np.cos(g), np.sin(g)], 1)[None]).reshape(-1, 2))      # 绳子有粗细，绕过方桩的棱是圆着过去的
            for k in range(j, min(j + n, m + 1)):
                rr[k] = ray2(h, np.array([np.cos(ph[k]), np.sin(ph[k])])) + slack
        return self.at(tt, np.cos(ph) * rr, np.sin(ph) * rr)


def knot(w, t, R, turns, pitch, start=0.0, n=36, back=.62, tail=1.0):
    """在木料 w 上绕 turns 圈，最后一道斜着压在前头几圈外面，再从头一圈底下穿出来。返回一串点，尾上朝外"""
    a = w.loop(t, R, turns=turns, start=start, pitch=pitch, n=n)
    e = start + turns * 2 * np.pi
    rise = pitch * turns
    b = w.loop(t + rise, R * 2.95, turns=back, start=e, pitch=-rise / back * 1.02, n=n)
    m = len(b)
    lift = np.clip(np.minimum(np.arange(m) / 4.0, (m - 1 - np.arange(m)) / 4.0), 0, 1)[:, None]      # 两头落回面上，中间骑在外头
    c = w.loop(t + rise, R, turns=back, start=e, pitch=-rise / back * 1.02, n=n)
    return smooth(np.concatenate([a, (c + (b - c) * lift)[1:]]), .015) if tail else a


def hull2(p):
    from scipy.spatial import ConvexHull
    return p[ConvexHull(p).vertices]


def ray2(h, d):
    """从原点朝 d 走，碰到外包的哪儿"""
    a, b = h, np.roll(h, -1, 0)
    e = b - a
    den = d[0] * e[:, 1] - d[1] * e[:, 0]
    s = (a[:, 0] * e[:, 1] - a[:, 1] * e[:, 0]) / np.where(np.abs(den) < 1e-9, 1e-9, den)
    u = (a[:, 0] * d[1] - a[:, 1] * d[0]) / np.where(np.abs(den) < 1e-9, 1e-9, den)
    ok = (s > 0) & (u >= -1e-6) & (u <= 1 + 1e-6)
    return float(s[ok].max()) if ok.any() else float(np.linalg.norm(h, axis=1).max())


# ---------------- 线 ----------------

def smooth(p, step=.02, tight=.5):
    """过这几个点的顺溜的线，隔 step 一个点"""
    p = np.asarray(p, float)
    if len(p) < 3:
        n = max(int(np.linalg.norm(p[-1] - p[0]) / step), 1)
        return p[0] + (p[-1] - p[0]) * np.linspace(0, 1, n + 1)[:, None]
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    k = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(q, axis=0), axis=1), 1e-6) ** tight)]
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        ka, kb, kc, kd = k[i - 1:i + 3]
        n = max(int(np.linalg.norm(c - b) / step), 1)
        t = (kb + (kc - kb) * np.arange(n) / n)[:, None]
        A1, A2, A3 = (kb - t) / (kb - ka) * a + (t - ka) / (kb - ka) * b, (kc - t) / (kc - kb) * b + (t - kb) / (kc - kb) * c, (kd - t) / (kd - kc) * c + (t - kc) / (kd - kc) * d
        B1, B2 = (kc - t) / (kc - ka) * A1 + (t - ka) / (kc - ka) * A2, (kd - t) / (kd - kb) * A2 + (t - kb) / (kd - kb) * A3
        out.append((kc - t) / (kc - kb) * B1 + (t - kb) / (kc - kb) * B2)
    return np.concatenate(out + [p[-1:]])


class Loose(np.ndarray):
    """一串点，末了 long 米是没拴着的，能自己晃。dangle 出来的就是，join 接在最后也还是"""
    long = 0.0


def loose(p, long):
    q = np.asarray(p, float).view(Loose)
    q.long = float(long)
    return q


def join(*ps):
    out = [np.atleast_2d(np.asarray(ps[0], float))]
    for p in ps[1:]:
        p = np.atleast_2d(np.asarray(p, float))
        out.append(p[1:] if np.linalg.norm(p[0] - out[-1][-1]) < 1e-4 else p)
    return loose(np.concatenate(out), getattr(ps[-1], 'long', 0.0))


def coil(at, axis, R, turns, pitch=.03, start=0.0, n=10, up=(0, 1, 0)):
    """绕着一根直的轴转圈：R 是绳子正中离轴多远；角度从 up 那边数起"""
    axis, up = unit(np.asarray(axis, float)), np.asarray(up, float)
    if abs(unit(up) @ axis) > .99:                                       # 轴是竖着的：从正前头数起，不然圈会缩成一条线，埋在绳子里看不见
        up = np.array([0, 0, 1.0])
    x = unit(up - axis * (up @ axis))
    y = np.cross(axis, x)
    m = max(int(abs(turns) * n), 2)
    a = start + np.linspace(0, turns, m + 1) * 2 * np.pi
    return np.asarray(at, float) + axis * (np.linspace(-.5, .5, m + 1) * pitch * abs(turns))[:, None] + R * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y)


def hitch(at, axis, R, q, face=(0, 0, 1), down=True, tail=.055, lean=0.0, step=.012):
    """双套结：细绳（半径 q）拴在一根粗绳、粗棍（半径 R）上。两圈并排，正面一道斜着压过去，两个绳头都从它底下出来。
    face = 结朝哪边；down = 吃劲的那头朝下（吊绳的上头），False 就朝上（吊绳的下头）。返回一串点：从吃劲那头进来，到短绳头为止"""
    axis, up = unit(np.asarray(axis, float)), np.array([0, 1.0 if down else -1.0, 0])
    up = unit(up - axis * (up @ axis))
    x = unit(np.asarray(face, float) - axis * (np.asarray(face, float) @ axis))
    K = [(-38, -.30, 1.45), (0, -.62, 1), (45, -.90, 1), (90, -1.05, 1), (180, -1.08, 1), (265, -1.08, 1.05), (315, -.72, 2.35), (360, 0, 2.85), (405, .72, 2.35), (455, 1.08, 1.05), (540, 1.08, 1), (630, 1.05, 1), (680, .80, 1), (720, .50, 1), (762, .12, 1.25)]
    at = np.asarray(at, float)
    p = [at + axis * (c * q) + (R + q * h) * (np.cos(np.radians(d)) * x + np.sin(np.radians(d)) * up) for d, c, h in K]
    e = unit(p[-1] - p[-2] + x * .012 + axis * lean * .02)
    return smooth(np.array(p + [p[-1] + e * tail * .5, p[-1] + e * tail + np.array([0, -.35 * tail, 0])]), step)


def girdle(disks, axis, R, turns=3, pitch=None, start=(0, 1, 0), n=20, out=0.0):
    """一根绳把几根料拢在一起勒几圈：disks = [(正中, 半径) 或 (正中, 半径, 长的那向, 长半径)]，axis = 圈是绕着哪根轴转的；从 start 那边起头。返回一串点"""
    axis = unit(np.asarray(axis, float))
    s = np.asarray(start, float)
    y = unit(s - axis * (s @ axis))
    x = np.cross(y, axis)
    o = np.mean([np.asarray(d[0], float) for d in disks], 0)
    g, pts = np.linspace(0, 2 * np.pi, 40, endpoint=False), []
    for d in disks:
        c = np.asarray(d[0], float) - o
        if len(d) > 2:                                                    # 斜着切过去的圆木是个椭圆
            e = unit(np.asarray(d[2], float) - axis * (np.asarray(d[2], float) @ axis))
            f = np.cross(axis, e)
            q = c + np.cos(g)[:, None] * e * (d[3] + R) + np.sin(g)[:, None] * f * (d[1] + R)
        else:
            q = c + (np.cos(g)[:, None] * x + np.sin(g)[:, None] * y) * (d[1] + R)
        pts.append(np.stack([q @ x, q @ y], 1))
    h = hull2(np.concatenate(pts))
    h = np.concatenate([h, h[:1]])
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]
    i0 = int(h[:-1, 1].argmax())
    m = max(int(turns * n), 3)
    u = l[i0] + np.linspace(0, turns, m + 1) * l[-1]
    a, b = np.interp(u % l[-1], l, h[:, 0]), np.interp(u % l[-1], l, h[:, 1])
    pitch = R * 2.08 if pitch is None else pitch
    lift = 1 + out * np.linspace(0, 1, m + 1)
    return o + x * (a * lift)[:, None] + y * (b * lift)[:, None] + axis * ((np.linspace(0, turns, m + 1) - turns / 2) * pitch)[:, None]


def crosslash(a, da, Ra, b, db, Rb, R, turns=(2.6, 2.6), pitch=None, n=20):
    """两根交着的圆料打个叉捆住：a、b 是两根在交的地方的正中，da、db 朝哪，Ra、Rb 半径。先顺一条斜线勒几圈，再顺另一条压在外头勒几圈。返回一串点"""
    a, b, da, db = np.asarray(a, float), np.asarray(b, float), unit(np.asarray(da, float)), unit(np.asarray(db, float))
    db = db if da @ db >= 0 else -db
    nn = unit(np.cross(da, db))
    nn = nn if nn @ (b - a) >= 0 else -nn
    out = []
    for i, e in enumerate((unit(da + db), unit(da - db))):
        ax = unit(np.cross(nn, e))
        D = [(c, r, e, min(r / max(np.sqrt(max(1 - (d @ e) ** 2, 0)), .3), r * 2.4)) for c, d, r in ((a, da, Ra), (b, db, Rb))]
        out.append(girdle(D, ax, R * (1 if i == 0 else 1.0), turns[i], pitch, start=nn, n=n, out=0 if i == 0 else .0) + (0 if i == 0 else 0))
    p, q = out
    o = (a + b) / 2
    e = nn                                                                # 后勒的那几圈骑在先勒的外头：前后两面各抬起一根绳
    k = np.clip(np.abs((q - o) @ e) / (np.linalg.norm(b - a) / 2 + max(Ra, Rb)), 0, 1)[:, None]
    q = q + np.sign((q - o) @ e)[:, None] * e * k * R * 1.7
    return smooth(np.concatenate([p, q]), R * .8)


def sag(a, b, drop, n=40, off=0.0):
    """两头拴着、中间坠 drop 的绳子；off 让最低点往一头偏"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = np.linspace(0, 1, n + 1)
    v = u ** (1 + off) if off >= 0 else 1 - (1 - u) ** (1 - off)
    return a + (b - a) * u[:, None] - np.array([0, 1.0, 0]) * (drop * 4 * v * (1 - v))[:, None]


def dangle(p, d, long, n=14, stiff=.25, swing=(0, 0, 0), floor=None, seed=1, wob=.012):
    """从 p 朝 d 出去、往下耷拉的一截绳头，长 long"""
    r = np.random.default_rng(seed)
    q, d = [np.asarray(p, float)], unit(np.asarray(d, float))
    s = long / n
    for i in range(n):
        d = unit(d + np.array([0, -1.0, 0]) * min(s / stiff, 1) + np.asarray(swing, float) * s + r.normal(0, wob, 3))
        x = q[-1] + d * s
        if floor is not None and x[1] < floor:
            x[1] = floor + r.uniform(0, .004)
            d = unit([d[0], 0, d[2]] if abs(d[0]) + abs(d[2]) > .1 else [r.normal(), 0, r.normal()])
        q.append(x)
    return loose(q, long if floor is None else 0.0)


class Chain:
    """一串骨头，排在 pts 这几个点上。at(u) = 走到第 u 根（小数）的那些点各跟哪两根、各几成"""

    def __init__(self, name, pts, first):
        self.pts, self.first = np.atleast_2d(np.asarray(pts, float)), first
        self.bones = [('%s_%02d' % (name, i), tuple(p)) for i, p in enumerate(self.pts)]

    def at(self, u):
        u = np.clip(np.asarray(u, float), 0, len(self.pts) - 1 - 1e-6)
        i = np.floor(u).astype(int)
        t = u - i
        t = t * t * (3 - 2 * t)                                             # 过一根骨头不起折
        return np.stack([i, i + 1], 1) + self.first, np.stack([1 - t, t], 1)


def blend(*parts):
    """几串各占几成：blend((哪两根, 各几成, 这一串占几成), …)，最多两串"""
    J = np.concatenate([p[0] for p in parts] + [np.zeros((len(parts[0][0]), 4 - 2 * len(parts)), int)], 1)
    W = np.concatenate([p[1] * np.asarray(p[2], float)[:, None] for p in parts] + [np.zeros((len(parts[0][0]), 4 - 2 * len(parts)))], 1)
    J = np.where(W > 0, J, 0)
    return J.astype(np.uint8), (W / W.sum(1, keepdims=True)).astype(np.float32)


def write_model(path, mat, pieces):
    """跟 lib.py 的 write_glb 一样，多一样：带 bones、J、W 的那块写上骨架。根底下平着排一排骨头，谁也不管着谁，静止的时候都没转没缩"""
    if not any('bones' in m for _, m in pieces):
        return write_glb(path, mat, pieces)
    import json, struct
    write_glb(path, mat, [(n, {k: x for k, x in m.items() if k not in ('bones', 'J', 'W')}) for n, m in pieces])
    raw = open(path, 'rb').read()
    n = struct.unpack('<I', raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + n]), raw[28 + n:]

    def put(a, kind, comp):
        nonlocal blob
        blob += b'\0' * (-len(blob) % 4)
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes})
        blob += a.tobytes()
        doc['accessors'].append({'bufferView': len(doc['bufferViews']) - 1, 'componentType': comp, 'count': len(a), 'type': kind})
        return len(doc['accessors']) - 1
    doc['skins'] = []
    for i, (name, m) in enumerate(pieces):
        if 'bones' not in m:
            continue
        at = doc['meshes'][i]['primitives'][0]['attributes']
        at['JOINTS_0'], at['WEIGHTS_0'] = put(m['J'].astype(np.uint8), 'VEC4', 5121), put(m['W'].astype(np.float32), 'VEC4', 5126)
        o = len(doc['nodes'])
        doc['nodes'].append({'name': 'root' if len(pieces) < 3 else 'root_' + name[-1], 'children': list(range(o + 1, o + 1 + len(m['bones'])))})
        doc['nodes'] += [{'name': b, 'translation': [float(x) for x in p]} for b, p in m['bones']]
        back = np.tile(np.eye(4, dtype=np.float32), (len(m['bones']) + 1, 1, 1))
        for j, (_, p) in enumerate(m['bones']):
            back[j + 1, 3, :3] = -np.asarray(p, np.float32)                  # 一列一列存的，平移在最后一行
        doc['skins'].append({'name': name, 'joints': list(range(o, o + 1 + len(m['bones']))), 'skeleton': o, 'inverseBindMatrices': put(back.reshape(-1, 16), 'MAT4', 5126)})
        doc['nodes'][i]['skin'] = len(doc['skins']) - 1
        doc['scenes'][0]['nodes'].append(o)
    blob += b'\0' * (-len(blob) % 4)
    doc['buffers'][0]['byteLength'] = len(blob)
    js = json.dumps(doc, separators=(',', ':'), ensure_ascii=False).encode()
    js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as h:
        h.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(blob)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


def thin_out(p, tol, far):
    """弯的地方点多，直的地方点少"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    keep = {0, len(p) - 1}

    def cut(i, j):
        if j - i < 2:
            return
        e = p[j] - p[i]
        l = np.linalg.norm(e)
        q = p[i + 1:j] - p[i]
        d = np.linalg.norm(np.cross(q, e / l) if l > 1e-9 else q, axis=1)
        k = int(d.argmax()) + i + 1
        if d.max() > tol:
            keep.add(k); cut(i, k); cut(k, j)
        elif s[j] - s[i] > far:
            k = int(np.searchsorted(s, (s[i] + s[j]) / 2))
            if i < k < j:
                keep.add(k); cut(i, k); cut(k, j)
    cut(0, len(p) - 1)
    return np.array(sorted(keep))


def round_off(tan, k, turn):
    """两圈之间最多拐 turn 度，拐多了就在当中再加一圈：绕桩的那几道不会是六角的，直的地方一圈不多"""
    bend = np.r_[0, np.cumsum(np.degrees(np.arccos(np.clip((tan[1:] * tan[:-1]).sum(1), -1, 1))))]
    out = [k[0]]
    for i, j in zip(k[:-1], k[1:]):
        n = int(np.ceil((bend[j] - bend[i]) / turn - 1e-6))
        real = np.degrees(np.arccos(np.clip(tan[i] @ tan[j], -1, 1)))            # 只是来回抖、没真拐过去的不算
        n = min(n, max(int(np.ceil(2 * real / turn)), 1)) if real < turn else n
        for t in range(1, n):
            m = int(np.searchsorted(bend, bend[i] + (bend[j] - bend[i]) * t / n))
            if out[-1] < m < j:
                out.append(m)
        out.append(j)
    return np.array(out)


def crumbs(f, n, least):
    """连在一起不到 least 个三角的碎块扔掉（全是碎块就都留着）"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]])
    lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1][f[:, 0]]
    keep = np.bincount(lab)[lab] >= least
    return f[keep] if keep.any() else f


def zip_rings(o0, n0, o1, n1):
    """把挨着的两圈缝起来，两圈的边数可以不一样多"""
    i, j, t = 0, 0, []
    while i < n0 or j < n1:
        if j == n1 or (i < n0 and (i + 1) * n1 <= (j + 1) * n0):
            t.append((o0 + i, o0 + i + 1, o1 + j)); i += 1
        else:
            t.append((o0 + i, o1 + j + 1, o1 + j)); j += 1
    return np.array(t)


# ---------------- 一套 ----------------

class Kit:
    L = None

    def __init__(self, name, ground=-1e9, seed=1):
        Kit.L = Kit.L or engine()
        self.name, self.ground, self.r = name, ground, np.random.default_rng(seed)
        self.woods, self.ropes, self.cords, self.stale, self.rigs = [], [], {}, True, {}
        self.both = False                                                  # 两面都会给人看见的（能转半圈摆的），背面不省像素
        self.origins = {}                                                  # 几块隔开摆着、一起烘的：每一块的原点在哪，写出去时各自挪回来

    def wood(self, a, b, up=(0, 1, 0), w=.2, h=None, piece='a', faces=180, dense=(1, 1, 1), **kw):
        x = Wood(a, b, up, w, h, piece, faces, dense, **dict(dict(seed=len(self.woods) + 1), **kw))
        x.kit, x.i, self.stale = self, len(self.woods), True
        self.woods.append(x)
        return x

    def rock(self, at, size, turn=(0, 0, 0), piece='a', faces=220, edge=None, **kw):
        """一块石头：正中在哪、多大（左右、高、前后）、左右转、前后倒、左右歪几度"""
        y, p, r = np.radians(turn)
        cy, sy, cp, sp, cr, sr = np.cos(y), np.sin(y), np.cos(p), np.sin(p), np.cos(r), np.sin(r)
        M = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
        at, T, B = np.asarray(at, float), M[:, 0], M[:, 1]
        return self.wood(at - T * size[0] / 2, at + T * size[0] / 2, B, size[2], size[1], piece, faces, (1, 1, 1), **dict(dict(kind=ROCK, edge=edge or .075 * min(size), facet=.012, wane=0, relief=0, wava=0, wavb=0, soak=.8, soak0=0, soak1=0), **kw))

    def turn(self, deg):
        """已经摆好的整件绕着竖轴转过去（两头对调，前后也跟着换）"""
        c, d = np.cos(np.radians(deg)), np.sin(np.radians(deg))
        M = np.array([[c, 0, d], [0, 1, 0], [-d, 0, c]])
        for w in self.woods:
            for k in 'OTAB':
                v = M @ [w.q[k + x] for x in 'xyz']
                w.q.update({k + x: float(y) for x, y in zip('xyz', v)})
        for r in self.ropes:
            r['p'] = r['p'] @ M.T
        self.stale = True

    def sync(self):
        """把所有料的数送过去"""
        if not self.stale and self.sent == sum(len(w.f) for w in self.woods):
            return
        rows, feats = [], []
        for w in self.woods:
            rows.append(w.row(len(feats)))
            feats += w.f
        self.L.parts(len(rows), fl(rows), len(feats), fl(feats if feats else [[0.0] * 10]))
        self.stale, self.sent = False, len(feats)

    def cord(self, key, R, high=None, P=None, lay=3.3, yarn=.0052, old=.5, dirt=.45, tone=1.0, seed=None, kind=HEMP):
        """一种绳子：半径 R；贴图上占 high 个像素高（按 2048 算），横着一个循环 P 米。kind：HEMP 三股麻绳、VINE 老藤（一根一根的，要成捆就用 twine 拧）、IRON 铁条"""
        P = P or (4.2 if R > .035 else 3.0 if R > .02 else 2.1)
        lays = max(1, round(P / (lay * 2 * R)))
        self.cords[key] = dict(R=R, P=P, lays=lays, yarns=max(9, round(2 * np.pi * R / max(yarn, R * .13))), seed=seed or 10 * (len(self.cords) + 1), old=old, dirt=dirt, tone=tone, kind=kind,
                               high=high or int(np.clip(2 * np.pi * R * 430, 40, 150)))

    def rope(self, p, cord, piece='a', sides=None, tol=None, far=.40, taper=(1, 1), scale=1.0, cap=(True, True), bone=None, free=None, swing=(), bend=None, turn=None):
        """照 p 这一串点走的绳子。sides = 截面几个边，bend = 绕桩打结的地方几个边（不写就按粗细来），turn = 两圈之间最多拐几度（粗绳在人跟前翻过什么东西，给 22，不然看得出是折的）。taper = 两头缩到几成（散开的绳股用），tol = 弯的地方许差几米（不写就按粗细来）。
        没拴着的那一截让着色器晃，离拴着的地方多远写进顶点色的绿：p 的末尾是 dangle 出来的，自己就算好了；swing = 两头拴着、当中荡着的那几段 [(这头, 那头, 正中当成离头多远)…]；free = 整根都当成离头多远（链子的一环）"""
        R = self.cords[cord]['R'] * scale
        tol = tol or R * (.050 if R > .025 else .13 if R > .018 else .27)
        self.ropes.append(dict(p=np.asarray(p, float), cord=cord, piece=piece, sides=sides, tol=tol, far=far, taper=taper, scale=scale, cap=cap, bone=bone, bend=bend, turn=turn, s0=float(self.r.uniform(0, 9)), a0=float(self.r.uniform(0, 1)), long=getattr(p, 'long', 0.0), base=0.0, free=free, swing=swing, luck=len(self.ropes)))
        return self.ropes[-1]

    def rig(self, piece, bones, skin):
        """这一块带骨架，能晃：bones = [(名字, 在哪)…]，名字写成 一串_号；头一根是不动的根，自己加，不用写。skin(点) 返回每个点跟哪几根（最多四根，0 是根）、各几成。
        某一根木头、绳子要另算，给它的 bone：写一个点 = 整根照那个点算；写一个函数 = 它自己的 skin"""
        assert len(bones) < 32, '骨头多了'
        self.rigs[piece] = (bones, skin)

    def fray(self, p, d, cord, piece='a', n=3, long=.20, spread=.20, scale=.9, seed=1, floor=None, limp=None, **kw):
        """绳头散成几股：先贴在一块儿，走一截才各自张开，有长有短；floor = 地在多高（拖在地上的）。
        limp = 每股几米：不张开，软软地挨着往下垂（长绳的绳尾，张开了像鸡爪子）"""
        r = np.random.default_rng(seed)
        p, d = np.asarray(p, float), unit(np.asarray(d, float))
        x = unit(np.cross(d, [0.3, 0.2, 1.0]))
        y = np.cross(d, x)
        R = self.cords[cord]['R'] * scale
        head = next((q for q in reversed(self.ropes) if q['piece'] == piece and np.linalg.norm(q['p'][-1] - p) < 1e-6), None)      # 是哪根绳子的头：跟着它一起晃
        for i in range(len(limp) if limp else n):
            a = 2 * np.pi * (i + r.uniform(-.3, .3)) / (len(limp) if limp else n)
            o = x * np.cos(a) + y * np.sin(a)
            l, m = (limp[i], 0) if limp else (long * (1.0, .50, .74, .33, .88)[i % 5] * r.uniform(.85, 1.15), 7)
            q, e = [p - d * .025 + o * R * .55], unit(d + o * spread * r.uniform(.2, .7))
            if limp:                                                 # 自己的捻劲让它弯一点，沉甸甸地垂直了
                q = dangle(q[0], unit(d + o * .22), l, n=max(int(l / .035), 4), stiff=.16, swing=o * r.uniform(-1.6, .9), seed=seed + i, wob=.085)
            for j in range(m):
                c = q[-1] + e * l / m
                if floor is not None and c[1] < floor + R:
                    c[1] = floor + R
                q.append(c)
                e = unit(e + o * spread * r.uniform(-.1, .55) + np.array([0, -.10, 0]) * l / .2 + r.normal(0, .07, 3))
            x_ = self.rope(loose(smooth(q, .012), l if floor is None else 0.0), cord, piece, sides=4, tol=.003, taper=(1, .72), scale=scale * r.uniform(.85, 1.1), **dict(dict(bone=head and head['bone']), **kw))
            if head:
                x_['base'], x_['luck'], x_['long'] = head['long'], head['luck'], x_['long'] if head['long'] else 0.0

    # ---------------- 出网格 ----------------

    def shape_wood(self, w, tight=1.0):
        import fast_simplification as fs
        from skimage.measure import marching_cubes
        ra, rb = w.ha * max(1, w.sa), w.hb * max(1, w.sb)
        ma, mb = ra * .12 + w.wane * (ra if w.kind else 1) + .012, rb * .12 + (w.wane * ra if w.kind else .3 * w.wane) + abs(w.cup) + .012
        ma, mb = ma + 1.6 * w.flare * ra, mb + 1.6 * w.flare * rb
        h = np.array([.012, max(.0045, min(.010, ra / 10)), max(.0045, min(.010, rb / 6))]) * tight
        x0, x1 = (w.x0 * .8 if w.e0 == SNAPPED else .02), (w.x1 * .8 if w.e1 == SNAPPED else .02)
        if w.kind == ROCK:
            ma, mb, x0, x1 = .03 + .25 * ra, .03 + .25 * rb, .12 * w.L + .02, .12 * w.L + .02
        lo = np.array([-x0 - 2 * h[0], -ra - ma, -rb - mb])
        n = np.ceil((np.array([w.L + x1 + 2 * h[0], ra + ma, rb + mb]) - lo) / h).astype(np.int32) + 1
        g = np.zeros(int(np.prod(n)), np.float32)
        self.L.part_grid(w.i, fl(lo), fl(h), n, g)
        g = g.reshape(n[2], n[1], n[0])
        v, f, _, _ = marching_cubes(g, 0.0)
        v = v[:, ::-1] * h + lo
        f = f[:, ::-1].astype(np.int32)
        if signed(v.astype(np.float32), f) < 0:
            f = f[:, ::-1].copy()
        v, f = biggest(v.astype(np.float32), f)
        with THIN:
            v, f = fs.simplify(v, f, target_count=min(w.faces, len(f) - 1), agg=5)
            v, f = np.array(v, np.float32), np.array(f, np.int32)
        return biggest(v, f, .25)                                  # 减面有时候会掐下来一小片，悬在空中

    def shape_rope(self, r, hidden=True):
        c = self.cords[r['cord']]
        R = c['R'] * r['scale']
        p = r['p']
        k = thin_out(p, r['tol'], r['far'])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        tan = unit(np.gradient(p, axis=0))
        if R > .022 or c['kind'] == IRON:
            k = round_off(tan, k, r['turn'] or (45 if c['kind'] == IRON else 40))
        q, T, S = p[k], tan[k], s[k]
        side = np.full(len(q), r['sides'] or (8 if R > .035 else 6 if R > .018 else 5))
        if R > .018:                                                # 绕桩、绕梁的那几道，两头看得见绳子的截面：边少了是六角的，多给几个；直的地方照旧
            by = lambda d: unit(np.stack([np.interp(S + d, s, tan[:, j]) for j in range(3)], 1))
            side[np.degrees(np.arccos(np.clip((by(-1.5 * R) * by(1.5 * R)).sum(1), -1, 1))) > 25] = r['bend'] or (10 if R > .035 else 8)
        N = np.zeros_like(q)                                       # 横着那根轴一路带过去，不打转
        n0 = unit(np.cross(T[0], [0.13, 0.31, 0.94] if abs(T[0][2]) < .9 else [0.9, 0.3, 0.1]))
        for i in range(len(q)):
            n0 = unit(n0 - T[i] * (n0 @ T[i]))
            N[i] = n0
        B = np.cross(T, N)
        u = S / S[-1]
        w = np.interp(u, [0, .12, .88, 1], [r['taper'][0], 1, 1, r['taper'][1]]) if r['taper'] != (1, 1) else np.ones(len(q))
        if c['kind'] == VINE:                                        # 藤不是一般粗的：一节一节鼓出来，朝哪边也不一定
            g = (S + r['s0']) * 2.1
            w = w * (1 + .11 * np.sin(g * 2.3 + 1.7 * np.sin(g * .9)) + .09 * np.sin(g * 5.1 + r['a0'] * 6))
        m, at = len(q), np.r_[0, np.cumsum(side + 1)]                  # 每一圈头一个点排第几（接缝那儿多一个）
        ring = np.repeat(np.arange(m), side + 1)
        a = np.concatenate([np.arange(n + 1) * 2 * np.pi / n for n in side])
        rr = (R * w * (np.pi / (side * np.sin(np.pi / side))) ** .5)[ring]
        nn = np.cos(a)[:, None] * N[ring] + np.sin(a)[:, None] * B[ring]
        v = q[ring] + rr[:, None] * nn
        U = np.stack([(S[ring] + r['s0']) / c['P'], a / (2 * np.pi)], 1)
        tri = [zip_rings(at[j], side[j], at[j + 1], side[j + 1]) for j in range(m - 1)]
        for e, (end, sg) in enumerate(((0, -1), (m - 1, 1))):         # 两头各收一个小尖顶
            if not r['cap'][e]:
                continue
            tip = len(v)
            v = np.concatenate([v, [q[end] + sg * T[end] * R * w[end] * .55]])
            nn = np.concatenate([nn, [sg * T[end]]])
            U = np.concatenate([U, [[(S[end] + sg * R * .5 + r['s0']) / c['P'], .5]]])
            l = at[end] + np.arange(side[end])
            tri.append(np.stack([l + 1, l, np.full(len(l), tip)], 1) if sg < 0 else np.stack([l, l + 1, np.full(len(l), tip)], 1))
        f = np.concatenate(tri).astype(np.int32)
        v = v.astype(np.float32)
        if hidden:                                                  # 贴着木头、埋在别的绳圈里的面看不见，不要
            fn = unit(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]))
            q4 = np.concatenate([v[f], v[f].mean(1, keepdims=True)], 1) + fn[:, None] * min(.012, R * .8)
            deep = np.zeros(len(f) * 4, np.float32)
            self.L.inside(len(deep), fl(q4.reshape(-1, 3)), deep)
            keep = deep.reshape(-1, 4).max(1) > -.002
            f = f[keep] if keep.sum() > 6 else f
            f = crumbs(f, len(v), 6)                                 # 剩下三五个三角的碎渣也不要
        uu, inv = np.unique(f, return_inverse=True)
        return v[uu], inv.reshape(-1, 3).astype(np.int32), U[uu].astype(np.float32), nn[uu].astype(np.float32)

    def slack(self, r, S):
        """绳子上走了 S 米的地方，离拴着的那头多远（米）；拴死了的是 0"""
        L = float(np.linalg.norm(np.diff(r['p'], axis=0), axis=1).sum())
        if r['free'] is not None:
            return np.full(len(S), float(r['free']))
        out = np.where(r['long'] > 0, r['base'] + np.maximum(S - (L - r['long']), 0), 0.0)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r['p'], axis=0), axis=1))]
        for a, b, much in r['swing']:
            s0, s1 = sorted(s[int(np.linalg.norm(r['p'] - np.asarray(x, float), axis=1).argmin())] for x in (a, b))
            out = np.maximum(out, much * np.sin(np.pi * np.clip((S - s0) / max(s1 - s0, 1e-6), 0, 1)))
        return out

    def segs(self):
        out = []
        for r in self.ropes:
            k = thin_out(r['p'], .006, 1.0)
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r['p'], axis=0), axis=1))]
            R = self.cords[r['cord']]['R'] * r['scale'] * np.interp(s[k] / s[-1], [0, .12, .88, 1], [r['taper'][0], 1, 1, r['taper'][1]])      # 两头收细的照收细的算，不然自己把自己当成埋住了
            p = r['p'][k]
            for a, ra, b, rb in zip(p[:-1], R[:-1], p[1:], R[1:]):
                out.append([*a, ra, *b, rb])
        return fl(out) if out else np.zeros((1, 8), np.float32)

    def gather(self, h=.016, box=None):
        self.sync()
        s = self.segs()
        pts = [s[:, :3], s[:, 4:7]] if self.ropes else []
        for w in self.woods:
            r = max(w.ha, w.hb) * 1.2
            pts.append(np.concatenate([w.at(np.linspace(0, w.L, 5)) - r, w.at(np.linspace(0, w.L, 5)) + r]))
        p = np.concatenate(pts)
        lo, hi = (p.min(0) - .12, p.max(0) + .12) if box is None else box
        self.lo, self.hi = lo, hi
        self.L.gather(fl(lo), fl(hi), h, float(self.ground), len(s) if self.ropes else 0, s)

    def look(self, path, at, view, turns=(0,), size=(960, 640), tilt=.055):
        """只看形：灰的小图"""
        rows = []
        for t in turns:
            o = np.zeros(size[0] * size[1], np.float32)
            self.L.look(size[0], size[1], *[float(x) for x in at], float(view), float(np.radians(t)), tilt, 0, 1, o)
            rows.append(o.reshape(size[1], size[0]))
        save(np.concatenate(rows, 1), path)

    # ---------------- 展开、烘、写 ----------------

    def make(self, size=2048, fine=2, rays=18, out=None, tight=1.0, far=.42, only_mesh=False):
        out = out or os.path.join(OUT, 'kit')
        t0 = time.time()
        say = lambda x: print('%5.1f 秒　%s' % (time.time() - t0, x), flush=True)
        self.gather()
        say('攒成一整件：%d 根料，%d 截绳子' % (len(self.woods), len(self.ropes)))
        self.L.hair(.0125)
        with ThreadPoolExecutor(4) as ex:
            raw = list(ex.map(lambda w: self.shape_wood(w, tight), self.woods))
        self.L.hair(0)
        say('木料 %d 个三角' % sum(len(f) for _, f in raw))
        tubes = [self.shape_rope(r) for r in self.ropes]
        say('绳子 %d 个三角' % sum(len(t[1]) for t in tubes))
        # 绳子的长条码在最上头，横着通栏（一直接着走），剩下的给木料
        k = size / 2048
        y, rows = 0, {}
        for key, c in self.cords.items():
            hi = max(int(round(c['high'] * k)), 16)
            rows[key] = (y + 2, hi)
            y += hi + 4
        laid = self.unwrap(raw, size, y) if raw else []
        say('展开了')
        parts, solid = [], []
        for key, (y0, hi) in rows.items():
            c = self.cords[key]
            W, H = size * fine, hi * fine
            o = np.zeros(W * H * 12, np.float32)
            self.L.cord_strip(W, H, fl([c[x] for x in ('R', 'P', 'lays', 'yarns', 'seed', 'old', 'dirt', 'tone', 'kind')]), o)
            o = o.reshape(H, W, 12)
            pad = 2 * fine
            o = np.concatenate([o[-pad:], o, o[:pad]])                # 上下各多铺两行，接得上
            at = (np.arange((y0 - 2) * fine, (y0 + hi + 2) * fine)[:, None] * W + np.arange(W)[None]).ravel()
            parts.append((at, o.reshape(-1, 12)))
        if raw:
            parts.append(self.bake_woods(laid, size * fine, rays, far, solid, fine))
        say('木料烘好了')
        for w, m in zip(self.woods, solid):
            m['piece'], m['bone'] = w.piece, w.bone
            m['col'][:, 1:3] = 0
        for r, (v, f, uv, n) in zip(self.ropes, tubes):
            y0, hi = rows[r['cord']]
            sky = np.zeros(len(v) * 2, np.float32)
            self.L.sky(len(v), fl(v), fl(n), .02, 24, .5, sky)
            sky = sky.reshape(-1, 2)
            uv = uv.copy()
            uv[:, 1] = (y0 + uv[:, 1] * hi) / size
            col = np.ones((len(v), 4), np.float32)
            col[:, 0] = np.clip(.18 + .95 * sky[:, 0], 0, 1)
            col[:, 1] = np.clip(self.slack(r, uv[:, 0] * self.cords[r['cord']]['P'] - r['s0']) / 2, 0, 1)      # 离拴着的地方多远，两米算满
            col[:, 2] = (r['luck'] * .618034) % 1
            m = dict(v=v, f=f, uv=uv, n=n, t=tangents(v, f, uv, n), col=col, piece=r['piece'], bone=r['bone'])
            solid.append(m)
        say('绳子的明暗量好了')
        write_maps(self.name, os.path.join(out, 'tex'), size, fine, parts)
        pieces = []
        for q in sorted({m['piece'] for m in solid}):
            ms = [m for m in solid if m['piece'] == q]
            off = np.cumsum([0] + [len(m['v']) for m in ms])
            pieces.append(('%s_%s' % (self.name, q), dict({x: np.concatenate([m[x] for m in ms]) for x in ('v', 'n', 't', 'uv', 'col')}, f=np.concatenate([m['f'] + o for m, o in zip(ms, off)]).astype(np.int32))))
            if q in self.rigs:
                bones, skin = self.rigs[q]
                J, W = zip(*(m['bone'](m['v'].astype(float)) if callable(m['bone']) else skin(m['v'].astype(float) if m['bone'] is None else np.repeat(np.atleast_2d(np.asarray(m['bone'], float)), len(m['v']), 0)) for m in ms))
                pieces[-1][1].update(bones=bones, J=np.concatenate(J), W=np.concatenate(W))
        for name, m in pieces:
            m['v'] = m['v'] - np.asarray(self.origins.get(name[-1], (0, 0, 0)), np.float32)
        write_model(os.path.join(out, 'models', self.name + '.glb'), self.name, pieces)
        for name, m in pieces:
            e = m['v'].max(0) - m['v'].min(0)
            print('    %s　%d 个三角　宽 %.2f 高 %.2f 厚 %.2f 米' % (name, len(m['f']), *e))
        say('写好了，一共 %d 个三角' % sum(len(m['f']) for _, m in pieces))
        return pieces

    def unwrap(self, raw, size, top, pad=3):
        """每根料在自己的坐标里展开，再自己码进贴图剩下的那一块（xatlas 只会码成方的）"""
        import xatlas
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        at = xatlas.Atlas()
        for (v, f), w in zip(raw, self.woods):
            s = v * np.float32(w.dense)
            at.add_mesh(s.astype(np.float32), f.astype(np.uint32), smooth_normals(s, f).astype(np.float32))
        co, po = xatlas.ChartOptions(), xatlas.PackOptions()
        co.max_cost, co.normal_deviation_weight, co.roundness_weight, co.straightness_weight, co.max_iterations = 5.0, 1.6, 0.02, 4.0, 4
        po.texels_per_unit, po.resolution, po.padding, po.bilinear, po.rotate_charts, po.bruteForce = 256.0, 0, 2, True, True, False
        at.generate(co, po)
        charts, meshes = [], []
        for i, ((v, f), w) in enumerate(zip(raw, self.woods)):
            vm, idx, uv = at[i]
            uv = uv * [at.width, at.height] / 256.0                     # 米（按 dense 缩过的）
            e = np.concatenate([idx[:, [0, 1]], idx[:, [1, 2]]])
            n, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(uv), len(uv))), directed=False)
            o = np.zeros_like(v, np.float32)                            # 这一片朝哪边：背着镜头的、朝地的看不见，少给点像素，省下来给正面
            self.L.part_out(w.i, len(v), fl(v), o)
            q = o[vm][idx]
            face = np.zeros((n, 3))
            np.add.at(face, lab[idx[:, 0]], np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]))
            face = unit(face)
            for c in range(n):
                m = np.flatnonzero(lab == c)
                fx, fy, fz = face[c]
                rock = w.kind == ROCK
                p = uv[m] * ((.36 if rock else .62) if fy < -.62 else .50 if fz < -.38 and not self.both else 1.45 if rock else 1.0)
                lo, hi = p.min(0), p.max(0)
                p = p - lo
                if hi[1] - lo[1] > hi[0] - lo[0]:                         # 长的那一向放横
                    p = np.stack([p[:, 1], (hi - lo)[0] - p[:, 0]], 1)
                charts.append((i, m, p, p.max(0)))
            meshes.append([v[vm], idx.astype(np.int32), np.zeros((len(vm), 2), np.float32), vm])
        W, H = size, size - top
        need = sum(c[3][0] * c[3][1] for c in charts)
        lo, hi, best = .3 * np.sqrt(W * H / need), 1.15 * np.sqrt(W * H / need), None
        for _ in range(9):
            mid = (lo + hi) / 2
            got = skyline([(c[3][0] * mid + 2 * pad, c[3][1] * mid + 2 * pad) for c in charts], W, H)
            if got is None:
                hi = mid
            else:
                lo, best = mid, (mid, got)
        assert best, '木料码不下'
        s, pos = best
        print('    展开：%d 片，一米 %d 个像素（按 1 算），用上 %.0f%%' % (len(charts), s, 100 * need * s * s / (W * H)))
        for (i, m, p, _), (x, y) in zip(charts, pos):
            meshes[i][2][m] = (p * s + [x + pad, y + pad + top]) / size
        return meshes

    def bake_woods(self, laid, S, rays, far, solid, fine=1):
        V, Fc, Uv, N, NL, T, VL, who, nv = [], [], [], [], [], [], [], [], 0
        for w, (v, f, uv, src) in zip(self.woods, laid):
            o = np.zeros_like(v, np.float32)
            self.L.part_out(w.i, len(v), fl(v), o)
            n, nl = normals(o, f, src), normals(v, f, src)
            t = tangents(o, f, uv, n)
            solid.append(dict(v=o, f=f, uv=uv, n=n, t=t, col=np.ones((len(v), 4), np.float32)))
            for a, x in ((V, o), (Uv, uv), (N, n), (NL, nl), (T, t), (VL, v)):
                a.append(x)
            Fc.append(f + nv); who.append(np.full(len(f), w.i, np.int32)); nv += len(v)
        V, Fc, Uv, N, NL, T, VL, who = [np.concatenate(x) for x in (V, Fc, Uv, N, NL, T, VL, who)]
        tri, ba = np.zeros(S * S, np.int32), np.zeros(S * S * 2, np.float32)
        self.L.raster(len(Fc), fl(Uv[Fc].reshape(-1)), S, S, 1.5, tri, ba)
        at = np.flatnonzero(tri >= 0)
        b = ba.reshape(-1, 2)[at]
        b = np.concatenate([b, 1 - b.sum(1, keepdims=True)], 1)
        ft = Fc[tri[at]]
        mixin = lambda x: np.einsum('ij,ijk->ik', b, x[ft])
        n, t = unit(mixin(N)), unit(mixin(T[:, :3]))
        bt = unit(mixin(np.cross(N, T[:, :3]) * T[:, 3:4]))
        from scipy.ndimage import uniform_filter
        o, wi, pp, nn = np.zeros((len(at), 12), np.float32), np.ascontiguousarray(who[tri[at]], np.int32), fl(mixin(VL)), fl(unit(mixin(NL)))
        # 一格 fine×fine 个小像素里挑一个，量缝暗、淋雨、凹凸棱；跟左右上下抹匀了，再拿去给每个小像素用
        g = S // fine
        cell, first, inv = np.unique(at // S // fine * g + at % S // fine, return_index=True, return_inverse=True)
        sh, waste = np.zeros((len(first), 4), np.float32), np.zeros((len(first), 12), np.float32)
        self.L.part_bake(len(first), np.ascontiguousarray(wi[first]), fl(pp[first]), fl(nn[first]), .022, .0009, rays, far, None, sh.ctypes.data, waste)
        im, on = np.zeros(g * g, np.float32), np.zeros(g * g, np.float32)
        on[cell] = 1
        near = np.maximum(uniform_filter(on.reshape(g, g), 3), 1e-6)
        for c in (0, 1):
            im[:] = 0
            im[cell] = sh[:, c]
            sh[:, c] = (uniform_filter(im.reshape(g, g), 3) / near).ravel()[cell]
        given = fl(sh[inv])
        self.L.part_bake(len(at), wi, pp, nn, .022, .0009, rays, far, given.ctypes.data, None, o)
        q = np.linalg.solve(np.stack([t, bt, n], 2), o[:, 1:4].astype(np.float64)[:, :, None])[:, :, 0]
        q[:, 2] = np.maximum(q[:, 2], .04)
        o[:, 1:4] = unit(q)
        return at, o


def skyline(rects, W, H):
    """把一堆长方块码进 W×H：每次挑最低的地方放。放不下返回 None"""
    order = sorted(range(len(rects)), key=lambda i: (-rects[i][1], -rects[i][0]))
    line = [[0.0, 0.0, float(W)]]                                      # 从哪儿起、多高、多宽
    pos = [None] * len(rects)
    for i in order:
        w, h = rects[i]
        best = None
        for a in range(len(line)):
            x = line[a][0]
            if x + w > W:
                break
            y, b, left = 0.0, a, w
            while left > 1e-6:
                y = max(y, line[b][1])
                if best and y + h >= best[0]:
                    break
                left -= line[b][2]
                b += 1
            else:
                if y + h <= H and (best is None or y + h < best[0]):
                    best = (y + h, x, y, a)
        if best is None:
            return None
        top, x, y, a = best
        pos[i] = (x, y)
        new, end = [[x, top, w]], x + w
        rest = []
        for s in line[a:]:
            if s[0] + s[2] <= end + 1e-6:
                continue
            if s[0] < end:
                rest.append([end, s[1], s[0] + s[2] - end])
            else:
                rest.append(s)
        line = line[:a] + new + rest
        k = 0
        while k + 1 < len(line):
            if abs(line[k][1] - line[k + 1][1]) < 1e-6:
                line[k][2] += line[k + 1][2]
                del line[k + 1]
            else:
                k += 1
    return pos


from concurrent.futures import ThreadPoolExecutor
