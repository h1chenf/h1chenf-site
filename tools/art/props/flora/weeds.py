"""荒地上的高杆子，冬天站着的死草：枯伞花、羊蹄草、枯蓟、起绒草。全靠影子认，所以每样只抓一个样子：
伞花是一把把倒撑的伞骨，羊蹄草是一根根锈了的塔尖，蓟是一身刺挂着破布，起绒草是一架枝形烛台。
都湿透了、发黑，只有梢头和右边那条棱吃得到光。不用竹子那种节，也不画成一把扇子。"""
import sys
from kit import *
import paint
from litter import face


# ------------------------------------------------------------ 料子

def ribbed(seed, real, ribs=9, nodes=(0.26, 0.52, 0.76), tone=0.11, foot=(0.02, 0.35), prick=0.0, deep=0.55):
    """空心的老杆子：一圈竖棱，棱亮沟黑；长枝子的地方鼓一圈，底下发黑；裂了几道长口子。prick 刺根子留下的小疙瘩"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        y = s * real[1]
        a = x * np.pi
        cx, cy = np.cos(a) * 1.6, np.sin(a) * 1.6
        ridge = 0.5 + 0.5 * np.cos((a / 2 / np.pi * ribs + 0.12 * noise(cx, cy + y / 200, seed)) * 2 * np.pi)
        fine = noise(cx * 8, cy * 8 + y / 150, seed + 1)
        old = fbm(cx * 0.9, cy * 0.9 + y / 160, seed + 2, 4)
        t = tone * (0.80 + 0.32 * ridge) * (1 + 0.55 * old + 0.2 * fine)
        z = deep * ridge + 0.15 * fine
        for n in nodes:
            d = y - n * real[1] - 4 * np.cos(a + n * 40)
            t = t * (1 - 0.55 * bell(d + 9, 10)) * (1 + 0.45 * bell(d - 5, 4))
            z = z + 1.3 * bell(d, 7)
        r = np.random.default_rng(seed)
        for k in range(5):                                          # 裂口
            at, lo, hi = r.uniform(-0.8, 0.8), *sorted(r.uniform(0.15, 1.0, 2) * real[1])
            gap = np.abs(x - at - 0.05 * noise(y / 40, 0 * s, seed + 10 + k)) / (0.05 * np.sqrt(np.clip((y - lo) * (hi - y), 0, None)) / (hi - lo + 1) * 2 + 1e-4)
            t = t * (1 - 0.8 * step(1.2, 0.7, gap))
            z = z - 1.0 * step(1.3, 0.6, gap)
        spot = step(0.25, 0.60, noise(cx * 2.2, cy * 2.2 + y / 17, seed + 3)) * step(-0.1, 0.4, noise(cx, cy + y / 120, seed + 4))
        t = t * (1 - 0.5 * spot)
        if prick:
            gx, gy = x * real[0] / 2 / 9 + 0.5 * np.floor(y / 13), y / 13
            q = np.hypot((gx % 1) - 0.5, (gy % 1) - 0.5)
            on = bell(q, 0.20) * (noise(np.floor(gx) * 1.3, np.floor(gy) * 1.7, seed + 5) > 0)
            t, z = t * (1 + 0.9 * prick * on), z + 1.2 * prick * on
        low = step(foot[1], foot[0], s + 0.05 * fine)
        wet = step(0.05, 0.45, noise(cx * 1.1, cy * 1.1 + y / 90, seed + 6))
        t = t * (1 - 0.82 * low)
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.BROWN, paint.STRAW, ridge), h=z, rough=np.clip(0.66 + 0.1 * fine - 0.20 * wet * (1 - low) + 0.2 * low, 0.3, 1), damp=0.35 + 0.35 * wet * (1 - low), ao=(0.75 + 0.25 * ridge) * (1 - 0.4 * low), real=real)
    return paint_


def valves(seed, real, tone=0.13, cell=7.5):
    """羊蹄草的籽：三片小翅膀包着一粒，一片压一片，锈色；当中那粒亮"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        n = max(int(real[0] / cell), 1)
        u, v = (x + 1) / 2 * n, s * real[1] / cell
        best, t, z, ao = np.full_like(s, -9.0), np.full_like(s, 0.35 * tone), 0 * s, np.full_like(s, 0.45)
        for i in range(-1, 2):
            for j in range(-1, 2):
                iu, iv = np.floor(u) + i, np.floor(v) + j
                wu = np.mod(iu, n)                                  # 绕一圈接得上
                rnd = lambda k, b: noise(wu * 5.31 + k + 0.5, iv * 7.17 + k * 1.9 + 0.5, seed + b)
                dx, dy = u - iu - 0.5 - 0.6 * rnd(0, 1), v - iv - 0.5 - 0.6 * rnd(3, 2)
                a = np.arctan2(dy, dx)
                q = np.hypot(dx, dy) / (0.70 * (1 + 0.20 * np.cos(3 * a + 8 * rnd(5, 3))))
                up = rnd(7, 4)
                on = (q < 1) & (up > best)
                shade = tone * (0.62 + 0.45 * (up + 0.6)) * (0.62 + 0.38 * step(0, 0.35, 1 - q)) * (1 + 0.75 * bell(q, 0.30)) * (1 + 0.15 * np.cos(a * 9))
                t, z, ao = np.where(on, shade, t), np.where(on, 1.2 * up + 0.9 * bell(q, 0.35) + 0.4 * (1 - q), z), np.where(on, 0.5 + 0.5 * step(0, 0.4, 1 - q), ao)
                best = np.where(on, up, best)
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.BROWN, paint.STRAW, np.clip(t * 4, 0, 1)), h=z, rough=0.80 - 0.10 * step(0.1, 0.5, best), damp=0.35 + 0 * s, ao=ao, real=real)
    return paint_


def scales(seed, real, tone=0.12, across=11, rows=8):
    """蓟头：鳞片一层压一层往上收，每片当中一道棱，尖上一根白刺"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        u, v = (x + 1) / 2 * across, s * rows
        t, z, ao = np.full_like(s, 0.012), 0 * s, np.full_like(s, 0.4)
        for i in range(1, -3, -1):                                   # 从上头一排画到底下一排：底下的压着上头的
            row = np.floor(v) + i
            g = (v - row) / 2.2
            for j in (0, 1):
                mid = np.floor(u + 0.5 * np.mod(row, 2)) + j - 0.5 * np.mod(row, 2)
                id_ = np.mod(mid, across)
                half = 0.62 * np.clip(1 - g, 0, 1) ** 0.75
                q = np.abs(u - mid) / np.maximum(half, 0.02)
                on = (q < 1) & (g > 0) & (g < 1) & (row >= 0)
                luck = noise(id_ * 3.7 + 0.5, row * 2.9 + 0.5, seed)
                shade = tone * (0.55 + 0.9 * g ** 2 + 2.6 * step(0.72, 0.95, g)) * (0.5 + 0.5 * step(0, 0.4, 1 - q)) * (1 + 0.5 * bell(q, 0.25)) * (1 + 0.5 * luck)
                t = np.where(on, shade, t * np.where((q < 1.35) & (g > 0) & (g < 1.05), 0.75, 1.0))
                z = np.where(on, 1.4 * (1 - g) + 0.6 * (1 - q) + 0.5 * bell(q, 0.25) + 0.8 * step(0.75, 0.95, g), z)
                ao = np.where(on, 0.45 + 0.55 * step(0, 0.5, 1 - q), ao)
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.BROWN, paint.STRAW, np.clip(t * 4, 0, 1)), h=z, rough=0.70 + 0.08 * noise(x * 9, s * 9, seed + 1), damp=0.35 + 0 * s, ao=ao, real=real)
    return paint_


def quills(seed, real, tone=0.13, cell=9.0):
    """起绒草的头：蜂窝一样的坑，坑沿亮、坑底黑，每个坑里一根刺往上挑，压着上头那个坑"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        n = max(int(real[0] / cell), 1)
        t, z = np.full_like(s, 0.012), 0 * s
        u, v = (x + 1) / 2 * n, s * real[1] / cell / 0.87
        row = np.floor(v)
        uu = u + 0.5 * np.mod(row, 2)
        q = np.hypot((uu % 1) - 0.5, ((v % 1) - 0.5) * 0.95) / 0.5
        rim = step(0.62, 0.98, q)
        t = tone * (0.10 + 0.75 * rim)
        z = 1.0 * rim
        for i in (0, 1, 2):                                          # 刺：从下头的坑里挑上来的也算
            rw = row - i
            uu = u + 0.5 * np.mod(rw, 2)
            id_ = np.mod(np.floor(uu), n)
            sway = 0.16 * noise(id_ * 2.3 + 0.5, rw * 3.1 + 0.5, seed)
            g = (v - rw - 0.35) / 1.9
            q2 = np.abs((uu % 1) - 0.5 - sway * g) / np.maximum(0.17 * np.clip(1 - g, 0, 1), 1e-3)
            on = (g > 0) & (g < 1) & (q2 < 1) & (rw >= 0)
            t = np.where(on, tone * (1.0 + 1.5 * g) * (1 + 0.6 * noise(id_ * 1.7 + 0.5, rw * 1.3 + 0.5, seed + 1)), t)
            z = np.where(on, 1.2 + 1.5 * g + 0.4 * (1 - q2), z)
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.BROWN, paint.STRAW, np.clip(t * 4, 0, 1)), h=z, rough=0.74 + 0 * s, damp=0.3 + 0 * s, ao=np.clip(0.35 + 0.4 * z, 0, 1), real=real)
    return paint_


def silk(seed, real, tone=0.3):
    """蓟的绒：细丝顺着长，湿了黏成股，股和股中间暗，根上暗梢上亮"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        way = x * (1.25 - 0.45 * s)
        a, b = noise(way * 3.2, 0.7 * s, seed), noise(way * 9, 1.4 * s, seed + 1)
        clot = step(-0.45, 0.30, a)
        t = tone * (0.35 + 0.65 * clot) * (1 + 0.35 * b) * (0.30 + 0.70 * step(0.0, 0.55, s))
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.STRAW, paint.STRAW, 0 * s), h=0.6 * a + 0.35 * b, rough=0.80 - 0.12 * clot, damp=0.3 + 0 * s, ao=0.6 + 0.4 * clot, real=real)
    return paint_


# ------------------------------------------------------------ 形

class Bag:
    """零碎的面攒成一块"""
    def __init__(self):
        self.v, self.f, self.n, self.uv, self.k = [], [], [], [], 0

    def put(self, v, f, n, uv):
        v = np.asarray(v, float)
        self.v.append(v); self.f.append(np.asarray(f) + self.k); self.n.append(np.asarray(n, float)); self.uv.append(np.asarray(uv, float))
        self.k += len(v)

    def all(self):
        return tuple(np.concatenate(x) for x in (self.v, self.f, self.n, self.uv))


def basis(d):
    a = np.cross(d, CAM)
    a = unit(a if np.linalg.norm(a) > 0.2 else np.cross(d, LEFT))
    return a, np.cross(a, d)


def strip(bag, pts, wide, tile, v=(0.0, 1.0), puff=0.7):
    """几个点连成一条窄片，宽的那面朝镜头，法线两边撇开，看着是圆的"""
    pts = np.asarray(pts, float)
    m = len(pts)
    d = unit(np.gradient(pts, axis=0))
    e = np.cross(d, CAM)
    e = unit(np.where(np.linalg.norm(e, axis=1, keepdims=True) > 0.15, e, np.cross(d, UP)))
    up = np.cross(e, d)
    up = np.where(up[:, 2:] < 0, -up, up)
    w = np.broadcast_to(wide, m)[:, None] / 2
    x0, y0, x1, y1 = tile
    s = np.linspace(v[0], v[1], m)
    V = np.stack([pts - e * w, pts + e * w], 1).reshape(-1, 3)
    n = np.stack([unit(up - e * puff), unit(up + e * puff)], 1).reshape(-1, 3)
    uv = np.stack([np.tile([x0, x1], m), np.repeat(y1 + (y0 - y1) * s, 2)], 1)
    f = []
    for i in range(m - 1):
        a = 2 * i
        f += [[a, a + 1, a + 3], [a, a + 3, a + 2]]
    bag.put(V, f, n, uv)


def fan(bag, p, way, wide, tile, u=(0.0, 1.0), tip=0.0):
    """一小片倒三角：尖在根上，宽的在外头。一撮籽就是三四片。tip 外头当中再鼓出来几成（给了就多一个面）"""
    way = np.asarray(way, float)
    e = np.cross(way, CAM)
    e = unit(e) if np.linalg.norm(e) > 0.15 * np.linalg.norm(way) else LEFT
    n = np.cross(e, unit(way))
    n = n if n[2] > 0 else -n
    x0, y0, x1, y1 = tile
    a, b = x0 + (x1 - x0) * u[0], x0 + (x1 - x0) * u[1]
    if tip:
        k = 1 - tip
        ym = y1 + (y0 - y1) * k
        bag.put([p, p + way * k + e * wide / 2, p + way, p + way * k - e * wide / 2], [[0, 1, 2], [0, 2, 3]], [n, unit(n + e * 0.7), n, unit(n - e * 0.7)], [[(a + b) / 2, y1], [b, ym], [(a + b) / 2, y0], [a, ym]])
        return
    bag.put([p, p + way + e * wide / 2, p + way - e * wide / 2], [[0, 1, 2]], [n, unit(n + e * 0.6), unit(n - e * 0.6)], [[(a + b) / 2, y1], [b, y0], [a, y0]])


def thorns(c, q, many, rad, tile, ride, ph, a=0.1, b=0.95, long=(0.013, 0.022), rank=0.5, down=0.25):
    """杆子上的刺：贴着杆边支出来，尖往下撇一点"""
    r = c.r
    at, way = [], []
    for k in range(many):
        t = a + (b - a) * (k + r.uniform(0, 1)) / many
        p, d, _ = q.at(t)
        e1, e2 = basis(d)
        g = r.choice([0, np.pi]) + r.normal(0, 0.8)
        out = np.cos(g) * e1 + np.sin(g) * e2
        rd = np.interp(t, q.s, rad)
        at.append(p + out * rd * 0.7)
        way.append(unit(out - d * down) * (r.uniform(*long) + rd * 0.3))
    rr = [ride[0] + (ride[1] - ride[0]) * (a + (b - a) * (k + 0.5) / many) ** 1.5 for k in range(many)]
    c.add(spikes(at, way, 0.0125, tile, rr, r), phase=ph, rank=rank)


def post(c, root, d0, long, soft, rad, kind, ph, ride, sides=5, weak=(), v=(0.0, 1.0), thin=0.5, wob=0.5, wind=0.5, head=0.0, curl=0.0, rank=0.0, least=5, heed=1.6, cap=False, floor=None, nodes=()):
    """一根杆子。d0 从哪个方向长出来，rad 根上多粗，thin 梢上剩几成，nodes 哪几处鼓一圈"""
    q = grow(root, d0, long, soft, wind=wind, taper=thin, power=2.4, head=head, weak=weak, wob=wob, rng=c.r, curl=curl, floor=floor)
    rd = rad * (1 - (1 - thin) * q.s)
    for n in nodes:
        rd = rd * (1 + 0.45 * bell(q.s - n, 0.018))
    for at, k in weak:
        rd = rd * (1 - 0.3 * bell(q.s - at, 0.02))
    c.add(Tube(q, rd, c.where[kind], sides=sides, v0=v[0], v1=v[1], cap=cap), ride=ride, phase=ph, rank=rank, least=least, heed=heed)
    return q, rd


def side_of(d, face, off):
    """从朝 d 的杆子上往 face 那边岔出去 off 度"""
    out = aim(90, face)
    out = unit(out - d * (out @ d))
    return unit(d * np.cos(np.radians(off)) + out * np.sin(np.radians(off)))


# ------------------------------------------------------------ 枯伞花

def umbel(c, p, d, size, rays, ride, ph, rank=0.0, bowl=0.28, open_=76, miss=0.10, tuft=4, drag=0.10, bend=3):
    """一把伞骨：骨子从一个点撒出去，头上各一小撮籽，合起来一个平顶；掉了几根，歪了几根。bowl 往上拢多少（过 1 就往里抱成一团），bend 一根骨子分几截"""
    r = c.r
    e1, e2 = basis(d)
    near, far = Bag(), Bag()
    bone, seed = c.where['骨'], c.where['籽']
    for k in range(rays):
        g = np.sqrt((k + 0.6) / rays)
        a = k * 2.39996 + r.normal(0, 0.18)
        out = np.cos(a) * e1 + np.sin(a) * e2
        long = size * (0.60 + 0.40 * g) * r.uniform(0.86, 1.10)
        gone = r.uniform() < miss
        t0 = np.radians(min(open_ * 1.10 * g + r.normal(0, 4), 98))
        t1 = t0 * (1 - bowl) + np.radians(r.normal(0, 5))
        m = bend if g > 0.45 else 2
        pts, go = [p], None
        for i in range(m):
            t = t0 + (t1 - t0) * (i / max(m - 1, 1)) ** 1.2
            go = unit(unit(d * np.cos(t) + out * np.sin(t)) + (LEFT * drag - UP * 0.05) * i / m)
            pts.append(pts[-1] + go * long / m)
            if gone and i == m - 2:
                break
        strip(near, pts, np.linspace(0.0125, 0.0100, len(pts)), bone)
        if k % 2 == 0:
            strip(far, [p, pts[-1]], [0.017, 0.014], bone)
        if gone:
            continue
        big = size * 0.19 * r.uniform(0.8, 1.2) * (0.75 + 0.35 * g)
        for j in range(tuft):                                       # 骨子头上那一小撮
            b = j * 2.4 + a
            o = np.cos(b) * e1 + np.sin(b) * e2
            fan(near, pts[-1] - go * 0.004, unit(go * 0.6 + d * 0.5 + o * (0.85 if j else 0.1)) * big * r.uniform(0.75, 1.15), 0.0170 * r.uniform(0.85, 1.2), seed, u=(r.uniform(0, 0.4), r.uniform(0.6, 1.0)), tip=0.30 if bend == 3 else 0.0)
        if k % 2 == 0:
            fan(far, pts[-1] - go * 0.01, unit(go * 0.6 + d * 0.5) * big * 1.1, big * 1.5, seed)
    c.add(Patch(*near.all(), ride, far=far.all(), shake=0.6), phase=ph, flutter=0.35, rank=rank)


def tatter(c, g, wide, kind, ride, ph, rank=0.4, turn=60, spin=110, m=7, rough=0.38, neck=0.30, flat=None, flutter=0.6, split=True):
    """照一条线长出来的破叶子：两边各撕各的，梢上裂成两绺。flat 给了就按它定叶面朝哪边（趴在地上的）"""
    r = c.r
    ax = twisted(g, (r.choice([-1, 1]) * turn) + r.uniform(-spin, spin) * g.s, 0.6) if flat is None else unit(np.cross(g.d, flat))
    x0, y0, x1, y1 = c.where[kind]
    mid = (x0 + x1) / 2
    full = lambda u: wide / 2 * (neck + (1 - neck) * step(0, 0.24, u)) * np.maximum(1 - np.clip((u - 0.42) / 0.58, 0, 1) ** 1.7, 0.10)

    def lay(m, rough):
        V, n, uv, f = [], [], [], []
        for i in range(m + 1):
            u = i / m * 0.86
            k = int(round(u * (len(g.s) - 1)))
            nn = unit(np.cross(ax[k], g.d[k]))
            fold = r.uniform(-0.25, 0.45)
            for sgn in (-1, 1):
                w = full(u) * (1 + (r.uniform(-rough, rough) if 0 < i else 0))
                V.append(g.p[k] + ax[k] * sgn * w + nn * w * fold + (g.d[k] * r.normal(0, 0.12) * g.long / m if 0 < i else 0)); n.append(unit(nn + ax[k] * sgn * 0.45)); uv.append([mid + sgn * 0.47 * (x1 - x0) * min(w / (wide / 2) * 0.9 + 0.1, 1), y1 + (y0 - y1) * u])
            if i:
                a = 2 * (i - 1)
                f += [[a, a + 1, a + 3], [a, a + 3, a + 2]]
        a = 2 * m                                                    # 梢：两绺，一长一短
        nn = n[-1]
        core = (V[a] + V[a + 1]) / 2
        for sgn, far_ in ((-1, 1.0), (1, r.uniform(0.35, 0.8))) if split else ((0, 1.0),):
            e = g.p[-1] + (ax[-1] * sgn * wide * 0.10) if far_ == 1.0 else core + (g.p[-1] - core) * far_ + ax[-1] * sgn * wide * 0.22
            V += [core, e]; n += [nn, nn]; uv += [[mid, y1 + (y0 - y1) * 0.86], [mid + sgn * 0.25 * (x1 - x0), y0]]
            b = len(V)
            f.append([a, b - 2, b - 1] if sgn < 0 else [b - 2, a + 1, b - 1] if sgn > 0 else [a, a + 1, b - 1])
        V = np.array(V)
        if g.p[0, 1] < 0.06:
            V[:, 1] = np.maximum(V[:, 1], 0.004)
        return V, np.array(f), np.array(n), np.array(uv)
    return c.add(Patch(*lay(m, rough), ride, far=lay(max(m // 2, 2), rough * 0.5), shake=0.7), phase=ph, flutter=flutter, rank=rank)


def rag(c, q, t, long, wide, face, off, kind, ride, ph, soft=26, rank=0.4, wind=0.5, turn=60, weak=(), m=6):
    """挂在杆子上的枯叶：湿透了，顺着杆子耷拉着，边扯烂了"""
    p, d, _ = q.at(t)
    g = grow(p, side_of(d, face, off), long, soft, wind=wind, taper=0.3, power=2.2, weak=weak, wob=2.6, rng=c.r, floor=0.004)
    tatter(c, g, wide, kind, ride, ph, rank=rank, turn=turn, m=m)


def slump(c, x, z, lean, face, long, wide, soft, kind, rank, y=0.012, m=7, rough=0.28, weak=(), split=True):
    """根上趴下去的叶子：从根上出来，弯下去贴着地走，叶面朝天"""
    r = c.r
    g = grow((x, y, z), aim(lean, face), long, soft, wind=0.4, taper=0.35, power=2.0, weak=weak, wob=2.2, rng=r, floor=0.006)
    tatter(c, g, wide, kind, 0.02, r.uniform(), rank=rank, m=m, rough=rough, neck=0.22, flat=UP * 0.75 + CAM * 0.6 + r.normal(0, 0.25, 3), flutter=0.2, split=split)


def umbel_a():
    c = Clump(131)
    c.where = atlas.where
    r = c.r
    UPR = lambda lean, face=0.0: aim(lean, face)

    def tall(x, z, long, lean, face, soft, rad, big, rays, weak=(), v=(0.0, 1.0), open_=76, bowl=0.28, sides=5, head=0.5):
        ph = r.uniform()
        ride = 0.22 * long
        q, rd = post(c, (x, -0.02, z), UPR(lean, face), long, soft, rad, '杆', ph, (0, ride), sides=sides, weak=weak, v=v, thin=0.42, wob=0.55, wind=0.5, head=head, nodes=[(n - v[0]) / (v[1] - v[0]) for n in NODE if v[0] < n < v[1]])
        umbel(c, q.p[-1], q.d[-1], big, rays, ride, ph, open_=open_, bowl=bowl)
        return q, ph, ride

    def branch(q, ph, ride, t, face, off, long, big, rays, bowl=0.3, curl=0.0, open_=70):
        p, d, _ = q.at(t)
        a = ride * t ** 1.5
        b, _ = post(c, p, side_of(d, face, off), long, 0.8, 0.0085, '细杆', ph, (a, a + 0.05), sides=3, thin=0.7, wob=0.8, wind=0.4, head=0.4, curl=curl, rank=0.15, least=3, heed=1.4)
        umbel(c, b.p[-1], b.d[-1], big, rays, a + 0.05, ph, rank=0.2, bowl=bowl, open_=open_, tuft=3, bend=2)
        w = grow(p - d * 0.03, side_of(d, face, off * 0.7), 0.13, 3, wind=0.2, rng=r, wob=1)         # 抱着杆子的那片鞘
        c.add(Ribbon(w, 0.034 * np.maximum(1 - w.s ** 2, 0), c.where['鞘'], 60, show=0.6), ride=(a, a), phase=ph, rank=0.5, least=2)

    # 老大：直的，三把伞；老二矮一头，往左倾；老三从半腰折了，伞倒挂着；右边一根矮的，伞抱成一团没撒开
    q, ph, ride = tall(0.06, 0.0, 1.86, 2, 10, 0.55, 0.0185, 0.235, 19, sides=6)
    branch(q, ph, ride, NODE[1], 180, 36, 0.50, 0.130, 11)
    branch(q, ph, ride, NODE[2], 10, 38, 0.34, 0.120, 10, open_=74)
    rag(c, q, NODE[1] - 0.004, 0.40, 0.058, -10, 60, '烂一', ride * 0.4, ph, soft=34)
    rag(c, q, NODE[1] - 0.010, 0.27, 0.044, 40, 80, '烂二', ride * 0.4, ph, soft=40, rank=0.6)
    rag(c, q, NODE[0], 0.34, 0.062, 190, 50, '烂二', ride * 0.15, ph, soft=40)
    q, ph, ride = tall(-0.12, 0.10, 1.50, 11, 14, 0.75, 0.0155, 0.180, 15, v=(0.1, 0.92), open_=80)
    branch(q, ph, ride, (NODE[2] - 0.1) / 0.82, 200, 34, 0.26, 0.085, 8, bowl=1.0)
    rag(c, q, (NODE[1] - 0.1) / 0.82, 0.32, 0.050, 20, 60, '烂二', ride * 0.4, ph, soft=30)
    q, ph, ride = tall(0.20, -0.08, 1.62, -7, -20, 0.6, 0.0165, 0.185, 15, weak=[(0.57, 0.0004)], v=(0.05, 0.95), bowl=0.2)
    q, ph, ride = tall(0.33, 0.06, 0.84, -19, 25, 0.9, 0.0115, 0.110, 13, v=(0.45, 1.0), bowl=1.35, open_=84, sides=4)
    # 早断了的一截空杆子，豁着口
    q, rd = post(c, (-0.27, -0.02, -0.04), UPR(17), 0.46, 0.3, 0.0150, '杆', 0.3, (0, 0.04), sides=5, v=(0.0, 0.30), thin=0.9, least=2, cap=True, rank=0.2)
    e, d, _ = q.at(1.0)
    c.add(spikes([e - d * 0.01] * 3, [unit(d + v) * h for v, h in ((np.array([0.2, 0, 0.3]), 0.055), (np.array([-0.3, 0, 0.1]), 0.035), (np.array([0.1, 0, -0.3]), 0.045))], 0.014, c.where['鞘'], 0.04, r), phase=0.3, rank=0.4)
    # 根上：塌了的老叶子，一摊黑
    for k in range(13):
        up = k % 3 == 0                                             # 三片里一片还拱着，把杆子脚边垫起来
        slump(c, r.normal(0.05, 0.12), r.normal(0.02, 0.06), r.uniform(8, 34) if up else r.uniform(30, 80), 28 * k + r.normal(0, 14), r.uniform(0.24, 0.42), r.uniform(0.045, 0.075), r.uniform(6, 11) if up else r.uniform(10, 28), ['烂一', '烂二'][k % 2], 0.08 * k + 0.05, m=5, rough=0.4)
    return c


NODE = (0.27, 0.53, 0.77)


def sheet_umbel(seed):
    a = Atlas(1024, 256)
    a.column(72, ('杆', 1024, ribbed(seed + 1, (105, 1860), ribs=9, nodes=NODE, tone=0.115)))
    a.column(48, ('细杆', 512, ribbed(seed + 2, (50, 600), ribs=5, nodes=(), tone=0.12, foot=(-0.3, -0.2))), ('骨', 256, ribbed(seed + 3, (36, 230), ribs=2, nodes=(), tone=0.14, foot=(-0.3, 0.25), deep=0.3)), ('籽', 128, valves(seed + 4, (30, 60), tone=0.17, cell=6)), ('鞘', 128, paint.snap(seed + 5, (40, 130), tone=0.14)))
    a.column(68, ('烂一', 512, paint.leaf(seed + 6, (62, 420), tone=0.15, dry=1.0, rot=0.35, foot=(-0.2, -0.1), black=0.0, veins=3, fine=0.6)), ('烂二', 512, paint.leaf(seed + 7, (62, 420), tone=0.10, dry=1.0, rot=0.45, foot=(-0.2, -0.1), black=0.0, veins=3, fine=0.6)))
    a.column(68, ('叶', 512, face(seed + 8, (70, 420), tone=0.14, veins=16, slope=1.2, rot=0.4)))
    return a


# ------------------------------------------------------------ 羊蹄草

def rope(c, q, fat, ride, ph, rank=0.0, sides=5, gap=0.030, tile='籽串', v0=0.0, loose=0.4, bits=0, blunt=2.6):
    """一根籽串：一圈一圈的籽疙瘩串在杆子上，鼓一下收一下，毛边。梢上收成尖。ride 是一个函数：走到几成，跟着风走多少（得跟里头那根杆子一样，不然风一吹就脱开）"""
    r = c.r
    m = max(int(q.long / gap), 3)
    x0, y0, x1, y1 = c.where[tile]

    def lay(m, sides, plain=False):
        t = np.linspace(0, 1, m + 1)
        V, n, uv, f = [], [], [], []
        for i, g in enumerate(t):
            p, d, _ = q.at(g)
            e1, e2 = basis(d)
            body = fat * (0.45 + 0.55 * step(0, 0.10, g)) * np.maximum(1 - g ** blunt, 0.06)
            body *= 1.0 if plain else (1.18 if i % 2 else 0.62) * r.uniform(0.85, 1.15)
            turn = i * 0.5
            for j in range(sides + 1):
                a = 2 * np.pi * (j % sides) / sides + turn * 0
                o = np.cos(a) * e1 + np.sin(a) * e2
                if j < sides:
                    k = 1.0 if plain else r.uniform(1 - loose, 1 + loose)
                    first = k if j == 0 else first
                else:
                    k = first
                V.append(p + o * body * k + d * (0 if plain else r.normal(0, 0.10) * q.long / m if j < sides else 0))
                if j == sides:
                    V[-1] = V[-1 - sides]
                n.append(unit(o + d * (0.4 if i % 2 else -0.2)))
                uv.append([x0 + (x1 - x0) * j / sides, y1 + (y0 - y1) * min(v0 + g * q.long / 1.0, 1.0)])
        for i in range(m):
            for j in range(sides):
                a = i * (sides + 1) + j
                f += [[a, a + 1, a + sides + 2], [a, a + sides + 2, a + sides + 1]]
        return np.array(V), np.array(f), np.array(n), np.array(uv)
    near = lay(m, sides)
    few = max(m // 3, 2)
    far = lay(few, 3, True)
    body = Patch(*near, np.repeat([ride(g) for g in np.linspace(0, 1, m + 1)], sides + 1), far=far, shake=0.4)
    body.far_ride = np.repeat([ride(g) for g in np.linspace(0, 1, few + 1)], 4)
    c.add(body, phase=ph, flutter=0.15, rank=rank)
    if bits:                                                       # 支出来的几粒
        bag, rr = Bag(), []
        for k in range(bits):
            g = r.uniform(0.04, 0.92)
            rr += [ride(g)] * 3
            p, d, _ = q.at(g)
            e1, e2 = basis(d)
            a = r.choice([0, np.pi]) + r.normal(0, 0.6)
            o = np.cos(a) * e1 + np.sin(a) * e2
            fan(bag, p + o * fat * 0.45 * (1 - g ** 2.6), unit(o - d * 0.5 - UP * 0.5) * r.uniform(0.016, 0.026), 0.014, c.where['籽粒'], u=(0.1, 0.9))
        c.add(Patch(*bag.all(), np.array(rr), shake=0.5), phase=ph, flutter=0.2, rank=0.6)


def dock_a():
    c = Clump(137)
    c.where = atlas.where
    r = c.r

    def spire(x, z, long, lean, face, soft, rad, t0, arms, fat, weak=(), v=(0.0, 1.0)):
        """一根：上半截全是籽。旁枝贴着主杆往上长，越往上越短，合起来是一个毛毛的塔尖"""
        ph = r.uniform()
        ride = 0.24 * long
        q, rd = post(c, (x, -0.02, z), aim(lean, face), long, soft, rad, '杆', ph, (0, ride), sides=5, weak=weak, v=v, thin=0.22, wob=0.8, wind=0.55, head=0.8)
        top = q.cut(t0 + (1 - t0) * 0.16, 1.0)
        t1 = t0 + (1 - t0) * 0.16
        rope(c, top, fat, lambda g: ride * (t1 + (1 - t1) * g) ** 1.5, ph, sides=5, bits=8, loose=0.28, blunt=4.5)
        for k in range(arms):
            g = k / max(arms - 1, 1)
            t = t0 + (0.92 - t0) * g ** 0.9 * 0.90
            p, d, _ = q.at(t)
            a = ride * t ** 1.5
            size = (0.27 - 0.185 * g) * long / 1.2 * r.uniform(0.85, 1.15)
            b = grow(p, side_of(d, (0 if k % 2 else 180) + r.normal(0, 40), r.uniform(17, 27) - 4 * g), size, 1.2, wind=0.3, curl=0.0, wob=1.5, rng=r)
            bare = b.cut(0.0, 0.30)
            c.add(Ribbon(bare, np.full(len(bare.s), 0.0125), c.where['细杆'], 40, show=0.95), ride=(a, a), phase=ph, rank=0.5, least=1)
            rope(c, b.cut(0.14 + 0.1 * r.uniform(), 1.0), fat * (0.84 - 0.20 * g), lambda e, a=a: a + 0.04 * e ** 1.5, ph, rank=0.15 + 0.35 * (k % 2), sides=4, v0=r.uniform(0, 0.4), bits=3, loose=0.3)
        return q, ph, ride

    # 三根塔尖，高矮差开；左边再一根籽掉光了的，只剩光杆子和几粒
    q, ph, ride = spire(0.04, 0.0, 1.24, -2, 10, 0.55, 0.0125, 0.38, 10, 0.0250)
    rag(c, q, 0.36, 0.30, 0.060, 0, 50, '叶二', ride * 0.2, ph, soft=26)
    rag(c, q, 0.24, 0.26, 0.070, 180, 60, '叶三', ride * 0.1, ph, soft=30)
    q, ph, ride = spire(-0.10, 0.07, 0.96, 10, 16, 0.75, 0.0110, 0.38, 7, 0.0225, v=(0.1, 0.9))
    rag(c, q, 0.33, 0.24, 0.052, 200, 55, '叶三', ride * 0.2, ph, soft=26)
    spire(0.17, -0.05, 0.80, -13, -14, 0.8, 0.0105, 0.36, 5, 0.0210, v=(0.2, 0.85))
    ph = r.uniform()
    q, rd = post(c, (-0.02, -0.02, -0.10), aim(24, -16), 0.86, 1.4, 0.0095, '杆', ph, (0, 0.20), sides=4, v=(0.1, 0.8), thin=0.5, wob=1.6, wind=0.7, weak=[(0.55, 0.01)], rank=0.3)
    bag, rr = Bag(), []
    for k in range(9):
        t = 0.45 + 0.06 * k
        rr += [0.20 * t ** 1.5] * (7 if k % 3 == 0 else 4)
        p, d, _ = q.at(t)
        w = side_of(d, 0 if k % 2 else 180, r.uniform(30, 60))
        e = p + w * r.uniform(0.03, 0.07)
        strip(bag, [p, e], [0.0125, 0.0105], c.where['细杆'], v=(0, 0.2))
        if k % 3 == 0:
            fan(bag, e, unit(w - UP) * 0.02, 0.016, c.where['籽粒'])
    c.add(Patch(*bag.all(), np.array(rr), shake=0.3), phase=ph, flutter=0.2, rank=0.6)

    # 根上的大叶子：宽，边打着皱、豁着口，烂的趴下去了，还有两三片撑着
    for x, z, lean, face, long, wide, soft, kind, rank in [
            (-0.05, 0.05, 40, 12, 0.44, 0.100, 9, '叶一', 0.05), (0.13, 0.04, -38, 26, 0.38, 0.092, 10, '叶二', 0.1), (0.02, 0.10, 58, 82, 0.32, 0.100, 12, '叶一', 0.2),
            (-0.10, 0.00, 66, -14, 0.42, 0.090, 16, '叶三', 0.15), (0.18, 0.00, -64, -10, 0.36, 0.090, 16, '叶三', 0.2), (-0.04, 0.12, 30, 40, 0.34, 0.086, 14, '叶二', 0.5),
            (0.10, 0.12, -70, 55, 0.30, 0.088, 18, '叶三', 0.6), (0.03, -0.08, 14, -30, 0.32, 0.076, 9, '叶二', 0.6), (-0.13, 0.09, 74, 30, 0.30, 0.080, 20, '叶三', 0.7)]:
        slump(c, x, z, lean, face, long, wide, soft, kind, rank, m=8, rough=0.24, split=False)
    m = 16
    at = np.stack([r.normal(0.03, 0.13, m), np.full(m, 0.004), r.normal(0.04, 0.08, m)], 1)
    c.add(spikes(at, unit(np.stack([r.normal(-0.3, 0.9, m), r.uniform(0.0, 0.7, m), r.normal(0.3, 0.6, m)], 1)) * r.uniform(0.05, 0.13, m)[:, None], 0.018, c.where['叶三'], 0.01, r), phase=0.4, rank=0.5)
    return c


def sheet_dock(seed):
    a = Atlas(1024, 384)
    a.column(56, ('杆', 1024, ribbed(seed + 1, (70, 1250), ribs=7, nodes=(0.22, 0.34, 0.45, 0.56, 0.67), tone=0.115)))
    a.column(112, ('籽串', 1024, valves(seed + 2, (118, 1080), tone=0.135)))
    a.column(108, ('叶一', 512, face(seed + 3, (110, 460), tone=0.18, veins=12, slope=1.0, rot=0.28)), ('叶二', 512, face(seed + 4, (105, 420), tone=0.14, veins=11, slope=1.0, rot=0.42)))
    a.column(108, ('叶三', 512, face(seed + 5, (105, 420), tone=0.085, veins=11, slope=1.0, rot=0.5)), ('细杆', 384, ribbed(seed + 6, (36, 300), ribs=3, nodes=(), tone=0.12, foot=(-0.3, -0.2))), ('籽粒', 128, valves(seed + 7, (24, 28), tone=0.15)))
    return a


# ------------------------------------------------------------ 枯蓟

def bur(c, p, d, size, ride, ph, blown=0.0, rank=0.0, tall=1.15, tile='头', fluff='绒', sides=6):
    """一个蓟头：鳞片包着的蛋，刺往外支。blown 炸开几成：顶上翻出一蓬绒，湿得黏成几绺"""
    r = c.r
    e1, e2 = basis(d)
    x0, y0, x1, y1 = c.where[tile]
    half, high = size / 2, size * tall
    lay = [(0.0, 0.30), (0.22, 0.92), (0.55, 1.0), (0.86, 0.62), (1.0, 0.44 + 0.5 * blown)]

    def egg(lay, sides):
        V, n, uv, f = [], [], [], []
        for i, (h, w) in enumerate(lay):
            for j in range(sides + 1):
                a = 2 * np.pi * j / sides + 0.4
                o = np.cos(a) * e1 + np.sin(a) * e2
                V.append(p + d * h * high + o * half * w)
                n.append(unit(o + d * (h - 0.4) * 1.2))
                uv.append([x0 + (x1 - x0) * j / sides, y1 + (y0 - y1) * h])
        for i in range(len(lay) - 1):
            for j in range(sides):
                a = i * (sides + 1) + j
                f += [[a, a + 1, a + sides + 2], [a, a + sides + 2, a + sides + 1]]
        a = (len(lay) - 1) * (sides + 1)
        f += [[a, a + j, a + j + 1] for j in range(1, sides - 1)]
        return np.array(V), np.array(f), np.array(n), np.array(uv)
    c.add(Patch(*egg(lay, sides), ride, far=egg([lay[0], lay[2], lay[4]], 4), shake=0.4), phase=ph, flutter=0.2, rank=rank)
    m = 13
    a = np.arange(m) * 2.39996
    h = np.linspace(0.12, 0.92, m)
    o = np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2
    w = np.interp(h, [q[0] for q in lay], [q[1] for q in lay])
    at = p + d * (h * high)[:, None] + o * (half * w * 0.80)[:, None]
    c.add(spikes(at, unit(o + d * (0.55 - 0.9 * blown * h)[:, None]) * (size * r.uniform(0.30, 0.52, m))[:, None], 0.0125, c.where['刺'], ride, r), phase=ph, flutter=0.2, rank=0.6)
    if blown:
        top = p + d * high * 0.86
        bag, few = Bag(), Bag()
        m = int(6 + 7 * blown)
        for k in range(m):
            g = np.sqrt((k + 0.5) / m)
            b = k * 2.39996
            o = np.cos(b) * e1 + np.sin(b) * e2
            way = unit(d * (1.05 - 0.75 * g * blown) + o * g * 1.1 + LEFT * 0.35 * blown - UP * 0.12) * size * r.uniform(0.62, 1.05) * (0.7 + 0.4 * blown)
            fan(bag, top + o * half * 0.25 * g, way, size * r.uniform(0.24, 0.36), c.where[fluff], u=(r.uniform(0, 0.3), r.uniform(0.7, 1)), tip=0.22 + 0.28 * (k * 0.618 % 1))
            if k % 3 == 0:
                fan(few, top, way, size * 0.7, c.where[fluff])
        c.add(Patch(*bag.all(), ride + 0.02, far=few.all(), shake=1.0), phase=ph, flutter=0.8, rank=rank)


def jag(c, q, t, long, wide, face, off, kind, ride, ph, soft=22, lobes=5, wind=0.5, rank=0.3, weak=(), turn=None):
    """蓟的叶子：当中一条，两边一叉一叉地支出去，每叉头上是刺。死了，湿透了，耷拉着、拧着"""
    r = c.r
    p, d, _ = q.at(t) if hasattr(q, 'at') else (np.asarray(q[0], float), np.asarray(q[1], float), None)
    g = grow(p, side_of(d, face, off) if t is not None else d, long, soft, wind=wind, taper=0.35, power=2.2, weak=weak, wob=2.4, rng=r, floor=0.006)
    ax = twisted(g, (r.choice([-1, 1]) * r.uniform(20, 60) if turn is None else turn) + r.uniform(-120, 120) * g.s, 0.7)
    x0, y0, x1, y1 = c.where[kind]

    def lay(m):
        V, n, uv, f = [], [], [], []
        s = np.linspace(0, 1, m + 1)
        for i, u in enumerate(s):
            k = int(round(u * (len(g.s) - 1)))
            rib = 0.20 * wide * (1 - u) + 0.004
            nn = unit(np.cross(ax[k], g.d[k]))
            for sgn in (-1, 1):
                V.append(g.p[k] + ax[k] * sgn * rib); n.append(unit(nn + ax[k] * sgn * 0.3)); uv.append([(x0 + x1) / 2 + sgn * 0.12 * (x1 - x0), y1 + (y0 - y1) * u])
            if i:
                a = 2 * (i - 1)
                f += [[a, a + 1, a + 3], [a, a + 3, a + 2]]
        for i in range(m):                                          # 一叉一叉
            a0, a1 = 2 * i, 2 * (i + 1)
            u = (i + 0.55) / m
            k = int(round(min(u, 1) * (len(g.s) - 1)))
            body = wide * np.sin(np.pi * np.clip(u * 0.85 + 0.12, 0, 1)) ** 0.7 * r.uniform(0.75, 1.2)
            nn = unit(np.cross(ax[k], g.d[k]))
            for j, sgn in enumerate((-1, 1)):
                e = g.p[k] + ax[k] * sgn * body * r.uniform(0.8, 1.1) + g.d[k] * long / m * r.uniform(0.35, 0.95) + nn * body * r.uniform(-0.35, 0.45)
                V.append(e); n.append(unit(nn + ax[k] * sgn * 0.5)); uv.append([(x0 + x1) / 2 + sgn * 0.49 * (x1 - x0), y1 + (y0 - y1) * min(u + 0.4 / m, 1)])
                f.append([a0 + j, a1 + j, len(V) - 1])
        return np.array(V), np.array(f), np.array(n), np.array(uv)
    c.add(Patch(*lay(lobes), ride, far=lay(max(lobes // 2, 2)), shake=0.7), phase=ph, flutter=0.6, rank=rank)


def thistle_a():
    c = Clump(139)
    c.where = atlas.where
    r = c.r
    ph = r.uniform()
    ride = 0.34
    q, rd = post(c, (0.02, -0.02, 0.0), aim(2, 10), 1.24, 0.7, 0.0165, '杆', ph, (0, ride), sides=6, thin=0.42, wob=1.3, wind=0.6, head=0.7)
    thorns(c, q, 26, rd, c.where['刺'], (0, ride), ph, a=0.16, b=0.93, rank=0.6)
    bur(c, q.p[-1], q.d[-1], 0.066, ride, ph, blown=1.0)

    def arm(t, face, off, long, heads, soft=1.4, curl=0.0, weak=(), rank=0.1):
        p, d, _ = q.at(t)
        a = ride * t ** 1.5
        b, brd = post(c, p, side_of(d, face, off), long, soft, 0.0098, '细杆', ph, (a, a + 0.08), sides=4, thin=0.6, wob=1.8, wind=0.4, head=0.8, curl=curl, rank=rank, least=3, heed=1.3, weak=weak)
        thorns(c, b, int(long * 24), brd, c.where['刺'], (a, a + 0.08), ph, rank=0.6)
        for g, size, blown in heads:
            pp, dd, _ = b.at(g)
            if g < 1:                                               # 半路上岔一根短的
                k = grow(pp, side_of(dd, r.uniform(0, 360), 42), 0.09, 1.0, wind=0.2, rng=r)
                c.add(Ribbon(k, np.full(N + 1, 0.0125), c.where['细杆'], 40, show=0.95), ride=(a + 0.05, a + 0.06), phase=ph, rank=0.3, least=1)
                pp, dd = k.p[-1], k.d[-1]
            bur(c, pp, dd, size, a + 0.08, ph, blown=blown, rank=0.1 if g == 1 else 0.35)
        jag(c, q, t, r.uniform(0.16, 0.24), 0.050, face, r.uniform(60, 100), '叶一' if rank < 0.15 else '叶二', a, ph, soft=26, lobes=4, rank=0.3)
        return b

    # 顶上岔成一把：右边两根翘得高，左边一根让风按平了，还有一根折了，头倒挂着
    arm(0.86, 185, 34, 0.24, [(1, 0.056, 0.0)])
    arm(0.78, 10, 40, 0.34, [(1, 0.060, 0.7), (0.62, 0.044, 0.0)])
    arm(0.68, 172, 38, 0.44, [(1, 0.058, 0.4), (0.70, 0.042, 0.0)])
    arm(0.58, 30, 46, 0.38, [(1, 0.054, 0.0)], weak=[(0.55, 0.002)])
    arm(0.47, 200, 44, 0.30, [(1, 0.044, 0.0)], rank=0.2)
    # 杆子上一路往下挂的枯叶：越往下越长、越烂
    for t, face, long, wide, kind in [(0.40, 0, 0.30, 0.070, '叶一'), (0.35, 170, 0.28, 0.066, '叶二'), (0.29, 40, 0.34, 0.078, '叶二'), (0.23, 195, 0.33, 0.078, '叶一'), (0.17, -15, 0.32, 0.082, '叶二'), (0.11, 150, 0.30, 0.080, '叶二')]:
        jag(c, q, t, long, wide, face, r.uniform(55, 95), kind, ride * t ** 1.5, ph, soft=r.uniform(18, 34), lobes=6, rank=0.15 if t in (0.40, 0.23, 0.17) else 0.45)
    # 旁边一棵小的，没长起来，折在半腰
    ph2 = r.uniform()
    q2, rd2 = post(c, (-0.20, -0.02, 0.08), aim(16, 10), 0.72, 0.9, 0.0100, '杆', ph2, (0, 0.18), sides=4, v=(0.2, 0.75), thin=0.55, wob=1.6, wind=0.6, head=0.6, weak=[(0.66, 0.003)], rank=0.2)
    thorns(c, q2, 11, rd2, c.where['刺'], (0, 0.18), ph2, rank=0.6)
    bur(c, q2.p[-1], q2.d[-1], 0.048, 0.18, ph2, blown=0.0, rank=0.2)
    for t, face in [(0.55, 10), (0.38, 180), (0.22, 20)]:
        jag(c, q2, t, 0.20, 0.052, face, 70, '叶二', 0.18 * t ** 1.5, ph2, soft=26, lobes=4, rank=0.5)
    # 根上一盘刺叶子，趴着
    for k in range(9):
        a = 40 * k + r.normal(0, 12)
        way = aim(r.uniform(48, 84), a)
        jag(c, (np.array([0.0 - 0.02 * np.cos(np.radians(a)), 0.02, 0.02 + 0.02 * np.sin(np.radians(a))]), way), None, r.uniform(0.22, 0.34), 0.080, 0, 0, ['叶二', '叶一'][k % 3 == 0], 0.01, r.uniform(), soft=r.uniform(8, 20), lobes=5, rank=0.1 + 0.1 * k, turn=r.uniform(-30, 30))
    return c


def sheet_thistle(seed):
    a = Atlas(1024, 256)
    a.column(64, ('杆', 1024, ribbed(seed + 1, (95, 1250), ribs=8, nodes=(), tone=0.115, prick=0.6)))
    a.column(40, ('细杆', 512, ribbed(seed + 2, (50, 560), ribs=5, nodes=(), tone=0.13, foot=(-0.3, -0.2), prick=0.5)), ('刺', 256, paint.snap(seed + 3, (14, 30), tone=0.22)), ('绒', 256, silk(seed + 4, (24, 60), tone=0.34)))
    a.column(72, ('叶一', 512, face(seed + 5, (80, 330), tone=0.16, veins=9, slope=1.6, rot=0.30)), ('头', 128, scales(seed + 7, (190, 75), tone=0.105, across=12, rows=8)), ('叶三', 384, face(seed + 8, (80, 330), tone=0.12, veins=9, slope=1.6, rot=0.40)))
    a.column(72, ('叶二', 1024, face(seed + 6, (80, 330), tone=0.095, veins=9, slope=1.6, rot=0.42)))
    return a


# ------------------------------------------------------------ 起绒草

def comb(c, p, d, long, ride, ph, rank=0.0, sides=7, bracts=7, wide=0.52, lost=0.0):
    """一个头：立着的蛋，一身往上挑的刺；底下一圈细长的苞片往外撇、再往上弯，抱着它"""
    r = c.r
    e1, e2 = basis(d)
    x0, y0, x1, y1 = c.where['头']
    half = long * wide / 2
    lay = [(0.0, 0.34), (0.13, 0.80), (0.38, 1.0), (0.66, 0.90), (0.88, 0.58), (1.0, 0.20)]

    def egg(lay, sides):
        V, n, uv, f = [], [], [], []
        for h, w in lay:
            for j in range(sides + 1):
                a = 2 * np.pi * j / sides + 0.3
                o = np.cos(a) * e1 + np.sin(a) * e2
                V.append(p + d * h * long + o * half * w); n.append(unit(o + d * (h - 0.4) * 1.1)); uv.append([x0 + (x1 - x0) * j / sides, y1 + (y0 - y1) * h])
        for i in range(len(lay) - 1):
            for j in range(sides):
                a = i * (sides + 1) + j
                f += [[a, a + 1, a + sides + 2], [a, a + sides + 2, a + sides + 1]]
        a = (len(lay) - 1) * (sides + 1)
        f += [[a, a + j, a + j + 1] for j in range(1, sides - 1)]
        return np.array(V), np.array(f), np.array(n), np.array(uv)
    c.add(Patch(*egg(lay, sides), ride, far=egg([lay[0], lay[2], lay[4]], 4), shake=0.3), phase=ph, flutter=0.12, rank=rank)
    m = 30                                                          # 边上看得见的刺：细、往上挑，顶上一撮长的
    h = np.concatenate([np.linspace(0.06, 0.92, m - 5), np.full(5, 0.97)])
    a = np.arange(m) * 2.39996
    o = np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2
    w = np.interp(h, [q[0] for q in lay], [q[1] for q in lay])
    at = p + d * (h * long)[:, None] + o * (half * w * 0.86)[:, None]
    big = long * np.where(h > 0.95, 0.24, 0.15) * r.uniform(0.8, 1.25, m)
    c.add(spikes(at, unit(o * 0.9 + d * np.where(h > 0.95, 2.2, 0.75)[:, None]) * big[:, None], 0.0105, c.where['刺'], ride, r), phase=ph, flutter=0.12, rank=0.6)
    for k in range(bracts):
        if r.uniform() < lost:
            continue
        b = 2 * np.pi * k / bracts + r.normal(0, 0.2)
        o = np.cos(b) * e1 + np.sin(b) * e2
        g = np.linspace(0, 1, N + 1)
        size = long * r.uniform(0.85, 1.45)
        th = np.radians(98 - 92 * g ** 0.8 * r.uniform(0.85, 1.05))              # 先往外（略往下），再弯上去
        dd = d * np.cos(th)[:, None] + o * np.sin(th)[:, None]
        pp = p + d * long * 0.02 + o * half * 0.30 + np.concatenate([np.zeros((1, 3)), np.cumsum((dd[1:] + dd[:-1]) / 2, 0)]) * size / N
        q = Path(g, pp, dd, unit(np.cross(dd, CAM + 0.01 * UP)), size)
        c.add(Ribbon(q, 0.0135 * np.maximum(1 - g ** 1.8, 0), c.where['苞'], r.uniform(-25, 25), show=0.9), ride=(ride, ride), phase=ph, flutter=0.2, rank=0.25 + 0.5 * (k % 2), least=3, heed=1.2)


def teasel_a():
    c = Clump(149)
    c.where = atlas.where
    r = c.r
    ph = r.uniform()
    ride = 0.40
    q, rd = post(c, (0.0, -0.02, 0.0), aim(1, 0), 1.66, 0.45, 0.0170, '杆', ph, (0, ride), sides=6, thin=0.42, wob=0.7, wind=0.5, head=0.5, nodes=JOINT)
    thorns(c, q, 30, rd, c.where['刺'], (0, ride), ph, a=0.10, b=0.96, long=(0.012, 0.020), rank=0.6)
    comb(c, q.p[-1], q.d[-1], 0.108, ride, ph, bracts=8)

    def arm(t, face, long, big, off=52, curl=-2.6, weak=(), rank=0.1, sub=None, lost=0.0):
        """对着长的枝子：先往外，再弯上去，直直地竖着"""
        p, d, _ = q.at(t)
        a = ride * t ** 1.5
        g = np.linspace(0, 1, N + 1)
        out = aim(90, face)
        out = unit(out - d * (out @ d))
        th = np.radians(off * (1 - 0.92 * step(0.0, 0.75, g)) + 3 * np.sin(g * 7 + face))
        dd = d * np.cos(th)[:, None] + out * np.sin(th)[:, None]
        if weak:                                                    # 折了的：从折的地方起倒挂
            at = weak
            turn = step(at - 0.012, at + 0.012, g)[:, None]
            dd = unit(dd * (1 - turn) + unit(-UP + out * 0.35 + LEFT * 0.25) * turn)
        pp = p + np.concatenate([np.zeros((1, 3)), np.cumsum((dd[1:] + dd[:-1]) / 2, 0)]) * long / N
        b = Path(g, pp, dd, unit(np.cross(dd, CAM + 0.01 * UP)), long)
        brd = 0.0100 * (1 - 0.35 * g)
        c.add(Tube(b, brd, c.where['细杆'], sides=4), ride=(a, a + 0.06), phase=ph, rank=rank, least=4, heed=1.6)
        thorns(c, b, int(long * 26), brd, c.where['刺'], (a, a + 0.06), ph, long=(0.010, 0.017), rank=0.6)
        comb(c, b.p[-1], b.d[-1], big, a + 0.06, ph, rank=rank, sides=6, bracts=6, lost=lost)
        return b

    # 三层，对着长：上头一对齐整，当中一对一高一矮，底下一对右边那根折了倒挂着
    arm(JOINT[3], 8, 0.32, 0.074)
    arm(JOINT[3], 188, 0.27, 0.070)
    arm(JOINT[2], -30, 0.52, 0.084)
    arm(JOINT[2], 152, 0.44, 0.078, rank=0.15)
    arm(JOINT[1], 172, 0.46, 0.070, weak=0.50, rank=0.2, lost=0.4)
    arm(JOINT[1], 14, 0.40, 0.066, rank=0.25)
    # 每层底下一对枯叶，原先抱着杆子兜水的，现在破布一样挂着
    for t, face, long, wide, kind in [(JOINT[3], 95, 0.16, 0.035, '叶一'), (JOINT[2], 60, 0.25, 0.042, '叶一'), (JOINT[2], 235, 0.20, 0.038, '叶二'), (JOINT[1], 100, 0.33, 0.054, '叶二'), (JOINT[1], -70, 0.26, 0.050, '叶一'), (JOINT[0], 20, 0.36, 0.062, '叶二'), (JOINT[0], 195, 0.34, 0.058, '叶一')]:
        rag(c, q, t, long, wide, face, r.uniform(50, 80), kind, ride * t ** 1.5, ph, soft=r.uniform(20, 36), rank=0.1 if t in (JOINT[0], JOINT[1]) else 0.5)
    # 旁边一根矮的，单个头，往左歪
    ph2 = r.uniform()
    q2, rd2 = post(c, (-0.16, -0.02, 0.07), aim(9, 12), 0.98, 0.8, 0.0110, '杆', ph2, (0, 0.24), sides=5, v=(0.25, 0.80), thin=0.55, wob=1.0, wind=0.6, head=0.8, rank=0.1)
    thorns(c, q2, 14, rd2, c.where['刺'], (0, 0.24), ph2, rank=0.6)
    comb(c, q2.p[-1], q2.d[-1], 0.080, 0.24, ph2, rank=0.1, sides=6, bracts=6)
    rag(c, q2, 0.52, 0.24, 0.044, 10, 60, '叶二', 0.10, ph2, soft=28, rank=0.4)
    rag(c, q2, 0.30, 0.28, 0.054, 190, 60, '叶一', 0.05, ph2, soft=28, rank=0.5)
    # 去年的老杆子，断在膝盖高
    q3, rd3 = post(c, (0.17, -0.02, -0.05), aim(-14, 10), 0.52, 0.3, 0.0125, '杆', 0.7, (0, 0.05), sides=5, v=(0.0, 0.32), thin=0.85, least=2, cap=True, rank=0.2)
    e, d, _ = q3.at(1.0)
    c.add(spikes([e - d * 0.01] * 2, [unit(d + v) * h for v, h in ((np.array([0.3, 0, 0.3]), 0.05), (np.array([-0.3, 0, 0.0]), 0.032))], 0.013, c.where['刺'], 0.05, r), phase=0.7, rank=0.4)
    # 根上一盘宽叶子，烂平了
    for k in range(12):
        a = 31 * k + r.normal(0, 10)
        up = k % 3 == 0
        slump(c, -0.02 * np.cos(np.radians(a)), 0.02 + 0.02 * np.sin(np.radians(a)), r.uniform(12, 36) if up else r.uniform(48, 82), a, r.uniform(0.24, 0.38), r.uniform(0.055, 0.080), r.uniform(6, 11) if up else r.uniform(10, 26), ['叶二', '叶一'][k % 3 == 0], 0.08 * k + 0.04, m=6, rough=0.3)
    return c


JOINT = (0.16, 0.38, 0.60, 0.80)


def sheet_teasel(seed):
    a = Atlas(1024, 256)
    a.column(64, ('杆', 1024, ribbed(seed + 1, (98, 1660), ribs=8, nodes=JOINT, tone=0.12, prick=0.7)))
    a.column(40, ('细杆', 512, ribbed(seed + 2, (52, 520), ribs=5, nodes=(), tone=0.13, foot=(-0.3, -0.2), prick=0.6)), ('刺', 200, paint.snap(seed + 3, (12, 26), tone=0.24)), ('苞', 312, paint.leaf(seed + 4, (14, 150), tone=0.19, dry=1.2, foot=(-0.2, -0.1), black=0.0, veins=2, fine=0.35)))
    a.column(76, ('叶一', 512, face(seed + 5, (76, 400), tone=0.155, veins=13, slope=1.2, rot=0.32)), ('叶二', 512, face(seed + 6, (76, 400), tone=0.095, veins=13, slope=1.2, rot=0.42)))
    a.column(76, ('头', 160, quills(seed + 7, (175, 108), tone=0.125)), ('叶三', 864, face(seed + 8, (76, 400), tone=0.10, rot=0.5)))
    return a


# 哪一件：贴图、种子、近处几面、远处几面
MAKE = {'umbel': (umbel_a, sheet_umbel, 1800, 1250, 400), 'dock': (dock_a, sheet_dock, 1840, 1700, 480), 'thistle': (thistle_a, sheet_thistle, 1880, 1450, 440), 'teasel': (teasel_a, sheet_teasel, 1920, 1500, 450)}

if __name__ == '__main__':
    for k in sys.argv[1:] or MAKE:
        make, sheet, seed, near, far = MAKE[k]
        atlas = sheet(seed)
        c = make()
        save(f'zc_{k}_a', atlas, c.mesh(near), c.mesh(far, far=True))
