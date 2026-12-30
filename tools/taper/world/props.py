# -*- coding: utf-8 -*-
"""地上立着的东西：屋子、桥、栈道、箱子、树、船、烛塔。都按米搭，大小照 docs/04 的尺寸表。
每样东西记三件事：形状、料子（MAT）、归哪间房（place），后面查“看得见的走不走得到”就靠 place。"""
import math
import numpy as np
import rooms3d as W
import terrain as T
from terrain import ground

R = W.R
MAT = dict(rock=0, wood=1, roof=2, tower=3, lamp=4, cloth=5, box=6, path=7, bone=8, rope=9, dark=10, frame=12)
IDS = {k: n + 1 for n, k in enumerate(["V1", "V2", "V3", "V4", "V5", "V6", "V7", "K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "Z1", "Z2", "Z3", "Z4", "Z5", "Z6", "TOWER", "WATER", "ROCK"])}
pos, mat, plc = [], [], []
LAMPS = []
rng = np.random.default_rng(20)
cur = dict(place="ROCK")


def G(x, n): return float(ground(x, n)[0])


def tris(v, m, place=None):
    """v: [k*3, 3] 的 (x, y, n)。"""
    v = np.asarray(v, dtype=np.float64).reshape(-1, 3)
    pos.append(v); k = len(v)
    mat.append(np.full(k, MAT[m], np.uint8)); plc.append(np.full(k, IDS[place or cur["place"]], np.uint8))


def quad(a, b, c, d, m): tris([a, b, c, a, c, d], m)


def rot(yaw, tilt=0.0, roll=0.0):
    """yaw 绕竖轴（度，0 = 本地 x 朝东），tilt 往前后歪，roll 往左右歪。列向量是 (x, y, n)。"""
    a, t, r = map(math.radians, (yaw, tilt, roll))
    Y = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    X_ = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
    Z = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
    return Y @ X_ @ Z


CUBE = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float) - [.5, 0, .5]
FACES = [(0, 1, 2, 3), (5, 4, 7, 6), (4, 0, 3, 7), (1, 5, 6, 2), (3, 2, 6, 7), (4, 5, 1, 0)]
CIDX = np.array([i for a, b, c, d in FACES for i in (a, b, c, a, c, d)])


def box(c, size, m, M=None, off=(0, 0, 0)):
    """c 是底面正中 (x, y, n)，size = (宽, 高, 深)。"""
    v = CUBE * np.array(size) + np.array(off)
    if M is not None: v = v @ M.T
    tris((v + np.array(c))[CIDX], m)


def cyl(a, b, r0, r1, m, k=5):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d)
    if L < 1e-6: return
    d /= L; s = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]); s /= np.linalg.norm(s); t = np.cross(d, s)
    an = np.arange(k) * 2 * math.pi / k; ring = np.outer(np.cos(an), s) + np.outer(np.sin(an), t)
    A, B = a + ring * r0, b + ring * r1; o = []
    for i in range(k):
        j = (i + 1) % k; o += [A[i], B[i], B[j], A[i], B[j], A[j]]
    tris(o, m)


def roof(c, w, dp, rise, m="roof", M=None, over=.9, hip=0.0, broken=0.0, flare=.35):
    """两面坡（hip>0 时四面坡）。坡面往里凹，檐口往上翘。c 是檐口高度那一层的正中。"""
    M = np.eye(3) if M is None else M
    hw, hd = w / 2 + over, dp / 2 + over; o = []
    prof = [(0, 1.0), (.33, .52), (.7, .16), (1.0, 0.0)]            # 从脊到檐：(离脊多远, 多高)
    xs = [-1, -.62, 0, .62, 1]
    def p(x, t, y, sgn):
        lift = flare * (abs(x) ** 3) * (t ** 2)
        hx = hw * x * (1 - hip * (1 - t))
        return M @ np.array([hx, y * rise + lift, sgn * hd * t]) + np.array(c)
    for sgn in (-1, 1):
        for (t0, y0), (t1, y1) in zip(prof, prof[1:]):
            for xa, xb in zip(xs, xs[1:]):
                if broken and rng.random() < broken: continue
                a, b, cc, d = p(xa, t0, y0, sgn), p(xb, t0, y0, sgn), p(xb, t1, y1, sgn), p(xa, t1, y1, sgn)
                o += [a, b, cc, a, cc, d]
                dn = np.array([0, -.16, 0]); o += [a + dn, cc + dn, b + dn, a + dn, d + dn, cc + dn]
                if t1 == 1.0: o += [d, cc, cc + dn, d, cc + dn, d + dn]
    if o: tris(o, m)
    if not hip and not broken:
        for sx in (-1, 1):
            k = .86; g = [M @ np.array([sx * w / 2 * k, 0, -dp / 2]) + c, M @ np.array([sx * w / 2 * k, rise * .92, 0]) + c, M @ np.array([sx * w / 2 * k, 0, dp / 2]) + c]
            tris(g, "wood")
    # 脊
    if not broken:
        a, b = p(-1, 0, 1, 1), p(1, 0, 1, 1); cyl(a + [0, .06, 0], b + [0, .06, 0], .14, .14, m, 4)


def house(x, n, yaw, w=7.0, dp=5.0, floors=2, stilt=1.3, light=0, ruin=0.0, base=None, tilt=0.0, roll=0.0, whole=False):
    """吊脚楼：吊脚、楼板、一两层屋、悬挑的上层、青瓦坡顶。"""
    M = rot(yaw, tilt, roll); c0 = np.array([x, 0, n])
    g = [G(*(c0 + M @ np.array([sx * w * .44, 0, sn * dp * .42]))[[0, 2]]) for sx in (-1, 1) for sn in (-1, 1)]
    y = (max(g) if base is None else base) + stilt; c = np.array([x, y, n])
    k = 0
    for sx in (-1, 0, 1):
        for sn in (-1, 1):
            p = c + M @ np.array([sx * w * .44, 0, sn * dp * .42]); gy = min(G(p[0], p[2]), y) - .4
            cyl((p[0], gy, p[2]), p, .15, .13, "wood", 4); k += 1
            if y - gy > 1.0: box((p[0], gy + .12, p[2]), (.74, .54, .74), "rock", M)                  # 垫脚的石头，不然柱子像悬在坡前头
    box(c, (w + .5, .22, dp + .5), "wood", M)
    h = .22
    for f in range(floors):
        grow = .7 * f
        if ruin and not whole and rng.random() < ruin * .6 and f: break
        box(c + [0, h, 0], (w + grow, 2.45, dp + grow), "wood", M)
        if light and f == light - 1:
            for sn in (-1, 1):
                q = [M @ np.array([ax, h + ay, sn * (dp + grow) / 2 * 1.012]) + c for ax, ay in ((-.55, .75), (.35, .75), (.35, 1.85), (-.55, 1.85))]
                quad(*q, "lamp")
        h += 2.45
        if f < floors - 1: box(c + [0, h, 0], (w + .7 * (f + 1) + .9, .18, dp + .7 * (f + 1) + .9), "roof" if rng.random() < .3 else "wood", M); h += .18
    roof(c + [0, h, 0], w + .7 * (floors - 1), dp + .7 * (floors - 1), (dp + 1.4) * .40, M=M, broken=ruin)
    return y + h


def tree(x, n, h=9.0, seed=0, m="rock", lean=0.0):
    """枯树。"""
    r = np.random.default_rng(seed); y = G(x, n) - .4
    def go(p, d, L, rad, lv):
        q = p + d * L; bend = d + np.array([r.normal(0, .16), 0, r.normal(0, .16)]); mid = p + (q - p) * .52 + bend * L * .05 - d * L * .05; cyl(p, mid, rad, rad * .84, m, 6 if lv < 2 else 3); cyl(mid, q, rad * .84, rad * .66, m, 6 if lv < 2 else 3)
        if lv >= 6 or rad < .018: return
        for _ in range(3 if lv in (0, 2) else 2):
            nd = d + r.normal(0, .52, 3) * [1, .6, 1] + [0, .10, 0]; nd /= np.linalg.norm(nd)
            go(q - d * rad * .7, nd, L * r.uniform(.60, .86), rad * r.uniform(.46, .66), lv + 1)
    d = np.array([lean, 1, 0.0]); d /= np.linalg.norm(d); go(np.array([x, y, n]), d, h * .33, h * .031, 0)


def lamp(x, n, y=None, h=2.6, post=True):
    y = G(x, n) if y is None else y
    if post: cyl((x, y - .3, n), (x, y + h, n), .07, .06, "wood", 4); cyl((x, y + h, n), (x + .5, y + h, n), .05, .04, "wood", 4)
    lantern((x + (.5 if post else 0), y + h - .42, n))


def lantern(p):
    """p 是灯笼正中。"""
    x, y, n = p; LAMPS.append((float(x), float(y), float(n))); prof = [(-.30, .10), (-.22, .19), (0, .235), (.20, .19), (.27, .10)]; k = 8; an = np.arange(k) * 2 * math.pi / k; o = []
    for (h0, r0), (h1, r1) in zip(prof, prof[1:]):
        A = [(x + math.cos(a) * r0, y + h0, n + math.sin(a) * r0) for a in an]; B = [(x + math.cos(a) * r1, y + h1, n + math.sin(a) * r1) for a in an]
        for i in range(k): j = (i + 1) % k; o += [A[i], B[i], B[j], A[i], B[j], A[j]]
    tris(o, "lamp"); cyl((x, y + .27, n), (x, y + .36, n), .13, .05, "wood", 6); cyl((x, y - .30, n), (x, y - .55, n), .025, .02, "wood", 3)


def rock(x, y, n, s, seed, m="rock"):
    r = np.random.default_rng(seed); k = 7; o = []
    a = np.arange(k) * 2 * math.pi / k; lo = [np.array([x + math.cos(t) * s * r.uniform(.7, 1.1), y - .5, n + math.sin(t) * s * r.uniform(.7, 1.1)]) for t in a]
    hi = [np.array([x + math.cos(t) * s * r.uniform(.3, .75), y + s * r.uniform(.5, 1.0), n + math.sin(t) * s * r.uniform(.3, .75)]) for t in a]; top = np.mean(hi, 0) + [0, s * .12, 0]
    for i in range(k): j = (i + 1) % k; o += [lo[i], hi[i], hi[j], lo[i], hi[j], lo[j], hi[i], top, hi[j]]
    tris(o, m)


class F:
    """跟着一间房走的小坐标：d 沿路走多远，s 往画面里面偏多少，y 高低。"""
    def __init__(f, i): f.r = R[i] if isinstance(i, str) else i; f.yaw = f.r.head
    def p(f, d, s=0.0, y=None):
        x, n = f.r.x + f.r.dx * d + f.r.lx * s, f.r.n + f.r.dn * d + f.r.ln * s
        return np.array([x, f.r.y(d) if y is None else y, n])
    def g(f, d, s): q = f.p(d, s); return G(q[0], q[2])
    def box(f, d, s, y, size, m, yaw=0, tilt=0, roll=0): box(f.p(d, s, y), size, m, rot(f.yaw + yaw, tilt, roll))
    def cyl(f, a, b, r0, r1, m, k=5): cyl(f.p(*a), f.p(*b), r0, r1, m, k)
    def roof(f, d, s, y, w, dp, rise, yaw=0, tilt=0, roll=0, **k): roof(f.p(d, s, y), w, dp, rise, M=rot(f.yaw + yaw, tilt, roll), **k)
    def house(f, d, s, yaw=0, *a, **k): q = f.p(d, s); return house(q[0], q[2], f.yaw + yaw, *a, **k)
    def lamp(f, d, s=2.0, h=2.6):
        y = f.r.y(d); f.cyl((d, s, y - .3), (d, s, y + h), .07, .06, "wood", 4); f.cyl((d, s, y + h), (d + .5, s, y + h), .05, .04, "wood", 4); lantern(f.p(d + .5, s, y + h - .42))
    def tree(f, d, s, *a, **k): q = f.p(d, s); tree(q[0], q[2], *a, **k)
    def rock(f, d, s, z, seed, y=None): q = f.p(d, s); rock(q[0], G(q[0], q[2]) if y is None else y, q[2], z, seed)


# ═════════ 南岸：坡地村落 ═════════
def village():
    """村子的后排：近处临街的屋子、门洞、寨门在 chapter1.py。"""
    cur["place"] = "V1"; f = F("V1"); f.house(17, 21, 3, 6.2, 5, 2, 1.2)
    # 上半村：晒坪和风雨廊桥，后排还有几栋。台面往下让 6 厘米，人踩的那一层游戏里自己铺
    cur["place"] = "V5"; f = F("V5"); y = f.r.y(0)
    for d, s, w, fl, yw in ((-23, 1, 6.6, 2, 6), (-32, -5, 6.0, 1, -8), (6, 11, 5.6, 1, 12), (-38, 5, 6.0, 2, 3)): f.house(d, s, yw, w, 4.8, fl, 1.8)
    f.box(13.5, 0, y - .31, (28, .25, 9), "wood")
    for d in np.linspace(.5, 26.5, 7):
        for s in (-4, 4): f.cyl((d, s, f.g(d, s) - .5), (d, s, y - .06), .14, .13, "wood", 4)
    for s in (1.6, 2.8, 3.9):
        for d in np.arange(2.5, 25, 4.4): f.cyl((d, s, y - .06), (d, s, y + 3.3), .06, .05, "wood", 4)
        f.cyl((2.5, s, y + 3.25), (24.5, s, y + 3.25), .04, .04, "wood", 4)
        for q in range(8):
            d0 = 2.9 + q * 2.72 + rng.uniform(-.1, .1); w = rng.uniform(1.5, 2.2); b = y + rng.uniform(.5, 1.2)
            if rng.random() < .8: quad(f.p(d0, s, b), f.p(d0 + w, s, b + rng.uniform(-.1, .1)), f.p(d0 + w, s, y + 3.25), f.p(d0, s, y + 3.25), "cloth")
    cur["place"] = "V6"; f = F("V6"); L = f.r.len; y = W.VIL + 7.2
    f.box(L / 2, 0, y - .56, (L, .5, 4.2), "wood")
    for d in (3, L * .36, L * .68, L - 3): g = f.g(d, 0); f.box(d, 0, g - 1, (2.6, y - .56 - g + 1, 3.4), "rock")
    for d in np.arange(0, L + .1, 2.75):
        for s in (-1.9, 1.9): f.cyl((d, s, y - .06), (d, s, y + 2.7), .1, .1, "wood", 4)
    for s in (-1.95, 1.95): f.box(L / 2, s, y + .55, (L, .12, .1), "wood"); f.box(L / 2, s, y + .1, (L, .1, .1), "wood")
    f.roof(L / 2, 0, y + 2.7, L, 4.0, 1.5, over=.8)
    for t, z in ((.5, 1.0), (.14, .72), (.86, .72)):
        d = L * t; f.box(d, 0, y + 3.5, (5.4 * z, 1.5, 4.0 * z), "wood"); f.roof(d, 0, y + 4.9, 6.0 * z, 4.8 * z, 1.5 * z, over=.8, hip=.45); f.box(d, 0, y + 6.0, (3.0 * z, 1.0, 2.4 * z), "wood"); f.roof(d, 0, y + 6.8, 3.4 * z, 3.0 * z, 1.7 * z, over=.7, hip=.7)
    # 崖边路：老枯树、石栏、一盏灯
    cur["place"] = "V7"; f = F("V7"); y = f.r.y(0)
    f.tree(8.6, 4.0, 12, 5, lean=-.12)
    for d in np.arange(6.2, 24.5, 2.6): f.box(d, 4.9, f.r.y(d) - .4, (.26, 1.35, .26), "rock", roll=rng.uniform(-6, 6))
    for d in np.arange(6.2, 22, 2.6): f.cyl((d, 4.9, f.r.y(d) + .62), (d + 2.6, 4.9, f.r.y(d) + .62), .05, .05, "wood", 4)
    f.lamp(20.1, 2.9)                                                                              # 再往右，崖脚那间的左边沿会露出一丝灯笼


def east():
    """崖脚、残亭、空寨、雾涧吊桥。"""
    cur["place"] = "K1"; f = F("K1")                                                                # 残墙、拦路的横木在 chapter1.py
    f.rock(33, 4.4, 1.4, 62); f.lamp(34.4, 2.6); f.tree(4.5, 5.0, 7, 31)
    cur["place"] = "K2"; f = F("K2")                                                                # 亭子在游戏里（taper/rooms/crane/ruin.gd），鹤要上它的檐
    for k in range(5): f.rock(rng.uniform(2, 34), rng.uniform(5.5, 8), rng.uniform(.5, 1.2), 80 + k)
    f.tree(31, 6.4, 8, 33, lean=.1)
    cur["place"] = "K5"; f = F("K5"); y = f.r.y(0); L = f.r.len
    f.box(L / 2, 0, y - .3, (L + 1, .3, 4.6), "wood")
    for d in np.arange(.6, L, 5.4):
        for sd in (-2.0, 2.0): f.cyl((d, sd, f.g(d, sd) - .5), (d, sd, y + 2.5), .17, .14, "wood", 5)
    for d, w in ((1.2, 1.8), (10.5, 1.6), (17, 2.0), (24, 1.6), (31.6, 2.2)): f.box(d, 2.1, y, (w, 2.4, .14), "wood")
    f.box(L / 2, -2.1, y + .5, (L, .1, .1), "wood")
    for d, w, br in ((6, 11, .12), (17, 9, .4), (27.5, 12, .18)): f.roof(d, 0, y + 2.4, w, 4.6, 2.2, broken=br)
    # 空寨：人走空了，一层层贴着坡。没有一扇亮的窗
    cur["place"] = "K3"; f = F("K3")
    for d, s, w, fl, yw, ru in ((8, 7.6, 6.2, 1, 6, .35), (34, 7.8, 6, 1, 4, .5), (62, 7.6, 6.4, 1, 3, .4)): f.house(d, s, yw, w, 4.4, fl, .6, ruin=ru, roll=rng.uniform(-4, 4))
    for d, s, w, fl, yw, ru in ((16, -13, 7, 2, 5, .3), (38, -15, 6.6, 1, -6, .4), (58, -14, 7, 2, 4, .3), (80, -16, 6.6, 2, -3, .3)): f.house(d, s, yw, w, 4.8, fl, .8, ruin=ru, roll=rng.uniform(-3, 3))
    cur["place"] = "K4"; f4 = F("K4")
    for d, w, yw, ru in ((2.2, 7, 0, .18), (15.5, 7.4, -3, .12), (29.5, 6.8, 2, .15), (43.5, 7, -2, .2), (57.5, 7.4, 1, .12), (71.5, 6.8, -3, .18), (86.5, 8.6, 2, .12)):
        top = f4.r.y(d) - .16; q = f4.p(d, 0); g = max(G(*f4.p(d + a, b)[[0, 2]]) for a in (-3, 3) for b in (-2.1, 2.1)); rise = 6.4 * .40
        fl = max(1, min(4, int((top - rise - .22 - .5 - g) / 2.63))); tall = .22 + 2.45 * fl + .18 * (fl - 1) + rise
        f4.house(d, 0, yw, w, 5, fl, .5, base=top - tall - .5, ruin=ru, whole=True); f4.box(d, 0, top - .02, (w + .7 * (fl - 1) + 1.5, .16, .42), "roof", yw)
    miss = 0
    for d in np.arange(-.3, 91, 1.05):
        if miss < 2 and rng.random() < .2: miss += 1; continue
        miss = 0; f4.box(d, 0, f4.r.y(max(d, 0)) - .22, (1.12, .22, rng.uniform(1.7, 2.5)), "roof", rng.uniform(-5, 5), 0, rng.uniform(-3, 3))
    for d, s, w, yw in ((11, 9.5, 6.2, 8), (40, 10, 6.4, -6), (67, 9.5, 6, 5)): q = f4.p(d, s); f4.house(d, s, yw, w, 4.6, 1, 1.0, ruin=.3, roll=rng.uniform(-4, 4))
    # 吊桥：左半边好好的，右半边断了，板子耷拉着
    cur["place"] = "K7"; f = F("K7"); r = f.r; b0, b1 = 22.0, 112.0
    for d in (b0 - .5, b1 + .5):
        for s in (-1.3, 1.3): f.cyl((d, s, r.y(d) - 1.5), (d, s, r.y(d) + 5.4), .24, .2, "wood", 6)
        f.box(d, 0, r.y(d) + 4.6, (.35, .3, 3.4), "wood")
    for s in (-1.25, 1.25):
        ds = np.linspace(b0, b1, 31); hand = [f.p(d, s, r.y(d) + 1.05 + 4.2 * (2 * k / 30 - 1) ** 2) for k, d in enumerate(ds)]
        for a, b in zip(hand, hand[1:]): cyl(a, b, .05, .05, "rope", 4)
        for k in range(1, 30):
            if k < 17 or k > 26 or k % 3 == 0: cyl(hand[k], f.p(ds[k], s), .025, .025, "rope", 3)
    miss = 0
    for d in np.arange(b0, b1, .62):
        gone = 70 < d < 96
        if gone and miss < 3 and rng.random() < .72: miss += 1; continue
        miss = 0
        f.box(d, 0, r.y(d) - .1 + rng.uniform(-.4, 0) * gone, (.5, .09, 2.6 if not gone else rng.uniform(1.5, 2.4)), "wood", roll=rng.uniform(-9, 9) * gone)
    for k in range(9):
        d = rng.uniform(72, 95); s = rng.choice([-1.2, 1.2]); y = r.y(d); L = rng.uniform(2, 7); cyl(f.p(d, s), f.p(d + rng.uniform(-.6, .6), s, y - L), .03, .03, "rope", 3); f.box(d, s, y - L - .3, (1.6, .1, .3), "wood", rng.uniform(0, 180), 0, rng.uniform(40, 80))
    f.lamp(16, 2.6); f.tree(10, 6.5, 8, 35)
    for k in range(16): f.rock(rng.uniform(24, 108), rng.uniform(-3.5, 9), rng.uniform(1.0, 2.6), 200 + k, y=-.6)


def lower():
    """滞水沉坊：老街半沉在水里。"""
    cur["place"] = "F3"; f = F("F3"); r = f.r
    for d in np.arange(-4, r.len + .1, .55): f.box(d, 0, r.y(max(d, 0)) - .12, (.48, .1, 3.0), "wood", rng.uniform(-2, 2))
    for d in np.arange(0, r.len, 4.2):
        for s in (-1.4, 1.4): f.cyl((d, s, -3), (d, s, r.y(d) + (1.0 if rng.random() < .5 else 0)), .13, .12, "wood", 5)
    f.lamp(6, 1.3)
    cur["place"] = "F5"; M = rot(f.yaw - 8, 0, 4.0); c = f.p(61, 10.5, -3.0); h = 0                             # 沉阁：一栋歪着沉下去的高楼
    for k, (w, dp) in enumerate(((12, 8.5), (12.4, 8.8), (10.5, 7.6), (7.5, 5.6))):
        if k == 2:
            for ax in np.linspace(-w / 2 + .3, w / 2 - .3, 5):
                for an_ in (-dp / 2 + .3, dp / 2 - .3): box(c + M @ np.array([ax, h, an_]), (.34, 4.6, .34), "wood", M)
            for an_ in (-dp / 2 + .3, dp / 2 - .3): box(c + M @ np.array([0, h + .75, an_]), (w, .12, .12), "wood", M)
            box(c + M @ np.array([-w * .2, h, dp / 2 - .3]), (w * .24, 4.6, .16), "wood", M); box(c + M @ np.array([0, h + 3.5, 0]), (w, 1.1, dp), "wood", M); box(c + M @ np.array([0, h - .3, 0]), (w, .3, dp), "wood", M)
        else: box(c + M @ np.array([0, h, 0]), (w, 4.6 if k else 6.4, dp), "wood", M)
        h += 4.6 if k else 6.4
        roof(c + M @ np.array([0, h - .2, 0]), w, dp, 1.2 if k < 3 else 3.6, M=M, over=1.5, hip=.25 if k < 3 else .55, flare=.7)
    cur["place"] = "F4"; f = F("F4")
    for d, s, w, fl, yw, dy in ((6, 7, 8, 2, -3, -3.6), (20, 8.5, 7, 1, 4, -1.6), (34, 7.5, 8.4, 2, -1, -3.2), (50, 8.5, 7.2, 2, -5, -4.2), (66, 7.8, 8, 1, 2, -1.2), (82, 8.4, 7.4, 2, 0, -3.4), (13, 17, 7, 1, -7, -2.4), (43, 18, 7.6, 2, 5, -4.6), (74, 17.5, 7, 1, -1, -2.0)):
        f.house(d, s, yw, w, 5.2, fl, .4, base=dy, roll=rng.uniform(-5, 5), tilt=rng.uniform(-3, 3))
    for d in np.arange(0, 97, .62):                                                                       # 街上搭的跳板
        if rng.random() < .84: f.box(d, 0, f.r.y(d) - .12, (.5, .1, 2.4), "wood", rng.uniform(-3, 3))
    for d in np.arange(1, 97, 6): f.cyl((d, 1.2, -3), (d, 1.2, f.r.y(d) + rng.uniform(0, 1.4)), .12, .1, "wood", 5)
    for k in range(34): q = f.p(rng.uniform(0, 97), rng.uniform(1.6, 6.5), -.25); z = rng.uniform(.8, 1.4); box(q, (z, .55 * z, .7 * z), "box", rot(rng.uniform(0, 180), rng.uniform(-10, 10), rng.uniform(-10, 10)))
    cur["place"] = "F6"; f.house(42, 13, 0, 14, 8, 1, .2, base=-4.4, roll=-3)
    cur["place"] = "F7"; f = F("F7"); r = f.r
    for k, (d, s) in enumerate(((8, 2.5), (20, 5.5), (31, 2.2), (43, 6.5), (55, 2.6), (69, 7.5), (80, 2.4), (94, 5.0), (50, 13), (26, 12), (74, 15), (90, 11))): q = f.p(d, s); boat(q[0], q[2], r.head + rng.uniform(-24, 24), k)
    for d in np.arange(0, r.len, .6):
        if 24 < d < 60 and rng.random() < .35: continue
        f.box(d, 0, r.y(d) - .12, (.5, .1, 2.2), "wood", rng.uniform(-3, 3))
    for d in np.arange(2, r.len, 7): f.cyl((d, 1.3, -3), (d, 1.3, r.y(d) + rng.uniform(.6, 2.6)), .12, .1, "wood", 5)
    cur["place"] = "F9"; f = F("F9")
    for d in np.arange(2, 60, 1.1):
        yw = rng.uniform(-3, 3)
        if abs(f.p(d)[2] - R["Z1"].n) > 5.2: f.box(d, 0, f.r.y(d) - 1.0, (1.15, 1.0, 4.2), "rock", yw)          # 快并进枯灰岗的那几级不铺，免得从它脚下露出来
    # 雾涧底下的一条：石墩子、断板，从沉坊踩过去
    cur["place"] = "K7"; f = F("K7b")
    for d in np.arange(0, f.r.len, 1.9): z = rng.uniform(1.3, 1.8); f.box(d, rng.uniform(-.2, .2), -4, (z, f.r.y(d) + 4, rng.uniform(1.6, 2.4)), "rock", rng.uniform(-12, 12))
    # 两处拐弯的小路：沉坊到涧底、涧底到水巷
    for a, b, i in (("F4", "K7b", "F4"), ("K7b", "F7", "F7")):
        cur["place"] = i; o = W.between(R[a], R[b], 40)
        for (x, n, y), (x2, n2, _) in zip(o, o[1:]):
            L = math.hypot(x2 - x, n2 - n)
            for t in np.arange(0, L, .62): box((x + (x2 - x) * t / L, y - .12, n + (n2 - n) * t / L), (.5, .1, 2.2), "wood", rot(math.degrees(math.atan2(n2 - n, x2 - x)) + rng.uniform(-3, 3)))
    cur["place"] = "F5"; f = F("F5"); y = 8.0                                                               # 沉阁两头伸出去的走廊，断了一截
    for d in np.arange(0, 44, .6):
        if 6 < d < 10 and rng.random() < .5: continue
        f.box(d, 0, y - .12, (.52, .12, 2.6), "wood", rng.uniform(-3, 3))
    for d in (1, 5, 12, 33, 38, 43):
        for sd in (-1.2, 1.2): f.cyl((d, sd, -3), (d, sd, y + rng.uniform(.2, 1.1)), .15, .13, "wood", 5)
    for ax in (34, 37, 40):
        for sd in (-1.8, 1.8): f.cyl((ax, sd, -3), (ax, sd, y + 2.6), .15, .13, "wood", 5)
    f.roof(37, 0, y + 2.5, 6.4, 4.0, 1.9, broken=.25)                                                          # 四面敞着的小亭，人在里头也看得见


def links():
    """岔路和近路在地面上的那几截：石阶、木梯、跳板。"""
    for a, b, pts, how in W.CONNECT:
        if how == "朝着塔门走进去" or (how == "平着过去" and a != "V5"): continue
        if (a, b) in (("V3", "V5"), ("V5", "V6"), ("V6", "V4"), ("K4", "K5")): continue                # 上晒坪、上廊桥的石阶在 chapter1.py；过街的跳板等做空寨坡再搭
        cur["place"] = b if R.get(b) else a; m = "rock" if "石阶" in how else "wood"
        for p, q in zip(pts, pts[1:]):
            L = math.hypot(q[0] - p[0], q[1] - p[1]); dy = q[2] - p[2]
            if how.startswith("跳下去") and dy < -4: continue
            yw = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) if L > .3 else 0
            if L < abs(dy) * .5:                                                                         # 太陡的做成梯子
                for sd in (-.35, .35): cyl((p[0] + sd, p[2], p[1]), (q[0] + sd, q[2] + .6, q[1]), .06, .06, "wood", 4)
                for t in np.arange(.05, 1, .35 / max(abs(dy), .4)): c = [p[i] + (q[i] - p[i]) * t for i in range(3)]; box((c[0], c[2], c[1]), (.8, .06, .1), "wood")
                continue
            k = max(int(max(L / .8, abs(dy) / .3)), 1)
            for j in range(k):
                t = (j + 1) / k; x, n, y = (p[i] + (q[i] - p[i]) * t for i in range(3))
                if (a, b) == ("K1", "F3") and y > W.VIL - 1.0: continue                              # 头一截就是路面
                box((x, y - .34, n), (max(L / k * 1.25, .3), .34, 2.0), m, rot(yw))
            for j in range(2, k, 5):
                t = j / k; x, n, y = (p[i] + (q[i] - p[i]) * t for i in range(3)); g = max(G(x, n), -3)
                if y - .4 - g > .6: cyl((x, g - .5, n), (x, y - .3, n), .16, .14, "wood", 4); box((x, g - .3, n), (.84, .56, .84), "rock", rot(yw))


def boat(x, n, yaw, seed):
    """乌篷船。"""
    M = rot(yaw); c = np.array([x, 0, n]); L, w = 6.4, 1.5; k = 9; o = []
    st = np.linspace(-1, 1, k); up = [.25 + .75 * abs(t) ** 2.6 for t in st]; hw = [w / 2 * (1 - abs(t) ** 2.4 * .82) for t in st]
    P = lambda i, s, y: M @ np.array([st[i] * L / 2, y, s]) + c
    for i in range(k - 1):
        for s in (-1, 1): o += [P(i, s * hw[i], up[i]), P(i + 1, s * hw[i + 1], up[i + 1]), P(i + 1, s * hw[i + 1] * .6, -.3), P(i, s * hw[i], up[i]), P(i + 1, s * hw[i + 1] * .6, -.3), P(i, s * hw[i] * .6, -.3)]
        o += [P(i, -hw[i], up[i] - .12), P(i + 1, -hw[i + 1], up[i + 1] - .12), P(i + 1, hw[i + 1], up[i + 1] - .12), P(i, -hw[i], up[i] - .12), P(i + 1, hw[i + 1], up[i + 1] - .12), P(i, hw[i], up[i] - .12)]
    a = np.linspace(0, math.pi, 7)
    for x0, x1 in ((-.36, .02), (.08, .4)):
        for t0, t1 in zip(a, a[1:]):
            q = [M @ np.array([X * L / 2, .35 + math.sin(t) * 1.05, math.cos(t) * w * .52]) + c for X, t in ((x0, t0), (x1, t0), (x1, t1), (x0, t1))]; o += [q[0], q[1], q[2], q[0], q[2], q[3]]
    tris(o, "wood")


def north():
    """北崖栈道、枯灰岗、千箱旧道、屋脚线。"""
    cur["place"] = "K8"; f = F("K8"); r = f.r
    for d in np.arange(0, r.len, .58): f.box(d, 0, r.y(d) - .1, (.5, .1, 2.3), "wood", rng.uniform(-2, 2))
    for d in np.arange(1, r.len, 3.6):
        y = r.y(d); f.cyl((d, 1.05, y - .15), (d, -1.6, y - 2.6), .1, .12, "wood", 4); f.cyl((d, 1.05, y - .15), (d, 1.05, y + 1.1), .06, .05, "wood", 4)
        e = min(d + 3.6, r.len); f.cyl((d, 1.05, y + 1.0), (e, 1.05, r.y(e) + 1.0), .03, .03, "rope", 3)
    for k, (d, w) in enumerate(((15, 3.2), (37, 2.4), (62, 3.8), (88, 2.6), (113, 3.4), (131, 2.4))):        # 路外侧贴着水立起来的石柱，把海湾隔成一窗一窗
        q = f.p(d, 7.5); y = r.y(d); o = np.random.default_rng(900 + k); m = 9
        hh = y + 11 + o.uniform(-1.5, 4); lv = np.linspace(-4.0, hh, 11); rings = [(v, (1.75 - 1.25 * t ** .8) * (1.13 if i % 2 else .9) * o.uniform(.92, 1.1)) for i, (v, t) in enumerate(zip(lv, np.linspace(0, 1, 11)))]; rings.append((hh + 1.6, .14)); pr = None
        jit = o.uniform(.78, 1.16, m)
        for yy, z in rings:
            rad = w / 2 * z * jit * o.uniform(.9, 1.1, m); an = np.arange(m) * 2 * math.pi / m; cur_ = [np.array([q[0] + math.cos(t) * c, yy + o.uniform(-.8, .8), q[2] + math.sin(t) * c * .75]) for t, c in zip(an, rad)]
            if pr is not None:
                v = []
                for i in range(m): j = (i + 1) % m; v += [pr[i], cur_[i], cur_[j], pr[i], cur_[j], pr[j]]
                tris(v, "rock")
            pr = cur_
    o = np.random.default_rng(77); ds = np.arange(0, 153, 1.7); lo = [r.y(d) + 7.4 + 1.5 * math.sin(d * .21) + .9 * math.sin(d * .53 + 1) + o.uniform(-.45, .45) for d in ds]
    for d, d2, a, b in zip(ds, ds[1:], lo, lo[1:]):                                              # 头顶悬出来的崖，下沿参差
        quad(f.p(d, 1.6, a), f.p(d2, 1.6, b), f.p(d2, 1.2, b + 14), f.p(d, 1.2, a + 14), "frame"); quad(f.p(d, 1.6, a), f.p(d2, 1.6, b), f.p(d2, -2.2, b + .8), f.p(d, -2.2, a + .8), "frame")
        if o.random() < .16: L = o.uniform(.6, 1.9); cyl(f.p(d, 1.5, a + .3), f.p(d + .2, 1.5, a - L), .32, .03, "frame", 5)
    f.lamp(5, 1.0, 2.3)
    cur["place"] = "Z1"; r = R["Z1"]
    for d, s, h, sd in ((14, 4, 8, 11), (30, -4, 10, 12), (47, 5, 7, 13), (52, -7, 9, 14), (22, -9, 7, 15), (64, 3.5, 6, 18)): x, n, y = r.at(d, s); tree(x, n, h, sd)
    x, n, y = r.at(8, 1.8); lamp(x, n, y)                                                           # 只在崖边路见塔那一下看得到。再往里，会落在崖脚没点的灯笼后头像漏光，或者落在打鹤那间的正当中
    # 千箱旧道：没拆封的箱笼堆成山，路从顶上翻过去
    cur["place"] = "Z2"; r = R["Z2"]
    fl = lambda d: r.y(d)
    for d in np.arange(12.5, 134.5, 1.15):
        for s in np.arange(-1.6, 15.5, 1.55):
            top = fl(d) - .02 if abs(s) < 1.9 else fl(d) - .3 - max(0, abs(s) - 2) * 1.12 + rng.uniform(-1.5, 1.7)
            x, n, _ = r.at(d + rng.uniform(-.25, .25), s + rng.uniform(-.25, .25)); g = G(x, n)
            if top < g + .2: continue
            hh = min(top - g + .4, 2.6)
            box((x, top - hh, n), (rng.uniform(1.15, 1.7), hh, rng.uniform(1.4, 1.9)), "box", rot(rng.uniform(-9, 9) + 180, 0, 0 if abs(s) < 1.9 else rng.uniform(-6, 6)))
    for d in np.arange(16, 131, 2.1):
        for s in (-4.5, -8, -12, -16):
            top = fl(d) - .4 - max(0, -s - 2) * .85 + rng.uniform(-1.4, 1.9); x, n, _ = r.at(d + rng.uniform(-.8, .8), s + rng.uniform(-1, 1)); g = G(x, n)
            if top > g + .2: box((x, g - .3, n), (rng.uniform(1.8, 2.6), top - g + .3, rng.uniform(2.6, 3.8)), "box", rot(rng.uniform(-12, 12) + 180, 0, rng.uniform(-4, 4)))
    for k in range(26):                                                                         # 顶上几个歪着的
        d, s = rng.uniform(48, 98), rng.uniform(2.6, 7); x, n, _ = r.at(d, s); z = rng.uniform(.9, 1.7); box((x, fl(d) - .6 - (s - 2) * .8, n), (z, z * .9 + .6, z), "box", rot(rng.uniform(0, 90), rng.uniform(-14, 14), rng.uniform(-14, 14)))
    # 侧翼旧石阶：架在石墩上的一条旧石桥，薄薄一道，塔从桥洞里透过来
    cur["place"] = "Z4"; f = F("Z4"); r = f.r
    for d in np.arange(0, r.len, 1.3): f.box(d, 0, r.y(d) - .8, (1.36, .8, 2.6), "rock")
    for d in np.arange(3, r.len, 1.3):
        if rng.random() < .72: f.box(d, 1.15, r.y(d), (1.0, rng.uniform(.5, .95), .22), "rock", roll=rng.uniform(-4, 4))
    piers = [6, 22, 39, 56, 73, 90, 107, 124, 141, 156]
    for d in piers:
        g = f.g(d, 0); top = r.y(d) - .8
        if top - g > .5: f.box(d, 0, g - 1, (2.0, top - g + 1, 2.4), "rock"); f.box(d, 0, top - 1.1, (4.2, 1.1, 2.5), "rock"); f.box(d, 0, top - .55, (6.4, .55, 2.5), "rock")
    # 屋脚线：房子一直挤到离塔百步的那条线，齐刷刷停住
    cur["place"] = "Z5"
    ring = 58 + 76                                                                              # 离塔脚一百步的那一圈
    for n, dp in ((-153, 7), (-118.5, 8), (-108, 8), (-97.5, 8)):
        lim = -math.sqrt(max(ring ** 2 - n ** 2, 0)) if abs(n) < ring else -46; x = min(lim, -44)
        for c in range(9):
            w = rng.uniform(6.2, 9.4); fl = int(rng.choice([2, 3, 3, 4, 5])) if n > -140 else int(rng.choice([1, 2]))
            cx = x - w / 2 - (0 if c == 0 else rng.uniform(.3, 1.4)); x = cx - w / 2; nn = n + (0 if c == 0 else rng.uniform(-1, 1))
            if min(G(cx - w / 2 - 2.5, nn - 3), G(cx - w / 2 - 2.5, nn + 3)) < 11 or cx < -140: break
            if abs(nn - T.CORNER[8][1]) < 20 and cx < T.CORNER[8][0] + 8 and n < -118: continue               # 拐角那条路让出来
            house(cx, nn, 0 if c == 0 else rng.uniform(-5, 5), w, dp * .8, fl, .6)
    x, n, y = R["Z5"].at(33, 2.4); lamp(x, n, y)
    cur["place"] = "Z6"


def tower():
    """烛塔：一根扎进地里的白蜡石巨针。胖瘦照 tower.py，脚下一圈蜡，一层是一重重滴水的檐，二层一列小洞，腰上三段断环，针眼里一点火。"""
    cur["place"] = "TOWER"
    from tower import EYE
    K = 72; an = np.arange(K) * 2 * math.pi / K
    ribs = .035 * np.sin(an * 11 + .4) + .025 * np.sin(an * 23 + 1.1) + .016 * np.sin(an * 5)
    hs = np.concatenate([np.linspace(-.6, 1.6, 16), np.linspace(1.9, 13.4, 36), np.linspace(13.9, 29.4, 34), np.linspace(30, 45.5, 34), np.linspace(45.9, 55, 34)])
    def ring(h, grow=1.0):
        wob = ribs * (1 + .5 * math.sin(h * .7)) + .012 * np.sin(an * 17 + h * 2.1)
        rad = W.tw(h) * grow * (1 + wob); return np.stack([W.tc(h) + np.cos(an) * rad, np.full(K, W.ty(h)), np.sin(an) * rad], 1)
    eye0, eye1 = EYE[0] - EYE[2], EYE[0] + EYE[2]
    pr = None
    for h in hs:
        rg = ring(h)
        if pr is not None:
            h0, r0 = pr; o = []
            for i in range(K):
                j = (i + 1) % K
                hm = (h0 + h) / 2; a = an[i] + math.pi / K
                if i in (53, 54) and h > -.55 and W.ty(h0) < W.TB + 11.4: continue                        # 门洞里头不长蜡，免得从地上拱出来
                if eye0 < hm < eye1:                                                            # 针眼：前后打通
                    hwid = W.tw(hm); ew = EYE[1] * W.SW * math.sqrt(max(0, 1 - ((hm - EYE[0]) / EYE[2]) ** 2))
                    if abs(math.cos(a) * hwid) < ew: continue
                o += [r0[i], rg[i], rg[j], r0[i], rg[j], r0[j]]
            tris(o, "tower")
        pr = (h, rg)
    # 针眼的内壁
    t = np.linspace(0, 2 * math.pi, 33); o = []
    ex = [(W.tc(EYE[0] + EYE[2] * math.sin(q)) + EYE[1] * W.SW * math.cos(q), W.ty(EYE[0] + EYE[2] * math.sin(q))) for q in t]; dep = [math.sqrt(max(.01, W.tw(EYE[0] + EYE[2] * math.sin(q)) ** 2 - (EYE[1] * W.SW * math.cos(q)) ** 2)) for q in t]
    for i in range(32): a, b = ex[i], ex[i + 1]; o += [(a[0], a[1], -dep[i]), (b[0], b[1], -dep[i + 1]), (b[0], b[1], dep[i + 1]), (a[0], a[1], -dep[i]), (b[0], b[1], dep[i + 1]), (a[0], a[1], dep[i])]
    tris(o, "tower")
    # 一层雨檐：一层层压下来的石檐，檐口挂着蜡
    def eave(h, out, drop, seed, frac=1.0, start=0.0):
        r = np.random.default_rng(seed); K2 = 96; a2 = start + np.arange(K2 + 1) * 2 * math.pi * frac / K2; ri = W.tw(h) * .97; ro = W.tw(h) + out; c = W.tc(h); y = W.ty(h); o = []
        lip = np.abs(r.normal(0, 1, K2 + 1)) * drop
        for i in range(K2):
            q0, q1 = a2[i], a2[i + 1]; p = lambda a, rad, yy: (c + math.cos(a) * rad, yy, math.sin(a) * rad)
            o += [p(q0, ri, y + 1.6), p(q0, ro, y), p(q1, ro, y), p(q0, ri, y + 1.6), p(q1, ro, y), p(q1, ri, y + 1.6)]
            o += [p(q0, ro, y), p(q0, ro - .1, y - 1.1 - lip[i]), p(q1, ro - .1, y - 1.1 - lip[i]), p(q0, ro, y), p(q1, ro - .1, y - 1.1 - lip[i]), p(q1, ro, y)]
            o += [p(q0, ro - .1, y - 1.1 - lip[i] * .4), p(q0, ri, y - .4), p(q1, ri, y - .4), p(q0, ro - .1, y - 1.1 - lip[i] * .4), p(q1, ri, y - .4), p(q1, ro - .1, y - 1.1 - lip[i] * .4)]
        tris(o, "tower")
    for k, h in enumerate((1.9, 3.1, 4.3, 5.6, 6.9, 8.3, 9.8, 11.4, 13.0)): eave(h, 5.2 - k * .28, 2.6, 300 + k)
    # 二层风廊：一列往上绕的小洞（贴在外面的暗块）
    for k in range(54):
        h = 14.6 + k * .27; a = k * .42 - 1.2; rad = W.tw(h) * 1.045; c = np.array([W.tc(h) + math.cos(a) * rad, W.ty(h), math.sin(a) * rad]); box(c, (2.1, 4.4, 1.2), "dark", rot(math.degrees(a) + 90))
    # 三段断环
    for h, st, fr in ((20.3, 2.2, .62), (23.4, -.6, .5), (26.6, 1.0, .56)):
        K2 = 60; a2 = st + np.arange(K2 + 1) * 2 * math.pi * fr / K2; ro = W.tw(h) + 13; c = W.tc(h); y = W.ty(h)
        for a, b in zip(a2, a2[1:]): cyl((c + math.cos(a) * ro, y + math.sin(a) * 2, math.sin(a) * ro), (c + math.cos(b) * ro, y + math.sin(b) * 2, math.sin(b) * ro), .8, .8, "tower", 5)
        for a in a2[::12]: cyl((c + math.cos(a) * ro, y + math.sin(a) * 2, math.sin(a) * ro), (c + math.cos(a) * W.tw(h) * .9, y + 1, math.sin(a) * W.tw(h) * .9), .4, .5, "tower", 4)
    # 塔门：朝南，隔着水就看得见的那面。门楼从塔脚的蜡里伸出来
    for sx in (-1, 1): box((sx * 5.6, W.TB - .3, -52), (2.6, 13.5, 13), "tower")
    box((0, W.TB + 11.2, -52), (13.8, 2.6, 13.6), "tower"); box((0, W.TB + 13.6, -52), (16.4, 1.0, 15.4), "tower"); box((0, W.TB - .3, -49), (8.8, 11.6, 6), "dark")
    box((0, W.TB - .3, -51), (8.6, 1.9, 17), "tower")
    for k in range(7): box((0, W.TB - .3, -59.4 - k * .9), (15 + k * 1.2, 2.2 - k * .3, 1.0), "tower")
    # 蜡从塔脚淌开
    for k in range(40):
        a = rng.uniform(0, 2 * math.pi); r0 = W.tw(0) * rng.uniform(.98, 1.16); x, n = math.cos(a) * r0, math.sin(a) * r0
        if abs(x) < 9 and n < 0: continue
        rock(x, W.TB - .2, n, rng.uniform(1.4, 3.4), 400 + k, "tower")
    h = EYE[0] - EYE[2] + .55; tris([], "tower") if False else None
    x, y = W.tc(h), W.ty(h); box((x, y - 3.2, 0), (20, 1.2, 16), "tower"); rockfire(x, y + 1.2)


def rockfire(x, y):
    k = 6; o = []; a = np.arange(k) * 2 * math.pi / k
    for i in range(k):
        j = (i + 1) % k; p = lambda q, r, yy: (x + math.cos(q) * r, yy, math.sin(q) * r)
        o += [p(a[i], 0, y - 1), p(a[i], 1.9, y + 1), p(a[j], 1.9, y + 1), p(a[i], 1.9, y + 1), (x, y + 6, 0), p(a[j], 1.9, y + 1)]
    tris(o, "lamp")


def build():
    village(); east(); lower(); links(); north(); tower()
    return np.concatenate(pos), np.concatenate(mat), np.concatenate(plc)


if __name__ == "__main__":
    p, m, c = build(); print("三角面", len(p) // 3, p.min(0), p.max(0))
