# -*- coding: utf-8 -*-
"""把 chapter1.py 的积木换成“残石古亭”那套搭法。谁在哪、多宽多高、开几扇窗，照 chapter1.py 一处不动；这里只管每块积木长什么样。

用法：先 import chapter1，再 install(chapter1)，然后照常叫 chapter1.lock_shop()、lodgers()……，东西就攒进 geo.PARTS，按料子分件。

街上和亭子不一样的地方：亭子后头是空的，亮雾衬着黑人；街上后头全是房子，黑人贴着黑墙会没了。所以墙自己得亮：
  底下一层填白灰墙（竹篾夹泥、外头抹石灰），黑木架一格一格框着；楼上是黑木板，屋顶黑到底。亮的那一条正好在人身后。
"""
import math, random
import numpy as np
from mathutils import noise as mn, Vector
import geo
from geo import tube, halfpipe, lathe, rot

R = random.Random(31)
LEVEL = [0]                       # 这座房子搭到第几层了：0 底下，1 楼上
SHOP = [False]                    # 正在搭修锁铺：门板缝里漏光
CH = [None]
PFX = [""]                        # 件名前头加什么：后一排的房子加 b_，另用一套便宜的料子
PLAIN = [False]                   # 后一排：不排瓦、不钉木板，只要大形


def part(name):
    return geo.part(PFX[0] + name)


def nz(x, z, s=1.0, o=0.0):
    return mn.noise(Vector((x * s + o, z * s - o * 0.7, o * 1.3)))


def V(*a):
    return np.array(a, dtype=np.float64)


# ---------------- 颜色带着料子走 ----------------

class Tone(np.ndarray):
    """chapter1.py 里颜色乘来乘去，料子跟着它走。"""
    def __array_finalize__(self, o):
        self.mat = getattr(o, "mat", None)


def tone(mat, rgb):
    a = np.array(rgb, float).view(Tone)
    a.mat = mat
    return a


NAMES = {"WALL": "lime", "SEAM": "dark", "DOOR": "doors", "PAPER": "paper", "WOOD": "timber", "DARK": "dark", "TILE": "tiles", "UNDER": "dark",
         "STONE": "stone", "TRUNK": "crate", "IRON": "iron", "SIGN": "iron", "WARM": "lit"}


def mat_of(c, other="timber"):
    return getattr(c, "mat", None) or other


# ---------------- 底下的几样 ----------------

def face(p, pts, uv=None, col=None, smooth=False, back=False):
    pts = [np.asarray(q, float) for q in pts]
    if uv is None:
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        k = int(np.argmax(np.abs(n)))
        o = {0: (2, 1), 1: (0, 2), 2: (0, 1)}[k]
        uv = [(q[o[0]], q[o[1]]) for q in pts]
    f = tuple(range(len(pts)))
    p.emit(pts, [f], [list(uv)], smooth, col=col)
    if back:
        p.emit(pts, [tuple(reversed(f))], [list(reversed(list(uv)))], smooth, col=col)


def sweep(p, pts, w, h, up=(0, 1, 0), bev=0.014, wob=0.0, taper=1.0, col=None, seed=None):
    """一根方木料：顺着一串点走，w 横着多宽，h 顺着 up 多高。棱倒过，wob 让它不那么直（老木头都有点弯）。"""
    pts = [np.asarray(q, float) for q in pts]
    up = np.asarray(up, float)
    n = len(pts)
    hw, hh = w / 2, h / 2
    b = min(bev, hw * 0.45, hh * 0.45)
    prof = [(-hw + b, -hh), (hw - b, -hh), (hw, -hh + b), (hw, hh - b), (hw - b, hh), (-hw + b, hh), (-hw, hh - b), (-hw, -hh + b)]
    m = len(prof)
    per = [0.0]
    for i in range(m):
        a, c = prof[i], prof[(i + 1) % m]
        per.append(per[-1] + math.hypot(c[0] - a[0], c[1] - a[1]))
    run = [0.0]
    for i in range(1, n):
        run.append(run[-1] + float(np.linalg.norm(pts[i] - pts[i - 1])))
    s0 = R.uniform(0, 50) if seed is None else seed
    u0, v0 = R.uniform(0, 5), R.uniform(0, 5)
    verts, axis = [], []
    for i in range(n):
        d = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        d = d / np.linalg.norm(d)
        q = up - d * np.dot(up, d)
        q /= np.linalg.norm(q)
        s = np.cross(d, q)
        c = pts[i] + (s * nz(run[i], 0.0, 0.8, s0) + q * nz(run[i], 7.0, 0.8, s0 + 9.0)) * wob
        k = 1 + (taper - 1) * i / max(n - 1, 1)
        axis.append(c)
        verts += [c + (s * x + q * y) * k for x, y in prof]
    F, UV = [], []
    for i in range(n - 1):
        for k in range(m):
            k2 = (k + 1) % m
            F.append((i * m + k, i * m + k2, (i + 1) * m + k2, (i + 1) * m + k))
            UV.append([(per[k] + u0, run[i] + v0), (per[k + 1] + u0, run[i] + v0), (per[k + 1] + u0, run[i + 1] + v0), (per[k] + u0, run[i + 1] + v0)])
    A = np.array(verts)
    # 朝向：拿每一面跟轴心比
    for i, f in enumerate(F):
        q = A[list(f)]
        nrm = np.cross(q[1] - q[0], q[2] - q[0])
        mid = (axis[i // m] + axis[i // m + 1]) / 2
        if np.dot(nrm, q.mean(0) - mid) < 0:
            F[i] = tuple(reversed(f))
            UV[i] = list(reversed(UV[i]))
    for end, ring in ((0, range(m)), (n - 1, range((n - 1) * m, n * m))):
        f = tuple(ring)
        q = A[list(f)]
        nrm = np.cross(q[1] - q[0], q[2] - q[0])
        out = axis[end] - axis[1 if end == 0 else n - 2]
        uv = [(x + u0, y + v0) for x, y in prof]
        if np.dot(nrm, out) < 0:
            f, uv = tuple(reversed(f)), list(reversed(uv))
        F.append(f)
        UV.append(uv)
    p.emit(verts, F, UV, False, col=col)


def line(a, b, step=1.1):
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(int(round(np.linalg.norm(b - a) / step)), 1)
    return [a + (b - a) * i / n for i in range(n + 1)]


def plate(p, x0, x1, y0, y1, z, th=0.035, bev=0.007, tilt=0.0, col=None, uv0=None, lean=0.0):
    """钉在墙上的一块板：朝外的一面、四条倒了角的边、四边的厚。背面看不见，不要。"""
    c = V((x0 + x1) / 2, (y0 + y1) / 2, 0)
    ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    u0, v0 = uv0 or (R.uniform(0, 5), R.uniform(0, 5))

    def at(x, y, zz):
        dx, dy = x - c[0], y - c[1]
        return V(c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca, zz + lean * dy)
    out = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    inn = [(x0 + bev, y0 + bev), (x1 - bev, y0 + bev), (x1 - bev, y1 - bev), (x0 + bev, y1 - bev)]
    U = lambda q: (q[0] - x0 + u0, q[1] - y0 + v0)
    pts = [at(*q, z) for q in inn] + [at(*q, z - bev) for q in out] + [at(*q, z - th) for q in out]
    F, UV = [(0, 1, 2, 3)], [[U(q) for q in inn]]
    for i in range(4):
        j = (i + 1) % 4
        F.append((4 + i, 4 + j, j, i))
        UV.append([U(out[i]), U(out[j]), U(inn[j]), U(inn[i])])
        F.append((8 + i, 8 + j, 4 + j, 4 + i))
        UV.append([U(out[i]), U(out[j]), (U(out[j])[0] + 0.02, U(out[j])[1] + 0.02), (U(out[i])[0] + 0.02, U(out[i])[1] + 0.02)])
    p.emit(pts, F, UV, False, col=col)


# ---------------- 换掉 chapter1 的积木 ----------------

def put(tri, col):
    if getattr(col, "mat", None) is None:        # 没写料子的是画上去的光（窗里漏到街上的那一片），这儿用真灯，不画
        return
    tri = np.asarray(tri, float).reshape(-1, 3, 3)
    p = part(mat_of(col))
    for t in tri:
        if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-9:
            face(p, t)


def quad(a, b, c, d, col):
    if getattr(col, "mat", None) is None:
        return
    face(part(mat_of(col)), [a, b, c, d])


def box(x0, x1, y0, y1, z0, z1, c, roll=0.0, yaw=0.0, top=1.32):
    m = mat_of(c)
    size = V(x1 - x0, y1 - y0, z1 - z0)
    mid = V((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    foot = V(mid[0], y0, mid[2])
    M = rot(ry=yaw) @ rot(rz=roll)
    g = int(np.argmax(size))
    if m == "timber" and size[g] > 0.7:
        e = np.zeros(3)
        e[g] = size[g] / 2
        a, b = foot + M @ (mid - e - foot), foot + M @ (mid + e - foot)
        if g == 1:
            sweep(part(m), line(a, b, 0.8), size[0], size[2], up=M @ V(0, 0, 1), bev=0.02, wob=0.012)
        elif g == 0:
            sweep(part(m), line(a, b), size[2], size[1], up=M @ V(0, 1, 0), bev=0.018, wob=0.014)
        else:
            sweep(part(m), line(a, b), size[0], size[1], up=M @ V(0, 1, 0), bev=0.018, wob=0.010)
        return
    if m == "stone":
        geo.box(part("stone"), foot + M @ (mid - foot), size, R=M, bev=0.03, rng=R, jit=0.014)
        return
    geo.box(part(m), foot + M @ (mid - foot), size, R=M, bev=0.012, rng=R, jit=0.004)


def slab(shape, z1, z0, c, at=(0, 0), roll=0.0, side=True):
    from shapely import constrained_delaunay_triangles
    from shapely.geometry import Polygon
    if tuple(at) == (23.7, 2.94):                  # 晾衣杆上那件蓑衣
        return straw_coat(at[0], at[1], z1)
    g = shape if hasattr(shape, "geom_type") else Polygon(shape)
    p = part(mat_of(c))
    ca, sa = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    fix = lambda x, y, z: V(at[0] + x * ca - y * sa, at[1] + x * sa + y * ca, z)
    for poly in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
        for t in constrained_delaunay_triangles(poly).geoms:
            q = list(t.exterior.coords)[:3]
            if not t.exterior.is_ccw:
                q.reverse()
            face(p, [fix(x, y, z1) for x, y in q])
        if not side:
            continue
        for ring in [poly.exterior] + list(poly.interiors):
            pts = list(ring.coords)
            if not ring.is_ccw:
                pts.reverse()
            if ring is not poly.exterior:
                pts.reverse()
            for a, b in zip(pts, pts[1:]):
                if math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-6:
                    continue
                face(p, [fix(a[0], a[1], z0), fix(b[0], b[1], z0), fix(b[0], b[1], z1), fix(a[0], a[1], z1)])


def pole(a, b, r, c, k=4, r1=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    pts = line(a, b, 0.5)
    s = R.uniform(0, 50)
    pts = [q + V(nz(i * 0.4, 0, 1, s), 0, nz(i * 0.4, 5, 1, s)) * r * 0.35 for i, q in enumerate(pts)]
    r1 = r if r1 is None else r1
    tube(part(mat_of(c)), pts, [r + (r1 - r) * i / (len(pts) - 1) for i in range(len(pts))], n=max(k, 7), rng=R)


# ---------------- 墙 ----------------

def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lime(a, b, y0, y1, z, foot=None, dim=1.0):
    """白灰墙：一格一格框在木架里。面不平，墙脚溅了泥发黑，檐底下和木头边上暗，雨水顺着往下淌出一道道。"""
    if b - a < 0.03 or y1 - y0 < 0.03:
        return
    p = part("lime")
    foot = y0 if foot is None else foot
    nx, ny = max(int((b - a) / 0.16), 1), max(int((y1 - y0) / 0.16), 1)
    ox, oy = R.uniform(0, 9), R.uniform(0, 9)
    s = R.uniform(0, 80)

    def pt(i, j):
        x, y = a + (b - a) * i / nx, y0 + (y1 - y0) * j / ny
        edge = min(x - a, b - x, y - y0, y1 - y)
        bulge = smooth(edge / 0.25)
        return V(x, y, z - 0.012 + 0.020 * bulge + 0.016 * nz(x, y, 1.3, s) * bulge)

    def dirt(i, j):
        x, y = a + (b - a) * i / nx, y0 + (y1 - y0) * j / ny
        k = 0.30 + 0.70 * smooth((y - foot - 0.05 + 0.18 * nz(x, 0.0, 1.7, s + 3)) / 0.75)     # 墙脚
        k *= 1.0 - 0.38 * smooth(0.5 + 1.5 * nz(x, y * 0.12, 2.6, s + 11)) * smooth((y - foot) / 0.4)      # 往下淌的水道子
        k *= 0.80 + 0.20 * smooth((y1 - y) / 0.35)                                     # 上沿
        if LEVEL[0] == 1:
            k *= 0.42 + 0.58 * smooth((foot + 1.95 - y + 0.10 * nz(x, 3.0, 1.1, s + 20)) / 0.42)     # 楼上挑出来一截，墙顶上压着一道影子
        k *= 0.72 + 0.28 * smooth(min(x - a, b - x) / 0.12 + 0.2)                      # 木头边上
        return k * dim * (0.42 if LEVEL[0] > 1 else 1.0)
    P = [[pt(i, j) for j in range(ny + 1)] for i in range(nx + 1)]
    D = [[dirt(i, j) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            q = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            base = p.n
            p.v.extend([P[u][v].tolist() for u, v in q])
            p.n += 4
            p.f.append((base, base + 1, base + 2, base + 3))
            p.uv.append([(P[u][v][0] + ox, P[u][v][1] + oy) for u, v in q])
            p.sm.append(True)
            p.col.append([(D[u][v], 0.0, 0.0) for u, v in q])


def framed(a, b, y0, y1, z, foot=None):
    """白灰墙加穿枋、短柱：太宽、太高的一格再分小。"""
    lime(a, b, y0, y1, z, foot)
    w, h = b - a, y1 - y0
    tm = part("timber")
    if h > 1.5:
        y = y0 + h * 0.56
        sweep(tm, line((a, y, z + 0.012), (b, y, z + 0.012)), 0.06, 0.13, wob=0.010)
    if w > 1.15:
        for k in range(1, int(w / 0.95) + 1):
            x = a + w * k / (int(w / 0.95) + 1)
            sweep(tm, line((x, y0, z + 0.006), (x, y1, z + 0.006), 0.7), 0.10, 0.05, up=(0, 0, 1), wob=0.012)


def planks(x0, x1, y0, y1, z, c, wide=0.44):
    """一块块竖着的板：宽窄、长短、前后都差一点，有几块裂了、烂了脚。墙板（WALL）在底下一层换成白灰墙。"""
    m = mat_of(c)
    if m == "lime":
        if LEVEL[0] <= 1:
            framed(x0, x1, y0, y1, z)
            return
        m = "boards"
    if x1 - x0 < 0.03 or y1 - y0 < 0.03:
        return
    face(part("dark"), [(x0, y0, z - 0.055), (x1, y0, z - 0.055), (x1, y1, z - 0.055), (x0, y1, z - 0.055)])
    boards(part(m), x0, x1, y0, y1, z, min(wide, 0.24))


def boards(p, x0, x1, y0, y1, z, wide=0.22, gap=0.010, rot_foot=0.10):
    x = x0
    while x < x1 - 0.02:
        w = min(wide * R.uniform(0.75, 1.25), x1 - x)
        if x1 - x - w < wide * 0.4:
            w = x1 - x
        g = gap * R.uniform(0.6, 1.8)
        a, b = x + g / 2, x + w - g / 2
        lo = y0 + (R.uniform(0.02, 0.13) if R.random() < rot_foot and y1 - y0 > 1.2 else R.uniform(0, 0.012))
        plate(p, a, b, lo, y1 - R.uniform(0, 0.012), z + R.uniform(-0.012, 0.012), tilt=R.uniform(-0.35, 0.35), col=(0, 0, R.random()), lean=R.uniform(-0.006, 0.006))
        x += w


def lattice(x0, x1, y0, y1, z, c, nx=3, ny=2, bar=0.045, ink=None):
    """糊纸的直棂窗：竖棂密，横的两三道，后头是发暗的旧纸。"""
    face(part("paper"), [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], uv=[(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    lt = part("lattice")
    f = 0.06
    zf = z + 0.035
    for a, b in (((x0, y0 + f / 2), (x1, y0 + f / 2)), ((x0, y1 - f / 2), (x1, y1 - f / 2))):
        sweep(lt, [V(*a, zf), V(*b, zf)], 0.06, f, bev=0.008)
    for x in (x0 + f / 2, x1 - f / 2):
        sweep(lt, [V(x, y0, zf), V(x, y1, zf)], f, 0.06, up=(0, 0, 1), bev=0.008)
    n = max(int((x1 - x0) / 0.115), 2)
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        if R.random() < 0.05:
            continue
        sweep(lt, [V(x, y0 + f, z + 0.03), V(x + R.uniform(-0.004, 0.004), y1 - f, z + 0.03)], 0.026, 0.03, up=(0, 0, 1), bev=0.005)
    for k in ((0.5,) if y1 - y0 < 0.8 else (0.27, 0.73)):
        y = y0 + (y1 - y0) * k
        sweep(lt, [V(x0 + f, y, z + 0.028), V(x1 - f, y, z + 0.028)], 0.024, 0.03, bev=0.005)


def shutter(a, b, s, e, z):
    """关着的撑窗：一扇板往外斜着一点，上头是合页，两道横档。"""
    face(part("dark"), [(a, s - 0.06, z - 0.05), (b, s - 0.06, z - 0.05), (b, e + 0.10, z - 0.05), (a, e + 0.10, z - 0.05)])      # 上下多盖一点，不然缝里看穿到屋后的亮雾
    k = 0.20 / (e - s)
    x = a + 0.09
    while x < b - 0.11:
        w = min(R.uniform(0.17, 0.27), b - 0.09 - x)
        if b - 0.09 - x - w < 0.1:
            w = b - 0.09 - x
        plate(part("boards"), x + 0.004, x + w - 0.004, s + R.uniform(0, 0.015), e, z + 0.13 + R.uniform(-0.006, 0.006), lean=-k, col=(0, 0, R.random()))
        x += w
    for u in (0.2, 0.76):
        y = s + (e - s) * u
        zz = z + 0.13 - k * (y - (s + e) / 2) + 0.03
        sweep(part("timber"), line((a + 0.07, y, zz), (b - 0.07, y, zz)), 0.05, 0.09, wob=0.006)


def bay(kind, a, b, y, h, z):
    up = LEVEL[0] > 1
    t = y + h - 0.2
    m = (a + b) / 2
    tm = part("timber")
    fill = (lambda p, q, r, s_: planks(p, q, r, s_, z, CH[0].WALL)) if up else (lambda p, q, r, s_: framed(p, q, r, s_, z, y))
    if kind == "n":
        framed(a, b, y, t, z, y)
    elif kind == "b":
        fill(a, b, y, t)
    elif kind in "wsl":
        s, e = (y + 0.70, t - 0.08) if kind == "l" else (y + 0.95, min(y + 2.07, t - 0.12))
        fill(a, b, y, s - 0.04)
        fill(a, b, e + 0.03, t)
        sweep(tm, line((a, s - 0.04, z + 0.04), (b, s - 0.04, z + 0.04)), 0.14, 0.09, wob=0.006)
        if kind == "w":
            lattice(a + 0.10, b - 0.10, s, e, z + 0.01, None)
        if kind == "s":
            shutter(a, b, s, e, z)
        if kind == "l":
            lit_window(a, b, m, s, e, z)
    elif kind == "d":
        e = min(y + 2.12, t)
        if t - e > 0.12:
            lattice(a + 0.08, b - 0.08, e + 0.05, t, z, None)
        sweep(tm, line((a, e, z + 0.03), (b, e, z + 0.03)), 0.10, 0.12, wob=0.006)
        face(part("dark"), [(a, y, z - 0.10), (b, y, z - 0.10), (b, e, z - 0.10), (a, e, z - 0.10)])
        for p, q in ((a + 0.02, m - 0.008), (m + 0.008, b - 0.02)):
            boards(part("doors"), p, q, y + 0.02, e - 0.06, z - 0.03, 0.17, 0.006, 0.05)
            for yy in (0.45, 1.5):
                sweep(tm, line((p + 0.03, y + yy, z - 0.012), (q - 0.03, y + yy, z - 0.012)), 0.035, 0.075, bev=0.008)
        for x in (m - 0.12, m + 0.12):
            tube(part("iron"), [V(x, y + 1.06, z - 0.03), V(x, y + 1.06, z + 0.005)], 0.05, n=10, rng=R)
            tube(part("iron"), [V(x + 0.045 * math.cos(q), y + 1.0 + 0.045 * math.sin(q), z + 0.02) for q in np.linspace(0.5, 5.8, 9)], 0.008, n=5)
    elif kind == "D":
        shop_door(a, b, y, t, z)
    elif kind == "o":
        for q in ([(a, y, z - 1.1), (b, y, z - 1.1), (b, t, z - 1.1), (a, t, z - 1.1)], [(a, y, z - 1.1), (a, y, z), (a, t, z), (a, t, z - 1.1)][::-1], [(b, y, z - 1.1), (b, y, z), (b, t, z), (b, t, z - 1.1)]):
            face(part("dark"), q, back=True)
        boards(part("boards"), a, b, y, y + 0.86, z - 0.1)
        sweep(tm, line((a, y + 0.90, z - 0.14), (b, y + 0.90, z - 0.14)), 0.52, 0.09, wob=0.006)
    elif kind == "r":                              # 往里退的走廊：里头黑，栏杆在外头
        q = z - 0.85
        face(part("dark"), [(a, y, q), (b, y, q), (b, t, q), (a, t, q)])
        face(part("dark"), [(a, y, q), (a, y, z), (a, t, z), (a, t, q)], back=True)
        face(part("dark"), [(b, y, q), (b, y, z), (b, t, z), (b, t, q)], back=True)
        for u in (0.16, 0.92):
            sweep(tm, line((a, y + u, z), (b, y + u, z)), 0.07, 0.08, wob=0.010)
        x = a + 0.14
        while x < b - 0.08:
            sweep(part("lattice"), [V(x, y + 0.16, z), V(x + R.uniform(-0.01, 0.01), y + 0.92, z)], 0.035, 0.035, up=(0, 0, 1), bev=0.006)
            x += 0.16


def shop_door(a, b, y, t, z):
    """修锁铺的正门：一溜门板，屋里点着灯，板缝里漏出一线一线的光。外头横一根闩。"""
    lk = part("leak")
    face(lk, [(a, y + 0.03, z - 0.06), (b, y + 0.03, z - 0.06), (b, t, z - 0.06), (a, t, z - 0.06)],
         uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    x = a
    p = part("doors")
    while x < b - 0.02:
        w = min(R.uniform(0.27, 0.36), b - x)
        if b - x - w < 0.15:
            w = b - x
        g = R.choice([0.003, 0.005, 0.008, 0.012, 0.018])
        plate(p, x + g / 2, x + w - g / 2, y + R.uniform(0.012, 0.03), t, z + R.uniform(-0.008, 0.008), th=0.045, tilt=R.uniform(-0.12, 0.12), col=(0, 0, R.random()))
        x += w
    tm = part("timber")
    sweep(tm, line((a - 0.04, y + 1.19, z + 0.07), (b + 0.04, y + 1.19, z + 0.07)), 0.12, 0.14, wob=0.012)
    for x in (a + 0.28, b - 0.28):
        sweep(part("iron"), [V(x, y + 1.06, z + 0.02), V(x, y + 1.06, z + 0.15), V(x, y + 1.33, z + 0.15), V(x, y + 1.33, z + 0.02)], 0.05, 0.016, up=(1, 0, 0), bev=0.003)


def lit_window(a, b, m, s, e, z, w=0.36):
    """修锁铺那扇窄窗：没有窗纸，看得进屋里的灯光；窗板从上头往外撑开半扇。窗里挂着一溜配好的钥匙，灯一衬就是黑的。"""
    LEVEL_WAS = LEVEL[0]
    for p, q in ((a, m - w - 0.045), (m + w + 0.045, b)):
        lime(p, q, s, e, z, s - 0.7)
    q = z - 0.42
    lt = part("lit")
    n, k = 8, 14
    for i in range(n):
        for j in range(k):
            P = [(m - w - 0.25 + (2 * w + 0.5) * u / n, s - 0.15 + (e - s + 0.3) * v / k) for u, v in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            col = []
            face(lt, [(x, y, q) for x, y in P], uv=[((x - (m - w)) / (2 * w), (y - s) / (e - s)) for x, y in P])
    rv = part("reveal")                          # 窗洞里头那一圈厚，灯照得到
    for x, sgn in ((m - w, 1), (m + w, -1)):
        f = [(x, s, z), (x, s, q), (x, e, q), (x, e, z)]
        face(rv, f if sgn > 0 else f[::-1])
    face(rv, [(m - w, s, z), (m + w, s, z), (m + w, s, q), (m - w, s, q)])
    face(rv, [(m - w, e, q), (m + w, e, q), (m + w, e, z), (m - w, e, z)])
    tm = part("timber")
    for x in (m - w, m + w):
        sweep(tm, line((x, s - 0.04, z + 0.03), (x, e + 0.06, z + 0.03), 0.6), 0.09, 0.10, up=(0, 0, 1), wob=0.006)
    sweep(tm, line((m - w - 0.05, e + 0.02, z + 0.03), (m + w + 0.05, e + 0.02, z + 0.03)), 0.10, 0.08, wob=0.004)
    sweep(tm, line((m - w - 0.10, s - 0.03, z + 0.07), (m + w + 0.10, s - 0.03, z + 0.07)), 0.20, 0.06, wob=0.004)
    # 一溜钥匙
    ir = part("keys")
    for i, dx in enumerate((-0.25, -0.13, -0.01, 0.11, 0.24)):
        L = (0.62, 0.50, 0.78, 0.56, 0.70, 0.52)[i]
        x, yy, zz = m + dx, e - 0.02, z - 0.10 - 0.05 * (i % 2)
        tube(ir, [V(x, yy, zz), V(x, yy - L, zz)], 0.004, n=4)
        c = V(x, yy - L - 0.036, zz)
        tube(ir, [c + V(0.036 * math.cos(q2), 0.036 * math.sin(q2), 0) for q2 in np.linspace(0, 6.28, 9)], 0.010, n=5)
        tube(ir, [c + V(0, -0.036, 0), c + V(0, -0.21, 0)], 0.011, n=5)
        geo.box(ir, c + V(0.028, -0.195, 0), (0.046, 0.024, 0.012), bev=0.002)
        geo.box(ir, c + V(0.022, -0.15, 0), (0.036, 0.020, 0.012), bev=0.002)
    # 撑开的窗板
    top, low = V(0, e + 0.05, z + 0.10), V(0, e - 0.40, z + 0.80)
    d = (low - top) / np.linalg.norm(low - top)
    nn = np.cross(V(1, 0, 0), d)
    nn = nn if nn[1] > 0 else -nn
    for i in range(3):
        x0 = m - w - 0.07 + (2 * w + 0.14) * (i + 0.5) / 3
        sweep(part("shutter"), [V(x0, 0, 0) + top, V(x0, 0, 0) + low], (2 * w + 0.14) / 3 - 0.008, 0.035, up=nn, bev=0.006)
    for u in (0.2, 0.8):
        c = top + (low - top) * u - nn * 0.03
        sweep(part("shutter"), [c + V(m - w - 0.05, 0, 0), c + V(m + w + 0.05, 0, 0)], 0.06, 0.03, up=nn, bev=0.005)
    pole((m + w - 0.03, s + 0.02, z + 0.12), V(m + w - 0.03, 0, 0) + top + (low - top) * 0.9 - nn * 0.05, 0.014, CH[0].WOOD)
    LEVEL[0] = LEVEL_WAS


def storey(x0, x1, y, h, zf, zb, bays):
    LEVEL[0] += 1
    if PLAIN[0]:
        for q in ([(x0, y - 0.9, zf), (x1, y - 0.9, zf), (x1, y + h, zf), (x0, y + h, zf)], [(x1, y - 0.9, zf), (x1, y - 0.9, zb), (x1, y + h, zb), (x1, y + h, zf)], [(x0, y - 0.9, zb), (x0, y - 0.9, zf), (x0, y + h, zf), (x0, y + h, zb)]):
            face(part("wall"), q)
        n = max(int((x1 - x0) / 1.5), 2)
        for i in range(n):
            a = x0 + (x1 - x0) * (i + 0.2) / n
            b = a + (x1 - x0) * 0.6 / n
            face(part("dark"), [(a, y + 0.9, zf + 0.03), (b, y + 0.9, zf + 0.03), (b, y + 1.95, zf + 0.03), (a, y + 1.95, zf + 0.03)])
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            face(part("dark"), [(x - 0.08, y, zf + 0.05), (x + 0.08, y, zf + 0.05), (x + 0.08, y + h, zf + 0.05), (x - 0.08, y + h, zf + 0.05)])
        return
    up = LEVEL[0] > 1
    W = CH[0]
    # 后墙、地板：挡住从后头来的光
    dk = part("shell")
    face(dk, [(x1, y, zb), (x0, y, zb), (x0, y + h, zb), (x1, y + h, zb)], back=True)
    face(dk, [(x0, y, zb), (x0, y, zf), (x1, y, zf), (x1, y, zb)], back=True)
    for x, sgn in ((x0, -1), (x1, 1)):
        gable_wall(x, sgn, y, y + h, zf, zb, up)
    k = [(s[0], float(s[2:]) if len(s) > 1 else 1.0) for s in bays.split()]
    tot = sum(v for _, v in k)
    x = x0
    cut = [x0]
    for kind, v in k:
        w = (x1 - x0) * v / tot
        if kind == "l":
            WINDOW.append((x + w / 2, y + 0.70, y + h - 0.28, zf))
        bay(kind, x + 0.07, x + w - 0.07, y + 0.05, h - 0.05, zf)
        x += w
        cut.append(x)
    tm = part("timber")
    for i, p in enumerate(cut):
        fat = 0.19 if i in (0, len(cut) - 1) else 0.16
        sweep(tm, line((p, y, zf + 0.015), (p + R.uniform(-0.015, 0.015), y + h, zf + 0.015), 0.6), fat, 0.15, up=(0, 0, 1), bev=0.028, wob=0.016)
    sweep(tm, line((x0 - 0.12, y + h - 0.10, zf + 0.03), (x1 + 0.12, y + h - 0.10, zf + 0.03)), 0.15, 0.20, bev=0.022, wob=0.022)
    sweep(tm, line((x0 - 0.08, y + 0.05, zf + 0.03), (x1 + 0.08, y + 0.05, zf + 0.03)), 0.14, 0.14, bev=0.02, wob=0.014)


WINDOW = []                       # 亮着的窗在哪：(正中 x, 窗台多高, 窗顶多高, 墙面 z)


def gable_wall(x, sgn, y0, y1, zf, zb, up):
    """两头的山墙：四根柱子，中间白灰墙；楼上照样是木板。"""
    n = 3
    zs = np.linspace(zf, zb, n + 1)
    tm = part("timber")
    for i in range(n):
        side_panel(x, sgn, zs[i], zs[i + 1], y0, y1, up)
    for z in zs[1:]:
        sweep(tm, line((x + sgn * 0.02, y0, z), (x + sgn * 0.02, y1, z), 0.9), 0.14, 0.14, up=(0, 0, 1), bev=0.022, wob=0.014)
    for y in (y0 + 0.06, (y0 + y1) / 2 + 0.2, y1 - 0.1):
        sweep(tm, line((x + sgn * 0.02, y, zf), (x + sgn * 0.02, y, zb)), 0.10, 0.13, bev=0.018, wob=0.012)


def side_panel(x, sgn, za, zb, y0, y1, up):
    n = 6
    m = 8
    p = part("boards" if up else "lime")
    ox, oy = R.uniform(0, 9), R.uniform(0, 9)
    for i in range(n):
        for j in range(m):
            q = [(za + (zb - za) * u / n, y0 + (y1 - y0) * v / m) for u, v in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]
            if sgn < 0:
                q.reverse()
            pts = [V(x + sgn * 0.01 * nz(z, y, 1.4, ox), y, z) for z, y in q]
            base = p.n
            p.v.extend([v.tolist() for v in pts])
            p.n += 4
            p.f.append((base, base + 1, base + 2, base + 3))
            p.uv.append([(z + ox, y + oy) for z, y in q])
            p.sm.append(True)
            p.col.append([((0.30 + 0.70 * smooth((y - y0 - 0.05) / 0.75)) * (0.85 + 0.15 * smooth((y1 - y) / 0.4)), 0.0, 0.0) for z, y in q])


# ---------------- 屋顶 ----------------

def worn(q):
    """这片瓦亮不亮：新旧不一，一片片苔把亮光吃掉。写在顶点色的红里。"""
    k = smooth(0.5 + 1.7 * nz(q[0], q[2] + q[1], 0.42, 17.0)) * smooth(0.55 + 1.3 * nz(q[0], q[2] + q[1], 1.6, 23.0))
    return 0.12 + 0.88 * k * R.uniform(0.25, 1.0)


COL = 0.235                       # 一垄瓦多宽


def roof(x0, x1, y, zf, zb, rise, over=0.9, c=None, back=False):
    """脊顺着街的坡顶：檐口两头翘，脊中间往下沉一点；一垄垄筒瓦压着，缺几片、滑几片；檐底下露一排椽头。"""
    a, b = x0 - over, x1 + over
    ze, zbk, zm = zf + over, zb - over, (zf + zb) / 2
    s = R.uniform(0, 60)

    def P(x, t, side=1, up=0.0):
        z = zm + (ze - zm) * t if side > 0 else zm + (zbk - zm) * t
        u = (x - a) / (b - a)
        yy = y + rise * max(0.0, 1.0 - t) ** 1.65 + 0.38 * abs(2 * u - 1) ** 3 * t * t
        yy += -0.11 * math.sin(math.pi * min(1, max(0, u))) * (1 - 0.45 * t) + 0.035 * nz(x, z, 0.45, s) + 0.012 * nz(x, z, 1.6, s + 5)
        return V(x, yy + up, z)
    n = int(round((b - a) / COL))
    xs = np.linspace(a, b, n + 1)
    L = sum(float(np.linalg.norm(P((a + b) / 2, (i + 1) / 20) - P((a + b) / 2, i / 20))) for i in range(20))
    NT = max(int(round(L / 0.30)), 4)
    top, und, tl, ev, rf = part("roof"), part("roof_under"), part("tiles"), part("eave"), part("rafters")
    # 屋面、屋面底
    gx = np.linspace(a, b, max(int((b - a) / 0.6), 4) + 1)
    gt = np.linspace(0, 1, 9)
    for side in (1, -1):
        for i in range(len(gx) - 1):
            for j in range(len(gt) - 1):
                q = [P(gx[i], gt[j + 1], side), P(gx[i + 1], gt[j + 1], side), P(gx[i + 1], gt[j], side), P(gx[i], gt[j], side)]
                if side < 0:
                    q.reverse()
                face(top, q, smooth=True)
                lo = [v - V(0, 0.08, 0) for v in reversed(q)]
                face(und, lo, uv=[(v[0], v[2]) for v in lo], smooth=True)
            e = [P(gx[i], 1, side), P(gx[i + 1], 1, side)]
            d = V(0, -0.08, 0)
            q = [e[0] + d, e[1] + d, e[1], e[0]]
            face(und, q if side > 0 else q[::-1], uv=[(0, 0), (0.2, 0), (0.2, 0.08), (0, 0.08)])
    # 瓦：只有朝着街的这一坡
    for i, x in enumerate(xs if not PLAIN[0] else []):
        lost = 0.03 if 0 < i < n else 0.0
        for k in range(NT):
            ta, tb = 1 - k / NT, 1 - (k + 1) / NT
            if R.random() < lost:
                continue
            A, B = P(x, ta, 1, 0.012), P(x, tb, 1, 0.012)
            d = (A - B) / np.linalg.norm(A - B)
            if R.random() < 0.07:
                sl = R.uniform(0.02, 0.10)
                yaw = V(R.uniform(-1, 1), 0, R.uniform(-1, 1)) * 0.022
                A, B = A + d * sl + yaw, B + d * sl - yaw
            halfpipe(tl, A, B, (0, 1, 0), 0.066, n=5, lift=0.014, col=(worn(A), 0, R.random()))
            if k == 0:
                tube(ev, [A + d * 0.045 + V(0, 0.03, 0), A - d * 0.004 + V(0, 0.03, 0)], 0.07, n=8, rng=R)
        if i < n:
            A, B = P(x, 1), P(xs[i + 1], 1)
            M = (A + B) / 2
            tip = M + V(0, -0.115, 0.012)
            sv = (B - A) * 0.36
            ev.emit([M - sv, M + sv, tip, tip, M + sv, M - sv], [(0, 1, 2), (3, 4, 5)], [[(0, 0), (0.17, 0), (0.085, 0.11)], [(0.085, 0.11), (0.17, 0), (0, 0)]], False)
            xm = (x + xs[i + 1]) / 2
            tw = (zf - 0.15 - zm) / (ze - zm)
            tube(rf, [P(xm, 0.985, 1, -0.125), P(xm, tw, 1, -0.125)], 0.042, n=6, caps=(True, False), rng=R)
    # 正脊：三层，两头往上翘
    rd = part("ridge")
    rx = np.linspace(a + 0.12, b - 0.12, max(int((b - a) / 0.5), 4))
    mid = [P(x, 0, 1, 0.0) for x in rx]
    if PLAIN[0]:                                  # 后一排的脊往下坐一点，不然脊和屋面中间漏天光
        sweep(rd, [q + V(0, -0.10, 0) for q in mid], 0.50, 0.30, bev=0.03)
    sweep(rd, [q + V(0, 0.07, 0) for q in mid], 0.30, 0.12, bev=0.03)
    sweep(rd, [q + V(0, 0.20, 0) for q in mid], 0.15, 0.18, bev=0.02)
    sweep(rd, [q + V(0, 0.32, 0) for q in mid], 0.21, 0.07, bev=0.03)
    for sg, q in ((-1, mid[0]), (1, mid[-1])):
        sweep(rd, [q + V(sg * u, v, 0) for u, v in ((-0.1, 0.21), (0.10, 0.23), (0.26, 0.31), (0.38, 0.45), (0.45, 0.64))], 0.15, 0.27, up=(0, 1, 0), bev=0.02, taper=0.32)
    # 两头的博风板、压边瓦
    tm = part("timber")
    for sg, x in ((-1, a), (1, b)):
        for side in (1, -1):
            sweep(tm, [P(x + sg * 0.03, t, side, -0.13) for t in np.linspace(0.0, 1.0, 9)], 0.045, 0.25, bev=0.01)
        w = x0 if sg < 0 else x1
        for side, zz in ((1, zf), (-1, zb)):                    # 山尖
            n2 = 8
            for i in range(n2):
                ta, tb = i / n2, (i + 1) / n2
                za, zc = zm + (zz - zm) * ta, zm + (zz - zm) * tb
                T = lambda z: P(w, abs(z - zm) / abs((ze if side > 0 else zbk) - zm), side, -0.10)[1]
                q = [V(w, y - 0.12, za), V(w, y - 0.12, zc), V(w, T(zc), zc), V(w, T(za), za)]
                nrm = np.cross(q[1] - q[0], q[2] - q[0])
                if nrm[0] * sg < 0:
                    q.reverse()
                face(part("boards"), q, uv=[(v[2], v[1]) for v in q])
    if not PLAIN[0]:
        ROOFS.append((a, b, y, ze))


ROOFS = []                        # 檐口：(从 x, 到 x, 多高, z 几)，滴水照着它排


def gable(x0, x1, y, zf, zb, rise, over=0.8, c=None):
    """脊朝着街的坡顶，正面看是一个山花。瓦垄顺着两边往下。"""
    m = (x0 + x1) / 2
    hw = (x1 - x0) / 2 + over
    z1, z0 = zf + over, zb - 0.3
    s = R.uniform(0, 60)
    top, und, tl, ev, tm = part("roof"), part("roof_under"), part("tiles"), part("eave"), part("timber")

    def P(sg, t, z, up=0.0):
        return V(m + sg * hw * t, y + rise * (1 - t) ** 1.65 + 0.30 * t ** 6 + 0.03 * nz(sg * t * 3, z, 0.6, s) + up, z)
    L = sum(float(np.linalg.norm(P(1, (i + 1) / 20, 0) - P(1, i / 20, 0))) for i in range(20))
    NT = max(int(round(L / 0.30)), 4)
    zs = np.linspace(z1, z0, max(int((z1 - z0) / COL), 3))
    gt = np.linspace(0, 1, 9)
    for sg in (-1, 1):
        for i in range(4):
            za, zc = z1 + (z0 - z1) * i / 4, z1 + (z0 - z1) * (i + 1) / 4
            for j in range(8):
                q = [P(sg, gt[j], za), P(sg, gt[j + 1], za), P(sg, gt[j + 1], zc), P(sg, gt[j], zc)]
                if np.cross(q[1] - q[0], q[2] - q[0])[1] < 0:
                    q.reverse()
                face(top, q, smooth=True)
                lo = [v - V(0, 0.08, 0) for v in reversed(q)]
                face(und, lo, uv=[(v[2], v[0]) for v in lo], smooth=True)
        for k, z in enumerate(zs if not PLAIN[0] else []):
            for i in range(NT):
                ta, tb = 1 - i / NT, 1 - (i + 1) / NT
                if R.random() < 0.03 and k:
                    continue
                halfpipe(tl, P(sg, ta, z, 0.012), P(sg, tb, z, 0.012), (0, 1, 0), 0.066, n=5, lift=0.014, col=(worn(P(sg, ta, z)), 0, R.random()))
        sweep(tm, [P(sg, t, z1 + 0.02, -0.15) for t in np.linspace(0, 1, 9)], 0.05, 0.27, bev=0.012)      # 博风板
        for t in (0.30, 0.62, 0.9):                                                                        # 檩头
            sweep(tm, [P(sg, t, z1 - 0.08, -0.17), P(sg, t, zf, -0.17)], 0.12, 0.12, bev=0.02)
    # 山花：白灰墙，当中一根童柱，两道横枋
    base = y - 0.2
    n = 16
    for i in range(n):
        ua, ub = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
        k = (x1 - x0) / 2
        T = lambda u: P(1 if u > 0 else -1, abs(u) * k / hw, zf, -0.10)[1]
        q = [V(m + ua * k, base, zf), V(m + ub * k, base, zf), V(m + ub * k, T(ub), zf), V(m + ua * k, T(ua), zf)]
        d = [0.75 if v[1] > base + 0.01 else 0.85 for v in q]
        pl = part("lime")
        b0 = pl.n
        pl.v.extend([v.tolist() for v in q])
        pl.n += 4
        pl.f.append((b0, b0 + 1, b0 + 2, b0 + 3))
        pl.uv.append([(v[0] + s, v[1] + s) for v in q])
        pl.sm.append(False)
        pl.col.append([(e, 0, 0) for e in d])
    sweep(tm, line((x0, y + 0.05, zf + 0.04), (x1, y + 0.05, zf + 0.04)), 0.12, 0.17, wob=0.015)
    y2 = y + rise * 0.42
    k = 0
    for t in np.linspace(0, 1, 60):
        if P(1, t, zf)[1] - 0.15 > y2:
            k = t
    sweep(tm, line((m - hw * k, y2, zf + 0.04), (m + hw * k, y2, zf + 0.04)), 0.10, 0.14, wob=0.012)
    sweep(tm, line((m, y, zf + 0.045), (m, y + rise * 0.92, zf + 0.045)), 0.14, 0.10, up=(0, 0, 1), wob=0.010)
    for sg in (-1, 1):
        sweep(tm, line((m + sg * hw * 0.42, y, zf + 0.04), (m + sg * hw * 0.42, P(1, 0.42, zf)[1] - 0.12, zf + 0.04)), 0.11, 0.09, up=(0, 0, 1), wob=0.010)
    rd = part("ridge")
    pts = [V(m, P(1, 0, z)[1] + 0.12, z) for z in np.linspace(z1 + 0.05, z0, 8)]
    sweep(rd, pts, 0.24, 0.26, bev=0.04)


# ---------------- 零碎 ----------------

def steps(x, y0, y1, zf, w=1.5):
    n = max(round((y1 - y0) / 0.22), 1)
    for i in range(n):
        h = y0 + (y1 - y0) * (n - i) / (n + 1)
        z = zf + 0.1 + 0.32 * (i + 1)
        k = 0
        xx = x - w / 2
        while xx < x + w / 2 - 0.05:                    # 一级两三块条石拼的
            ww = min(R.uniform(0.55, 0.95), x + w / 2 - xx)
            geo.box(part("stone"), V(xx + ww / 2, (y0 - 0.3 + h) / 2, z - 0.25), V(ww - 0.012, h - y0 + 0.3, 0.5), R=rot(rz=R.uniform(-0.8, 0.8), rx=R.uniform(-0.5, 1.2)), bev=0.03, rng=R, jit=0.010)
            xx += ww


def jar(x, y, z, s=1.0):
    lathe(part("clay"), (x, y, z - 0.3), [(r * s, h * s) for r, h in ((0.22, 0.0), (0.25, 0.04), (0.34, 0.24), (0.37, 0.42), (0.34, 0.58), (0.29, 0.68), (0.32, 0.74), (0.31, 0.77), (0.27, 0.76), (0.25, 0.68))], n=22)
    sweep(part("boards"), [V(x - 0.27 * s, y + 0.79 * s, z - 0.3), V(x + 0.05 * s, y + 0.79 * s, z - 0.3)], 0.5 * s, 0.03, bev=0.006)


def trunk(x, y, z, w, h, d=0.6, roll=0.0, c=None):
    """木箱：板子钉的，四角包着木条，一道麻绳。"""
    yaw = R.uniform(-9, 9)
    M = rot(ry=yaw) @ rot(rz=roll)
    at = V(x, y, z - d / 2)
    p, tm = part("crate"), part("timber")
    geo.box(p, at + M @ V(0, h / 2, 0), (w - 0.05, h - 0.02, d - 0.05), R=M, bev=0.01, rng=R, jit=0.003)
    n = max(int(round(h / 0.19)), 2)
    for i in range(n):
        geo.box(p, at + M @ V(0, h * (i + 0.5) / n, d / 2 - 0.015), (w - 0.02, h / n - 0.012, 0.03), R=M @ rot(rz=R.uniform(-0.6, 0.6)), bev=0.006, rng=R, jit=0.004)
    for sx in (-1, 1):
        geo.box(tm, at + M @ V(sx * (w / 2 - 0.045), h / 2, d / 2 + 0.012), (0.09, h, 0.03), R=M, bev=0.008, rng=R, jit=0.004)
    geo.box(p, at + M @ V(0, h + 0.012, 0), (w + 0.02, 0.03, d + 0.03), R=M, bev=0.008, rng=R, jit=0.004)
    if w > 0.7:
        for u in (-0.2, 0.22):
            tube(part("rope"), [at + M @ V(u * w, 0.0, d / 2 + 0.035), at + M @ V(u * w + 0.01, h * 0.5, d / 2 + 0.036), at + M @ V(u * w, h + 0.035, d / 2 + 0.02), at + M @ V(u * w, h + 0.035, -d / 2)], 0.011, n=5, rng=R)


def bench(x, y, z, w=1.1, h=0.46, c=None):
    p = part("timber")
    sweep(p, line((x - w / 2, y + h - 0.035, z - 0.15), (x + w / 2, y + h - 0.035, z - 0.15), 0.5), 0.27, 0.06, bev=0.012, wob=0.006)
    for s in (-1, 1):
        for q in (-0.07, -0.23):
            sweep(p, [V(x + s * (w / 2 - 0.10), y, z + q - 0.02 * (1 if q < -0.1 else -1)), V(x + s * (w / 2 - 0.16), y + h - 0.06, z + q)], 0.05, 0.05, up=(0, 0, 1), bev=0.008)
        sweep(p, [V(x + s * (w / 2 - 0.13), y + 0.17, z - 0.24), V(x + s * (w / 2 - 0.13), y + 0.17, z - 0.06)], 0.035, 0.045, bev=0.006)


def house(*a, **k):
    LEVEL[0] = 0
    if PLAIN[0]:                                  # 桩、楼板、撑木都省掉
        keep = {n: getattr(CH[0], n) for n in ("box", "slab", "quad", "steps")}
        for n in keep:
            setattr(CH[0], n, lambda *a, **k: None)
        out = CH[0]._house(*a, **k)
        for n, f in keep.items():
            setattr(CH[0], n, f)
        return out
    out = CH[0]._house(*a, **k)
    x, zf, w, d, h0 = a[:5]
    plinth(x - w / 2 - 0.05, x + w / 2 + 0.05, k.get("y", 0.0), h0 - 0.2, zf - 0.16, k.get("door"))
    return out


def plinth(x0, x1, y, h, z, door=None):
    """楼板底下那道石脚：大小不一的石头干垒，浅灰。原来那儿是一条黑缝，人的小腿站在前头就没了。"""
    p = part("plinth")
    y0, y1 = y - 0.25, y + h + 0.03
    rows = max(int(round((y1 - y0) / 0.20)), 1)
    lo = y0
    for r in range(rows):
        hi = y1 if r == rows - 1 else lo + (y1 - lo) / (rows - r) * R.uniform(0.85, 1.15)
        xx = x0 + R.uniform(-0.15, 0.0)
        while xx < x1:
            ww = min(R.uniform(0.22, 0.62), x1 - xx + 0.02)
            if ww < 0.10:
                break
            geo.box(p, V(xx + ww / 2, (lo + hi) / 2, z - 0.16 + R.uniform(-0.03, 0.03)), V(ww - 0.018, hi - lo - 0.012, 0.34), R=rot(rz=R.uniform(-1.5, 1.5), ry=R.uniform(-3, 3)), bev=0.035, rng=R, jit=0.018)
            xx += ww
        lo = hi


def straw_coat(x, y, z, w=1.18, h=1.24):
    """晾着的蓑衣：棕丝一层压一层，从领口往下披，下摆参差不齐。"""
    pole((x - 0.34, y - 0.02, z - 0.02), (x + 0.34, y - 0.05, z - 0.02), 0.02, CH[0].WOOD)
    for lay, (top, low, half, zz) in enumerate(((0.62, 1.0, 1.0, -0.05), (0.34, 0.80, 0.92, 0.0), (0.0, 0.52, 0.72, 0.05))):
        n = 58
        for i in range(n):
            u = -1 + 2 * (i + R.uniform(-0.5, 0.5)) / (n - 1)
            a = V(x + u * (0.16 + 0.30 * top * half) , y - top * h * 0.62 - 0.05 * abs(u), z + zz + R.uniform(-0.02, 0.02))
            L = h * (low - top * 0.62) * (1.0 - 0.16 * u * u) * R.uniform(0.82, 1.08)
            b = V(x + u * w * 0.5 * half * (0.62 + 0.38 * low) + R.uniform(-0.03, 0.03), y - top * h * 0.62 - L, z + zz * 1.4 + R.uniform(-0.03, 0.03))
            m = (a + b) / 2 + V(u * 0.05, 0.02, 0.05)
            p = part("straw_dry" if R.random() < 0.30 else "straw")
            wd = R.uniform(0.012, 0.024)
            for q0, q1, w0, w1 in ((a, m, wd * 0.7, wd), (m, b, wd, wd * 0.25)):
                face(p, [q0 + V(-w0, 0, 0), q1 + V(-w1, 0, 0), q1 + V(w1, 0, 0), q0 + V(w0, 0, 0)], uv=[(0, 0), (0, 1), (1, 1), (1, 0)])


def install(ch):
    CH[0] = ch
    for n, m in NAMES.items():
        if hasattr(ch, n):
            setattr(ch, n, tone(m, getattr(ch, n)))
    ch._house = ch.house
    for f in (put, quad, box, slab, pole, planks, lattice, bay, lit_window, storey, roof, gable, steps, jar, trunk, bench, house):
        setattr(ch, f.__name__, f)
    return ch
