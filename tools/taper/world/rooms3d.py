# -*- coding: utf-8 -*-
"""烛城世界：每间房在真地形上的位置。

房间和连线照用户认过的那张地图，一间不少、一条不改；这里只给它们补上原来没有的“前后”。
坐标是米：x 往东，n 往北，y 往上。烛塔的中轴在 (0, 0)，水面 y = 0。
一间房 = 地上的一段直路：起点 (x, n)、朝哪边走 head（度，0 = 往东，90 = 往北）、多长、地面高低。
镜头永远在人的右手边往左手边看，所以屏幕上都是从左往右走，和蜡纸地图一致；房里不转，换房才换朝向。
"""
import math

SW, SH = 18.6667, 10.5                     # 一屏宽、一屏高（米）
VIL = 28.0                                 # 村街有多高
PLAIN = 12.0                               # 止步原有多高
R = {}                                     # 房间


class Room:
    def __init__(s, id, x, n, head, floor, look_back=False, kind="surface", note=""):
        """floor: [(离起点多少米, 高)...]，第一个的距离是 0。"""
        s.id, s.x, s.n, s.head, s.floor, s.kind, s.note = id, x, n, head, floor, kind, note
        s.len = floor[-1][0]
        a = math.radians(head)
        s.dx, s.dn = math.cos(a), math.sin(a)
        s.lx, s.ln = -s.dn, s.dx            # 镜头看的方向（人的左手边）
        R[id] = s

    def at(s, d, side=0.0):
        """走到 d 米处，side 是往镜头里面偏多少米。返回 x, n, y"""
        return s.x + s.dx * d + s.lx * side, s.n + s.dn * d + s.ln * side, s.y(d)

    def y(s, d):
        f = s.floor
        if d <= f[0][0]: return f[0][1]
        for (a, ya), (b, yb) in zip(f, f[1:]):
            if d <= b: return ya + (yb - ya) * (d - a) / max(b - a, 1e-6)
        return f[-1][1]

    def end(s): return s.at(s.len)


def steps(d0, y0, d1, y1, n):
    """一级一级的台阶：n 级，每级先平再陡。"""
    o = []
    for i in range(n):
        a, b = d0 + (d1 - d0) * i / n, d0 + (d1 - d0) * (i + 1) / n
        ya, yb = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
        o += [(a + (b - a) * .62, ya), (b, yb)]
    return o


def chain(prev, id, head, floor, gap=0.0, turn_side=0.0, **k):
    """接在上一间的右头。gap = 两间之间往前空多少米（拐弯、门洞）。"""
    x, n, _ = prev.end()
    a = math.radians(prev.head)
    x += math.cos(a) * gap; n += math.sin(a) * gap
    return Room(id, x, n, head, floor, **k)


# ───────── 南岸：村子到残亭（五间能玩的，长短高低照游戏里 level.gd 的数，一格没动） ─────────
# 这一整段朝同一个方向，所以第一章里背景从头到尾不转。朝东偏北 18 度：出寨门那一下，塔正好落在画面右边三分之一的地方
PHI = 18.0
_a = math.radians(PHI); _u = (math.cos(_a), math.sin(_a)); _w = (-_u[1], _u[0])
MID7 = (78.0, -368.0)                       # 崖边路正中
_o = (MID7[0] - 100.5 * _u[0], MID7[1] - 100.5 * _u[1])          # 修锁铺左墙
def S_(d, side=0.0):                        # 南岸这条线上的点：离修锁铺左墙多远，往水那边偏多少
    return _o[0] + _u[0] * d + _w[0] * side, _o[1] + _u[1] * d + _w[1] * side
V2 = Room("V2", *S_(0), PHI, [(0, VIL), (13.4, VIL)])
V3 = Room("V3", *S_(13.4), PHI, [(0, VIL), (35.5, VIL)])
V4 = Room("V4", *S_(48.9), PHI, [(0, VIL), (1.7, VIL), (4.0, VIL + 1.34), (28.0, VIL + 1.34), (29.4, VIL + 2.33), (37.5, VIL + 2.33)])
V7 = chain(V4, "V7", PHI, [(0, VIL + 2.33), (24.2, VIL + 2.33), (28.2, VIL - .3)])
K1 = chain(V7, "K1", PHI, [(0, VIL - .3), (.8, VIL - .87), (37.1, VIL - .87)])
K2 = chain(K1, "K2", PHI, [(0, VIL - .87), (36.4, VIL - .87)])
V1 = Room("V1", *S_(-36.4), PHI, [(0, VIL), (36.4, VIL)], note="一直关着，真结局才开")

# ───────── 东岸：上路 ─────────
TOPB = 44.0                                 # 吊桥两头有多高
K3 = chain(K2, "K3", 44, [(0, VIL - .87), (7, VIL - .87)] + steps(7, VIL - .87, 86, TOPB, 6) + [(91.5, TOPB)])
K7 = chain(K3, "K7", 57, [(0, TOPB), (22, TOPB), (45, TOPB - 2.6), (66, TOPB - 3.6), (90, TOPB - 2.2), (112, TOPB - .6), (132.5, TOPB - .6)])
# ───────── 北岸：往西走，镜头朝南，隔着水看来时的路 ─────────
kx, kn, _ = K7.end()
NN_ = -161.0
K8 = Room("K8", kx - 5, NN_, 180, [(0, TOPB - .6), (11, TOPB - .8)] + steps(11, TOPB - .8, 142, PLAIN + 5, 10) + [(151, PLAIN + 4.4)])
Z1 = chain(K8, "Z1", 180, [(0, PLAIN + 4.4), (10, PLAIN + 2.0), (28, PLAIN + 4.6), (44, PLAIN + 5.2), (60, PLAIN + 2.4), (71, PLAIN)])
Z2 = chain(Z1, "Z2", 180, [(0, PLAIN), (14, PLAIN)] + steps(14, PLAIN, 62, PLAIN + 17, 11) + [(84, PLAIN + 17)] + steps(84, PLAIN + 17, 132, PLAIN, 11) + [(146, PLAIN)])
# ───────── 塔前：掉过头来往东走，镜头朝北，塔就在脸上。离塔脚七十来米，正好一百步 ─────────
Z5 = Room("Z5", Z2.end()[0] - 9, -130.0, 0, [(0, PLAIN), (41, PLAIN)])
Z6 = chain(Z5, "Z6", 0, [(0, PLAIN), (92, PLAIN)])

# ───────── 下路 ─────────
x, n, _ = K1.at(12, 34)
a = math.radians(PHI + 8)
F3 = Room("F3", x - 24 * math.cos(a), n - 24 * math.sin(a), PHI + 8, [(0, 1.4), (22, 1.4), (23.5, 1.9), (40, 1.9), (41.5, 1.3), (65.3, 1.3)])
F4 = chain(F3, "F4", 42, [(0, 1.3), (14, 1.3), (16, 2.4), (30, 2.4), (33, 3.6), (48, 3.6), (52, 2.2), (70, 2.2), (73, 1.2), (97, 1.2)])
# 雾涧底和吊桥是同一间房，上下两条路叠在一起
K7b = Room("K7b", *K7.at(40)[:2], K7.head, [(0, 1.2), (12, .8), (28, .9), (44, 1.6), (54, 1.2)])
# 两岸的崖脚往水里伸出十来米，水巷和涧底都走在崖脚外头的水面上
F7 = Room("F7", K7.at(94)[0] - 6.5, NN_ - 31, 180, [(0, 1.2), (24, 1.2), (26, .9), (60, .9), (62, 1.5), (104.5, 1.5)])
F9 = chain(F7, "F9", 161, [(0, 1.2)] + steps(2, 1.2, 60, PLAIN + 3.2, 9) + [(71, PLAIN + 3.4)])

# ───────── 岔路 ─────────
V5 = Room("V5", *S_(16.0, 25), PHI, [(0, VIL + 6.0), (27, VIL + 6.0)])
V6 = Room("V6", *S_(45.4, 25), PHI, [(0, VIL + 6.6), (4, VIL + 7.2), (40, VIL + 7.2), (44, VIL + 6.6)])
F1 = Room("F1", *S_(37.4, 3.5), PHI, [(0, -13.0), (17, -13.0)], kind="shaft")
F2 = Room("F2", *S_(54.4, 5), PHI + 14, [(0, -12.5), (20, -11.5), (40, -10), (56, -5)], kind="under")
F5 = Room("F5", *F3.at(38, 9)[:2], F3.head, [(0, 8.0), (44, 8.0)])
F6 = Room("F6", *F4.at(20, 10)[:2], F4.head, [(0, -9.5), (45, -9.5)], kind="water")
F8 = Room("F8", F7.x - 6, F7.n - 6, 180, [(0, -13.0), (50, -14.5), (126, -14)], kind="water")
K4 = Room("K4", *K3.at(10, 14)[:2], 44, [(0, VIL + 9)] + [(a, VIL + 9 + (TOPB + 5 - VIL) * k / 6) for k in range(6) for a in ()] + sum([[(5 + 14 * k, VIL + 9 + 3.5 * k), (12 + 14 * k, VIL + 12.5 + 3.5 * k)] for k in range(6)], []) + [(91, VIL + 30)])
K5 = Room("K5", *K2.at(3, -7)[:2], PHI, [(0, VIL + 10.5), (33.6, VIL + 10.5)])
K6 = Room("K6", *K3.at(38, -3)[:2], 50, [(0, 17.0), (40, 14.5), (85, 16.5)], kind="under")
Z3 = Room("Z3", Z2.at(61)[0], Z2.n + 1, 180, [(0, PLAIN + .6), (28, PLAIN + .6)], kind="under")
Z4 = Room("Z4", Z1.at(30)[0], Z2.n + 17, 180, [(0, PLAIN + 3.6), (5, PLAIN + 3.6)] + steps(5, PLAIN + 3.6, 60, PLAIN + 21, 8) + [(100, PLAIN + 21)] + steps(100, PLAIN + 21, 150, PLAIN + 2, 8) + [(163, PLAIN)])

# ───────── 地下：永缀旧城，和地上一样绕着水走，四口井上下对齐 ─────────
UY = -70.0
U1 = Room("U1", *S_(-32, 4), PHI, [(0, UY), (15, UY)], kind="shaft")
U3 = Room("U3", *S_(-26, 14), PHI + 4, [(0, UY), (215, UY)], kind="under")
U4 = Room("U4", *S_(0, 22), PHI, [(0, UY - 32), (12.3, UY - 32)], kind="under")
x, n, _ = U3.end()
U5a = Room("U5", x + 12, n + 8, 56, [(0, UY - 6), (60, UY - 12), (164, UY - 14)], kind="under")
U2 = Room("U2", F8.at(5)[0], F8.n, 180, [(0, -44), (15, -44)], kind="shaft")
U5b = Room("U5b", U2.x - 2, NN_ + 4, 186, [(0, UY - 14), (120, UY - 12), (285, UY - 15)], kind="under")
U6 = Room("U6", Z3.at(10)[0], Z3.n, 180, [(0, UY + 20), (30, UY + 20)], kind="shaft")
U7 = Room("U7", -96.0, -60.0, 22, [(0, UY - 22), (90, UY - 32), (150, UY - 30), (200, UY - 24)], kind="under")
U8 = Room("U8", -6.0, 6.0, 0, [(0, UY + 8), (12, UY + 8)], kind="shaft")

SURFACE_MAIN = ["V2", "V3", "V4", "V7", "K1", "K2", "K3", "K7", "K8", "Z1", "Z2", "Z5", "Z6"]
LOWER = ["F3", "F4", "K7b", "F7", "F9"]


CTRL = {("F4", "K7b"): ((12, 9), (-13, 7))}           # 这一截绕开吊桥这头的崖脚，从水面上过


def between(a, b, k=12):
    """两间房中间拐过去的那一小截路，弯着接上。返回一串 (x, n, y)。"""
    p0, p3 = a.end(), b.at(0); L = math.hypot(p3[0] - p0[0], p3[1] - p0[1]); q = max(L * .55, 1.0)
    p1 = (p0[0] + a.dx * q, p0[1] + a.dn * q); p2 = (p3[0] - b.dx * q, p3[1] - b.dn * q); o = []
    if (a.id, b.id) in CTRL: u, v = CTRL[(a.id, b.id)]; p1 = (p0[0] + u[0], p0[1] + u[1]); p2 = (p3[0] + v[0], p3[1] + v[1])
    for i in range(k + 1):
        t = i / k; c = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
        o.append((sum(w * p[0] for w, p in zip(c, (p0, p1, p2, p3))), sum(w * p[1] for w, p in zip(c, (p0, p1, p2, p3))), p0[2] + (p3[2] - p0[2]) * (t * t * (3 - 2 * t))))
    return o


# 岔路、近路在地面上怎么接：(从哪间, 到哪间, 一串 (x, n, y), 怎么走)
def _p(i, d, s=0.0, y=None):
    q = R[i].at(d, s); return (q[0], q[1], q[2] if y is None else y)
def ZIGZAG():
    return [_p("K1", 12, 0), _p("K1", 12, 2.5), _p("K1", 21, 13.5, 20.0), _p("K1", 3, 18, 12.0), _p("K1", 18, 24, 5.5), _p("F3", 24)]
CONNECT = [
    ("K1", "F3", ZIGZAG(), "贴着崖壁的之字石阶"),
    ("V3", "V5", [_p("V3", 23.5, 0), _p("V3", 23.5, 4.5), _p("V5", 20.9, -4, VIL + 6)], "石阶"),
    ("V5", "V6", [_p("V5", 27), _p("V6", 0)], "平着过去"),
    ("V6", "V4", [_p("V6", 30.5, 0), _p("V6", 30.5, -4), _p("V4", 27, 4.5), _p("V4", 27, 0)], "石阶"),
    ("K3", "K4", [_p("K3", 2, 0), _p("K3", 2, 3), _p("K4", -4, 0), _p("K4", 0, 0)], "靠着坡的木梯"),
    ("K4", "K5", [_p("K4", 0, 0), _p("K3", 6, 6, VIL + 10), _p("K2", 36.6, -4, VIL + 10.5), _p("K5", 33.6)], "过街的跳板"),
    ("K5", "K2", [_p("K5", 1.5), _p("K2", 3.5, -3, VIL + 10.5), _p("K2", 3.5, 0)], "跳下去，单向"),
    ("F4", "F5", [_p("F4", 9, 0), _p("F4", 9, 2.2), _p("F5", 38, -2.4), _p("F5", 38)], "爬梯子"),
    ("F5", "F3", [_p("F5", 0), _p("F3", 34, 9, 6.0), _p("F3", 31, 2.5, 2.6), _p("F3", 31, 0)], "推倒的板子"),
    ("Z5", "Z4", [_p("Z5", 33, 0), _p("Z4", 163)], "平着过去"),
    ("Z4", "Z1", [_p("Z4", 0), _p("Z1", 30)], "石阶"),
    ("Z6", "T11", [_p("Z6", 42, 0), (0, -66, PLAIN), (0, -56, PLAIN + 1.6), (0, -46, PLAIN + 1.6)], "朝着塔门走进去"),
]
# (上一间, 下一间)：接头超过两米的几处
TURNS = [("K7", "K8"), ("Z2", "Z5"), ("F4", "K7b"), ("K7b", "F7"), ("F9", "Z1")]


def merge():
    """泥滩石阶从水边上来，在枯灰岗半腰并进去。"""
    e = R["F9"].end(); d = R["Z1"].x - e[0] + 9; q = R["Z1"].at(d); m = R["Z1"].at(d - 2, 5.0)
    return [e, (m[0], m[1], (e[2] + q[2]) / 2), q]

# ───────── 烛塔：照 tower.py 的胖瘦，朝北看，往右（东）歪 ─────────
from tower import hw as _hw, LEAN, TOP, TIPH, EYE
TB = PLAIN                                  # 塔脚多高
tw = lambda h: _hw(h) * SW                  # 离塔脚 h 屏高那儿的半宽，米
tc = lambda h: LEAN * h * SW                # 那儿的中轴往东偏多少
ty = lambda h: TB + h * SH


def lens(d, k=504.0, p=1.54):
    """镜头把远处拉开多少倍：近处一比一，越远拉得越开。"""
    return 1 + (d / k) ** p


if __name__ == "__main__":
    tot = 0
    for i in SURFACE_MAIN:
        r = R[i]; a = r.at(0); b = r.end(); tot += r.len
        print("%-3s %-8s 朝%4.0f 长%5.1f  (%.0f,%.0f,%.0f) → (%.0f,%.0f,%.0f)" % (i, "", r.head, r.len, *a, *b))
    print("主路上路全长 %.0f 米，跑 %.0f 秒" % (tot, tot / 4.375))
    prev = None
    for i in SURFACE_MAIN:
        r = R[i]
        if prev:
            a, b = prev.end(), r.at(0)
            print("接缝 %s→%s 水平差 %.1f 高差 %.1f" % (prev.id, i, math.hypot(a[0] - b[0], a[1] - b[1]), b[2] - a[2]))
        prev = r
