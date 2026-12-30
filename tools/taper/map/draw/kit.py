"""画地图的底子：噪声、纸、墨怎么洇、把形状和模型涂成黑影。

坐标都是一张画自己的：2000 × 1250，往右挪 111 居中到 16:9。S(k) 是一张 1920·k 宽的画布，X()、Y() 把坐标换成像素。
"""
import json
import os
import struct
import warnings

import numba as nb
import numpy as np
import skia
from PIL import Image
from scipy import ndimage as nd
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import Delaunay
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

warnings.simplefilter("ignore")
F = np.float32
OX, TALL = 111.0, 1250.0
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("MAP_WORK", "/tmp/taper_map")                       # 半成品放这儿，不进仓库
mix = lambda a, b, t: a + (b - a) * t


def st(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------- 噪声、纤维 ----------------

def smooth(shape, scale, seed, octaves=3, fall=0.5):
    """云一样的起伏，0–1。scale 一团多大（像素）"""
    g = np.random.default_rng(seed)
    h, w = shape
    o = np.zeros(shape, F)
    amp, tot = 1.0, 0
    if np.isscalar(scale):
        scale = (scale, scale)
    for k in range(octaves):
        sx, sy = max(1.0, scale[0] / 2**k), max(1.0, scale[1] / 2**k)
        a = g.random((int(h / sy) + 4, int(w / sx) + 4)).astype(F)
        yy, xx = np.arange(h, dtype=F) / sy + 1, np.arange(w, dtype=F) / sx + 1
        iy, ix = yy.astype(int), xx.astype(int)
        fy, fx = (yy - iy)[:, None], (xx - ix)[None]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        r = a[iy] * (1 - fy) + a[iy + 1] * fy
        o += amp * (r[:, ix] * (1 - fx) + r[:, ix + 1] * fx)
        tot += amp
        amp *= fall
    return o / tot


@nb.njit(fastmath=True, parallel=True, cache=True)
def _lic(n, ax, ay, L):
    h, w = n.shape
    o = np.zeros_like(n)
    for y in nb.prange(h):
        for x in range(w):
            s = n[y, x]
            c = 1.0
            for sg in (-1.0, 1.0):
                px = float(x)
                py = float(y)
                for _ in range(L):
                    ix = int(px)
                    iy = int(py)
                    if ix < 0 or iy < 0 or ix >= w or iy >= h:
                        break
                    px += sg * ax[iy, ix]
                    py += sg * ay[iy, ix]
                    ix = int(px)
                    iy = int(py)
                    if ix < 0 or iy < 0 or ix >= w or iy >= h:
                        break
                    s += n[iy, ix]
                    c += 1
            o[y, x] = s / c
    return o


_fib = {}


def fib(sh, k, seed=0):
    """纸的纤维：墨顺着它走"""
    key = (sh, k, seed)
    if key not in _fib:
        f = np.zeros(sh, F)
        for i, (sc, L, wt) in enumerate(((250, 30, 1.0), (130, 20, 0.9), (430, 46, 1.0), (60, 12, 0.55))):
            an = smooth(sh, sc * k, seed * 97 + 50 + i, 3) * np.pi * 4 + i * 2.1
            n = nd.gaussian_filter(np.random.default_rng(seed * 31 + 80 + i).random(sh, dtype=F), 0.45 * k)
            g = _lic(n.astype(F), np.cos(an).astype(F), np.sin(an).astype(F), int(L * k))
            f += wt * (g - g.mean()) / g.std()
        _fib[key] = (f - f.mean()) / f.std()
    return _fib[key]


# ---------------- 墨 ----------------

@nb.njit(fastmath=True, cache=True)
def _sweep(T, s, it):
    h, w = T.shape
    for _ in range(it):
        for d in range(4):
            ys = range(h) if d in (0, 1) else range(h - 1, -1, -1)
            for y in ys:
                xs = range(w) if d in (0, 2) else range(w - 1, -1, -1)
                for x in xs:
                    a = min(T[y, x - 1] if x > 0 else 1e9, T[y, x + 1] if x < w - 1 else 1e9)
                    b = min(T[y - 1, x] if y > 0 else 1e9, T[y + 1, x] if y < h - 1 else 1e9)
                    f = s[y, x]
                    if abs(a - b) >= f:
                        t = min(a, b) + f
                    else:
                        t = 0.5 * (a + b + np.sqrt(2 * f * f - (a - b)**2))
                    if t < T[y, x]:
                        T[y, x] = t
    return T


def speed(sh, k, seed=0, a=0.95, b=3.2, big=60):
    """墨走过每一点要多久：顺着纤维快，有的地方纸厚走得慢"""
    s = np.exp(-fib(sh, k, seed) * a) * np.exp((smooth(sh, big * k, seed + 7, 3) - 0.5) * b)
    return (s / np.median(s) / k).astype(np.float64)


def soak(m, s, it=3):
    """m > .5 是墨心，算出墨多久洇到每一点（大约是 1920 宽下的像素）"""
    return _sweep(np.where(m > 0.5, 0, 1e9).astype(np.float64), s, it).astype(F)


def washes(s, g, n, seed, sp, r=(70, 190), a=(0.22, 0.55)):
    """一摊一摊叠上去的淡墨，每一摊边上积一道"""
    rr = np.random.default_rng(seed)
    b = g.bounds
    T = np.ones(s.sh, F)
    c = 0
    while c < n:
        x, y = rr.uniform(b[0], b[2]), rr.uniform(b[1], b[3])
        if not g.contains(Point(x, y)):
            continue
        q = affinity.rotate(affinity.scale(Point(x, y).buffer(1), rr.uniform(*r), rr.uniform(*r) * 0.8), rr.uniform(0, 180))
        D = soak(s.fill(q), sp, 2)
        R, v = rr.uniform(26, 60), rr.uniform(*a)
        T *= 1 - np.clip((1 - st(R * 0.7, R * 1.05, D)) * v + np.exp(-((D - R * 0.86) / (R * 0.10))**2) * v * 0.45, 0, 1)
        c += 1
    return 1 - T


# ---------------- 画布 ----------------

class S:
    def __init__(s, k):
        s.k, s.h, s.w = k, int(1080 * k), int(1920 * k)
        s.sh = (s.h, s.w)
        s.u = s.h / TALL                                                   # 一个单位几个像素
        s.yy, s.xx = np.mgrid[0:s.h, 0:s.w].astype(F)
        s.ux, s.uy = s.xx / s.u - OX, s.yy / s.u

    def X(s, x):
        return (x + OX) * s.u

    def Y(s, y):
        return y * s.u

    def path(s, g):
        p = skia.Path()
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if not q.is_empty and hasattr(q, "exterior"):
                for r in [q.exterior, *q.interiors]:
                    p.addPoly([skia.Point(float(s.X(x)), float(s.Y(y))) for x, y in r.coords[:-1]], True)
        p.setFillType(skia.PathFillType.kEvenOdd)
        return p

    def mask(s, f):
        a = np.zeros(s.sh, np.uint8)
        f(skia.Surface.MakeRasterDirect(skia.ImageInfo.MakeA8(s.w, s.h), a, s.w).getCanvas())
        return a.astype(F) / 255

    def fill(s, g):
        return s.mask(lambda c: c.drawPath(s.path(g), skia.Paint(AntiAlias=True)))

    def edt(s, m):
        """离这一块多远"""
        return nd.distance_transform_edt(m > 0.5).astype(F) / s.k

    def sm(s, sc, seed, o=4):
        return smooth(s.sh, (sc[0] * s.k, sc[1] * s.k), seed, o) - 0.5

    def rough(s, g, amp=2.2, step=9, seed=0):
        """把边走得参差一点，像蘸着墨画的"""
        r = np.random.default_rng(seed)
        out = []
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            L = q.exterior.length
            n = max(8, int(L / step))
            a = np.array([q.exterior.interpolate(i / n * L).coords[0] for i in range(n)])
            d = np.roll(a, -1, 0) - np.roll(a, 1, 0)
            d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
            w = nd.gaussian_filter1d(r.normal(0, 1, n), 1.1, mode="wrap")
            w2 = nd.gaussian_filter1d(r.normal(0, 1, n), 4.5, mode="wrap") * 2.6
            out.append(Polygon(a + np.column_stack([-d[:, 1], d[:, 0]]) * (w + w2)[:, None] * amp).buffer(0))
        return unary_union(out)


def ground(s, x0, x1, prof, h=9.5, seed=4, taper=(10, 10), wob=1.0, step=4.4):
    """一段黑地：上沿照真的高低，两头收尖，像一笔"""
    rg = np.random.default_rng(seed)
    X = np.linspace(x0, x1, max(8, int((x1 - x0) / step)))
    w = lambda a, n: np.interp(X, np.linspace(x0, x1, max(3, n)), rg.normal(0, a, max(3, n)))
    ty = np.interp(X, *prof) + w(0.42 * wob, len(X) // 2)
    e = np.minimum(st(0, taper[0], X - x0), st(0, taper[1], x1 - X))
    by = ty + (h + w(1.5 * wob, len(X) // 3) + 1.8 * wob * np.sin(X / (38 * wob))) * (0.16 + 0.84 * e)
    return Polygon(list(zip(X, ty)) + list(zip(X[::-1], by[::-1]))).buffer(0)


# ---------------- 白蜡纸 ----------------

def _crumple(sh, cell, seed):
    """揉过的纸：一片一片平的小面"""
    h, w = sh
    r = np.random.default_rng(seed)
    n = int((h / cell + 4) * (w / cell + 4))
    p = np.column_stack([r.uniform(-2 * cell, w + 2 * cell, n), r.uniform(-2 * cell, h + 2 * cell, n)])
    z = r.normal(0, 1, n) * cell * 0.16
    yy, xx = np.mgrid[0:h:2, 0:w:2]
    return nd.zoom(LinearNDInterpolator(Delaunay(p), z)(xx, yy).astype(F), 2, order=1)[:h, :w]


def _hairs(sh, k, seed, n, wd=(0.5, 1.4), L=(30, 160)):
    h, w = sh
    r = np.random.default_rng(seed)
    a = np.zeros(sh, np.uint8)
    cv = skia.Surface.MakeRasterDirect(skia.ImageInfo.MakeA8(w, h), a, w).getCanvas()
    for _ in range(int(h * w / (n * k * k))):
        x, y, l, an = r.uniform(0, w), r.uniform(0, h), r.uniform(*L) * k, r.uniform(0, 6.283)
        b = an + r.uniform(-1.1, 1.1)
        c = b + r.uniform(-0.8, 0.8)
        p = skia.Path()
        p.moveTo(x, y)
        x1, y1 = x + np.cos(an) * l * 0.4, y + np.sin(an) * l * 0.4
        x2, y2 = x1 + np.cos(b) * l * 0.3, y1 + np.sin(b) * l * 0.3
        p.cubicTo(x1, y1, x2, y2, x2 + np.cos(c) * l * 0.3, y2 + np.sin(c) * l * 0.3)
        cv.drawPath(p, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=float(r.uniform(*wd) * k), Alphaf=float(r.uniform(0.12, 0.75))))
    return a.astype(F) / 255


@nb.njit(cache=True)
def _grow(seed, n, W, H, x0, y0, dirs, lens, gap, bend, kink):
    np.random.seed(seed)
    occ = np.zeros((H, W), np.int32)
    pts = np.zeros((n * 700, 3), np.float32)
    at = np.zeros(n + 1, np.int64)
    c = 0
    for i in range(n):
        at[i] = c
        x, y, a = x0[i], y0[i], dirs[i]
        L = lens[i]
        d = 0.0
        alive = True
        while d < L and alive and c < len(pts) - 1:
            pts[c, 0] = x
            pts[c, 1] = y
            pts[c, 2] = 1 - d / L
            c += 1
            a += np.random.normal(0, bend)
            if np.random.random() < kink:
                a += np.random.normal(0, 0.55)
            for _ in range(4):
                x += np.cos(a)
                y += np.sin(a)
                d += 1
                xi, yi = int(x), int(y)
                if xi < 1 or yi < 1 or xi >= W - 1 or yi >= H - 1:
                    alive = False
                    break
                o = occ[yi, xi]
                if o != 0 and o != i + 1 and d > gap:
                    alive = False
                    break
                occ[yi, xi] = i + 1
            if not alive and c < len(pts) - 1:
                pts[c, 0] = x
                pts[c, 1] = y
                pts[c, 2] = max(0.35, 1 - d / L)
                c += 1
    at[n] = c
    return pts[:c], at


def _cracks(seed=11, stars=5, each=(4, 8), loose=120, L=(90, 420), twig=360, twL=(14, 90)):
    """蜡裂的细纹：一条一条往前长，碰到别的裂纹就停（所以是丁字口，不是蜂窝）"""
    W, H = 2222, 1250
    r = np.random.default_rng(seed)
    x, y, a, l = [], [], [], []
    for _ in range(stars):
        cx, cy = r.uniform(60, W - 60), r.uniform(40, H - 40)
        k = r.integers(*each)
        a0 = r.uniform(0, 6.28)
        for j in range(k):
            x.append(cx)
            y.append(cy)
            a.append(a0 + j * 6.283 / k + r.normal(0, 0.32))
            l.append(r.uniform(*L) * r.uniform(0.5, 1.1))
    for _ in range(loose):
        x.append(r.uniform(20, W - 20))
        y.append(r.uniform(20, H - 20))
        a.append(r.uniform(0, 6.28))
        l.append(r.uniform(L[0], L[1] * 0.6))
    p, s = _grow(seed, len(x), W, H, np.array(x, float), np.array(y, float), np.array(a, float), np.array(l, float), 6.0, 0.035, 0.030)
    i = r.integers(0, len(p), twig)                                        # 从大裂纹上再岔出小的
    d = np.roll(p, -1, 0) - p
    ang = np.arctan2(d[i, 1], d[i, 0]) + r.choice([-1, 1], twig) * r.uniform(0.6, 1.5, twig)
    return (p, s), _grow(seed + 1, twig, W, H, p[i, 0].astype(float), p[i, 1].astype(float), ang.astype(float), r.uniform(*twL, twig), 5.0, 0.05, 0.05)


def paper(s, seed=3, lum=0.826):
    """一张白蜡纸，0–1：揉过的面、纤维、一刷子一刷子的蜡、裂纹，四边暗一点"""
    sh, k = s.sh, s.k
    h, w = sh
    g = np.random.default_rng(seed)
    cloud = smooth(sh, (210 * k, 170 * k), seed + 1, 5, 0.6) - 0.5
    fine = smooth(sh, (26 * k, 22 * k), seed + 2, 4, 0.62) - 0.5
    low = smooth(sh, (1500 * k, 1000 * k), seed + 3, 2) - 0.5
    fd, fl = _hairs(sh, k, seed + 4, 5200), _hairs(sh, k, seed + 5, 2600, (0.4, 1.0), (16, 90))
    gr = nd.gaussian_filter(g.standard_normal(sh).astype(F), 0.62 * k)
    gr /= gr.std()
    z = _crumple(sh, 250 * k, seed + 6) * 0.42 + _crumple(sh, 120 * k, seed + 7) * 0.42 + _crumple(sh, 58 * k, seed + 8) * 0.36 + _crumple(sh, 30 * k, seed + 18) * 0.20
    z = nd.gaussian_filter(z, 1.7 * k)
    gy, gx = np.gradient(z)
    light = np.clip(gx * 0.55 + gy * 0.83, -0.5, 0.5)
    lap = nd.gaussian_laplace(z, 1.1 * k) * k
    crease, val = np.clip(-lap * 4.2, 0, 1), np.clip(lap * 3.0, 0, 1)
    where = st(0.30, 0.72, smooth(sh, (520 * k, 420 * k), seed + 9, 3))
    br = nd.gaussian_filter(np.random.default_rng(seed + 10).random((h, w // 6 + 1), dtype=F), (2.4 * k, 26 * k / 6))
    br = nd.zoom(br, (1, w / br.shape[1]), order=1)[:h, :w]
    br = (br - br.mean()) / br.std()
    wax = st(0.36, 0.62, smooth(sh, (620 * k, 300 * k), seed + 11, 5, 0.62) + 0.035 * br)
    p = np.full(sh, 0.858, F)
    p *= 1 + 0.075 * cloud + 0.045 * fine + 0.05 * low
    p -= fd * 0.040
    p += fl * 0.030
    p *= 1 + gr * 0.0065
    p *= 1 + light * 0.150 * (0.30 + 0.70 * where)
    p += crease * 0.060 * (0.25 + 0.75 * where)
    p -= val * 0.034 * (0.25 + 0.75 * where)
    p = np.clip(p * (1 - wax * 0.050) + wax * (0.010 * br) * 0.35, 0, 1) / 0.858
    r = np.hypot(s.xx / s.w - 0.45, (s.yy / s.h - 0.50) * 0.86)
    page = (1 + (p - 1) * 0.95) * (1.0 - 0.115 * st(0.22, 0.80, r)) * lum

    def lines(c):
        for (q, at), w0 in zip(_cracks(), (1.25, 0.75)):
            for i in range(len(at) - 1):
                a = q[at[i]:at[i + 1]]
                for j in range(len(a) - 1 if len(a) >= 3 else 0):
                    c.drawLine(float(a[j, 0] * s.u), float(a[j, 1] * s.u), float(a[j + 1, 0] * s.u), float(a[j + 1, 1] * s.u),
                               skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=float(max(0.35, w0 * a[j, 2]**0.7) * k), StrokeCap=skia.Paint.kRound_Cap))
    crk = s.mask(lines)
    vis = 0.35 + 0.65 * st(0.35, 0.65, smooth(sh, (380 * k, 300 * k), 41, 3))
    return page * (1 + 0.085 * nd.gaussian_filter(crk, 0.45 * k) * vis - 0.045 * nd.gaussian_filter(np.roll(crk, (int(1.2 * k) + 1, int(1.0 * k)), (0, 1)), 0.6 * k) * vis)


# ---------------- 模型涂黑 ----------------

_CT = {5120: "b", 5121: "B", 5122: "<h", 5123: "<H", 5125: "<I", 5126: "<f"}
_NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def _quat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def glb(path):
    """读一个 glb，返回 [(顶点, 三角)]，已经摆到它自己的坐标里"""
    b = open(path, "rb").read()
    n0 = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n0])
    B = b[20 + n0 + 8:]

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        dt = np.dtype(_CT[a["componentType"]])
        n = _NC[a["type"]]
        wide = v.get("byteStride", 0) or dt.itemsize * n
        off = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        if wide == dt.itemsize * n:
            r = np.frombuffer(B, dt, a["count"] * n, off).reshape(-1, n)
        else:
            raw = np.frombuffer(B, np.uint8, wide * (a["count"] - 1) + dt.itemsize * n, off)
            r = raw[np.arange(a["count"])[:, None] * wide + np.arange(dt.itemsize * n)[None]].copy().view(dt).reshape(-1, n)
        return r.astype(np.float32) / np.iinfo(dt).max if a.get("normalized") else r
    out = []

    def walk(i, M):
        n = j["nodes"][i]
        T = np.eye(4)
        if "matrix" in n:
            T = np.array(n["matrix"], float).reshape(4, 4).T
        else:
            T[:3, :3] = _quat(n.get("rotation", [0, 0, 0, 1])) * np.array(n.get("scale", [1, 1, 1]))[None]
            T[:3, 3] = n.get("translation", [0, 0, 0])
        M = M @ T
        if "mesh" in n:
            for pr in j["meshes"][n["mesh"]]["primitives"]:
                V = acc(pr["attributes"]["POSITION"]).astype(float) @ M[:3, :3].T + M[:3, 3]
                out.append((V, acc(pr["indices"]).reshape(-1, 3).astype(np.int64) if "indices" in pr else np.arange(len(V)).reshape(-1, 3)))
        for c in n.get("children", []):
            walk(c, M)
    for r in j["scenes"][j.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))
    return out


@nb.njit(fastmath=True, cache=True)
def _cover(P, I, C):
    h, w = C.shape
    for k in range(I.shape[0]):
        a = P[I[k, 0]]
        b = P[I[k, 1]]
        c = P[I[k, 2]]
        x0 = max(0, int(np.floor(min(a[0], b[0], c[0]))))
        x1 = min(w - 1, int(np.ceil(max(a[0], b[0], c[0]))))
        y0 = max(0, int(np.floor(min(a[1], b[1], c[1]))))
        y1 = min(h - 1, int(np.ceil(max(a[1], b[1], c[1]))))
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if x1 < x0 or y1 < y0 or abs(d) < 1e-9:
            continue
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px = x + 0.5
                py = y + 0.5
                u = ((px - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (py - a[1])) / d
                v = ((b[0] - a[0]) * (py - a[1]) - (px - a[0]) * (b[1] - a[1])) / d
                if u >= -1e-4 and v >= -1e-4 and u + v <= 1.0001:
                    C[y, x] = 1


def shadow(parts, w, h, cx, cy, mpp):
    """从正侧面看，涂黑。parts = [(顶点, 三角)]；cx、cy 画面正中是模型的哪儿；mpp 一个像素几米。返回盖住多少，0–1"""
    C = np.zeros((h * 3, w * 3), np.uint8)
    for V, I in parts:
        _cover(np.column_stack([w * 1.5 + (V[:, 0] - cx) / mpp * 3, h * 1.5 - (V[:, 1] - cy) / mpp * 3]), I, C)
    return C.reshape(h, 3, w, 3).mean((1, 3)).astype(F)


# ---------------- 字 ----------------

class Brush:
    """毛笔字：马善政楷体（SIL OFL），draw.sh 从 npm 拿。字在这儿就画成图了，字体不进游戏"""

    def __init__(s, woff):
        from fontTools.ttLib import TTFont
        t = TTFont(woff)
        t.flavor = None
        t.save(f"{WORK}/brush.ttf")
        s.face = skia.Typeface.MakeFromFile(f"{WORK}/brush.ttf")

    def path(s, c, size):
        """一个字的笔画，和它占多宽"""
        ft = skia.Font(s.face, size)
        g = ft.unicharToGlyph(ord(c))
        assert g, f"字体里没有「{c}」"
        return ft.getPath(g), ft.getWidths([g])[0]
