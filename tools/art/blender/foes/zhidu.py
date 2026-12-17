"""《烛城》城外区①常规精英【滞渡】：半截翘首残舟 + 两侧宽扁墨桨 + 船尾湿黑缆绳拖着一根斜立断木桩（d004 设计稿 E）。

跑法（仓库根目录）：
  SAMPLES=12 tools/art/bin/blender-py tools/art/blender/foes/zhidu.py 输出目录 [动作 ...] [--still 图.png 动作 秒]
  python3 tools/art/blender/foes/pack_foe.py 输出目录 图集目录 zhidu
概念图：交接\\概念图\\c006\\图\\15_E_*.png（弯月翘首、两点舟腔核光）；概念图里船尾是铁链，按设计稿改成泡湿的缆绳。

做法（foekit 之外自己加的）：
  · 船壳是“马蹄形截面”放样的开口壳（外皮 + 内皮 + 船舷厚度），两头收窄翘起；船首弯月钩、船尾系缆桩、船舷护条、
    几根断掉支出船舷的船肋、两条船板缝（中形），下缘一圈墨浪（晕边档）和一排滴墨；舟腔外侧两点淡核光。
  · 船、缆绳、木桩是三个网格挂在同一副骨架上：二阶段木桩钉在地上以后，游戏里木桩单独画（zhuang 那张图）、缆绳游戏里实时画，
    所以二阶段的动作（带 2 的）只烘船，木桩那张只烘木桩。
  · 缆绳 + 木桩是一条小小的“绳子物理”（位置约束 + 重力 + 地面摩擦，60Hz），船怎么动它就怎么被拖、被甩；
    要它按设计走的时候（搁浅时钉在岸上、甩尾抡圆、钉桩）用关键帧里的 _pin/_fx/_fz/_sa 把木桩拽到指定位置。
  · 侧翻用整副骨架绕 X 轴滚（_roll），这是侧视骨架做不到的那一下。
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foekit as K  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

rng = random.Random(1218)

# ---------------------------------------------------------------- 尺寸（米）
HALF_L = 1.3            # 船长 2.6
ROPE_N = 8
ROPE_SEG = 0.27         # 缆绳 2.16 米
TIE = (1.30, -0.05, 0.98)       # 船尾系缆点
ST_LEN = 1.05           # 木桩：系绳处 → 桩脚
ST_TOP = 0.17           # 系绳处往上还有一截断头


def gun(x):
    """船舷高度（船首一侧翘得更高）"""
    u = x / HALF_L
    return 0.72 + 0.26 * u ** 4 + (0.10 * u * u if u < 0 else 0.0)


def keel(x):
    u = abs(x / HALF_L)
    return -0.08 + 0.50 * u ** 2.6


def beam(x):
    u = min(abs(x / HALF_L), 0.999)
    return 0.42 * (1 - u ** 2.2) ** 0.6 + 0.035


def hull_w(x):
    """船身权重：前半 hull_f、后半 hull_b，中间 0.5 米过渡"""
    t = min(max((x + 0.25) / 0.5, 0.0), 1.0)
    if t <= 0.0:
        return {"hull_f": 1.0}
    if t >= 1.0:
        return {"hull_b": 1.0}
    return {"hull_f": 1 - t, "hull_b": t}


def loft(M, rings, weights, mat="ink", cap=(True, True)):
    n = len(rings)
    m = len(rings[0])
    base = len(M.v)
    for i, ring in enumerate(rings):
        for p in ring:
            M.v.append(Vector(p))
            M.w.append(weights[i])
    mi = M._mi(mat)
    for i in range(n - 1):
        for j in range(m):
            q = base + i * m + j
            r = base + i * m + (j + 1) % m
            M.f.append((q, r, r + m, q + m))
            M.fm.append(mi)
    if cap[0]:
        M.f.append(tuple(base + j for j in reversed(range(m))))
        M.fm.append(mi)
    if cap[1]:
        M.f.append(tuple(base + (n - 1) * m + j for j in range(m)))
        M.fm.append(mi)


def build_boat():
    M = K.Mesh()
    # 船壳：马蹄形截面放样（外皮 φ 0→π，内皮 π→0）
    rings, ws = [], []
    NS = 17
    xs = [-1.20 + 2.44 * (i / (NS - 1)) for i in range(NS)]
    T = 0.05
    for x in xs:
        g, k, b = gun(x), keel(x), beam(x)
        ring = []
        m = 9
        for j in range(m + 1):
            ph = math.pi * j / m
            wob = 1.0 + 0.04 * math.sin(x * 7.0 + j)          # 板子不是绝对平的
            ring.append((x, -b * math.cos(ph) * wob, g - (g - k) * math.sin(ph) ** 0.85))
        for j in range(m, -1, -1):
            ph = math.pi * j / m
            bi = max(b - T, 0.01)
            ring.append((x, -bi * math.cos(ph), g - 0.015 - (g - k - T) * math.sin(ph) ** 0.85))
        rings.append(ring)
        ws.append(hull_w(x))
    loft(M, rings, ws, "ink")

    # 船首：弯月钩（从船头收口处往上翘、往回勾）
    M.path([(-1.18, 0, 0.42, 0.10, 0.08), (-1.30, 0, 0.80, 0.085, 0.07), (-1.38, 0, 1.18, 0.07, 0.055),
            (-1.36, 0, 1.47, 0.055, 0.045), (-1.24, 0, 1.64, 0.045, 0.038), (-1.10, 0, 1.63, 0.035, 0.03),
            (-1.03, 0, 1.53, 0.022, 0.02)], 22, seg=10, mat="ink", weights={"hull_f": 1.0}, rough=0.06, seed=3)
    # 船尾：短系缆桩 + 收口
    M.path([(1.18, 0, 0.40, 0.10, 0.08), (1.29, 0, 0.75, 0.075, 0.06), (1.32, 0, 1.00, 0.06, 0.055),
            (1.31, 0, 1.10, 0.05, 0.05)], 12, seg=10, mat="ink", weights={"hull_b": 1.0}, rough=0.05, seed=5)
    M.blob((1.31, 0, 1.11), 0.055, {"hull_b": 1.0}, rng, mat="ink", rough=0.2)
    # 缆绳在船尾桩上绕的两圈
    for k, z in enumerate((0.93, 1.01)):
        pts = []
        for j in range(13):
            a = 2 * math.pi * j / 12
            pts.append((1.31 + 0.075 * math.cos(a), 0.075 * math.sin(a), z + 0.015 * math.sin(a + k)))
        M.tube([(p[0], p[1], p[2], 0.026, 0.026) for p in pts], seg=6, mat="ink_wet", weights={"hull_b": 1.0}, cap=(False, False))

    # 船舷护条（两侧）
    for side in (-1, 1):
        ctrl = []
        for i in range(9):
            x = -1.12 + 2.30 * i / 8
            ctrl.append((x, side * (beam(x) + 0.012), gun(x) + 0.01, 0.034, 0.03))
        M.path(ctrl, 30, seg=8, mat="ink", chain=[("hull_f", 3.5), ("hull_b", 8)], rough=0.12, seed=side * 2)
    # 两条船板缝（外皮上的细棱）
    for frac in (0.38, 0.68):
        ctrl = []
        for i in range(9):
            x = -1.05 + 2.15 * i / 8
            g, k, b = gun(x), keel(x), beam(x)
            ph = math.asin(min(frac, 0.999))
            z = g - (g - k) * math.sin(ph) ** 0.85 * 1.0
            ctrl.append((x, -b * math.cos(ph) - 0.01, z, 0.014, 0.012))
        M.path(ctrl, 26, seg=6, mat="ink", chain=[("hull_f", 3.5), ("hull_b", 8)])
    # 断掉、支出船舷的船肋（半截残舟）：近侧三根、远侧两根，上端是撕开的断茬
    for x, side, h, lean in ((-0.62, -1, 0.26, -0.05), (-0.08, -1, 0.16, 0.06), (0.46, -1, 0.30, 0.10),
                             (-0.35, 1, 0.22, 0.04), (0.78, 1, 0.20, -0.06)):
        b, g = beam(x), gun(x)
        M.path([(x, side * (b - 0.02), g - 0.18, 0.030, 0.026), (x + lean * 0.5, side * (b + 0.005), g + h * 0.5, 0.027, 0.024),
                (x + lean, side * (b - 0.01), g + h, 0.012, 0.012)], 8, seg=6, mat="ink", weights=hull_w(x), rough=0.25, seed=x * 10)
        M.blob((x + lean * 0.8, side * (b - 0.01), g + h * 0.85), 0.022, hull_w(x), rng, mat="ink", rough=0.5, rings=3, seg=6)
    # 船舷中间一段塌下去的缺口（剪影上的一个“断”）：用一块墨团压出凹陷边缘
    M.blob((0.18, -0.30, gun(0.18) - 0.03), 0.07, hull_w(0.18), rng, mat="ink_edge", squash=(2.2, 0.5, 0.6), rough=0.4)

    # 舟腔两点淡核光（近侧船身下半、偏前）
    for x, z, r in ((-0.36, 0.22, 0.03), (-0.13, 0.18, 0.026)):
        bb = beam(x)
        M.blob((x, -(bb * 0.93), z), r, hull_w(x), rng, mat="core", squash=(1.0, 0.6, 0.85), rough=0.15, rings=5, seg=10)

    # 船底一排滴墨（自带小骨，弹簧垂）
    for i in range(11):
        x = -0.95 + 1.9 * i / 10 + rng.uniform(-0.05, 0.05)
        k = keel(x)
        side = -1 if i % 2 == 0 else 1
        y = side * beam(x) * 0.7
        M.strand((x, y, k + 0.18), rng.uniform(0.10, 0.28), rng.uniform(0.018, 0.03), "hull_f" if x < 0 else "hull_b",
                 rng, sway=0.02, bead=(i % 3 == 0))
    # 船舷外侧挂下来的墨丝（上半段）
    for x in (-0.85, -0.45, 0.22, 0.65, 1.0):
        b, g = beam(x), gun(x)
        M.strand((x, -(b + 0.02), g - 0.02), rng.uniform(0.22, 0.42), 0.02, "hull_f" if x < 0 else "hull_b", rng,
                 sway=0.015, bead=True)

    # 墨浪：船身下缘一圈翻涌的墨（晕边档），前后各一根骨，冲的时候船头那团拉长成船首浪
    for i in range(19):
        x = -1.55 + 3.1 * i / 18 + rng.uniform(-0.06, 0.06)
        r = rng.uniform(0.07, 0.22) * (0.75 if abs(x) > 1.2 else 1.0)
        z = -0.06 + rng.uniform(0.0, 0.05) - (0.04 if r < 0.12 else 0.0)
        bone = "wave_f" if x < 0 else "wave_b"
        side = -1 if i % 3 else 1
        M.blob((x, side * (beam(min(max(x, -1.2), 1.2)) * 0.7 + 0.04), z), r, {bone: 1.0}, rng, mat="ink_edge",
               squash=(rng.uniform(1.5, 2.3), 1.3, rng.uniform(0.38, 0.6)), rough=0.45, rings=5, seg=10)
    # 浪尖甩起来的几粒墨
    for x, z, r in ((-1.42, 0.16, 0.03), (-1.55, 0.09, 0.022), (1.38, 0.12, 0.026), (-0.6, 0.12, 0.02), (0.7, 0.11, 0.018)):
        M.blob((x, -0.5, z), r, {"wave_f" if x < 0 else "wave_b": 1.0}, rng, mat="ink_edge", squash=(1, 1, 1.3), rough=0.3, rings=4, seg=8)

    # 两支宽扁墨桨：近侧前桨、远侧后桨；桨杆过船舷的桨栓处是转轴，上头是握把，下头是宽桨叶
    def oar(name, pivot, handle, end, y):
        px, pz = pivot
        hx, hz = handle
        ex, ez = end
        dx, dz = ex - px, ez - pz
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        bs = 0.52                                   # 桨叶从离桨梢 0.52 米处开始
        bx, bz = ex - ux * bs, ez - uz * bs
        # 握把 + 桨杆（到桨叶起点）
        M.slab([(hx, y, hz, 0.026, 0.024), (px, y, pz, 0.030, 0.028), (bx, y, bz, 0.032, 0.026)], seg=10, mat="ink",
               weights=[{name: 1.0}, {name: 1.0}, {name: 1.0}], sq=0.4)
        M.blob((hx, y, hz), 0.038, {name: 1.0}, rng, mat="ink", rough=0.15, rings=4, seg=8)
        # 桨叶：宽、扁、末端圆钝，边缘不齐
        bl = []
        for i in range(6):
            t = i / 5
            w = 0.035 + 0.10 * math.sin(min(t * 1.25, 1.0) * math.pi * 0.5) - (0.03 * t ** 3)
            bl.append((bx + ux * bs * t, y, bz + uz * bs * t, w, 0.022 - 0.006 * t))
        bw = [{name: 1.0} if i == 0 else ({name: 0.5, name + "b": 0.5} if i == 1 else {name + "b": 1.0}) for i in range(6)]
        M.slab(bl, seg=12, mat="ink", weights=bw, sq=0.3, rough=0.12, seed=len(name))
        # 桨栓（船舷上的一截木栓 + 绑绳）
        M.blob((px, y * 0.92, pz), 0.045, {"hull_f" if px < 0 else "hull_b": 1.0}, rng, mat="ink", squash=(0.8, 1.2, 1.2), rough=0.2)
        # 桨叶垂墨
        for k in range(3):
            t = 0.55 + 0.2 * k
            M.strand((bx + ux * bs * t + 0.06 * (k - 1), y, bz + uz * bs * t - 0.02), rng.uniform(0.08, 0.18), 0.016,
                     name + "b", rng, sway=0.01, bead=(k == 1))
        return (px, 0, pz), (ex, 0, ez), (bx, 0, bz)

    oF = oar("oarF", (-0.50, 0.80), (-0.31, 1.42), (-0.98, -0.14), -0.50)
    oB = oar("oarB", (0.52, 0.80), (0.33, 1.42), (1.00, -0.14), 0.50)
    return M, oF, oB


def build_rope():
    M = K.Mesh()
    pts = []
    n = 40
    for i in range(n):
        t = i / (n - 1)
        x = TIE[0] + ROPE_N * ROPE_SEG * t
        r = 0.030 * (1.0 + 0.12 * math.sin(i * 1.7))          # 泡胀不匀的湿麻绳
        pts.append((x, TIE[1], TIE[2], r, r))
    ws = [K.blend_chain([("r%d" % (k + 1), k + 1) for k in range(ROPE_N)], i / (n - 1) * ROPE_N, width=0.5) for i in range(n)]
    M.tube(pts, seg=7, mat="ink_wet", weights=ws, groove=0.15, seed=2)
    return M


def build_stake():
    M = K.Mesh()
    hx, hz = TIE[0] + ROPE_N * ROPE_SEG, TIE[2]
    y = TIE[1]
    # 方木桩（圆角）、上头斜着断开、脚下削尖
    top = hz + ST_TOP
    foot = hz - ST_LEN
    sl = [(hx, y, foot - 0.02, 0.025, 0.025), (hx, y, foot + 0.12, 0.068, 0.064), (hx + 0.005, y, hz - 0.45, 0.082, 0.078),
          (hx, y, hz, 0.084, 0.080), (hx - 0.004, y, top - 0.08, 0.082, 0.078), (hx - 0.02, y, top - 0.02, 0.06, 0.07)]
    M.slab(sl, seg=12, mat="ink", weights={"st": 1.0}, sq=0.3, rough=0.08, seed=7)
    # 断茬：几根劈开的木刺
    # 断头是斜着劈开的：一侧高出一根长木刺，另一侧矮茬
    M.path([(hx - 0.045, y, top - 0.06, 0.04, 0.06), (hx - 0.05, y, top + 0.08, 0.026, 0.04), (hx - 0.035, y, top + 0.2, 0.006, 0.01)],
           8, seg=6, mat="ink", weights={"st": 1.0}, rough=0.2, seed=1)
    M.path([(hx + 0.04, y + 0.02, top - 0.04, 0.03, 0.04), (hx + 0.06, y, top + 0.04, 0.012, 0.02)], 5, seg=6, mat="ink", weights={"st": 1.0})
    # 桩头暗苔（晕边档偏亮一点：V 2.0–2.6）
    for k in range(4):
        M.blob((hx + rng.uniform(-0.07, 0.07), y - 0.07, top - 0.02 - 0.07 * k), rng.uniform(0.035, 0.05), {"st": 1.0}, rng,
               mat="paper", squash=(1.3, 0.6, 0.8), rough=0.45, rings=4, seg=8)
    # 缆绳在桩上缠的两圈
    for k, z in enumerate((hz + 0.02, hz - 0.07)):
        pts = []
        for j in range(13):
            a = 2 * math.pi * j / 12
            pts.append((hx + 0.10 * math.cos(a), y + 0.10 * math.sin(a), z + 0.02 * math.sin(a + 1.3 * k)))
        M.tube([(p[0], p[1], p[2], 0.027, 0.027) for p in pts], seg=6, mat="ink_wet", weights={"st": 1.0}, cap=(False, False))
    # 桩身上挂的两缕墨
    M.strand((hx - 0.08, y - 0.03, hz - 0.1), 0.25, 0.018, "st", rng, own_bone=False, bead=True)
    M.strand((hx + 0.07, y - 0.03, hz - 0.3), 0.18, 0.016, "st", rng, own_bone=False)
    return M


# ---------------------------------------------------------------- 骨架
def bones(oF, oB):
    B = {
        "root": ((0, 0, 0), (0, 0, 0.35), None),
        "hull_f": ((0, 0, 0.35), (-1.2, 0, 0.55), "root"),
        "hull_b": ((0, 0, 0.35), (1.2, 0, 0.55), "root"),
        "wave_f": ((0, 0, 0.02), (-1.0, 0, 0.02), "root"),
        "wave_b": ((0, 0, 0.02), (1.0, 0, 0.02), "root"),
        "oarF": (oF[0], oF[2], "hull_f"),
        "oarFb": (oF[2], oF[1], "oarF"),
        "oarB": (oB[0], oB[2], "hull_b"),
        "oarBb": (oB[2], oB[1], "oarB"),
    }
    prev = "hull_b"
    for k in range(ROPE_N):
        x0 = TIE[0] + ROPE_SEG * k
        B["r%d" % (k + 1)] = ((x0, 0, TIE[2]), (x0 + ROPE_SEG, 0, TIE[2]), prev)
        prev = "r%d" % (k + 1)
    hx = TIE[0] + ROPE_N * ROPE_SEG
    B["st"] = ((hx, 0, TIE[2]), (hx, 0, TIE[2] - ST_LEN), prev)
    return B


KP = {
    "prow": ("hull_f", 1.0), "stern": ("hull_b", 1.0), "mid": ("root", 1.0), "base": ("root", 0.0),
    "hook": ("hull_f", 1.0),
    "oarF_e": ("oarFb", 1.0), "oarB_e": ("oarBb", 1.0), "oarF_p": ("oarF", 0.0),
    "tie": ("r1", 0.0), "stake_h": ("st", 0.0), "stake_f": ("st", 1.0), "stake_m": ("st", 0.5),
    "core": ("hull_f", 0.22),
}
for _k in range(ROPE_N):
    KP["n%d" % _k] = ("r%d" % (_k + 1), 0.0)
KP["n%d" % ROPE_N] = ("st", 0.0)


# ---------------------------------------------------------------- 2D 正向运动学 + 缆绳物理
class Rope:
    """缆绳 8 节 + 木桩（头、脚两个重点），位置约束解；地面摩擦；可以被关键帧拽住（pin）。"""
    G = 9.8

    def __init__(self, allb):
        self.allb = allb
        self.order = []
        seen = set()

        def visit(b):
            if b in seen:
                return
            p = allb[b][2]
            if p:
                visit(p)
            seen.add(b)
            self.order.append(b)
        for b in allb:
            visit(b)
        self.reset()

    def reset(self):
        self.P = None
        self.clip = None
        self.count = 0
        self.drift0 = 0.0

    def fk(self, ang, root, rot):
        """每根骨头头部的世界位置 (x, z) 和累计转角（度）。"""
        H, A = {}, {}
        for b in self.order:
            h, t, p = self.allb[b]
            if not p:
                A[b] = ang.get(b, 0.0) + rot
                H[b] = (h[0] + root[0], h[2] + root[1])
            else:
                hp = self.allb[p][0]
                a = math.radians(A[p])
                dx, dz = h[0] - hp[0], h[2] - hp[2]
                H[b] = (H[p][0] + dx * math.cos(a) - dz * math.sin(a), H[p][1] + dx * math.sin(a) + dz * math.cos(a))
                A[b] = A[p] + ang.get(b, 0.0)
        return H, A

    def init(self, p0):
        self.P = []
        for k in range(ROPE_N + 1):
            self.P.append([p0[0] + ROPE_SEG * k, max(p0[1] - 0.1 * k, 0.05)])
        h = self.P[-1]
        self.P.append([h[0] + 0.3, max(h[1] - ST_LEN, 0.0)])
        self.Q = [list(p) for p in self.P]

    def step(self, p0, pin, tgt, dt=1.0 / 60):
        if self.P is None:
            self.init(p0)
        P, Q = self.P, self.Q
        n = len(P)
        inv = [0.0] + [8.0] * (ROPE_N - 1) + [0.6, 0.6]
        # Verlet
        for i in range(1, n):
            vx = (P[i][0] - Q[i][0]) * 0.985
            vz = (P[i][1] - Q[i][1]) * 0.985
            Q[i] = [P[i][0], P[i][1]]
            P[i] = [P[i][0] + vx, P[i][1] + vz - self.G * dt * dt]
        P[0] = [p0[0], p0[1]]
        Q[0] = [p0[0], p0[1]]
        L = [ROPE_SEG] * ROPE_N + [ST_LEN]
        for it in range(40):
            for i in range(n - 1):
                a, b = P[i], P[i + 1]
                dx, dz = b[0] - a[0], b[1] - a[1]
                d = math.hypot(dx, dz) or 1e-6
                wa, wb = inv[i], inv[i + 1]
                if wa + wb == 0:
                    continue
                c = (d - L[i]) / d / (wa + wb)
                a[0] += dx * c * wa
                a[1] += dz * c * wa
                b[0] -= dx * c * wb
                b[1] -= dz * c * wb
            # 地面：绳子贴地、桩脚不入地（除非被钉住）；贴地的点横向摩擦
            for i in range(1, n):
                floor = 0.03 if i <= ROPE_N else 0.0
                if i == ROPE_N:
                    floor = 0.06
                if P[i][1] < floor:
                    P[i][1] = floor
                    P[i][0] = Q[i][0] + (P[i][0] - Q[i][0]) * 0.55
            if pin > 0.0 and tgt is not None:
                for i, tp in ((ROPE_N, tgt[0]), (ROPE_N + 1, tgt[1])):
                    P[i][0] += (tp[0] - P[i][0]) * pin
                    P[i][1] += (tp[1] - P[i][1]) * pin
        if pin >= 0.999 and tgt is not None:
            for i in (ROPE_N, ROPE_N + 1):
                Q[i] = [P[i][0], P[i][1]]
        return P


def rope_angles(P, A_parent_tie):
    """粒子 → 缆绳各节和木桩相对父骨的转角。A_parent_tie：r1 的父骨（hull_b）累计转角。"""
    out = {}
    prev = A_parent_tie
    for k in range(ROPE_N):
        a, b = P[k], P[k + 1]
        w = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        out["r%d" % (k + 1)] = K.angdiff(w, prev)     # 静止角 0
        prev = w
    a, b = P[ROPE_N], P[ROPE_N + 1]
    w = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    out["st"] = K.angdiff(w - (-90.0), prev)          # 木桩静止角 -90
    return out


# ---------------------------------------------------------------- 动作
def kf(t, pose=None, root=(0, 0), rot=0.0, ease="io", scale=None):
    return {"t": t, "pose": dict(pose or {}), "root": root, "rot": rot, "ease": ease, "scale": dict(scale or {})}


def P_(**kw):
    """姿势简写：桨用 F/B（整支桨绕桨栓转）、Fb/Bb（桨叶弯）、hf/hb（船身前后两半俯仰）、木桩 pin/fx/fz/sa、roll。"""
    m = {"F": "oarF", "B": "oarB", "Fb": "oarFb", "Bb": "oarBb", "hf": "hull_f", "hb": "hull_b",
         "pin": "_pin", "fx": "_fx", "fz": "_fz", "sa": "_sa", "roll": "_roll", "wf": "wave_f", "wb": "wave_b", "taut": "_taut"}
    return {m.get(k, k): v for k, v in kw.items()}


MOOR = dict(pin=1.0, fx=3.05, fz=-0.14, sa=96.0)          # 搁浅时：木桩钉在岸上（船尾后面 1.75 米），稍往后仰
DROP = dict(pin=0.0, fx=3.05, fz=0.0, sa=150.0)           # 放开：物理拖
PLANT = dict(pin=1.0, fx=2.55, fz=-0.16, sa=97.0)         # 半血钉桩钉下的地方（船尾后 1.25 米）


def clips():
    C = {}
    # 搁浅伪装：船斜搁着，桨歪在水里，木桩钉在岸上、缆绳松垂；慢慢起伏（循环）
    base = P_(F=8, B=-6, hf=-2, hb=3, **MOOR)
    C["idle"] = {"len": 1.6, "loop": True, "keys": [
        kf(0.0, base, root=(0, -0.05), rot=-3.0),
        kf(0.8, dict(base, **P_(F=10, B=-4, hf=-1, hb=2)), root=(0, -0.03), rot=-2.2),
        kf(1.6, base, root=(0, -0.05), rot=-3.0)]}
    # 浮起拔桩（开打）：墨浪涨起把船托高，双桨插水一搅，木桩被缆绳连根拔起拖进来
    C["rise"] = {"len": 1.5, "keys": [
        kf(0.0, base, root=(0, -0.05), rot=-3.0),
        kf(0.35, dict(base, **P_(F=-6, B=8)), root=(0, 0.10), rot=2.0, ease="out", scale={"wave_f": 1.25, "wave_b": 1.25}),
        kf(0.62, P_(F=28, B=-24, Fb=-10, Bb=10, hf=3, hb=-2, pin=1.0, fx=3.05, fz=-0.14, sa=96.0), root=(0, 0.14), rot=4.0, ease="in",
           scale={"wave_f": 1.3, "wave_b": 1.3}),
        kf(0.78, P_(F=-22, B=20, Fb=12, Bb=-12, hf=-2, hb=1, pin=1.0, fx=2.85, fz=0.45, sa=125.0), root=(-0.15, 0.08), rot=-3.0, ease="snap"),
        kf(0.86, P_(F=-18, B=16, pin=0.0, fx=2.85, fz=0.45, sa=125.0), root=(-0.18, 0.06), rot=-2.0, ease="lin"),
        kf(1.5, P_(F=0, B=0, pin=0.0), root=(0, 0.0), rot=0.0, ease="io")], "events": [(0.30, "splash@prow"), (0.78, "burst@stake_f")]}
    # 战斗待机（一阶段）：浮在墨浪上、木桩躺在船尾后面
    fl = P_(F=4, B=-4, pin=0.0)
    C["float"] = {"len": 1.6, "loop": True, "keys": [
        kf(0.0, fl, root=(0, 0.02), rot=0.0), kf(0.8, dict(fl, **P_(F=7, B=-7, hf=1, hb=-1)), root=(0, 0.06), rot=1.4),
        kf(1.6, fl, root=(0, 0.02), rot=0.0)]}
    # 划水移动（循环，往前 0.9 米）：两桨交替回划
    C["walk"] = {"len": 1.0, "loop": True, "move": -0.9, "keys": [
        kf(0.0, P_(F=-24, B=-34, Fb=8, Bb=8, pin=0.0), root=(0, 0.05), rot=1.0),
        kf(0.45, P_(F=26, B=22, Fb=-10, Bb=-10, pin=0.0), root=(0, 0.0), rot=-1.5, ease="in"),
        kf(1.0, P_(F=-24, B=-34, Fb=8, Bb=8, pin=0.0), root=(0, 0.05), rot=1.0, ease="out")],
        "events": [(0.45, "splash@oarF_e")]}
    # 双桨划冲（重击，不亮）：起手 0.28 船首下压、双桨后插 → 预警 0.48 墨浪翻白浪线、桨绷沉 → 冲（游戏里按 10 米/秒推，判定跟着船头走）
    C["chong_qi"] = {"len": 0.76, "keys": [
        kf(0.0, fl, root=(0, 0.02)),
        kf(0.28, P_(F=-36, B=-40, Fb=14, Bb=14, hf=3, hb=-2, pin=0.0), root=(0.18, -0.06), rot=6.0, ease="out",
           scale={"wave_f": 1.35, "wave_b": 1.1}),
        kf(0.76, P_(F=-44, B=-48, Fb=18, Bb=18, hf=4, hb=-3, pin=0.0), root=(0.26, -0.09), rot=7.5, ease="io",
           scale={"wave_f": 1.5, "wave_b": 1.1})], "events": [(0.30, "splash@prow"), (0.55, "drip@oarF_e")]}
    C["chong"] = {"len": 0.5, "loop": True, "move": -5.0, "keys": [           # move 只给弹簧/缆绳感受速度，打包后改成 0
        kf(0.0, P_(F=46, B=50, Fb=-16, Bb=-16, hf=-2, pin=0.0), root=(0.0, 0.06), rot=-5.0, scale={"wave_f": 1.9, "wave_b": 0.8}),
        kf(0.25, P_(F=42, B=46, Fb=-12, Bb=-12, hf=-3, pin=0.0), root=(0.0, 0.09), rot=-6.0, scale={"wave_f": 2.0, "wave_b": 0.8}),
        kf(0.5, P_(F=46, B=50, Fb=-16, Bb=-16, hf=-2, pin=0.0), root=(0.0, 0.06), rot=-5.0, scale={"wave_f": 1.9, "wave_b": 0.8})],
        "hits": [{"id": "chong", "t0": 0.0, "t1": 0.5, "dmg": 2, "heavy": True,
                  "box": {"kp": ["prow", "mid"], "grow": 0.3, "ground": True, "pad": [0.35, 0, 0.0, 0.5]}}]}
    # 收招 0.58：船首上翘急刹，往前滑 0.4 米
    C["chong_sha"] = {"len": 0.58, "move": -0.4, "keys": [
        kf(0.0, P_(F=46, B=50, Fb=-16, Bb=-16, hf=-2, pin=0.0), root=(0.0, 0.06), rot=-5.0, scale={"wave_f": 1.9, "wave_b": 0.8}),
        kf(0.18, P_(F=-30, B=-34, Fb=12, Bb=12, hf=-4, hb=2, pin=0.0), root=(-0.25, 0.10), rot=-11.0, ease="out",
           scale={"wave_f": 1.6, "wave_b": 1.0}),
        kf(0.58, P_(F=4, B=-4, pin=0.0), root=(-0.4, 0.02), rot=0.0, ease="io")], "events": [(0.12, "splash@prow")]}
    # 拖桩甩尾（轻击，亮金芒）：船尾一扭，缆绳把木桩抡成一圈横扫（侧面看是压扁的椭圆：先从船后低处扫到船前，再从上面绕回船后）
    def swing_pt(ph, sc=1.0):
        cx, cz = 1.15, 0.72
        hx = cx + 2.05 * math.cos(math.radians(ph))
        hz = cz + 0.42 * math.sin(math.radians(ph))
        d = 1.0 if math.cos(math.radians(ph)) >= 0 else -1.0
        return hx, hz, d
    keys = [kf(0.0, fl, root=(0, 0.02))]
    # 起手 0.20：船尾一沉，木桩被拽起来吊到船后
    keys.append(kf(0.20, P_(F=-14, B=-20, hf=-3, hb=-5, pin=1.0, fx=3.05, fz=0.25, sa=60.0), root=(0.05, 0.0), rot=4.0, ease="out"))
    # 预警 0.48：木桩吊在船后高处、桩脚朝外（金芒在桩脚）
    keys.append(kf(0.68, P_(F=-18, B=-26, hf=-4, hb=-7, pin=1.0, fx=3.55, fz=0.55, sa=165.0), root=(0.08, 0.02), rot=6.0, ease="io"))
    # 出手 0.22：沿椭圆下半扫到船前；桩身按朝向缩放（侧看朝镜头时变短）
    t0, t1 = 0.68, 0.90
    for k, ph in enumerate((-30, -70, -110, -150, -180)):
        hx, hz, d = swing_pt(ph)
        ln = max(0.30, abs(math.cos(math.radians(ph))))
        fx = hx + d * ST_LEN * ln
        keys.append(kf(t0 + (t1 - t0) * (k + 1) / 5, P_(F=10 + 6 * k, B=14 - 8 * k, hf=3, hb=6 - 2 * k, pin=1.0, fx=fx, fz=max(hz - 0.05, 0.12),
                                                        sa=(180.0 if d > 0 else 0.0), taut=1.0), root=(-0.12 * (k + 1) / 5, 0.04),
                       rot=6.0 - 3.0 * k, ease="lin", scale={"st": ln}))
    # 收招 0.50：从上面绕回船后（这一段在船身后面，不算伤害），落水
    for k, ph in enumerate((-220, -270, -320)):
        hx, hz, d = swing_pt(ph)
        ln = max(0.30, abs(math.cos(math.radians(ph))))
        keys.append(kf(0.90 + 0.30 * (k + 1) / 3, P_(F=6, B=-6, pin=1.0, fx=hx + d * ST_LEN * ln, fz=hz + 0.1, sa=(180.0 if d > 0 else 0.0), taut=1.0),
                       root=(-0.1, 0.03), rot=-4.0 + 2 * k, ease="lin", scale={"st": ln}))
    keys.append(kf(1.22, P_(F=4, B=-4, pin=0.0, fx=3.0, fz=0.6, sa=150.0), root=(-0.05, 0.02), rot=0.0, ease="lin"))
    keys.append(kf(1.40, fl, root=(0, 0.02), ease="io"))
    for kk in keys:
        kk["pose"].setdefault("_fx", 3.05)
        kk["pose"].setdefault("_fz", 0.0)
        kk["pose"].setdefault("_sa", 150.0)
    C["shuaiwei"] = {"len": 1.40, "keys": keys, "events": [(0.20, "glint@stake_f"), (0.80, "sweep@stake_f")],
                     "hits": [{"id": "shuaiwei", "t0": 0.68, "t1": 0.90, "dmg": 1, "heavy": False,
                               "box": {"kp": ["mid"], "grow": 0.0, "ground": True, "pad": [1.3, 0, 3.6, 0.85]}}]}
    # 折桨平切（一阶段近距，轻击亮金芒）：前桨从水里拔出来往后拧 → 横着往前平切
    C["qiejiang"] = {"len": 1.24, "keys": [
        kf(0.0, fl, root=(0, 0.02)),
        kf(0.16, P_(F=38, Fb=15, B=-6, hf=2, pin=0.0), root=(0.06, 0.02), rot=-2.0, ease="out"),
        kf(0.61, P_(F=50, Fb=20, B=-8, hf=3, pin=0.0), root=(0.12, 0.02), rot=-3.5, ease="io"),
        kf(0.70, P_(F=-60, Fb=-24, B=6, hf=-2, pin=0.0), root=(-0.22, 0.04), rot=4.0, ease="snap"),
        kf(0.79, P_(F=-72, Fb=-28, B=8, hf=-3, pin=0.0), root=(-0.30, 0.04), rot=5.0, ease="out"),
        kf(1.24, P_(F=4, B=-4, pin=0.0), root=(0, 0.02), rot=0.0, ease="io")],
        "events": [(0.16, "glint@oarF_e"), (0.70, "spit@oarF_e")],
        "hits": [{"id": "qiejiang", "t0": 0.61, "t1": 0.79, "dmg": 1, "heavy": False,
                  "box": {"kp": ["mid"], "grow": 0.0, "ground": True, "pad": [2.2, 0, 0.0, 0.95]}}]}
    # 受击：船身一颠（精英有霸体，这段只在待机 / 划水时挨刀才放）
    C["hit"] = {"len": 0.42, "keys": [
        kf(0.0, fl, root=(0, 0.02)),
        kf(0.08, P_(F=12, B=14, hf=-3, hb=3, pin=0.0), root=(0.10, 0.08), rot=-6.0, ease="snap"),
        kf(0.42, fl, root=(0, 0.02), ease="io")]}
    # 钉桩转场（半血）：缆绳一抡把木桩甩过头顶，倒插钉进船尾后面的石板缝（之后木桩不跟船走）
    def ring(phi, rad=1.6):
        hx = TIE[0] + rad * math.cos(math.radians(phi))
        hz = TIE[2] + rad * math.sin(math.radians(phi))
        fx = hx + ST_LEN * math.cos(math.radians(phi))
        fz = hz + ST_LEN * math.sin(math.radians(phi))
        return dict(pin=1.0, fx=fx, fz=fz, sa=phi + 180.0, taut=1.0)
    C["dingzhuang"] = {"len": 1.6, "keys": [
        kf(0.0, dict(fl, _fx=3.05, _fz=0.0, _sa=150.0), root=(0, 0.02)),
        kf(0.30, P_(F=-20, B=-26, hf=-3, hb=-6, **ring(-10)), root=(0.05, 0.0), rot=6.0, ease="out"),
        kf(0.48, P_(F=-24, B=-30, hf=-4, hb=-7, **ring(45)), root=(0.0, 0.05), rot=8.0, ease="io"),
        kf(0.62, P_(F=-26, B=-32, hf=-4, hb=-8, **ring(95)), root=(-0.05, 0.08), rot=9.0, ease="io"),
        kf(0.86, P_(F=-10, B=-20, hf=-2, hb=-4, pin=1.0, fx=2.43, fz=0.86, sa=97.0, taut=1.0), root=(-0.02, 0.06), rot=4.0, ease="in"),
        kf(0.98, P_(F=6, B=8, hf=2, hb=3, pin=1.0, fx=2.55, fz=-0.16, sa=97.0, taut=0.0), root=(0.0, -0.02), rot=-4.0, ease="snap"),
        kf(1.6, P_(F=4, B=-4, **PLANT), root=(0, 0.02), rot=0.0, ease="io")],
        "events": [(0.30, "splash@stern"), (0.98, "slam@stake_f"), (1.05, "shake")]}
    # 死（一阶段）：船身一歪、慢慢沉进墨里、顺水漂（之后游戏里化墨）
    C["death"] = {"len": 1.8, "move": -0.4, "keys": [
        kf(0.0, fl, root=(0, 0.02)),
        kf(0.25, P_(F=20, B=-24, Fb=10, hf=6, hb=-4, pin=0.0), root=(0.05, 0.05), rot=8.0, ease="snap"),
        kf(1.0, P_(F=36, B=-40, Fb=16, Bb=-16, hf=-4, hb=4, pin=0.0), root=(-0.2, -0.22), rot=-6.0, ease="io",
           scale={"wave_f": 1.4, "wave_b": 1.4}),
        kf(1.8, P_(F=44, B=-46, Fb=20, Bb=-20, hf=-6, hb=6, pin=0.0), root=(-0.4, -0.42), rot=-9.0, ease="io",
           scale={"wave_f": 1.6, "wave_b": 1.6})], "events": [(0.25, "burst@core"), (1.0, "drip@mid")]}

    # ---------------- 二阶段（只烘船：木桩钉在地上另画，缆绳游戏里实时画）
    # 绷停：冲到缆绳尽头被一把扯住，船尾往回一顿、船首翘起，整条船发颤（这 0.8 秒加回掠预警 0.4 秒 = 木桩暴露的 1.2 秒）
    C["beng"] = {"len": 0.8, "phase2": True, "keys": [
        kf(0.0, P_(F=46, B=50, Fb=-16, Bb=-16, hf=-2), root=(0.0, 0.06), rot=-5.0, scale={"wave_f": 1.9, "wave_b": 0.8}),
        kf(0.10, P_(F=-34, B=-30, Fb=18, Bb=18, hf=-6, hb=6), root=(0.30, 0.18), rot=-14.0, ease="snap", scale={"wave_f": 1.2, "wave_b": 1.5}),
        kf(0.22, P_(F=-24, B=-20, hf=-4, hb=4), root=(0.18, 0.10), rot=-6.0, ease="out"),
        kf(0.34, P_(F=-28, B=-24, hf=-5, hb=5), root=(0.24, 0.13), rot=-9.0, ease="io"),
        kf(0.48, P_(F=-26, B=-22, hf=-4, hb=4), root=(0.20, 0.11), rot=-7.0, ease="io"),
        kf(0.8, P_(F=-22, B=-18, hf=-3, hb=3), root=(0.18, 0.08), rot=-5.0, ease="io")],
        "events": [(0.10, "splash@stern"), (0.12, "shake")]}
    # 回掠（二阶段，轻击亮金芒）：被缆绳弹回来，倒着滑 3.0 米，后桨往身后扫
    C["tanfan"] = {"len": 1.30, "phase2": True, "move": 3.0, "keys": [
        kf(0.0, P_(F=-22, B=-18, hf=-3, hb=3), root=(0.18, 0.08), rot=-5.0),
        kf(0.40, P_(F=-10, B=-48, Bb=-20, hf=1, hb=-3), root=(0.24, 0.06), rot=-3.0, ease="io"),
        kf(0.55, P_(F=10, B=42, Bb=24, hf=-2, hb=3), root=(1.9, 0.10), rot=-7.0, ease="snap"),
        kf(0.70, P_(F=14, B=56, Bb=28, hf=-3, hb=4), root=(2.75, 0.06), rot=-6.0, ease="out"),
        kf(1.30, P_(F=4, B=-4), root=(3.0, 0.02), rot=0.0, ease="io")],
        "events": [(0.0, "glint@oarB_e"), (0.48, "splash@stern")],
        "hits": [{"id": "tanfan", "t0": 0.40, "t1": 0.70, "dmg": 1, "heavy": False,
                  "box": {"kp": ["stern", "mid"], "grow": 0.3, "ground": True, "pad": [0.1, 0, 0.55, 0.62]}}]}
    # 断缆侧翻：船一下翻到侧面（船底朝外），桨乱支，瘫在墨里 2.2 秒（游戏里拼：fan → fan_hold 循环 → fan_up）
    C["fan"] = {"len": 0.6, "phase2": True, "keys": [
        kf(0.0, P_(F=-22, B=-18), root=(0.18, 0.08), rot=-5.0),
        kf(0.22, P_(F=30, B=-30, Fb=20, Bb=-20, roll=-45.0, hf=4, hb=4), root=(0.1, 0.10), rot=8.0, ease="in"),
        kf(0.6, P_(F=58, B=-62, Fb=24, Bb=-24, roll=-78.0, hf=3, hb=3), root=(0.0, -0.10), rot=2.0, ease="out",
           scale={"wave_f": 1.4, "wave_b": 1.4})],
        "events": [(0.30, "burst@mid"), (0.32, "shake")]}
    C["fan_hold"] = {"len": 0.8, "loop": True, "phase2": True, "keys": [
        kf(0.0, P_(F=58, B=-62, Fb=24, Bb=-24, roll=-78.0, hf=3, hb=3), root=(0.0, -0.10), rot=2.0, scale={"wave_f": 1.4, "wave_b": 1.4}),
        kf(0.4, P_(F=62, B=-58, Fb=26, Bb=-22, roll=-76.0, hf=4, hb=2), root=(0.0, -0.13), rot=0.5, scale={"wave_f": 1.5, "wave_b": 1.45}),
        kf(0.8, P_(F=58, B=-62, Fb=24, Bb=-24, roll=-78.0, hf=3, hb=3), root=(0.0, -0.10), rot=2.0, scale={"wave_f": 1.4, "wave_b": 1.4})],
        "events": [(0.4, "drip@mid")]}
    C["fan_up"] = {"len": 0.8, "phase2": True, "keys": [
        kf(0.0, P_(F=58, B=-62, Fb=24, Bb=-24, roll=-78.0, hf=3, hb=3), root=(0.0, -0.10), rot=2.0, scale={"wave_f": 1.4, "wave_b": 1.4}),
        kf(0.35, P_(F=-20, B=20, roll=-20.0), root=(0.0, 0.12), rot=-4.0, ease="in"),
        kf(0.8, P_(F=4, B=-4, roll=0.0), root=(0, 0.02), rot=0.0, ease="out")], "events": [(0.4, "splash@mid")]}
    # 木桩（二阶段钉在地上那根，单独一张图，原点 = 桩脚）
    C["zhuang"] = {"len": 0.0, "stake_only": True, "keys": [kf(0.0, P_(pin=1.0, fx=0.0, fz=-0.16, sa=97.0))]}
    # 一阶段拖着走的整根木桩（桩脚不插进地里，整根都看得见；游戏里按每帧桩头 / 桩脚转、伸缩）
    C["zhuang_q"] = {"len": 0.0, "stake_only": True, "keys": [kf(0.0, P_(pin=1.0, fx=0.0, fz=0.02, sa=97.0))]}
    return C


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out = args[0]
    names = [a for a in args[1:] if not a.startswith("--")]
    still = None
    if "--still" in args:
        i = args.index("--still")
        still = (args[i + 1], args[i + 2], float(args[i + 3]))
        names = []
    sc = K.new_scene()
    Mb, oF, oB = build_boat()
    Mr = build_rope()
    Ms = build_stake()
    BONES = bones(oF, oB)
    stretch = tuple(["hull_b"] + ["r%d" % k for k in range(1, ROPE_N + 1)])
    ob, arm, allb = K.build(Mb, BONES, "zhidu", stretch=stretch)
    mats = {n: ob.data.materials[i] for i, n in enumerate(K.Mesh.MATS)}
    # 缆绳的湿面再亮一点点冷光（V 1.6–2.4），核光压到 V 6.6 左右
    mats["ink_wet"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.006, 0.0068, 0.0085, 1)
    cb = mats["core"].node_tree.nodes["Principled BSDF"]
    cb.inputs["Base Color"].default_value = (0.2, 0.195, 0.18, 1)
    cb.inputs["Emission Strength"].default_value = 0.42
    extra = []
    for M, nm in ((Mr, "zhidu_rope"), (Ms, "zhidu_stake")):
        me = bpy.data.meshes.new(nm)
        me.from_pydata([tuple(v) for v in M.v], [], M.f)
        for n in K.Mesh.MATS:
            me.materials.append(mats[n])
        me.polygons.foreach_set("material_index", M.fm)
        for p in me.polygons:
            p.use_smooth = True
        me.validate()
        me.update()
        o = bpy.data.objects.new(nm, me)
        sc.collection.objects.link(o)
        groups = {}
        for i, w in enumerate(M.w):
            tot = sum(w.values())
            for n, val in w.items():
                if n not in groups:
                    groups[n] = o.vertex_groups.new(name=n)
                groups[n].add([i], val / tot, "REPLACE")
        o.parent = arm
        mod = o.modifiers.new("rig", "ARMATURE")
        mod.object = arm
        extra.append(o)
    ob_rope, ob_stake = extra

    vis = {"boat": True, "rope": True, "stake": True}

    def apply_vis():
        ob.hide_render = not vis["boat"]
        ob_rope.hide_render = not vis["rope"]
        ob_stake.hide_render = not vis["stake"]

    orig_bbox = K.mesh_bbox

    def bbox_all(_ob):
        bs = [orig_bbox(o) for o, k in ((ob, "boat"), (ob_rope, "rope"), (ob_stake, "stake")) if vis[k]]
        return [min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)]
    K.mesh_bbox = bbox_all

    rope = Rope(allb)
    orig_sample = K.sample_clip

    def sample(clip, t):
        ang, root, rot, scales = orig_sample(clip, t)
        pin = ang.pop("_pin", 0.0)
        fx, fz, sa = ang.pop("_fx", 3.0), ang.pop("_fz", 0.0), ang.pop("_sa", 150.0)
        roll = ang.pop("_roll", 0.0)
        taut = ang.pop("_taut", 0.0)
        arm.rotation_euler = (math.radians(roll), 0.0, 0.0)
        if rope.clip is not clip:
            rope.reset()
            rope.clip = clip
        n_cycle = int(round(clip["len"] * K.SIM_FPS)) or 1
        drift = clip.get("move", 0.0) * (rope.count / n_cycle) if clip.get("loop") else 0.0
        rope.count += 1
        H, A = rope.fk(ang, root, rot)
        p0 = (H["r1"][0] + drift, H["r1"][1])
        foot = (fx + drift, fz)
        head = (foot[0] + ST_LEN * math.cos(math.radians(sa)) * scales.get("st", 1.0),
                foot[1] + ST_LEN * math.sin(math.radians(sa)) * scales.get("st", 1.0))
        if rope.P is None and clip.get("loop"):
            # 循环动作：先把绳子在这一圈里空跑两圈，接缝处才对得上
            for s in range(2 * n_cycle):
                tt = (s % n_cycle) / K.SIM_FPS
                a2, r2, ro2, sc2 = orig_sample(clip, tt)
                pin2 = a2.pop("_pin", 0.0)
                for k in ("_fx", "_fz", "_sa", "_roll", "_taut"):
                    a2.pop(k, None)
                H2, _ = rope.fk(a2, r2, ro2)
                d2 = clip.get("move", 0.0) * ((s - 2 * n_cycle) / n_cycle)
                rope.step((H2["r1"][0] + d2, H2["r1"][1]), pin2, (head, foot))
        if taut > 0.5:
            # 甩起来的时候缆绳绷直：直接拉一条直线（侧面看缩短的那部分用骨头长度缩放），绳子物理跟着这条线走
            dx, dz = head[0] - p0[0], head[1] - p0[1]
            dist = math.hypot(dx, dz) or 1e-6
            line = [[p0[0] + dx * k / ROPE_N, p0[1] + dz * k / ROPE_N] for k in range(ROPE_N + 1)] + [[foot[0], foot[1]]]
            if rope.P is None:
                rope.init(p0)
            rope.P = [list(q) for q in line]
            rope.Q = [list(q) for q in line]
            P = line
            for k in range(ROPE_N):
                scales["r%d" % (k + 1)] = dist / (ROPE_N * ROPE_SEG)
        else:
            P = rope.step(p0, pin, (head, foot))
        P = [[p[0] - drift, p[1]] for p in P]
        ang.update(rope_angles(P, A["hull_b"]))
        return ang, root, rot, scales
    K.sample_clip = sample

    view = (-2.6, 5.0, -0.3, 4.2)
    K.ortho_camera(sc, view, K.PPM_DUEL)
    C = clips()
    springs = [{"bones": [b for b in allb if b.startswith("drip")], "hz": 2.2, "zeta": 0.3, "g": 0.75, "drag": 1.0, "limit": 60},
               {"bones": ["oarFb", "oarBb"], "hz": 3.5, "zeta": 0.5, "g": 0.0, "drag": 0.4, "limit": 12}]
    if still:
        path, name, t = still
        clip = C[name]
        phase2 = clip.get("phase2", False)
        vis.update(boat=not clip.get("stake_only"), rope=not phase2 and not clip.get("stake_only"), stake=not phase2)
        apply_vis()
        # 跑一遍绳子到 t
        for s in range(int(0.5 * K.SIM_FPS)):
            sample(clip, 0.0)
        a = None
        for s in range(int(t * K.SIM_FPS) + 1):
            a = sample(clip, s / K.SIM_FPS)
        K.Poser(arm, allb).apply(a[0], a[1], a[2], a[3])
        bpy.context.view_layer.update()
        sc.render.use_border = False
        K.render(sc, path)
        return
    names = names or list(C)
    os.makedirs(out, exist_ok=True)
    for n in names:
        clip = C[n]
        phase2 = clip.get("phase2", False)
        so = clip.get("stake_only", False)
        vis.update(boat=not so, rope=False, stake=so)          # 船的图里不带缆绳和木桩：游戏里按每帧烘出来的绳结点和桩头桩脚画
        apply_vis()
        K.bake(sc, ob, arm, allb, C, [n], out, KP, view, springs=springs)
        if n == "chong":
            p = os.path.join(out, n + ".json")
            d = json.load(open(p))
            d["move"] = 0.0                      # 冲刺的位移游戏里推（遇到缆绳尽头 / 场地边就停）
            json.dump(d, open(p, "w"), ensure_ascii=False, indent=1)
    spec = {"name": "zhidu", "height_m": 1.65,
            "hurt": {"hull": {"kp": ["prow", "stern", "mid"], "grow": 0.22, "ground": True}},
            "kp_keep": ["prow", "stern", "mid", "tie", "stake_h", "stake_f", "core", "oarF_e", "oarB_e"] + ["n%d" % k for k in range(ROPE_N + 1)]}
    json.dump(spec, open(os.path.join(out, "spec.json"), "w"), ensure_ascii=False, indent=1)


main()
