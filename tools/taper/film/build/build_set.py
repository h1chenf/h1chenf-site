# 残亭试验房的模型：一座送行路上的长亭，四坡顶、翘角，右前角塌了。出一个 glb。
# 全用游戏里的坐标：x 左右（亭子正中 0），y 往上（路面 0），z 朝镜头（打斗的面 0）。单位米。
# 跑法：python build_set.py <出到哪个文件夹>
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import noise as mn, Vector
import geo
from geo import part, box, tube, halfpipe, lathe, quad, rot

OUT = sys.argv[1]                      # 出到哪个文件夹
rng = random.Random(7)


def nz(x, z, s=1.0, o=0.0):
    return mn.noise(Vector((x * s + o, z * s - o * 0.7, o * 1.3)))


# ---------------- 屋顶 ----------------
LX, ZF, ZB = 5.7, -0.5, -7.1          # 檐口围成的长方形：左右各 5.7，前檐 z=-0.5，后檐 z=-7.1
ZR, D = (ZF + ZB) / 2.0, (ZF - ZB) / 2.0
EAVE, RISE = 3.7, 2.6                 # 檐口离地 3.7（和打鹤那间一样），脊再高 2.6
RX = LX - D
TILE = 0.2375                         # 一垄瓦多宽
NT = 14                               # 从檐到脊分几片瓦
TH = 0.07                             # 屋面多厚


def roof_t(x, z):
    return max(0.0, min(D - abs(z - ZR), LX - abs(x))) / D


def lift(x, z):
    a = max(0.0, 1.0 - (LX - abs(x)) / 2.6)
    b = max(0.0, 1.0 - (D - abs(z - ZR)) / 2.6)
    return (a * b) ** 1.5


def roof_p(x, z, up=0.0):
    t = roof_t(x, z)
    f = 0.51 * t + 0.49 * t ** 2.04           # 檐口平、近脊陡
    y = EAVE + RISE * f + 0.95 * lift(x, z)   # 翘角
    y -= 0.17 * math.exp(-((x - 2.1) / 1.7) ** 2) * t      # 右半边脊往下沉
    y += 0.022 * nz(x, z, 0.55, 3.0)
    k = lift(x, z) ** 1.3 * 0.30
    return np.array([x + math.copysign(k, x), y + up, z + math.copysign(k, z - ZR)])


def alive(x, z):
    if x > 0.0 and z > ZR:                    # 右前角塌了，断口是一条参差的斜线
        g = (2.9 * (x - 2.55) + 3.1 * (z + 0.5)) / 4.245
        if g > 0.32 * nz(x, z, 1.25, 11.0):
            return False
    if ((x - 3.15) / 1.3) ** 2 + ((z + 5.15) / 0.9) ** 2 < 1.0 + 0.4 * nz(x, z, 2.0, 8.0):
        return False                          # 后坡的洞：冷光从这儿漏进来
    return True


def near_dead(x, z, r=0.55):
    for ax, az in ((r, 0), (-r, 0), (0, r), (0, -r), (r * .7, r * .7), (-r * .7, r * .7), (r * .7, -r * .7), (-r * .7, -r * .7)):
        if abs(x + ax) <= LX and ZB <= z + az <= ZF and not alive(x + ax, z + az):
            return True
    return False


def zt(side, t):
    return ZR + side * D * (1.0 - t)


def xt(sgn, t):
    return sgn * (LX - t * D)


def build_roof():
    top, und = part("roof"), part("roof_under")
    tiles, eave, raft = part("tiles"), part("eave"), part("rafters")
    xs = np.linspace(-LX, LX, 49)
    zs = np.linspace(ZB, ZF, 29)
    patches = []
    # 前后两坡：一垄一垄沿 x 排，瓦顺着坡往下
    for side in (1, -1):
        cells = {}
        for j in range(len(xs) - 1):
            x0, x1 = xs[j], xs[j + 1]
            tm0, tm1 = min(1.0, (LX - abs(x0)) / D), min(1.0, (LX - abs(x1)) / D)
            if tm0 < 1e-6 and tm1 < 1e-6:
                continue
            for k in range(NT):
                a = (x0, zt(side, tm0 * k / NT)); b = (x1, zt(side, tm1 * k / NT))
                c = (x1, zt(side, tm1 * (k + 1) / NT)); d = (x0, zt(side, tm0 * (k + 1) / NT))
                mx, mz = (a[0] + b[0] + c[0] + d[0]) / 4, (a[1] + b[1] + c[1] + d[1]) / 4
                if alive(mx, mz):
                    cells[(j, k)] = (a, b, c, d)
        patches.append(("fb", side, cells))
    # 两头的坡：瓦顺着 x 往外淌
    for sgn in (1, -1):
        cells = {}
        for j in range(len(zs) - 1):
            z0, z1 = zs[j], zs[j + 1]
            tm0, tm1 = (D - abs(z0 - ZR)) / D, (D - abs(z1 - ZR)) / D
            if tm0 < 1e-6 and tm1 < 1e-6:
                continue
            for k in range(NT):
                a = (xt(sgn, tm0 * k / NT), z0); b = (xt(sgn, tm1 * k / NT), z1)
                c = (xt(sgn, tm1 * (k + 1) / NT), z1); d = (xt(sgn, tm0 * (k + 1) / NT), z0)
                mx, mz = (a[0] + b[0] + c[0] + d[0]) / 4, (a[1] + b[1] + c[1] + d[1]) / 4
                if alive(mx, mz):
                    cells[(j, k)] = (a, b, c, d)
        patches.append(("end", sgn, cells))
    for kind, s, cells in patches:
        flip = (kind == "end" and s == 1)
        for (j, k), (a, b, c, d) in cells.items():
            P = [roof_p(*q) for q in (a, b, c, d)]
            uv = [(q[0], q[1]) for q in (a, b, c, d)] if kind == "fb" else [(q[1], q[0]) for q in (a, b, c, d)]
            order = (3, 2, 1, 0) if flip else (0, 1, 2, 3)
            top.emit([P[i] for i in order], [(0, 1, 2, 3)], [[uv[i] for i in order]], True)
            Q = [q - np.array([0.0, TH, 0.0]) for q in P]
            order2 = tuple(reversed(order))
            und.emit([Q[i] for i in order2], [(0, 1, 2, 3)], [[uv[i] for i in order2]], True)
            # 断口和檐口：把厚度露出来
            for (e0, e1, nb) in ((0, 1, (j, k - 1)), (1, 2, (j + 1, k)), (2, 3, (j, k + 1)), (3, 0, (j - 1, k))):
                if nb in cells:
                    continue
                if np.linalg.norm(P[e0] - P[e1]) < 1e-4:
                    continue
                r = [P[e0], P[e1], Q[e1], Q[e0]]
                if not flip:
                    r = list(reversed(r))
                und.emit(r, [(0, 1, 2, 3)], [[(0, 0), (0.24, 0), (0.24, TH), (0, TH)]], False)
        # 一垄垄筒瓦，压在每条格线上
        n_line = (len(xs) if kind == "fb" else len(zs))
        for j in range(n_line):
            if kind == "fb":
                x = xs[j]
                tm = min(1.0, (LX - abs(x)) / D)
                at = lambda t, x=x: (x, zt(s, tm * t))
            else:
                z = zs[j]
                tm = (D - abs(z - ZR)) / D
                at = lambda t, z=z: (xt(s, tm * t), z)
            if tm < 0.06:
                continue
            n_piece = max(1, int(round(NT * tm)))
            for k in range(n_piece):
                ta, tb = k / n_piece, (k + 1) / n_piece
                kk = min(NT - 1, int((ta + tb) * 0.5 * NT))
                if not ((j - 1, kk) in cells and (j, kk) in cells):
                    if not (((j - 1, kk) in cells or (j, kk) in cells) and rng.random() < 0.35):
                        continue
                pa, pb = at(ta), at(tb)
                mx, mz = (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2
                gone = 0.42 if near_dead(mx, mz) else 0.03
                if rng.random() < gone:
                    continue
                A, B = roof_p(*pa, up=0.012), roof_p(*pb, up=0.012)
                if rng.random() < (0.5 if near_dead(mx, mz, 0.9) else 0.07):       # 滑了、歪了的
                    dn = (A - B) / np.linalg.norm(A - B)
                    sl = rng.uniform(0.03, 0.13)
                    yaw = np.array([rng.uniform(-1, 1), 0.0, rng.uniform(-1, 1)]) * 0.03
                    A, B = A + dn * sl + yaw, B + dn * sl - yaw
                halfpipe(tiles, A, B, (0, 1, 0), 0.066, n=5, lift=0.014, uvs=1.0, col=(0, 0, rng.random()))
                if k == 0:                      # 檐口：瓦当
                    dn = (A - B) / np.linalg.norm(A - B)
                    tube(eave, [A + dn * 0.045 + np.array([0, 0.03, 0]), A - dn * 0.004 + np.array([0, 0.03, 0])], 0.07, n=8, rng=rng)
            # 檐口的滴水、椽头
            if (j, 0) in cells and j < n_line - 1:
                a, b, _c, _d = cells[(j, 0)]
                A, B = roof_p(*a), roof_p(*b)
                M = (A + B) / 2
                out = np.array([0.0, 0.0, float(s)]) if kind == "fb" else np.array([float(s), 0.0, 0.0])
                tip = M + np.array([0.0, -0.115, 0.0]) + out * 0.012
                side_v = (B - A) * 0.36
                eave.emit([M - side_v, M + side_v, tip, tip, M + side_v, M - side_v], [(0, 1, 2), (3, 4, 5)], [[(0, 0), (0.17, 0), (0.085, 0.11)], [(0.085, 0.11), (0.17, 0), (0, 0)]], False)
                # 椽头：檐底下露出来的一截
                if j % 1 == 0:
                    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    back = (mid[0], mid[1] - s * 0.95) if kind == "fb" else (mid[0] - s * 0.95, mid[1])
                    p0 = roof_p(*mid, up=-TH - 0.045) + out * (-0.05)
                    p1 = roof_p(*back, up=-TH - 0.045)
                    tube(raft, [p0, p1], 0.04, n=6, caps=(True, False), rng=rng)
    return patches


def build_ridges(patches):
    rid = part("ridge")
    # 四条戗脊，到角上往外翘
    for sx in (1, -1):
        for sz in (1, -1):
            pts, rad = [], []
            for i in range(-4, 25):
                tau = i / 24.0
                if tau >= 0:
                    x, z = sx * (LX - tau * D), ZR + sz * D * (1.0 - tau)
                    if not alive(x * 0.985, ZR + (z - ZR) * 0.985):
                        if pts:
                            if len(pts) > 1:
                                tube(rid, pts, rad, n=8, squash=1.15, rng=rng)
                            pts, rad = [], []
                        continue
                    pts.append(roof_p(x, z, up=0.085))
                    rad.append(0.105)
                else:                           # 角外头那截翘起来的尖
                    if not alive(sx * LX * 0.985, ZR + sz * D * 0.985):
                        continue
                    c = roof_p(sx * LX, ZR + sz * D, up=0.085)
                    e = -tau * 24.0 / 4.0       # 0..1
                    pts.append(c + np.array([sx * 0.42 * e, 0.62 * e ** 1.7, sz * 0.42 * e]))
                    rad.append(0.105 - 0.065 * e)
            if len(pts) > 1:
                tube(rid, pts, rad, n=8, squash=1.15, rng=rng)
    # 正脊：到 x=1.55 断了
    pts = []
    x = -RX - 0.12
    while x <= 1.56:
        pts.append(roof_p(max(-RX, min(RX, x)), ZR, up=0.13) + np.array([x - max(-RX, min(RX, x)), 0, 0]))
        x += 0.28
    tube(rid, pts, 0.125, n=10, squash=1.55, rng=rng)
    a = pts[0]
    tube(rid, [a + np.array([0.1, 0, 0]), a + np.array([-0.22, 0.05, 0]), a + np.array([-0.5, 0.2, 0]), a + np.array([-0.72, 0.47, 0])], [0.125, 0.115, 0.085, 0.04], n=8, squash=1.4, rng=rng)
    c = roof_p(0.4, ZR, up=0.2)
    lathe(rid, c, [(0.17, 0.0), (0.21, 0.07), (0.13, 0.15), (0.175, 0.27), (0.10, 0.41), (0.045, 0.56), (0.0, 0.64)], n=10)
    e = pts[-1]                                 # 断茬上歪着的两片
    halfpipe(part("tiles"), e + np.array([0.05, 0.1, 0.02]), e + np.array([0.33, -0.02, 0.1]), (0, 1, 0), 0.07, n=5, col=(0, 0, 0.5))


# ---------------- 木架 ----------------
COLS_X = [-4.2, -1.4, 1.4, 4.2]
ZC_F, ZC_B = -2.0, -5.6
PLAT = 0.45                                    # 台基多高
BEAM_Y = 3.5


def build_frame():
    col, beam, stone = part("columns"), part("beams"), part("bases")
    for x in COLS_X:
        for z in (ZC_F, ZC_B):
            lathe(stone, (x, PLAT, z), [(0.22, 0.0), (0.275, 0.07), (0.285, 0.13), (0.245, 0.21), (0.2, 0.235)], n=14)
            box(stone, (x, PLAT + 0.005, z), (0.62, 0.05, 0.62), bev=0.012, rng=rng)
            if x == 4.2 and z == ZC_F:          # 右前这根烂了根，倒了：剩个桩
                lean = np.array([0.03, 0, 0.02])
                tube(col, [np.array([x, PLAT + 0.22, z]), np.array([x, PLAT + 0.55, z]) + lean, np.array([x + 0.02, PLAT + 0.74, z]) + lean], [0.155, 0.15, 0.09], n=12, rng=rng)
                continue
            top = roof_p(x, z)[1] - TH - 0.2
            wob = np.array([rng.uniform(-0.012, 0.012), 0, rng.uniform(-0.012, 0.012)])
            tube(col, [np.array([x, PLAT + 0.22, z]), np.array([x, 2.0, z]) + wob, np.array([x, top, z]) + wob * 2], [0.155, 0.148, 0.132], n=14, rng=rng)
    # 额枋（柱头之间的横木）和雀替
    def lintel(x0, x1, z, y=3.3, drop=0.0, cut=None):
        L = x1 - x0
        if cut is None:
            box(beam, ((x0 + x1) / 2, y, z), (L, 0.26, 0.15), bev=0.014, rng=rng)
        else:                                   # 断了：从 x0 伸出去 cut 米，头往下耷
            R = rot(rz=-drop)
            c = np.array([x0, y, z]) + R @ np.array([cut / 2, 0, 0])
            box(beam, c, (cut, 0.26, 0.15), R=R, bev=0.014, rng=rng)
    def bracket(x, z, dirx):
        box(beam, (x + dirx * 0.36, 3.3 - 0.13 - 0.05, z), (0.46, 0.1, 0.085), bev=0.012, rng=rng)
        box(beam, (x + dirx * 0.27, 3.3 - 0.13 - 0.145, z), (0.26, 0.09, 0.08), bev=0.012, rng=rng)
    for z in (ZC_F, ZC_B):
        for i in range(3):
            x0, x1 = COLS_X[i], COLS_X[i + 1]
            if z == ZC_F and i == 2:
                lintel(x0 + 0.13, None, z, drop=24.0, cut=1.55) if False else None
                R = rot(rz=-22.0)
                c = np.array([x0 + 0.13, 3.3, z]) + R @ np.array([0.8, 0, 0])
                box(beam, c, (1.6, 0.26, 0.15), R=R, bev=0.014, rng=rng)
                bracket(x0, z, 1)
                continue
            box(beam, ((x0 + x1) / 2, 3.3, z), (x1 - x0 - 0.2, 0.26, 0.15), bev=0.014, rng=rng)
            bracket(x0, z, 1)
            bracket(x1, z, -1)
    # 檐檩（压在柱头上，顺着 x）
    for z, x0, x1 in ((ZC_F, -4.95, 2.15), (ZC_B, -4.95, 4.95)):
        y = roof_p(0.0, z)[1] - TH - 0.11
        tube(beam, [np.array([x0, y, z]), np.array([(x0 + x1) / 2, y - 0.01, z]), np.array([x1, y - (0.05 if x1 < 3 else 0), z])], 0.1, n=10, rng=rng)
    for x, z0, z1 in ((-4.2, -5.3, -2.3), (4.2, -5.3, -4.0)):          # 两头的额枋
        box(beam, (x, 3.3, (z0 + z1) / 2), (0.15, 0.26, z1 - z0), bev=0.014, rng=rng)
    # 一榀榀的架子：大梁、瓜柱、上梁、脊檩下的小柱
    for x in COLS_X:
        broken = (x == 4.2)
        z0 = ZC_B + 0.1
        z1 = ZC_F - 0.1 if not broken else -3.9
        if broken:
            R = rot(rx=9.0)
            c = np.array([x, BEAM_Y, ZC_B]) + R @ np.array([0, 0, (z1 - ZC_B) / 2])
            box(beam, c, (0.19, 0.3, z1 - ZC_B), R=R, bev=0.016, rng=rng)
        else:
            box(beam, (x, BEAM_Y, (z0 + z1) / 2), (0.19, 0.3, z1 - z0 + 0.5), bev=0.016, rng=rng)
        for zq in (-2.9, -4.7):
            if broken and zq > -3.9:
                continue
            yq = roof_p(x if abs(x) < 3.3 else math.copysign(3.3, x), zq)[1] - TH - 0.2
            if abs(x) > 3.5:
                continue
            tube(beam, [np.array([x, BEAM_Y + 0.15, zq]), np.array([x, yq, zq])], 0.085, n=8, rng=rng)
        if abs(x) < 3.5:
            yu = roof_p(x, -2.9)[1] - TH - 0.42
            box(beam, (x, yu, ZR), (0.15, 0.22, 2.1), bev=0.014, rng=rng)
            yk = roof_p(x, ZR)[1] - TH - 0.2
            tube(beam, [np.array([x, yu + 0.1, ZR]), np.array([x, yk, ZR])], 0.08, n=8, rng=rng)
        # 挑枋：从前柱往外挑，托着挑檐檩
        if not (x == 4.2):
            for z, s in ((ZC_F, 1), (ZC_B, -1)):
                box(beam, (x, 3.56, z + s * 0.52), (0.11, 0.2, 1.05), R=rot(rx=-s * 5.0), bev=0.012, rng=rng)
    # 金檩、脊檩、挑檐檩
    for z in (-2.9, -4.7):
        y = roof_p(0.0, z)[1] - TH - 0.1
        x1 = 1.75 if z > ZR else 3.25
        tube(beam, [np.array([-3.25, y, z]), np.array([0, y - 0.015, z]), np.array([x1, y - 0.07, z])], 0.09, n=10, rng=rng)
    y = roof_p(0.0, ZR)[1] - TH - 0.1
    tube(beam, [np.array([-2.5, y, ZR]), np.array([0, y - 0.02, ZR]), np.array([1.7, y - 0.12, ZR])], 0.095, n=10, rng=rng)
    for z, s, x1 in ((ZC_F + 0.95, 1, 2.3), (ZC_B - 0.95, -1, 5.2)):
        y = roof_p(0.0, z)[1] - TH - 0.085
        tube(beam, [np.array([-5.2, y + 0.06, z]), np.array([-4.2, y, z]), np.array([0, y, z]), np.array([x1, y - 0.03, z])], 0.075, n=8, rng=rng)
    # 洞里和断口上露着的椽子
    raft = part("rafters")
    xs = np.linspace(-LX, LX, 49)
    for j in range(0, len(xs) - 1):
        x = (xs[j] + xs[j + 1]) / 2
        for side in (1, -1):
            tm = min(1.0, (LX - abs(x)) / D)
            hit = [t for t in np.linspace(0.02, 0.98, 25) if not alive(x, zt(side, tm * t))]
            if not hit or tm < 0.3:
                continue
            if rng.random() < 0.3:
                continue
            t0, t1 = 0.0, 1.0
            if side == 1 and x > 2.3:           # 塌的那一角：椽子从上头断下来，长短不齐
                t0 = min(hit) + rng.uniform(0.0, 0.35) * (max(hit) - min(hit)) + 0.02
            pts = [roof_p(x, zt(side, tm * t), up=-TH - 0.045) for t in np.linspace(t0, t1, 6)]
            if t0 > 0.0:
                pts[0] = pts[0] + np.array([rng.uniform(-0.05, 0.05), -rng.uniform(0.0, 0.25), 0])
            tube(raft, pts, 0.04, n=6, rng=rng)


# ---------------- 台基、台阶、条凳 ----------------
PX, PZ0, PZ1 = 5.3, -6.7, -0.95


def tread(p, x0, x1, y0, y1, zf, zb, deep, rng):
    """一块踏步石。正中（x = 0 左右一步宽）踩下去 deep 米，前沿磨得最狠；边口有几处磕掉的小缺。"""
    n = max(4, int(round((x1 - x0) / 0.09)))
    tilt = rng.uniform(-0.006, 0.006)
    V, F, UV, sm = [], [], [], []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        sag = deep * (0.72 * math.exp(-((x + 0.12) / 0.42) ** 2) + 0.28 * math.exp(-((x - 0.55) / 0.30) ** 2))
        chip = rng.uniform(0.010, 0.028) if rng.random() < 0.10 else rng.uniform(0.0, 0.004)
        end = 0.012 if i in (0, n) else 0.0          # 两头的角也圆一点
        t = y1 + tilt * (2.0 * i / n - 1.0) - end * 0.5
        b = 0.016 + 0.5 * sag + chip
        V += [(x, y0, zf - rng.uniform(0, 0.004)), (x, t - sag - b, zf - rng.uniform(0, 0.004) - 0.4 * chip), (x, t - sag - 0.25 * b, zf - 0.55 * b),
              (x, t - 0.92 * sag, zf - 1.7 * b), (x, t - 0.30 * sag, zb), (x, y0, zb)]
    for i in range(n):
        a, b_ = i * 6, (i + 1) * 6
        for k in range(4):
            f = (a + k, b_ + k, b_ + k + 1, a + k + 1)
            F.append(f)
            UV.append([(V[q][0], V[q][1] + V[q][2]) for q in f])
            sm.append(k > 0)
    for a in (0, n * 6):
        f = tuple(a + k for k in range(6))
        F.append(f)
        UV.append([(V[q][2], V[q][1]) for q in f])
        sm.append(False)
    p.emit(V, F, UV, sm, centre=((x0 + x1) / 2, (y0 + y1) / 2 - 0.02, (zf + zb) / 2))


def build_platform():
    st = part("platform")
    pave = part("paving")
    box(st, (0, PLAT / 2 - 0.3, (PZ0 + PZ1) / 2), (PX * 2 - 0.3, PLAT + 0.6 - 0.14, PZ1 - PZ0 - 0.3), bev=0.0)
    # 正面两层条石，一块块长短不一，有的往里缩一点
    for row, (y0, h) in enumerate(((0.0, 0.22), (0.22, 0.16))):
        x = -PX
        while x < PX - 0.05:
            L = min(rng.uniform(0.75, 1.55), PX - x)
            if PX - (x + L) < 0.4:
                L = PX - x
            crushed = (x + L / 2 > 3.6)        # 右前角给塌下来的屋架砸过
            inset = rng.uniform(0.0, 0.025) + (rng.uniform(0.02, 0.09) if crushed else 0)
            tilt = rng.uniform(-0.4, 0.4) + (rng.uniform(-3, 3) if crushed else 0)
            if not (crushed and row == 1 and rng.random() < 0.55):
                box(st, (x + L / 2, y0 + h / 2 - (0.03 if crushed else 0), PZ1 - 0.17 - inset), (L - 0.012, h - 0.008, 0.34), R=rot(rz=tilt), bev=0.018, rng=rng, jit=0.004)
            x += L
    # 压面石：沿边一圈，挑出一点
    x = -PX - 0.04
    while x < PX:
        L = min(rng.uniform(0.9, 1.7), PX + 0.04 - x)
        if PX + 0.04 - (x + L) < 0.5:
            L = PX + 0.04 - x
        crushed = (x + L / 2 > 3.9)
        if not (crushed and rng.random() < 0.6):
            box(st, (x + L / 2, PLAT - 0.035 - (0.02 if crushed else 0), PZ1 - 0.2), (L - 0.012, 0.075, 0.5), R=rot(rz=rng.uniform(-0.3, 0.3), rx=rng.uniform(-0.5, 0.5) + (6 if crushed else 0)), bev=0.02, rng=rng, jit=0.004)
        x += L
    for sx in (-1, 1):                          # 两侧
        z = PZ0
        while z < PZ1 - 0.5:
            L = min(rng.uniform(0.9, 1.6), PZ1 - 0.45 - z)
            for (y0, h) in ((0.0, 0.22), (0.22, 0.16)):
                box(st, (sx * (PX - 0.17), y0 + h / 2, z + L / 2), (0.34, h - 0.008, L - 0.012), bev=0.018, rng=rng, jit=0.004)
            box(st, (sx * (PX - 0.2), PLAT - 0.035, z + L / 2), (0.5, 0.075, L - 0.012), bev=0.02, rng=rng, jit=0.004)
            z += L
    # 台面铺的石板
    z = PZ0 + 0.3
    r = 0
    while z < PZ1 - 0.46:
        d = min(rng.uniform(0.62, 0.86), PZ1 - 0.45 - z)
        x = -PX + 0.45 + (0.0 if r % 2 == 0 else -0.35)
        while x < PX - 0.45:
            L = min(rng.uniform(0.85, 1.35), PX - 0.45 - x)
            sunk = rng.random() < 0.08
            crushed = (x + L / 2 > 3.3 and z + d / 2 > -3.0)
            if x + L > -PX + 0.45 and not (crushed and rng.random() < 0.35):
                x0 = max(x, -PX + 0.45)
                box(pave, ((x0 + x + L) / 2, PLAT - 0.03 - (rng.uniform(0.012, 0.03) if sunk else 0), z + d / 2), (x + L - x0 - 0.014, 0.06, d - 0.014),
                    R=rot(rz=rng.uniform(-0.25, 0.25) + (rng.uniform(-2, 2) if crushed else 0), rx=rng.uniform(-0.25, 0.25)), bev=0.012, rng=rng, jit=0.003)
            x += L
        z += d
        r += 1
    # 台阶：正中一间，两级。一代代人从这儿上去歇脚，正中踩下去一道浅槽，边口也磨圆了
    steps, r2 = part("steps"), random.Random(41)
    for i, (y0, zf, deep) in enumerate(((0.0, -0.33, 0.034), (0.15, -0.64, 0.046))):
        x = -1.5
        while x < 1.5 - 0.05:
            L = min(rng.uniform(0.9, 1.6), 1.5 - x)
            if 1.5 - (x + L) < 0.45:
                L = 1.5 - x
            tread(steps, x + 0.006, x + L - 0.006, y0, y0 + 0.15, zf, PZ1 - 0.04, deep, r2)
            for _ in range(77):                 # 后头那堆碎料的摆法跟着同一串随机数走，这儿少抽一个它就全变样
                rng.random()
            x += L
    # 后排柱子之间的石条凳；右边那条塌了一头
    ben = part("benches")
    for i in range(3):
        x0, x1 = COLS_X[i] + 0.32, COLS_X[i + 1] - 0.32
        z = ZC_B + 0.1
        if i == 2:
            R = rot(rz=-9.0)
            box(ben, ((x0 + x1) / 2, PLAT + 0.33, z), (x1 - x0, 0.085, 0.4), R=R, bev=0.016, rng=rng)
            box(ben, (x0 + 0.25, PLAT + 0.21, z), (0.16, 0.42, 0.34), bev=0.016, rng=rng)
            box(ben, (x1 - 0.1, PLAT + 0.07, z + 0.1), (0.16, 0.42, 0.34), R=rot(rz=82.0, ry=20), bev=0.016, rng=rng)
        else:
            box(ben, ((x0 + x1) / 2, PLAT + 0.45, z), (x1 - x0, 0.085, 0.4), bev=0.016, rng=rng)
            for xx in (x0 + 0.28, x1 - 0.28):
                box(ben, (xx, PLAT + 0.205, z), (0.16, 0.41, 0.34), bev=0.016, rng=rng)


# ---------------- 塌下来的那一堆 ----------------
def build_debris():
    deb, col = part("debris"), part("columns")
    # 倒下的那根柱子：柱根还搭在台沿上，柱头滚到路后头
    a = np.array([4.5, PLAT + 0.12, -1.55]); b = np.array([7.35, 0.16, -0.78])
    tube(col, [a, (a + b) / 2 + np.array([0, 0.02, 0]), b], [0.15, 0.145, 0.13], n=12, rng=rng)
    # 一堆碎瓦烂木：先堆个包，再撒瓦片、断椽
    def mound(cx, cz, rx, rz, h, seed):
        n = 15
        P = {}
        for i in range(n + 1):
            for k in range(n + 1):
                u, w = i / n * 2 - 1, k / n * 2 - 1
                r = math.hypot(u, w)
                x, z = cx + u * rx, cz + w * rz
                y0 = 0.0 if z > PZ1 else PLAT - 0.01
                yy = h * max(0.0, 1 - r ** 1.6) * (0.75 + 0.5 * nz(x, z, 1.9, seed)) + 0.05 * nz(x, z, 5.0, seed + 3)
                P[(i, k)] = np.array([x, max(y0 - 0.02, y0 + yy), z])
        for i in range(n):
            for k in range(n):
                deb.emit([P[(i, k)], P[(i, k + 1)], P[(i + 1, k + 1)], P[(i + 1, k)]], [(0, 1, 2, 3)], [[(P[q][0], P[q][2]) for q in ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))]], True)
    mound(4.6, -1.9, 1.5, 1.2, 0.55, 20.0)
    mound(5.6, -0.75, 1.3, 0.55, 0.3, 30.0)
    tl = part("tiles")
    for i in range(95):
        ang = rng.uniform(0, math.tau)
        rr = rng.uniform(0, 1) ** 0.6
        x, z = 4.6 + math.cos(ang) * rr * 2.3, -1.6 + math.sin(ang) * rr * 1.25
        if z > -0.2:
            z = -0.2 - rng.uniform(0, 0.5)
        y0 = 0.0 if z > PZ1 else PLAT
        hh = 0.55 * max(0.0, 1 - (math.hypot((x - 4.6) / 1.5, (z + 1.9) / 1.2)) ** 1.6) + 0.3 * max(0.0, 1 - (math.hypot((x - 5.6) / 1.3, (z + 0.75) / 0.55)) ** 1.6)
        c = np.array([x, y0 + hh + 0.03, z])
        d = np.array([math.cos(rng.uniform(0, math.tau)), rng.uniform(-0.35, 0.35), math.sin(rng.uniform(0, math.tau))])
        d /= np.linalg.norm(d)
        L = rng.uniform(0.12, 0.3)
        up = np.array([rng.uniform(-0.6, 0.6), rng.choice([-1, 1]) * 1.0, rng.uniform(-0.6, 0.6)])
        halfpipe(tl, c - d * L / 2, c + d * L / 2, up, 0.066, n=4, col=(0, 0, rng.random()))
    bm = part("beams")
    for i in range(9):                          # 断椽、断檩
        x, z = rng.uniform(3.0, 6.6), rng.uniform(-2.9, -0.5)
        y0 = 0.0 if z > PZ1 else PLAT
        hh = 0.5 * max(0.0, 1 - (math.hypot((x - 4.6) / 1.5, (z + 1.9) / 1.2)) ** 1.6)
        c = np.array([x, y0 + hh + 0.08, z])
        d = np.array([math.cos(rng.uniform(0, math.tau)), rng.uniform(-0.1, 0.45), math.sin(rng.uniform(0, math.tau))])
        d /= np.linalg.norm(d)
        L = rng.uniform(0.7, 1.9)
        tube(bm, [c - d * L / 2, c + d * L / 2], rng.choice([0.04, 0.04, 0.075]), n=6, rng=rng)
    # 斜靠着的一根断檩：一头还挂在屋架上
    tube(bm, [np.array([2.2, 3.9, -2.05]), np.array([3.4, 2.3, -1.6]), np.array([4.3, 0.95, -1.25])], [0.1, 0.1, 0.095], n=10, rng=rng)
    tube(bm, [np.array([4.15, 4.15, -4.0]), np.array([4.55, 2.6, -3.0]), np.array([4.9, 1.0, -2.2])], [0.075, 0.075, 0.07], n=8, rng=rng)


# ---------------- 路、路后头的地、田埂 ----------------
ROAD_ZB, ROAD_ZF = -1.0, 2.7
WATER_Y = -0.34


def build_ground():
    road, gnd, bank = part("road"), part("ground"), part("bank")
    # 路：只有两三厘米的起伏，脚踩的面还是平的
    nx, nz_ = 130, 10
    xs = np.linspace(-28, 28, nx + 1)
    zs = np.linspace(ROAD_ZB - 0.6, ROAD_ZF, nz_ + 1)
    def ry(x, z):
        return 0.012 * nz(x, z, 0.8, 40.0) + 0.008 * nz(x, z, 2.7, 41.0) - 0.012
    for i in range(nx):
        for k in range(nz_):
            P = [np.array([xs[a], ry(xs[a], zs[b]), zs[b]]) for a, b in ((i, k + 1), (i + 1, k + 1), (i + 1, k), (i, k))]
            road.emit(P, [(0, 1, 2, 3)], [[(q[0], q[2]) for q in P]], True)
    # 路后头的荒地：前沿参差地钻到路底下（路和地没有一条直边），中间有起伏，到坡沿往下溜进雾里，z=-15 断成坎
    nx, nzz = 150, 30
    xs = np.linspace(-34, 34, nx + 1)
    zs = np.concatenate([np.linspace(-16.0, -2.6, 20), np.linspace(-2.2, ROAD_ZB + 0.35, 11)])
    def smooth(t):
        t = min(1.0, max(0.0, t))
        return t * t * (3 - 2 * t)
    def gy(x, z):
        out = smooth((abs(x) - PX - 0.2) / 1.6)                              # 亭子前头和底下不动，离开亭子才有起伏
        lip = ROAD_ZB - 0.42 + (0.34 * nz(x, 0.0, 0.55, 52.0) + 0.17 * nz(x, 0.0, 1.9, 53.0)) * out
        back = lip - z
        if back < 0.0:
            return -0.055 - 0.05 * min(1.0, -back / 0.3)
        y = -0.055 + 0.085 * smooth(back / 0.55)
        y += 0.10 * nz(x, z, 0.33, 50.0) * min(1.0, back / 2.0) + 0.03 * nz(x, z, 1.4, 51.0) * min(1.0, back / 1.0)
        y += 0.03 * min(back, 5.0) - 0.022 * max(0.0, back - 5.0) ** 1.7
        y += out * smooth((back - 1.2) / 3.5) * (0.30 * nz(x, z * 0.6, 0.21, 54.0) + 0.13 * nz(x, z * 0.8, 0.62, 55.0) + 0.05)
        if z < -14.2:
            y -= (-14.2 - z) ** 1.5 * 1.6
        return y
    for i in range(nx):
        for k in range(nzz):
            P = [np.array([xs[a], gy(xs[a], zs[b]), zs[b]]) for a, b in ((i, k + 1), (i + 1, k + 1), (i + 1, k), (i, k))]
            m = (P[0] + P[2]) / 2
            if abs(m[0]) < PX - 0.5 and PZ0 + 0.5 < m[2] < PZ1 - 0.5:
                continue
            gnd.emit(P, [(0, 1, 2, 3)], [[(q[0], q[2]) for q in P]], True)
    # 田埂：路的前沿一溜大小不一的压边石，缺了几块；底下是泥坡，一直伸进水里。坡上的散石由引擎摆扫描的
    x = -28.0
    while x < 28.0:
        L = rng.choice([rng.uniform(0.4, 0.75), rng.uniform(0.7, 1.15), rng.uniform(1.1, 1.7)])
        if rng.random() < 0.15:
            x += L * 0.7
            continue
        h, w = rng.uniform(0.15, 0.24), rng.uniform(0.32, 0.6)
        box(bank, (x + L / 2, 0.015 - h / 2 + rng.uniform(-0.05, 0.012), ROAD_ZF - 0.05 + rng.uniform(-0.12, 0.10)), (L - 0.025, h, w),
            R=rot(rz=rng.uniform(-2.6, 2.6), rx=rng.uniform(-2, 8), ry=rng.uniform(-6, 6)), bev=0.045, rng=rng, jit=0.022)
        x += L
    mud = part("mud")
    nxm, nzm = 150, 9
    xs = np.linspace(-28, 28, nxm + 1)
    zs = np.linspace(ROAD_ZF - 0.35, ROAD_ZF + 1.75, nzm + 1)
    def my(x, z):
        s_ = (z - (ROAD_ZF - 0.18) - 0.34 * nz(x, 0.0, 0.42, 60.0) - 0.12 * nz(x, 0.0, 1.6, 61.0)) / 1.25
        s_ = min(1.0, max(0.0, s_))
        return -0.035 - (0.62 - 0.035) * (s_ * s_ * (3 - 2 * s_)) + 0.045 * nz(x, z, 1.9, 62.0) * min(1.0, s_ * 5.0)
    for i in range(nxm):
        for k in range(nzm):
            P = [np.array([xs[a], my(xs[a], zs[b]), zs[b]]) for a, b in ((i, k + 1), (i + 1, k + 1), (i + 1, k), (i, k))]
            mud.emit(P, [(0, 1, 2, 3)], [[(q[0], q[2]) for q in P]], True)
    # 水田的底（水面由引擎画）
    bed = part("paddy_bed")
    quad(bed, (-60, WATER_Y - 0.25, 18), (60, WATER_Y - 0.25, 18), (60, WATER_Y - 0.25, ROAD_ZF), (-60, WATER_Y - 0.25, ROAD_ZF))


# ---------------- 路边的残碑 ----------------
def slab(p, outline, thick, M, bev=0.02):
    """一块照轮廓切出来的石板：正反两面加一圈边，边上倒一道角。outline 从左下角起逆时针。M 把石板自己的坐标搬到场景里。"""
    pts = [np.array([q[0], q[1], 0.0]) for q in outline]
    mid = sum(pts) / len(pts)
    n = len(pts)
    rings = []
    for (z, inset) in ((thick / 2, bev), (thick / 2 - bev, 0.0), (-thick / 2 + bev, 0.0), (-thick / 2, bev)):
        ring = []
        for q in pts:
            d = mid - q
            d = d / np.linalg.norm(d)
            ring.append(M(q + d * inset + np.array([0, 0, z])))
        rings.append(ring)
    c = M(mid)
    for j in range(3):
        for i in range(n):
            k = (i + 1) % n
            V = [rings[j][i], rings[j + 1][i], rings[j + 1][k], rings[j][k]]
            p.emit(V, [(0, 1, 2, 3)], [[(q[0] + q[2], q[1]) for q in V]], False, centre=c)
    p.emit(rings[0], [tuple(range(n))], [[(q[0], q[1]) for q in rings[0]]], False, centre=c)
    p.emit(rings[3], [tuple(range(n))], [[(q[0], q[1]) for q in rings[3]]], False, centre=c)


def build_stele(cx, cz):
    """送行路上的一块碑：歪了，右上角斜着断掉一截，断下来的那块靠在脚边。"""
    st = part("stele")
    R = rot(rz=-6.5, rx=-4.0, ry=9.0)
    at = np.array([cx, 0.10, cz])
    M = lambda q: R @ np.asarray(q) + at
    r = random.Random(77)
    # 碑身：左边到顶是好的（圆肩），右上角一道参差的断口
    line = [(-0.33, 0.0), (0.33, 0.0), (0.335, 0.55), (0.32, 1.02), (0.255, 1.10), (0.215, 1.085), (0.13, 1.23), (0.085, 1.22), (0.02, 1.36), (-0.03, 1.375), (-0.075, 1.50),
            (-0.13, 1.545), (-0.20, 1.535), (-0.27, 1.485), (-0.32, 1.39), (-0.335, 1.0), (-0.325, 0.5)]
    slab(st, line, 0.19, M)
    box(st, (cx, 0.09, cz), (1.02, 0.26, 0.56), R=rot(ry=9.0, rz=-3.0), bev=0.045, rng=rng, jit=0.018)                # 石座
    R2 = rot(rz=62.0, rx=-16.0, ry=-12.0)
    at2 = np.array([cx + 0.80, 0.13, cz + 0.16])
    slab(st, [(-0.24, -0.16), (0.10, -0.20), (0.27, -0.02), (0.16, 0.13), (0.02, 0.10), (-0.12, 0.20), (-0.26, 0.09)], 0.18, lambda q: R2 @ np.asarray(q) + at2)
    box(st, (cx + 0.05, 0.07, cz + 0.50), (0.74, 0.2, 0.36), R=rot(ry=-7.0, rz=2.0), bev=0.04, rng=rng, jit=0.015)    # 供石


# ---------------- 枯树 ----------------
def _unit(v):
    v = np.asarray(v, dtype=np.float64)
    return v / (np.linalg.norm(v) + 1e-9)


def _grow(p, r, start, d, length, r0, depth, tips):
    """一根枝：边长边拐，隔一段分出小枝。depth 0 是树干。细枝另成一件：只有一两个像素粗，逆光照上去是一串白珠子，游戏里不让光照它。"""
    if depth >= 2:
        p = part("twigs")
    nseg = [7, 6, 4, 3, 2][depth]
    sides = [8, 6, 4, 3, 3][depth]
    pts, rad = [np.asarray(start, dtype=np.float64)], [r0 * (1.18 if depth == 0 else 1.0)]
    d = _unit(d)
    pos = pts[0]
    kids = []
    for i in range(1, nseg + 1):
        t = i / nseg
        wob = np.array([r.uniform(-1, 1), r.uniform(-0.6, 1), r.uniform(-1, 1)]) * (0.16 + 0.07 * depth)
        d = _unit(d + wob + np.array([0, 0.10 if depth else 0.0, 0]))
        pos = pos + d * length / nseg
        pts.append(pos)
        rad.append(r0 * (1.0 - (0.55 if depth == 0 else 0.86) * t))
        if depth < 4 and t > (0.42 if depth == 0 else 0.2):
            n = [2, 1, 1, 1][depth] if r.random() < [0.95, 0.9, 0.85, 0.7][depth] else 0
            for _ in range(n):
                side = _unit(np.cross(d, np.array([r.uniform(-1, 1), r.uniform(-0.2, 0.2), r.uniform(-1, 1)])))
                ang = math.radians(r.uniform(32, 68))
                cd = _unit(d * math.cos(ang) + side * math.sin(ang) + np.array([0, 0.12, 0]))
                kids.append((pos.copy(), cd, length * r.uniform(0.42, 0.72), rad[-1] * r.uniform(0.55, 0.78)))
    if depth >= 2:                              # 平时镜头里一米才九十来个像素：再细就断成一串点
        rad = [max(q, 0.0105 if i < len(rad) - 1 else 0.0085) for i, q in enumerate(rad)]
    tube(p, pts, rad, n=sides, caps=(False, True), rng=None)
    for (kp, kd, kl, kr) in kids:
        _grow(p, r, kp, kd, kl, max(kr, 0.007), depth + 1, tips)
    if depth >= 3:
        tips.append(pts[-1])


def build_tree(cx, cz, seed=5, height=7.4, lean=(0.16, 1.0, -0.04), r0=0.30):
    """亭子左后的老树，叶子掉光了。干往亭子这边歪，枝子压在翘角上头。"""
    t = part("tree")
    r = random.Random(seed)
    tips = []
    _grow(t, r, (cx, -0.25, cz), lean, height * 0.62, r0, 0, tips)
    # 根：三四条露在土外头
    for k in range(4):
        a = r.uniform(0, 2 * math.pi)
        e = np.array([cx + math.cos(a) * 0.95, -0.12, cz + math.sin(a) * 0.8])
        tube(t, [np.array([cx + math.cos(a) * 0.12, 0.42, cz + math.sin(a) * 0.12]), (np.array([cx, 0.1, cz]) + e) / 2 + np.array([0, 0.06, 0]), e], [r0 * 0.55, r0 * 0.34, r0 * 0.1], n=5, caps=(False, True))
    return tips


def main():
    patches = build_roof()
    build_ridges(patches)
    build_frame()
    build_platform()
    build_debris()
    build_ground()
    build_stele(-10.9, -2.2)
    build_tree(-9.0, -6.2)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    obs = geo.finish(bpy)
    total = sum(len(o.data.polygons) for o in obs)
    print("共", total, "个面（四边的算一个）")
    bpy.ops.export_scene.gltf(filepath=OUT + "/set.glb", export_format="GLB", export_apply=True, export_yup=True,
                              export_materials="EXPORT", export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_normals=True, export_tangents=False)
    print("出到", OUT + "/set.glb")


main()
