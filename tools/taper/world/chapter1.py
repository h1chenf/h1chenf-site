# -*- coding: utf-8 -*-
"""第一章近处的东西：屋子、幌子、箱笼、门洞、寨门、残墙，人走到跟前要看得清的那一层，一件件搭。
大形（地、远山、对岸、塔）在 terrain.py、props.py，这里不管。

坐标照 taper/world/world.gd：x 往右，y 往上，z 朝着看的人，单位米；主路的石板铺在 z -2.6 到 1.6。
颜色写的就是屏幕上看到的数（1 = 纯白），雾在游戏里再加。人身后两米高以内的东西都要在 .23 以上，黑剪影才跳得出来；再暗的只放在檐口以上。"""
import math
import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, Point, Polygon, box as rect
from shapely.ops import unary_union

C = lambda r, g, b: np.array([r, g, b], float)
WALL, SEAM, DOOR, PAPER = C(.234, .248, .266), C(.192, .204, .220), C(.212, .224, .240), C(.292, .308, .327)
WOOD, DARK, TILE, UNDER = C(.158, .168, .186), C(.196, .207, .224), C(.142, .157, .182), C(.075, .082, .094)
STONE, TRUNK, IRON = C(.236, .252, .271), C(.222, .231, .243), C(.105, .112, .126)
WARM = C(.93, .75, .46)
rng = np.random.default_rng(31)
OUT = {}                                          # 组名 → [(三角面 [k,3,3], 颜色 [k,3])]
GROUP = [""]                                      # "" = 照前后自己分；"stair" = 站在上头那条路上也要看得见


def put(tri, col):
    tri = np.asarray(tri, float).reshape(-1, 3, 3)
    OUT.setdefault(GROUP[0], []).append((tri, np.broadcast_to(np.asarray(col, float), (len(tri), 3)).copy()))


def quad(a, b, c, d, col): put([a, b, c, a, c, d], col)


def turn(v, at, roll=0.0, yaw=0.0):
    """绕着 at 这一点，在画面里歪 roll 度，再绕竖轴转 yaw 度。"""
    v = np.asarray(v, float) - at; r, w = math.radians(roll), math.radians(yaw)
    x, y = v[..., 0] * math.cos(r) - v[..., 1] * math.sin(r), v[..., 0] * math.sin(r) + v[..., 1] * math.cos(r)
    return np.stack([x * math.cos(w) + v[..., 2] * math.sin(w), y, -x * math.sin(w) + v[..., 2] * math.cos(w)], -1) + at


def box(x0, x1, y0, y1, z0, z1, c, roll=0.0, yaw=0.0, top=1.32):
    """一个方块。背面和贴地的底看不见，不要。"""
    P = lambda x, y, z: (x, y, z)
    f = [((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), 1.0), ((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), top),
         ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), .80), ((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), .88)]
    if y0 > 2.5: f.append(((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), .55))
    for a, b, d, e, k in f:
        q = np.array([a, b, d, a, d, e], float)
        if roll or yaw: q = turn(q, np.array([(x0 + x1) / 2, y0, (z0 + z1) / 2]), roll, yaw)
        put(q, np.minimum(c * k, 1))


def slab(shape, z1, z0, c, at=(0, 0), roll=0.0, side=True):
    """照正面的轮廓切一块板：前头在 z1，往里厚到 z0。shape 是点或者 shapely 的面，可以有洞。"""
    g = shape if hasattr(shape, "geom_type") else Polygon(shape)
    for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]):
        t = np.array([list(q.exterior.coords)[:3] for q in constrained_delaunay_triangles(p).geoms]); v = np.concatenate([t, np.full(t.shape[:2] + (1,), z1)], 2)
        fix = lambda q: turn(q, np.zeros(3), roll) + np.array([at[0], at[1], 0])
        put(fix(v), c)
        if not side: continue
        for ring in [p.exterior] + list(p.interiors):
            pts = np.array(ring.coords); ccw = ring.is_ccw
            for a, b in zip(pts, pts[1:]):
                e = b - a; L = math.hypot(*e)
                if L < 1e-6: continue
                ny = (-e[0] if ccw else e[0]) / L; nx = (e[1] if ccw else -e[1]) / L
                put(fix(np.array([(a[0], a[1], z1), (b[0], b[1], z1), (b[0], b[1], z0), (a[0], a[1], z1), (b[0], b[1], z0), (a[0], a[1], z0)])), np.minimum(c * (.84 + .04 * nx + .48 * max(ny, 0) - .3 * max(-ny, 0)), 1))


def pole(a, b, r, c, k=4, r1=None):
    """一根杆子。"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; d /= np.linalg.norm(d); s = np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [0, 1.0, 0]); s /= np.linalg.norm(s); t = np.cross(d, s)
    an = np.arange(k) * 2 * math.pi / k + math.pi / k; ring = np.outer(np.cos(an), s) + np.outer(np.sin(an), t); A, B = a + ring * r, b + ring * (r if r1 is None else r1)
    for i in range(k):
        j = (i + 1) % k; n = ring[i] + ring[j]; n /= np.linalg.norm(n)
        if n[2] < -.3: continue
        put([A[i], A[j], B[j], A[i], B[j], B[i]], c * (.86 + .14 * max(n[2], 0) + .3 * max(n[1], 0)))


ellipse = lambda x, y, a, b, k=10: Polygon([(x + a * math.cos(t), y + b * math.sin(t)) for t in np.arange(k) * 2 * math.pi / k])


# ───────── 屋子 ─────────
def planks(x0, x1, y0, y1, z, c, wide=.44):
    """一块块竖着的板，缝是暗的。"""
    n = max(round((x1 - x0) / wide), 1); w = (x1 - x0) / n; quad((x0, y0, z - .02), (x1, y0, z - .02), (x1, y1, z - .02), (x0, y1, z - .02), SEAM)
    for i in range(n): a, b = x0 + w * i + .014, x0 + w * (i + 1) - .014; quad((a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z), c * rng.uniform(.94, 1.06))


def lattice(x0, x1, y0, y1, z, c, nx=3, ny=2, bar=.045, ink=None):
    """糊纸的窗格。"""
    ink = WOOD * 1.15 if ink is None else ink; quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), c); f = .07; z += .02
    g = [rect(x0, y0, x1, y0 + f), rect(x0, y1 - f, x1, y1), rect(x0, y0, x0 + f, y1), rect(x1 - f, y0, x1, y1)]
    g += [rect(x - bar / 2, y0, x + bar / 2, y1) for x in np.linspace(x0, x1, nx + 2)[1:-1]] + [rect(x0, y - bar / 2, x1, y + bar / 2) for y in np.linspace(y0, y1, ny + 2)[1:-1]]
    slab(unary_union(g), z, z - .03, ink, side=False)


def bay(kind, a, b, y, h, z):
    """一开间里填什么：b 门板 d 两扇门 w 窗 s 关死的撑窗 o 敞着的铺面 r 往里退的走廊带栏杆 n 光墙 l 修锁铺那扇窄窗。"""
    t = y + h - .2; m = (a + b) / 2
    if kind == "n": quad((a, y, z), (b, y, z), (b, t, z), (a, t, z), WALL)
    if kind == "b": planks(a, b, y, t, z, WALL)
    if kind in "wsl":
        s, e = (y + .70, t - .08) if kind == "l" else (y + .95, min(y + 2.07, t - .12)); planks(a, b, y, s, z, WALL * .97); planks(a, b, e, t, z, WALL * .97, .9); box(a, b, s - .08, s, z - .02, z + .09, WOOD * 1.25)
        if kind == "w": lattice(a + .12, b - .12, s, e, z + .01, PAPER)
        if kind == "s":
            k = np.array([(a + .1, s, z + .24), (b - .1, s, z + .24), (b - .1, e, z + .04), (a + .1, e, z + .04)]); quad(*k, WALL * 1.05)
            for u in (.22, .74): p, q = k[0] + (k[3] - k[0]) * u, k[1] + (k[2] - k[1]) * u; box(p[0], q[0], p[1] - .05, p[1] + .05, p[2] - .04, p[2] + .05, WOOD * 1.3)
        if kind == "l": lit_window(a, b, m, s, e, z)
    if kind == "d":
        e = min(y + 2.12, t); planks(a, b, e, t, z, WALL * .97, .9); box(a, b, e - .06, e + .06, z - .02, z + .08, WOOD * 1.25)
        for p, q in ((a, m - .012), (m + .012, b)): planks(p, q, y, e - .06, z - .03, DOOR, .3); box(p + .05, q - .05, y + .5, y + .58, z - .03, z, SEAM); box(p + .05, q - .05, y + 1.55, y + 1.63, z - .03, z, SEAM)
        for x in (m - .12, m + .12): slab(ellipse(x, y + 1.06, .06, .075, 6), z + .015, z, IRON * 1.5, side=False)
    if kind == "D":                                # 修锁铺的正门：一排门板，外头横一根闩
        planks(a, b, y, t, z, DOOR, .36); box(a - .02, b + .02, y + 1.12, y + 1.26, z, z + .12, WOOD * 1.2)
    if kind == "o":
        quad((a, y, z - 1.1), (b, y, z - 1.1), (b, t, z - 1.1), (a, t, z - 1.1), DARK); quad((a, y, z - 1.1), (a, y, z), (a, t, z), (a, t, z - 1.1), DARK * .9); quad((b, y, z - 1.1), (b, y, z), (b, t, z), (b, t, z - 1.1), DARK * .95)
        planks(a, b, y, y + .86, z - .1, WALL * .95, .5); box(a, b, y + .86, y + .95, z - .4, z + .12, WOOD * 1.4)
    if kind == "r":
        q = z - .85; quad((a, y, q), (b, y, q), (b, t, q), (a, t, q), WALL * .82); quad((a, y, q), (a, y, z), (a, t, z), (a, t, q), WALL * .66); quad((b, y, q), (b, y, z), (b, t, z), (b, t, q), WALL * .7)
        for u in (.42, .92): box(a, b, y + u - .035, y + u + .035, z - .03, z + .04, WOOD * 1.1)
        for x in np.arange(a + .3, b - .1, .42): box(x - .022, x + .022, y, y + .9, z - .02, z + .02, WOOD * 1.1)


def lit_window(a, b, m, s, e, z, w=.36):
    """修锁铺那扇窄窗：没有窗纸，看得进屋里的灯光；窗板从上头往外撑开半扇。a..b 这一开间，m 窗的正中，s..e 窗台到窗顶。"""
    planks(a, m - w, s, e, z, WALL * .97); planks(m + w, b, s, e, z, WALL * .97); n, k = 6, 12; q = z - .25; g = lambda i, j: (m - w + 2 * w * i / n, s + (e - s) * j / k)
    for i in range(n):
        for j in range(k): (x0, y0), (x1, y1) = g(i, j), g(i + 1, j + 1); far = math.hypot((i + .5) / n - .1, ((j + .5) / k - .25) * 1.3); quad((x0, y0, q), (x1, y0, q), (x1, y1, q), (x0, y1, q), C(1.0, .80, .50) * (.95 - .34 * min(far, 1.1)))
    for x, d in ((m - w, .62), (m + w, .74)): quad((x, s, q), (x, s, z), (x, e, z), (x, e, q), C(.62, .46, .26) * d)                        # 窗洞两边的厚，灯照得到的
    for x in (m - w, m + w): box(x - .045, x + .045, s - .04, e + .06, z - .02, z + .08, WOOD * 1.5)
    top, low = np.array([0, e + .06, z + .10]), np.array([0, e - .42, z + .78]); P = lambda x, u: top + (low - top) * u + [x, 0, 0]                 # 撑开的窗板
    for i in range(3): x0, x1 = m - w - .06 + (2 * w + .12) * i / 3, m - w - .06 + (2 * w + .12) * (i + 1) / 3; quad(P(x0, 0), P(x1, 0), P(x1, 1), P(x0, 1), WOOD * (.80 + .10 * (i % 2)))
    quad(P(m - w - .06, 1), P(m + w + .06, 1), P(m + w + .06, 1) - [0, .05, 0], P(m - w - .06, 1) - [0, .05, 0], C(.40, .31, .20))                 # 窗板底下那条边，灯从里头照亮了
    pole((m + w - .02, s + .02, z + .10), P(m + w - .02, .94) - [0, .04, 0], .016, WOOD * 1.7, 4)


def storey(x0, x1, y, h, zf, zb, bays):
    """一层：两侧的山墙、正面一开间一开间、柱子和上下梁。bays 里头 "d*1.4" 是这一间宽 1.4 份。"""
    quad((x0, y, zb), (x0, y, zf), (x0, y + h, zf), (x0, y + h, zb), WALL * .80); quad((x1, y, zf), (x1, y, zb), (x1, y + h, zb), (x1, y + h, zf), WALL * .86)
    k = [(s[0], float(s[2:]) if len(s) > 1 else 1.0) for s in bays.split()]; tot = sum(v for _, v in k); x = x0; cut = [x0]
    for kind, v in k: w = (x1 - x0) * v / tot; bay(kind, x, x + w, y, h, zf); x += w; cut.append(x)
    for p in cut: box(p - .085, p + .085, y, y + h, zf - .04, zf + .075, WOOD * 1.2)
    box(x0 - .1, x1 + .1, y + h - .2, y + h, zf - .04, zf + .10, WOOD); box(x0 - .06, x1 + .06, y, y + .12, zf - .04, zf + .09, WOOD * 1.25)


PROF = [(0, 1.0), (.33, .52), (.7, .16), (1.0, 0.0)]                     # 从脊到檐：(离脊多远, 多高)，坡面往里凹


def roof(x0, x1, y, zf, zb, rise, over=.9, c=TILE, back=False):
    """脊顺着街的坡顶。檐口两头翘，一垄一垄深浅差一点，有几垄的瓦掉了一截。x0..x1、zf..zb 是墙，y 是檐口多高。"""
    a, b, ze = x0 - over, x1 + over, zf + over; zm = (zf + zb) / 2; n = max(round((b - a) / .82), 4); xs = np.linspace(a, b, n + 1); f = lambda x: .36 * abs((x - (a + b) / 2) / ((b - a) / 2)) ** 3
    P = lambda x, t, h, z=0.0: (x, y + h * rise + f(x) * t * t, zm + (ze - zm) * t + z)
    for i in range(n):
        l, r = xs[i], xs[i + 1]; k = c * rng.uniform(.93, 1.07); cut = 1 - (rng.uniform(.04, .11) if rng.random() < .16 else 0)
        for (t0, h0), (t1, h1) in zip(PROF, PROF[1:]):
            if t1 == 1.0: h1 = h0 + (h1 - h0) * (cut - t0) / (t1 - t0); t1 = cut
            quad(P(l, t1, h1), P(r, t1, h1), P(r, t0, h0), P(l, t0, h0), k)
        e0, e1 = np.array(P(l, t1, h1)), np.array(P(r, t1, h1)); d = np.array([0, -.15, 0]); quad(e0 + d, e1 + d, e1, e0, c * .55); quad(e0 + d, e1 + d, (r, y - .12, zf), (l, y - .12, zf), UNDER)
        if back: quad(P(l, 0, 1), P(r, 0, 1), (r, y, zb - over), (l, y, zb - over), k * .8)
    for s, x, w in ((-1, a, x0), (1, b, x1)):
        side = [P(x, t, h) for t, h in PROF]; low = [(p[0], p[1] - .17, p[2]) for p in side]
        for p, q, u, v in zip(side, side[1:], low, low[1:]): quad(p, q, v, u, c * .7)
        tz = lambda t: zm + (zf - zm) * t                                        # 山墙尖
        for (t0, h0), (t1, h1) in zip(PROF, PROF[1:]): quad((w, y - .1, tz(t1)), (w, y - .1, tz(t0)), (w, y + h0 * rise * .94, tz(t0)), (w, y + h1 * rise * .94, tz(t1)), WALL * .74)
        put([(w, y - .1, zm), (w, y - .1, zb), (w, y + rise * .94, zm)], WALL * .74)
    box(a + .1, b - .1, y + rise, y + rise + .2, zm - .1, zm + .1, c * .8)
    for s, x in ((-1, a + .1), (1, b - .1)): slab([(x, y + rise), (x, y + rise + .2), (x + s * .34, y + rise + .46), (x + s * .26, y + rise + .08)][::s], zm + .1, zm - .1, c * .8)


def gable(x0, x1, y, zf, zb, rise, over=.8, c=TILE):
    """脊朝着街的坡顶，正面看是一个山花。"""
    m = (x0 + x1) / 2; hw = (x1 - x0) / 2; up = [(m + s * (hw + over) * t, y + h * rise + .3 * t ** 6) for s in (-1, 1) for t, h in (PROF[::-1] if s < 0 else PROF[1:])]
    slab([(x0, y - .2)] + [(m + s * hw * t, y - .1 + h * rise * .92) for s in (-1, 1) for t, h in (PROF[::-1] if s < 0 else PROF[1:])] + [(x1, y - .2)], zf, zf - .1, WALL * .95, side=False)
    z1, z0 = zf + over, zb - .3
    for p, q in zip(up, up[1:]):
        for i in range(4): u, v = z1 + (z0 - z1) * i / 4, z1 + (z0 - z1) * (i + 1) / 4; quad((p[0], p[1], u), (q[0], q[1], u), (q[0], q[1], v), (p[0], p[1], v), c * rng.uniform(.9, 1.1))
        quad((p[0], p[1] - .13, z1), (q[0], q[1] - .13, z1), (q[0], q[1] - .13, zf), (p[0], p[1] - .13, zf), UNDER)
    slab(up + [(px, py - .24) for px, py in up[::-1]], z1, z1 - .08, WOOD * .85)
    slab(rect(x0, y - .02, x1, y + .12), zf + .08, zf, WOOD); slab(rect(m - .07, y, m + .07, y + rise * .86), zf + .07, zf, WOOD * 1.1, side=False)


def steps(x, y0, y1, zf, w=1.5):
    """门前几级石头。"""
    n = max(round((y1 - y0) / .22), 1)
    for i in range(n): box(x - w / 2, x + w / 2, y0 - .3, y0 + (y1 - y0) * (n - i) / (n + 1), zf + .1, zf + .1 + .3 * (i + 1), STONE * .98)


def house(x, zf, w, d, h0, low, up="", y=0.0, front=False, door=None, h1=2.55, h2=2.35, jut=.5, rise=None, over=.9):
    """吊脚楼，正面朝街。zf = 正面在哪，h0 = 楼板离街多高，low / up = 下层、上层从左到右每一开间填什么，front = 山花朝街，door = 门前那几级石头在哪。"""
    x0, x1, zb, f = x - w / 2, x + w / 2, zf - d, y + h0
    for i, p in enumerate(np.linspace(x0 + .2, x1 - .2, max(round(w / 2.2) + 1, 3))):
        box(p - .11, p + .11, y - .6, f - .18, zf - .22, zf, WOOD * 1.45); box(p - .1, p + .1, y - .8, f - .18, zb + .1, zb + .3, WOOD * 1.3)
    box(x0 - .2, x1 + .2, f - .2, f, zb - .1, zf + .3, WOOD * 1.3); storey(x0, x1, f, h1, zf, zb, low); t = f + h1
    if door is not None: steps(door, y, f, zf + .2)
    if up:
        for p in np.linspace(x0, x1, len(low.split()) + 1): slab([(0, 0), (0, .5), (.09, .5), (.09, 0)], zf + .1, zf, WOOD, (p - .045, t - .5)); quad((p + .05, t - .5, zf + .1), (p + .05, t, zf + .1), (p + .05, t, zf + jut), (p + .05, t - .06, zf + jut), WOOD * .8); quad((p - .05, t - .5, zf + .1), (p - .05, t, zf + .1), (p - .05, t, zf + jut), (p - .05, t - .06, zf + jut), WOOD * .8)
        x0, x1, zf = x0 - .3, x1 + .3, zf + jut; box(x0 - .15, x1 + .15, t, t + .16, zb, zf + .2, WOOD); storey(x0, x1, t + .16, h2, zf, zb, up); t += .16 + h2
    (gable if front else roof)(x0, x1, t, zf, zb, rise or (d + jut * bool(up)) * .42, over)
    return t


# ───────── 幌子：不识字也看得懂 ─────────
def sign(x, y, z, kind, s=1.0, out=1):
    """墙角挑出一根杆子，底下吊着。x、y 是杆子根上，out = 往哪边挑。"""
    pole((x, y, z), (x + out * 1.5 * s, y + .10, z), .035, WOOD * .9); pole((x, y - .55, z), (x + out * .55, y + .02, z), .025, WOOD * .9); m = x + out * .92 * s
    if kind == "锁":                                 # 老式的横锁：锁身、锁梁，底下吊着钥匙
        g = unary_union([rect(-.40, 0, .28, .34), rect(-.50, -.05, -.34, .60), rect(-.5, .50, .50, .60), rect(.40, .06, .50, .60), rect(.28, .10, .50, .22)]); top = .6; hang = (-.3, .3)
        k = unary_union([rect(-.03, -.95, .03, -.34), rect(.0, -.95, .17, -.88), rect(.0, -.80, .13, -.74), ellipse(0, -.27, .10, .10, 8).difference(ellipse(0, -.27, .05, .05, 6))]); slab(turn_shape(k, s), z + .03, z - .03, IRON, (m, y - .32 - .6 * s))
    if kind == "刀": g = unary_union([Polygon([(-.52, .36), (-.52, -.04), (-.40, -.10), (.20, -.10), (.24, .36)]), rect(.22, .20, .62, .33)]).difference(ellipse(-.40, .24, .05, .05, 6)); top = .36; hang = (-.42, .5)
    if kind == "壶":
        g = unary_union([ellipse(0, 0, .36, .29, 14), rect(-.2, .22, .2, .30), ellipse(0, .35, .06, .06, 6), Polygon([(.26, -.10), (.62, .24), (.56, .30), (.24, .10)]), LineString([(-.30, .14), (-.52, .18), (-.56, -.04), (-.30, -.14)]).buffer(.035, quad_segs=1)]); top = .38; hang = (-.12, .12)
    if kind == "灯": g = unary_union([ellipse(0, 0, .30, .40, 12), rect(-.14, .36, .14, .46), rect(-.14, -.46, .14, -.36), rect(-.02, -.80, .02, -.44)]); top = .46; hang = (-.08, .08)
    base = y - .30 - top * s; slab(turn_shape(g, s), z + .05, z - .05, SIGN, (m, base))
    for h in hang: pole((m + h * s, base + top * s - .02, z), (m + h * s, y + .05, z), .012, WOOD * .9, 3)


SIGN = C(.085, .091, .105)
turn_shape = lambda g, s: __import__("shapely.affinity", fromlist=["scale"]).scale(g, s, s, origin=(0, 0))


def lantern(x, y, z, s=1.0, c=None, ribs=False):
    """没点的灯笼。ribs = 只有骨架，还没糊纸。"""
    c = C(.150, .160, .178) if c is None else c; g = ellipse(0, 0, .26 * s, .34 * s, 12)
    if ribs:
        g = unary_union([g.difference(ellipse(0, 0, .225 * s, .305 * s, 12))] + [ellipse(0, 0, .26 * s * k, .34 * s, 10).difference(ellipse(0, 0, .26 * s * k - .03, .34 * s - .02, 10)) for k in (.45,)] + [rect(-.25 * s, -.015, .25 * s, .015)]); c = WOOD * 1.1
    slab(g, z, z - .06, c, (x, y), side=False); slab(rect(-.11 * s, .32 * s, .11 * s, .40 * s), z + .01, z, WOOD, (x, y), side=False); slab(rect(-.11 * s, -.40 * s, .11 * s, -.32 * s), z + .01, z, WOOD, (x, y), side=False); pole((x, y + .4 * s, z), (x, y + .75 * s, z), .012, WOOD, 3)


def trunk(x, y, z, w, h, d=.6, roll=0.0, c=None):
    """没拆封的箱笼：盖子压出来一圈，两道绳子勒着。x 正中，y 底，z 正面。"""
    c = TRUNK * rng.uniform(.9, 1.08) if c is None else c; box(x - w / 2, x + w / 2, y, y + h * .78, z - d, z, c, roll)
    o = lambda a, b, e, f, k, m: (lambda v: put(turn(v, np.array([x, y, z - d / 2]), roll), m))(np.array([(x + a, y + e, z + k), (x + b, y + e, z + k), (x + b, y + f, z + k), (x + a, y + e, z + k), (x + b, y + f, z + k), (x + a, y + f, z + k)], float))
    q = np.array([[x - w / 2 - .03, x + w / 2 + .03], [y + h * .78, y + h]]); at = np.array([x, y, z - d / 2])
    for f, k in (([(q[0, 0], q[1, 0], z + .03), (q[0, 1], q[1, 0], z + .03), (q[0, 1], q[1, 1], z + .03), (q[0, 0], q[1, 1], z + .03)], .92), ([(q[0, 0], q[1, 1], z + .03), (q[0, 1], q[1, 1], z + .03), (q[0, 1], q[1, 1], z - d), (q[0, 0], q[1, 1], z - d)], 1.28)):
        f = turn(np.array(f), at, roll); quad(*f, c * k)
    for u in (-.28, .28): o(u * w - .02, u * w + .02, 0, h, .036, SEAM * .8)
    o(-w / 2, w / 2, h * .36, h * .36 + .04, .036, SEAM * .8)


def pile(x, y, z, rows):
    """一摞箱笼，从底下往上一排一排：[(往右偏, 宽, 高), ...]。"""
    for row in rows:
        for dx, w, h in row: trunk(x + dx, y, z + rng.uniform(-.08, .08), w, h, .62, rng.uniform(-1.5, 1.5))
        y += min(h for _, _, h in row)


def jar(x, y, z, s=1.0):
    """水缸。"""
    slab([(-.24 * s, 0), (.24 * s, 0), (.36 * s, .32 * s), (.35 * s, .58 * s), (.28 * s, .70 * s), (.31 * s, .76 * s), (-.31 * s, .76 * s), (-.28 * s, .70 * s), (-.35 * s, .58 * s), (-.36 * s, .32 * s)], z, z - .3, STONE * .92, (x, y)); slab([(-.33 * s, .76 * s), (.33 * s, .76 * s), (.26 * s, .82 * s), (-.26 * s, .82 * s)], z + .02, z - .5, WOOD * 1.5, (x, y))


def bench(x, y, z, w=1.1, h=.46, c=None):
    c = WOOD * 1.5 if c is None else c; box(x - w / 2, x + w / 2, y + h - .07, y + h, z - .3, z, c)
    for s in (-1, 1): box(x + s * (w / 2 - .12) - .035, x + s * (w / 2 - .12) + .035, y, y + h - .07, z - .1, z - .03, c * .95)


def masonry(x0, x1, y0, y1, z, c, course=.55, long=1.25, gap=.02):
    """一层层石头。"""
    quad((x0, y0, z - .02), (x1, y0, z - .02), (x1, y1, z - .02), (x0, y1, z - .02), c * .80); n = max(round((y1 - y0) / course), 1); h = (y1 - y0) / n
    for i in range(n):
        x = x0 - (long * .5 if i % 2 else 0)
        while x < x1:
            w = long * rng.uniform(.8, 1.2); a, b = max(x, x0), min(x + w, x1); x += w
            if b - a > .1: quad((a + gap / 2, y0 + h * i + gap / 2, z), (b - gap / 2, y0 + h * i + gap / 2, z), (b - gap / 2, y0 + h * (i + 1) - gap / 2, z), (a + gap / 2, y0 + h * (i + 1) - gap / 2, z), c * rng.uniform(.93, 1.07))


def boulder(x, y, z, s, seed, c=None, squash=1.0):
    """一块石头，棱角朝着看的人。"""
    r = np.random.default_rng(seed); c = STONE * .85 if c is None else c; k = 8; a = np.arange(k) * 2 * math.pi / k + r.uniform(0, 1)
    lo = np.array([(x + math.cos(t) * s * r.uniform(.85, 1.1), y - .4, z + math.sin(t) * s * .7) for t in a]); mi = np.array([(x + math.cos(t) * s * r.uniform(.75, 1.05), y + s * r.uniform(.45, .85) * squash, z + math.sin(t) * s * .62) for t in a])
    hi = np.array([(x + math.cos(t) * s * r.uniform(.25, .5), y + s * r.uniform(1.0, 1.35) * squash, z + math.sin(t) * s * .3) for t in a]); top = hi.mean(0) + [0, .05 * s, 0]
    for i in range(k):
        j = (i + 1) % k
        for q in ((lo[i], lo[j], mi[j], lo[i], mi[j], mi[i]), (mi[i], mi[j], hi[j], mi[i], hi[j], hi[i]), (hi[i], hi[j], top)):
            q = np.array(q, float); n = np.cross(q[1] - q[0], q[2] - q[0]); n /= max(np.linalg.norm(n), 1e-9); n *= 1 if n @ (q.mean(0) - [x, y, z]) > 0 else -1
            if n[2] > -.35: put(q, np.minimum(c * (.80 + .16 * max(n[2], 0) + .42 * max(n[1], 0) - .10 * n[0]), 1))


def reeds(x, y, z, n, h=1.2, seed=0):
    """一丛野苇：细秆往一边倒。"""
    r = np.random.default_rng(seed)
    for _ in range(n):
        a = x + r.normal(0, .42); t = h * r.uniform(.6, 1.1); b = r.uniform(.12, .5) * t * .6; c = WALL * r.uniform(.78, .95); zz = z + r.uniform(-.3, .3)
        p = [(a, y - .1), (a + b * .3, y + t * .62), (a + b, y + t)]
        for (x0, y0), (x1, y1), w0, w1 in ((*p[:2], .022, .017), (*p[1:], .017, .004)): quad((x0 - w0, y0, zz), (x0 + w0, y0, zz), (x1 + w1, y1, zz), (x1 - w1, y1, zz), c)


# ───────── 一段一段搭 ─────────
def gate_out():
    """出城门洞：路一直通进城楼底下的门洞，走到头两扇大门关死了，门缝里透着外头的雾。真结局雨停了才推得开。"""
    a, b, h = -47.0, -33.2, 4.1; masonry(a, b, 0, h, -2.72, STONE, .52); masonry(a, b, h, 8.0, 1.56, C(.120, .129, .143), .62, 1.5)                      # 门洞里头的墙、门洞顶上切开的墙身
    quad((a, h, 1.56), (b, h, 1.56), (b, h, -2.72), (a, h, -2.72), UNDER); quad((b, h, 1.56), (b, h, -7), (b, 8, -7), (b, 8, 1.56), C(.105, .113, .126)); quad((b, -.3, -2.72), (b, -.3, -7), (b, h, -7), (b, h, -2.72), STONE * .84)
    for y in (2.3, 4.1, 8.0): box(a, b + .16, y - .1, y + .1, -7.1, -2.68 if y < 4 else 1.58, C(.165, .176, .193))                                # 压出来的石线
    roof(a, b - .4, 10.4, 1.0, -7.4, 2.4, 1.5); storey(a, b - .4, 8.1, 2.3, .6, -7.0, "s w s s w s")
    d = -38.6; box(d - .3, d, 0, h, -2.72, 1.56, WOOD)                                                                                              # 两扇门，看见的是朝里这面
    for z0, z1 in ((-2.7, -.62), (-.54, 1.56)):
        n = 5; w = (z1 - z0) / n
        for i in range(n): p, q = z0 + w * i + .02, z0 + w * (i + 1) - .02; quad((d + .02, .05, q), (d + .02, .05, p), (d + .02, h, p), (d + .02, h, q), DOOR * rng.uniform(.92, 1.06))
        for y in (.8, 3.2): box(d + .02, d + .09, y - .09, y + .09, z0 + .05, z1 - .05, WOOD * 1.25)
        for y in (.8, 3.2):
            for z in np.linspace(z0 + .25, z1 - .25, 5): box(d + .09, d + .14, y - .035, y + .035, z - .035, z + .035, IRON * 2)
    quad((d + .025, .0, -.54), (d + .025, .0, -.62), (d + .025, h, -.62), (d + .025, h, -.54), C(.60, .65, .70)); quad((d + .025, 0, 1.56), (d + .025, 0, -2.7), (d + .025, .05, -2.7), (d + .025, .05, 1.56), C(.52, .57, .62))
    box(d + .1, d + .34, 1.62, 1.92, -2.5, 1.4, WOOD * 1.35)                                                                                       # 顶门杠
    for z in (-2.3, .1, 1.1): box(d, d + .4, 1.45, 1.64, z - .1, z + .1, IRON * 1.8)
    for k, x in enumerate((-36.9, -34.6)): slab([(0, 0), (.09, 0), (.09, .5), (.36, .62), (.36, .72), (0, .60)], -2.5, -2.7, IRON * 1.6, (x, 2.55)); lantern(x + .32, 2.72, -2.48, .8)                     # 墙上两盏没点的灯
    # 枯井压着石磨，只能从底下顶开
    x, z = -29.6, -3.6; slab([(-.95, 0), (.95, 0), (.86, .74), (-.86, .74)], z + .5, z - .8, STONE * .95, (x, 0)); slab([(-.98, .70), (.98, .70), (.98, .84), (-.98, .84)], z + .56, z - .85, STONE * .84, (x, 0))
    slab(Polygon([(-.72, .84), (.72, .84), (.72, 1.10), (-.72, 1.10)]), z + .36, z - .7, STONE * 1.02, (x, 0), -3); slab(rect(-.16, 1.10, .16, 1.22), z + .1, z - .2, WOOD * 1.5, (x, 0), -3); pole((x + .5, 1.02, z + .3), (x + 1.35, 1.32, z + .5), .05, WOOD * 1.5)
    house(-23.4, -7.2, 7.0, 5, 1.0, "s d b", door=-23.4); house(-13.2, -10.5, 6.6, 5, 1.0, "b s s", "s r s"); house(-5.6, -5.4, 5.6, 4.6, .8, "b d s", front=True, door=-5.6); jar(-9.4, 0, -4.9); jar(-1.9, 0, -4.4, .9)


def lock_shop():
    """修锁铺：正门是一排门板加一根闩，他只走右边那扇窄窗，翻出来就落在街上。整个村子背水这面只有它亮着。屋里那间在 shop.py，窗在哪、多高，两边要对上。"""
    house(6.4, -3.3, 8.8, 5.6, .5, "n*.8 D*1.9 n*.5 l*.6", "s n*.55 s n*.55 s", door=5.6); sign(11.0, 3.42, -2.2, "锁", 1.15); jar(12.3, 0, -3.5); bench(1.5, 0, -2.75, 1.0)
    trunk(10.1, 0, -2.85, .95, .62, .5, 0); x, k = 10.1, C(.52, .42, .28)                                                                               # 窗下垫脚的箱子；窗里漏出来的光落在街上
    for i in range(12): u, v = i / 12, (i + 1) / 12; z0, z1 = -2.6 + 3.4 * u, -2.6 + 3.4 * v; quad((x - .42 - .40 * v, .006, z1), (x + .42 + .6 * v, .006, z1), (x + .42 + .6 * u, .006, z0), (x - .42 - .40 * u, .006, z0), k + (C(.245, .262, .280) - k) * u ** .8)


def lodgers():
    """寄居巷：外头来等人的都住这儿，门口堆着没拆封的箱笼。"""
    house(18.2, -5.0, 7.4, 4.6, .8, "s d b", "r*1.4 s s", door=18.2); pile(15.6, 0, -4.3, [[(-.5, .9, .62), (.45, .8, .62)], [(-.1, .95, .5)]]); pile(20.9, 0, -4.2, [[(0, 1.1, .7), (1.0, .7, .7)], [(.1, .8, .5), (.9, .66, .45)], [(.35, .75, .4)]])
    house(28.9, -5.4, 6.4, 4.8, .8, "s d s", front=True, door=28.9); pile(26.2, 0, -4.4, [[(0, .95, .58)], [(.05, .8, .46)]]); pile(31.6, 0, -4.5, [[(-.4, .9, .66), (.5, .85, .66)], [(.0, 1.05, .5)]]); trunk(33.3, 0, -4.2, .9, .55, .6, 0)
    house(44.9, -4.9, 6.6, 4.6, .8, "b d s", "s s r*1.4", door=44.9); pile(47.4, 0, -4.1, [[(0, 1.0, .66)], [(-.1, .85, .5)], [(.05, .7, .42)]]); jar(42.6, 0, -4.2, .9)
    for i, x in enumerate((22.9, 24.6)): pole((x, 0, -4.9), (x, 3.0, -4.9), .045, WOOD * 1.3)                                                       # 晾衣杆，衣裳收了，剩一件蓑衣
    pole((22.7, 2.92, -4.9), (24.9, 2.98, -4.9), .03, WOOD * 1.3); slab([(-.14, 0), (.14, 0), (.30, -.22), (.62, -.80), (.46, -1.20), (.18, -1.06), (0, -1.28), (-.2, -1.08), (-.48, -1.22), (-.60, -.76), (-.30, -.22)], -4.85, -4.92, WALL * .86, (23.7, 2.94))
    x, z = 41.0, -3.5; slab([(-.9, 0), (.9, 0), (.82, .8), (-.82, .8)], z + .5, z - .7, STONE * .9, (x, 0)); slab([(-1.0, .8), (1.0, .8), (1.0, .92), (-1.0, .92)], z + .6, z - .8, WOOD * 1.45, (x, 0), 2)               # 废梯井，盖着板子，沉坊那头才顶得开
    box(x - .5, x + .1, .93, 1.24, z - .2, z + .25, STONE * .95, 6)


def shops():
    """村街：磨刀匠、茶嫂、灯笼匠。都上了板，人没了声。"""
    y = 1.34
    house(57.9, -5.2, 6.6, 4.8, .55, "o*1.5 b", y=y, door=60.0); sign(61.0, y + 2.95, -4.6, "刀", 1.25); x = 54.0                                         # 磨刀匠：门口一架石轮
    slab(ellipse(0, .62, .46, .46, 14).difference(ellipse(0, .62, .07, .07, 6)), -3.7, -3.86, STONE * 1.02, (x, y)); bench(x + .1, y, -3.55, 1.5, .5); slab([(-.62, 0), (-.5, 0), (-.05, .66), (-.13, .70)], -3.6, -3.68, WOOD * 1.5, (x, y)); slab([(.62, 0), (.5, 0), (.05, .66), (.13, .70)], -3.6, -3.68, WOOD * 1.5, (x, y)); pole((x, y + .62, -3.6), (x + .55, y + .62, -3.5), .03, WOOD * 1.5)
    house(69.3, -5.0, 7.6, 4.8, .5, "w o*1.4 d", "w r*1.6 w", y=y, door=71.8); sign(73.5, y + 2.95, -4.1, "壶", 1.45); x = 64.4                              # 茶嫂：灶、大壶、一张桌
    slab([(-.5, 0), (.5, 0), (.42, .62), (-.42, .62)], -3.6, -4.3, STONE * .92, (x, y)); slab(rect(-.17, .1, .17, .40), -3.58, -3.6, IRON * 2.0, (x, y), side=False)
    slab(unary_union([ellipse(0, .92, .40, .32, 14), rect(-.2, 1.18, .2, 1.26), ellipse(0, 1.31, .06, .06, 6), Polygon([(.30, .84), (.66, 1.20), (.60, 1.27), (.26, 1.06)]), LineString([(-.26, 1.10), (-.18, 1.50), (.18, 1.50), (.26, 1.10)]).buffer(.03, quad_segs=1)]), -3.75, -3.95, IRON * 2.0, (x, y))
    box(65.7, 67.3, y + .70, y + .77, -4.1, -3.4, WOOD * 1.55); [box(a, a + .07, y, y + .70, -3.6, -3.53, WOOD * 1.5) for a in (65.8, 67.13)]; bench(66.5, y, -3.1, 1.2, .42); slab(ellipse(66.1, y + .82, .08, .05, 6), -3.6, -3.7, PAPER * .9, side=False); slab(ellipse(66.8, y + .82, .08, .05, 6), -3.6, -3.7, PAPER * .9, side=False)
    house(81.9, -5.5, 6.2, 4.8, .55, "w o*1.5 b", y=y + .99, door=84.0); sign(78.9, y + 3.95, -4.9, "灯", 1.2, -1)                                      # 灯笼匠：檐下一溜没点的，地上几个骨架
    for i, (dx, s) in enumerate(((-2.3, .9), (-1.45, 1.1), (-.6, .8), (.35, 1.15), (1.3, .85), (2.2, 1.0))): lantern(81.9 + dx, y + 3.42 - .12 * (i % 2), -4.65, s)
    for dx, s in ((-2.9, 1.25), (-2.1, 1.0)): lantern(81.6 + dx, y + .99 + .42 * s, -4.1, s, ribs=True)


def palisade():
    """寨门：一座窄门楼骑在路上，走出去才看清塔。两扇门敞着，靠在外头；往里一道削尖的木桩，把村子和崖隔开。"""
    y = 2.33; a, b, m = 86.7, 90.1, 88.4; planks(a, b, y, y + 3.4, -2.85, WALL, .4); up = [(m + s * 2.95 * t, y + 3.75 + h * 1.95 + .42 * t ** 5) for s in (-1, 1) for t, h in (PROF[::-1] if s < 0 else PROF[1:])]
    for x in (a, b): box(x - .17, x + .17, y - .6, y + 4.0, -2.95, -2.60, WOOD * 1.15); box(x - .3, x + .3, y - .3, y + .28, -3.0, -2.5, STONE * .9)
    for h in (1.05, 2.95): box(a, b, y + h - .1, y + h + .1, -2.86, -2.72, WOOD * 1.35)
    for x in (a, b): box(x - .13, x + .13, y + 3.62, y + 3.86, -3.0, 1.56, WOOD * .8)
    box(a - .5, b + .5, y + 3.40, y + 3.62, -2.9, -2.62, WOOD); slab(up + [(px, py - .27) for px, py in up[::-1]], 1.56, -3.7, C(.082, .089, .102)); slab([(a, y + 3.62), (b, y + 3.62), (b, y + 3.86), (a, y + 3.86)], 1.56, 1.40, WOOD * .8); slab(rect(m - .1, y + 3.8, m + .1, y + 5.4), 1.4, 1.3, WOOD * .8)
    for x0, x1, z in ((90.45, 92.2, -2.62),): planks(x0, x1, y + .08, y + 3.1, z, DOOR * 1.12, .35); [box(x0, x1, y + h - .08, y + h + .08, z, z + .07, WOOD * 1.6) for h in (.6, 2.5)]; slab(LineString([(x0 + .1, y + .7), (x1 - .1, y + 2.4)]).buffer(.07, cap_style=2), z + .06, z, WOOD * 1.6, side=False)
    lantern(m, y + 2.98, -1.2, .95)
    for i in range(15): z = -3.3 - i * .42; x = m + .3 + rng.uniform(-.06, .06); t = y + rng.uniform(2.3, 3.0); pole((x, y - .8, z), (x, t, z), .19, WOOD * 1.25, 6); pole((x, t, z), (x, t + .36, z), .19, WOOD * 1.25, 6, .01)


def cliff_foot():
    """崖脚：塌掉的一户，剩三截墙。落壁影贴在第一截上，站在 x = 136.75：窗洞右边 135.9 到 137.5 是一整块实墙，两米六高，上头不贴石头，脚边不摆东西，别动。去沉坊的之字石阶口拦着，下路还没通。"""
    y = -.87; z = -3.35; J = lambda p, q, tops, foot=0.0: [(p, foot)] + [v for i, t in enumerate(tops) for v in ((p + (q - p) * i / len(tops), t), (p + (q - p) * (i + 1) / len(tops), t))] + [(q, foot)]
    wall = lambda pts, holes=(), zz=z: slab(Polygon(pts, holes), zz, zz - .5, STONE, (0, y))
    wall(J(133.9, 137.5, [1.1, 2.0, 2.9, 3.35, 3.2, 3.1, 3.3, 3.0, 2.6]), [[(134.75, 1.2), (135.7, 1.2), (135.7, 2.25), (134.75, 2.25)]]); wall(J(138.6, 141.0, [.5, 1.3, 1.75, 2.2, 1.6, .8])); wall(J(141.9, 144.0, [2.1, 3.3, 3.9, 4.05, 3.6]))
    for x0, x1, h in ((134.0, 134.55, .95), (134.3, 135.6, .5), (142.3, 143.2, 2.5), (142.8, 143.8, 1.1), (139.4, 140.4, .9)): slab(rect(x0, y + h, x1, y + h + .30), z + .015, z, STONE * rng.uniform(.88, 1.12), side=False)                   # 露出来的石头
    slab(rect(134.6, y + 2.25, 135.85, y + 2.43), z + .08, z - .5, WOOD * 1.5); slab(rect(134.65, y + 1.08, 135.8, y + 1.2), z + .1, z - .5, STONE * .9)
    pole((140.9, y, z + .5), (142.7, y + 3.0, z + .2), .11, WOOD * 1.45, 5); pole((137.9, y + .1, z + .6), (140.0, y + .22, z + .8), .10, WOOD * 1.45, 5)                                                                                                  # 掉下来的梁
    for k, (x, s) in enumerate(((138.1, .38), (141.4, .32), (144.6, .5), (133.2, .42), (139.9, .24))): boulder(x, y, z + .5, s, 500 + k)
    for s in (-1, 1): box(126.6 + s * 1.15 - .08, 126.6 + s * 1.15 + .08, y - .3, y + 1.25, -3.05, -2.9, WOOD * 1.5)                                                                                                                                        # 拦路的横木
    for h, r in ((.42, 4), (.86, -5)): box(125.1, 128.1, y + h, y + h + .14, -2.9, -2.82, WOOD * 1.6, r)
    for k, (x, s) in enumerate(((124.7, .7), (128.7, .85), (127.3, .5))): boulder(x, y, -3.8, s, 520 + k)
    for k, (x, n) in enumerate(((121.6, 12), (123.4, 9), (130.8, 14), (132.0, 9), (148.6, 14), (150.2, 10))): reeds(x, y, -3.3, n, 1.15, 40 + k)


def pavilion():
    """残亭两头：右头的路给塌下来的石头埋了，再往上是空寨坡，以后从这儿接着走。"""
    y = -.87
    for k, (x, h, z, s) in enumerate(((187.5, 0, .1, 1.45), (187.9, 1.5, .0, 1.3), (188.5, 2.9, -.3, 1.25), (188.6, 0, .7, 1.3), (190.0, 0, -1.6, 1.9), (189.4, 1.5, -1.2, 1.25), (191.5, 1.2, .1, 1.9), (190.9, 2.8, -1.6, 1.35), (192.7, 2.7, -.6, 1.9), (193.9, 0, -.4, 2.5), (193.4, 4.2, -1.4, 1.5), (195.5, 3.4, -.6, 2.4), (196.5, 0, -.8, 3.0), (188.9, 0, -3.4, 1.3), (187.2, 0, -3.2, .7), (195.2, 5.6, -1.4, 1.5))): boulder(x, y + h, z, s, 700 + k, STONE * (.60 if z > -.9 else .72))
    for k, (x, n) in enumerate(((153.6, 12), (155.4, 9), (159.9, 10), (183.4, 12), (185.2, 9))): reeds(x, y, -3.5, n, 1.2, 60 + k)


def upper():
    """晒坪、风雨廊桥两头：左边是一户人家横出来的院墙，右边桥头的门关着；梁下挂满名签，正中一张记事先生的桌子。"""
    y, z = 6.0, -25.0; f = z + 1.56; house(11.6, z + .3, 8.0, 5.6, .1, "w b d s", "s r s", y=y - .1, jut=.35)                                                                    # 晒坪左头那户
    d = 16.0; box(d - .3, d, y - .1, y + 3.3, z - 2.2, f, WALL * .62); box(d - .42, d + .12, y + 3.3, y + 3.44, z - 2.35, f + .02, C(.082, .089, .102)); n = 8; w = 3.7 / n                # 它的院墙，正好横在路上，一扇小门闩着
    for i in range(n): p, q = z - 2.17 + w * i + .015, z - 2.17 + w * (i + 1) - .015; quad((d + .01, y, q), (d + .01, y, p), (d + .01, y + 3.3, p), (d + .01, y + 3.3, q), WALL * rng.uniform(.80, .90))
    for h in (.9, 2.4): box(d + .01, d + .08, y + h - .07, y + h + .07, z - 2.15, f - .05, WOOD * 1.4)
    for x in (17.0, 17.9): jar(x, y, z - 1.7, .85)
    for i in range(4): box(41.2 + .1 * i, 42.6 - .1 * i, y + .22 * i, y + .22 * i + .2, z - 2.4, z - 1.6, DOOR, rng.uniform(-1, 1))                                               # 晒布用的一摞木盆
    y = 7.2; a, b = 45.4, 89.4
    for zz, seed in ((z - 1.72, 1), (z - .9, 2)):
        for x in np.arange(a + 1.4, b - 1.2, .62):
            if rng.random() < .24: continue
            h = rng.uniform(.26, .40); w = .055; t = y + 2.52; r = rng.uniform(-5, 5); put(turn(np.array([(x - w, t - .12 - h, zz), (x + w, t - .12 - h, zz), (x + w, t - .12, zz), (x - w, t - .12 - h, zz), (x + w, t - .12, zz), (x - w, t - .12, zz)]), np.array([x, t, zz]), r), PAPER * rng.uniform(.82, 1.02))
    x = 64.2; box(x - .75, x + .75, y + .66, y + .73, z - 1.75, z - 1.1, WOOD * 1.7); [box(q, q + .07, y, y + .66, z - 1.2, z - 1.13, WOOD * 1.6) for q in (x - .7, x + .63)]; bench(x + .1, y, z - 1.8, .8, .42)
    for i, w in enumerate((.42, .38, .40)): box(x - .55 + .02 * i, x - .55 + w, y + .73 + .06 * i, y + .785 + .06 * i, z - 1.5, z - 1.2, PAPER * (.9 - .06 * i))
    slab([(-.07, 0), (.07, 0), (.06, .16), (-.06, .16)], z - 1.2, z - 1.3, STONE, (x + .42, y + .73)); [pole((x + .42 + q * .2, y + .87, z - 1.25), (x + .42 + q, y + 1.14, z - 1.25), .008, WOOD * 1.4, 3) for q in (-.07, .02, .08)]
    d = b - .15; box(d, d + .3, y, y + 2.75, z - 2.0, f, WOOD); n = 7; w = 3.5 / n                                                                                               # 桥头关着的门
    for i in range(n): p, q = z - 1.96 + w * i + .015, z - 1.96 + w * (i + 1) - .015; quad((d - .02, y + .04, p), (d - .02, y + .04, q), (d - .02, y + 2.7, q), (d - .02, y + 2.7, p), DOOR * rng.uniform(.9, 1.06))
    box(d - .16, d - .02, y + 1.1, y + 1.3, z - 1.9, f - .1, WOOD * 1.5)


def stairs():
    """两处石阶：从街上往里，上到晒坪、廊桥。站在上头也看得见它往下走。"""
    GROUP[0] = "stair"
    for x, y0, y1, zt in ((36.9, 0.0, 6.0, -20.6), (75.9, 1.34, 7.2, -21.4)):
        z0, w, n = -4.6, 1.15, 34; run = (z0 - zt) / n; rise = (y1 - y0) / n; box(x - w - .1, x + w + .1, y0 - .4, y0 + .012, z0, -2.5, STONE * .94)
        for i in range(n):                                                                                                                                                     # 紧挨着台沿的三级背着光，最暗，再往下一级一级亮回去，到第九级是原样：“下石阶”那句写在这一截上（ui/teach.gd），底下得是黑的
            a = z0 - run * i; t = y0 + rise * (i + 1); k = rng.uniform(.95, 1.05); u = float(np.interp(n - 1 - i, (2, 8), (0, 1)))
            quad((x - w, t - rise, a), (x + w, t - rise, a), (x + w, t, a), (x - w, t, a), STONE * (.44 + (.78 - .44) * u) * k); quad((x - w, t, a), (x + w, t, a), (x + w, t, a - run), (x - w, t, a - run), STONE * (.54 + (1.24 - .54) * u) * k)
        for s in (-1, 1):                                                                                                                                                      # 两边的垂带
            p, q = x + s * w, x + s * (w + .26); lo, hi = min(p, q), max(p, q); A, B = (y0 + .16, z0 + .1), (y1 + .12, zt); quad((lo, A[0], A[1]), (hi, A[0], A[1]), (hi, B[0], B[1]), (lo, B[0], B[1]), STONE * 1.12)
            for e, k in ((lo, .80), (hi, .88)): quad((e, A[0] - 1.4, A[1]), (e, A[0], A[1]), (e, B[0], B[1]), (e, B[0] - 1.4, B[1]), STONE * k)
            quad((lo, y0 - .3, A[1]), (hi, y0 - .3, A[1]), (hi, A[0], A[1]), (lo, A[0], A[1]), STONE * .95); m = (lo + hi) / 2; box(m - .15, m + .15, y0, y0 + .95, z0 + .1, z0 + .4, STONE * .95); slab(ellipse(m, y0 + 1.06, .17, .15, 8), z0 + .36, z0 + .14, STONE)
            box(m - .07, m + .07, y1 - .2, y1 + .92, -23.5, -23.36, WOOD * 1.5); box(m - .07, m + .07, y1 - .2, y1 + .92, zt - .1, zt + .04, WOOD * 1.4); pole((m, y1 + .80, -23.42), (m, y1 + .80, zt), .03, WOOD * 1.5)     # 上头那一截的扶手
        box(x - w - .28, x + w + .28, y1 - .2, y1 + .004, -23.45, zt, WOOD * 1.5)
        for z in (zt + .2, -23.2): [pole((x + s * (w + .1), y1 - .2, z), (x + s * (w + .1), y1 - 6.4, z), .10, WOOD * 1.3) for s in (-1, 1)]
    GROUP[0] = ""


def build():
    """→ {组名: (三角面 [k,3,3], 颜色 [k,3])}"""
    gate_out(); lock_shop(); lodgers(); shops(); palisade(); cliff_foot(); pavilion(); upper(); stairs()
    return {g: tuple(np.concatenate(v) for v in zip(*o)) for g, o in OUT.items()}


if __name__ == "__main__":
    for g, (t, c) in build().items(): print(g or "照前后分", len(t), "个面", t.reshape(-1, 3).min(0).round(1), t.reshape(-1, 3).max(0).round(1))
