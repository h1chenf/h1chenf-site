# -*- coding: utf-8 -*-
"""把真实地形转成第一章这条直路的坐标，烤好颜色，切成块，写成一个文件给 Godot 那头存成网格。

坐标：x = 离修锁铺左墙多少米，y = 高（村街 = 0），z = 朝着看的人（负的在人身后）。
第一章从头到尾站在 x -36..188 这条线上看，看不见的面不要。"""
import math, struct, sys
import numpy as np
import rooms3d as W, terrain as T, props as Pp, chapter1 as Near

OX, ON = W._o; U = np.array(W._u); WW = np.array(W._w); VIL = W.VIL
def frame(p):
    r = np.stack([p[:, 0] - OX, p[:, 2] - ON], 1)
    return np.stack([r @ U, p[:, 1] - VIL, -(r @ WW)], 1)

FRONT = 1.6                     # 主角这条路，剖面切在人前面多远
UP_Z = -25.0                    # 晒坪、廊桥那条路在后头多远
TOWER = (140.04, -16.0, -374.09)   # 塔脚在地图上的真位置
STAND = (215.0, 2.0, -700.0)       # 第一章里画在这儿：照真位置近得像堵墙，看不出是根针。往后的关一间比一间近，走到跟前才是真的
CUTS = [FRONT, UP_Z + FRONT]

def clip(tri, c, keep):
    """沿 z = c 切。tri [k,3,6]：位置、法线。keep = -1 留后面的，+1 留前面的。"""
    d = (tri[:, :, 2] - c) * keep
    n = (d >= 0).sum(1); out = [tri[n == 3]]
    for cnt in (1, 2):
        t, e = tri[n == cnt], d[n == cnt]
        if not len(t): continue
        lone = (e >= 0) if cnt == 1 else (e < 0); i = lone.argmax(1); k = np.arange(len(t))
        a, b, q = t[k, i], t[k, (i + 1) % 3], t[k, (i + 2) % 3]; ea, eb, eq = e[k, i], e[k, (i + 1) % 3], e[k, (i + 2) % 3]
        ab = a + (b - a) * (ea / (ea - eb))[:, None]; aq = a + (q - a) * (ea / (ea - eq))[:, None]
        if cnt == 1: out.append(np.stack([a, ab, aq], 1))
        else: out += [np.stack([ab, b, q], 1), np.stack([ab, q, aq], 1)]
    return np.concatenate(out)


# ───────── 烤颜色：和网页里那套一样，只是不带雾；雾在游戏里现算 ─────────
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_g = np.random.default_rng(9).uniform(0, 1, (256, 256))
def vn(a, b):
    i, j = np.floor(a).astype(int), np.floor(b).astype(int); f, g = a - i, b - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
    q = lambda u, v: _g[u & 255, v & 255]
    return (q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - g) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * g
A = lambda *v: np.array(v, float)
mix = lambda a, b, t: a + (b - a) * t[:, None]

def land_colour(p, up):
    c = mix(A(.040, .047, .055), A(.150, .172, .182), sm(.80, .995, up))
    return c * (.86 + .28 * vn(p[:, 0] * .35, p[:, 2] * .35))[:, None]

def eye_for(c):
    """大概从哪儿看它：只用来分得清看见的是顶面还是底面。"""
    up = (c[:, 2] < UP_Z + FRONT) & (c[:, 1] > 3.0) & (c[:, 2] > -60)
    return np.stack([np.clip(c[:, 0], -27, 179), np.where(up, 11.0, 4.0), np.where(up, 5.0, 30.0)], 1)

def stuff_colour(tri, k, pl):
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    c = tri.mean(1); d = c - eye_for(c); flip = (n * d).sum(1) > 0; n[flip] *= -1
    up = np.clip(n[:, 1], 0, 1); lit = (.72 + up * up)[:, None]
    o = A(.038, .044, .052) * lit
    def put(code, v): s = k == code; o[s] = (v[s] if v.ndim == 2 else v)
    put(1, A(.046, .050, .057) * lit); put(2, A(.034, .041, .050) * (.7 + 1.5 * up)[:, None]); put(5, A(.090, .112, .140))
    put(6, A(.052, .055, .058) * ((.62 + 1.7 * up) * (.85 + .3 * vn(c[:, 0] * .6 + c[:, 2] * .4, c[:, 1] * .6 + c[:, 2] * .4)))[:, None])
    up_there = (pl == Pp.IDS["V6"]) | (pl == Pp.IDS["V5"]) & (c[:, 1] > 5.0)                       # 晒坪、廊桥人要走过去，身后的东西得比人亮
    for code, v in ((0, A(.150, .162, .178) * lit), (1, A(.165, .176, .194) * lit), (2, A(.092, .101, .116) * (.75 + 1.1 * up)[:, None]), (5, A(.206, .230, .264))):
        s = up_there & (k == code); o[s] = v[s] if v.ndim == 2 else v
    near = (np.abs(c[:, 2]) < 9) & (k == 0) & (c[:, 0] > 114); o[near] = (A(.170, .183, .198) * lit)[near]                    # 崖脚、残亭路边的石头
    put(7, A(.230, .250, .262)); put(9, A(.022, .022, .022)); put(10, A(.020, .024, .030)); put(4, A(1.0, .80, .48))
    return o


# ───────── 看得见的才要：把第一章里镜头能站的地方全走一遍，框外头的扔掉 ─────────
def seen(tri, asp=2.4, view=14.0):
    lo, hi = tri.min(1), tri.max(1); dist = view * .5 / math.tan(math.radians(10)); ok = np.zeros(len(tri), bool); t = math.tan(math.radians(10))
    # 崖边路见塔那一下：镜头不动，框往上放大。数照 camera/follow_cam.gd 的 VISTA，房间的 vista
    lw, hg = math.tan(math.radians(9) + .055), math.tan(math.radians(43.6) - .055); far = dist - lo[:, 2]; side = far * (lw + hg) * asp * .5; y = 2.33 + view * .2 + .055 * dist
    ok |= (hi[:, 0] > 97 - side) & (lo[:, 0] < 120 + side) & (lo[:, 1] < y + far * hg) & (hi[:, 1] > y - far * lw) & (lo[:, 2] < FRONT)
    for x0, x1, y0, y1, z in ((-36, 188, -1, 2.4, 0.0), (12, 92, 5.9, 7.3, UP_Z)):
        far = z + dist - lo[:, 2]                               # 最远的一角离镜头多远
        side = far * t * asp; mid = (y1 + view * .2 + .055 * dist, y0 + view * .2 + .055 * dist)
        ok |= (hi[:, 0] > x0 - side + dist * t * asp * .5) & (lo[:, 0] < x1 + side - dist * t * asp * .5) & (lo[:, 1] < mid[0] + far * math.tan(math.radians(10) - .055)) & (hi[:, 1] > mid[1] - far * math.tan(math.radians(10) + .055)) & (lo[:, 2] < z + FRONT)
    return ok


# ───────── 地 ─────────
def road_y(x):
    """主角这条路多高（村街 = 0）。"""
    pts = []
    for i in ("V1", "V2", "V3", "V4", "V7", "K1", "K2"):
        r = W.R[i]; d0 = float(np.dot((r.x - OX, r.n - ON), U)); pts += [(d0 + a, b - VIL) for a, b in r.floor]
    a, b = zip(*pts); return np.interp(x, a, b)

def under(t):
    """屋子、台子底下的地有多背光，0 到 1，一格地一个数。t [k,3,3] 是没转过的坐标。照这个把地压暗，东西看着才是落在地上的。"""
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(n, axis=1); s = (abs(n[:, 1]) > .5 * a) & (a > .2) & (a < 120); t, a = t[s], a[s]
    r = np.random.default_rng(3); i = np.repeat(np.arange(len(t)), np.ceil(a * 1.5).astype(int)); u = r.random((len(i), 2)); f = u.sum(1) > 1; u[f] = 1 - u[f]
    p = t[i, 0] + (t[i, 1] - t[i, 0]) * u[:, :1] + (t[i, 2] - t[i, 0]) * u[:, 1:]; x, z = np.rint((p[:, 0] - T.X0) / T.STEP).astype(int), np.rint((p[:, 2] - T.N0) / T.STEP).astype(int)
    ok = (x >= 0) & (x < T.NX) & (z >= 0) & (z < T.NN); x, z, y = x[ok], z[ok], p[ok, 1]; over = y - T.H[z, x]; o = np.zeros(T.H.shape); np.maximum.at(o, (z, x), np.where(over > -.3, np.exp(-np.maximum(over - 1.0, 0) / 3.0), 0))
    return T.ndi.gaussian_filter(o, .6)

def land(dim):
    H = T.H - VIL; P = np.stack([T.XX.ravel(), T.H.ravel(), T.NNN.ravel()], 1); P = frame(P); h = P[:, 1].copy()
    near = (P[:, 2] > -3.6) & (P[:, 2] < 4.0) & (P[:, 0] > -48) & (P[:, 0] < 200)
    low = np.min([road_y(P[:, 0] + e) for e in np.linspace(-2.2, 2.2, 9)], 0) - .07           # 路自己另铺，底下的地让一让
    P[near, 1] = np.minimum(h[near], low[near])
    gn, gx = np.gradient(T.H, T.STEP); n = np.stack([-gx.ravel(), np.ones(gx.size), -gn.ravel()], 1); n /= np.linalg.norm(n, axis=1)[:, None]
    c = land_colour(P, n[:, 1]) * (1 - .72 * dim.ravel())[:, None]
    nx, nn = T.NX, T.NN; i, j = np.meshgrid(np.arange(nx - 1), np.arange(nn - 1)); a = (j * nx + i).ravel(); b, q, d = a + 1, a + nx, a + nx + 1
    y = P[:, 1] + VIL; wet = np.max([y[a], y[b], y[q], y[d]], 0) < -1.5; a, b, q, d = (v[~wet] for v in (a, b, q, d))
    s = np.abs(y[a] - y[d]) < np.abs(y[b] - y[q])
    I = np.concatenate([np.stack([a, b, d], 1)[s], np.stack([a, d, q], 1)[s], np.stack([a, b, q], 1)[~s], np.stack([b, d, q], 1)[~s]])
    return np.concatenate([P, c], 1)[I]                          # [k, 3, 6]


# ───────── 切成块：镜头照不到的块引擎自己略过 ─────────
def weld(tri, col):
    """tri [k,3,3]、col [k,3,3] → 去掉重复的点。位置收到毫米，颜色开了方再存，暗处才分得细。"""
    v = np.round(tri.reshape(-1, 3) * 1000).astype(np.int64); c = np.round(np.sqrt(np.clip(col.reshape(-1, 3), 0, 1)) * 255).astype(np.int64)
    key = np.concatenate([v, c], 1); u, inv = np.unique(key, axis=0, return_inverse=True)
    return (u[:, :3] / 1000).astype("<f4"), u[:, 3:].astype(np.uint8), inv.reshape(-1).astype("<u4")

def store(out, parts, lamps=()):
    """parts = {名字: [(面 [k,3,3], 颜色 [k,3,3]), ...]}，写成 save.gd 认得的一包。lamps = 灯在哪。"""
    f = open(out, "wb"); names = sorted(parts); f.write(struct.pack("<I", len(names))); tot = 0
    for nme in names:
        t = np.concatenate([a for a, _ in parts[nme]]); col = np.concatenate([b for _, b in parts[nme]]); v, c, i = weld(t, col)
        i = i.reshape(-1, 3); i = i[(i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 0] != i[:, 2])].reshape(-1); tot += len(i) // 3
        b = nme.encode(); f.write(struct.pack("<I", len(b))); f.write(b); f.write(struct.pack("<II", len(v), len(i))); f.write(v.tobytes()); f.write(c.tobytes()); f.write(i.tobytes())
    f.write(struct.pack("<I", len(lamps))); f.write(np.array(lamps, "<f4").tobytes()); f.close()
    print("%d 块，%d 个面，%d 盏灯" % (len(names), tot, len(lamps)))

def blocks(tri):
    """每个面归哪一块：离路近的切得碎一点。"""
    c = tri.mean(1); z = c[:, 2]; band = np.where(z > UP_Z + FRONT, 0, np.where(z > -70, 1, np.where(z > -200, 2, 3))); step = np.array([24, 40, 80, 140])[band]
    return band, np.floor((c[:, 0] + 400) / step).astype(int)

def needle(add, t, k):
    """烛塔。外形一点不动，只挪地方。背着人的那半边不要；塔门、塔根埋在雾里，也不要。"""
    t = t - A(*TOWER); c = t.mean(1); h = c[:, 1]; front = (c[:, 2] > .033 * h - 3) | (h > 480); s = (k == Pp.MAT["tower"]) & front & (h > -2)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; n[(n * (c - A(-115, 4, 740))).sum(1) > 0] *= -1
    add("tower", t[s] + A(*STAND), np.repeat((n[s] * .5 + .5)[:, None], 3, 1) ** 2)              # 塔的颜色在游戏里算，这里存的是朝向
    s = (k == Pp.MAT["dark"]) & front & (h > 100); add("holes", t[s] + A(*STAND), np.zeros_like(t[s]))
    f = t[k == Pp.MAT["lamp"]]; m = f.reshape(-1, 3).mean(0); add("fire", (f - m) * 1.5 + m + A(*STAND), np.zeros_like(f))      # 塔顶那点火

def lift(v):
    """路边的东西，两米高以内至少 .23，黑剪影站在跟前才认得出来；再往上慢慢黑回去，看着像雾压在脚边。v [k,3,6]：位置、颜色。"""
    p, c = v[:, :, :3], v[:, :, 3:]; lum = c @ A(.2126, .7152, .0722); want = np.maximum(.226 + .1 * lum, lum)
    low = (1 - sm(1.9, 4.2, p[:, :, 1] - road_y(p[:, :, 0]))) * (p[:, :, 2] > -9) * (p[:, :, 2] < -1.2)
    return np.concatenate([p, c + (A(.50, .56, .62) - c) * (low * (want - lum) / np.maximum(.55 - lum, .2))[:, :, None]], 2)

def main(out):
    parts = {}
    def add(name, tri, col): parts.setdefault(name, []).append((tri, col))
    p, m, place = Pp.build(); q = frame(p).reshape(-1, 3, 3); k = m[::3]; pl = place[::3]
    L = land(under(p.reshape(-1, 3, 3)[(k != Pp.MAT["frame"]) & (pl != Pp.IDS["TOWER"]) & (pl != Pp.IDS["WATER"])])); L = L[seen(L[:, :, :3])]
    mine = pl == Pp.IDS["TOWER"]; needle(add, q[mine], k[mine])
    keep = seen(q) & (k != Pp.MAT["frame"]) & ~mine; q, k, pl = q[keep], k[keep], pl[keep]
    S = lift(np.concatenate([q, np.repeat(stuff_colour(q, k, pl)[:, None], 3, 1)], 2))
    near = {g: np.concatenate([t, np.repeat(c[:, None], 3, 1)], 2) for g, (t, c) in Near.build().items()}
    allt = np.concatenate([L, S, near.pop("")])
    for g, t in near.items(): add(g, t[:, :, :3], t[:, :, 3:])
    allt = clip(allt, FRONT, -1); front, back = clip(allt, UP_Z + FRONT, 1), clip(allt, UP_Z + FRONT, -1)
    for name, t in (("near", front), ("far", back)):
        a = np.linalg.norm(np.cross(t[:, 1, :3] - t[:, 0, :3], t[:, 2, :3] - t[:, 0, :3]), axis=1); t = t[a > 1e-7]
        band, cell = blocks(t[:, :, :3])
        for b in np.unique(band):
            for e in np.unique(cell[band == b]): s = (band == b) & (cell == e); add("%s_%d_%d" % (name, b, e), t[s, :, :3], t[s, :, 3:])
    lamps = frame(np.array(Pp.LAMPS)); store(out, parts, [l for l in lamps if seen(np.repeat(l[None, None], 3, 1))[0]])

if __name__ == "__main__": main(sys.argv[1])
