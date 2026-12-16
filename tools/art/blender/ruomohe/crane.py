"""《烛城》城外精英「濡墨鹤」· 程序化建模 + 绑骨

造型逐点量自概念图 B1_00001（1536×768，主角 288px = 1.75 m → 164.6 px/m，地面 y=693，
两脚中点 x=1095）。下面所有坐标都是米：X 朝右（鹤面朝 -X，和概念图一致），Z 朝上，Y 是纵深。

用法（tools/art/setup.sh 装好的 bpy）：
  blender-py crane.py glb   输出目录/          # ruomohe.glb + ruomohe.blend + ruomohe_rig.json
  blender-py crane.py sheet 输出.png [概念图]   # 侧视正交模型图（和概念图同比例，可叠图比轮廓）
  blender-py crane.py turn  输出目录/          # 侧 / 前 3/4 / 正面 / 背 3/4 四个角度
  blender-py crane.py pose  输出.png           # 绑骨检查：换一个姿势（探喙 + 提腿）

也可以被 scene.py 当模块 import：build(collection) 返回 (网格对象, 骨架对象, 墨潭对象)。
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise

PX_PER_M_CONCEPT = 288 / 1.75      # 概念图比例
HEIGHT_M = 3.07                    # 头顶离地（概念图量得：主角的 1.75 倍）

# ---------------------------------------------------------------- 骨架（静止姿势 = 概念图的站姿）
# 名字: (头, 尾, 父)。XZ 是侧视平面；前腿（迈在前面那条）靠近镜头。
YF, YB = -0.075, 0.075
BONES = {
    "root":     ((0.0, 0, 0.0), (0.0, 0, 0.25), None),
    "hips":     ((-0.12, 0, 1.85), (-0.097, 0, 2.08), "root"),
    "spine":    ((-0.097, 0, 2.08), (-0.110, 0, 2.36), "hips"),
    "chest":    ((-0.110, 0, 2.36), (-0.150, 0, 2.66), "spine"),
    "neck1":    ((-0.190, 0, 2.665), (-0.212, 0, 2.80), "chest"),
    "neck2":    ((-0.212, 0, 2.80), (-0.238, 0, 2.95), "neck1"),
    "head":     ((-0.238, 0, 2.975), (-0.60, 0, 2.925), "neck2"),
    "beak1":    ((-0.60, 0, 2.925), (-1.00, 0, 2.860), "head"),
    "beak2":    ((-1.00, 0, 2.860), (-1.415, 0, 2.81), "beak1"),
    "thigh.F":  ((-0.215, YF, 1.85), (-0.380, YF, 0.95), "hips"),
    "shin.F":   ((-0.380, YF, 0.95), (-0.268, YF, 0.08), "thigh.F"),
    "foot.F":   ((-0.268, YF, 0.08), (-0.38, YF, 0.02), "shin.F"),
    "thigh.B":  ((-0.088, YB, 1.85), (0.042, YB, 0.88), "hips"),
    "shin.B":   ((0.042, YB, 0.88), (0.282, YB, 0.08), "thigh.B"),
    "foot.B":   ((0.282, YB, 0.08), (0.17, YB, 0.02), "shin.B"),
    # 垂挂的长墨绦（做摆动用）：背后那条最长（翅的残迹），胸前一条
    "rag.B1":   ((-0.02, 0, 2.56), (0.005, 0, 2.20), "chest"),
    "rag.B2":   ((0.005, 0, 2.20), (0.00, 0, 1.78), "rag.B1"),
    "rag.B3":   ((0.00, 0, 1.78), (0.00, 0, 1.38), "rag.B2"),
    "rag.F1":   ((-0.222, 0, 2.56), (-0.224, 0, 2.22), "chest"),
    "rag.F2":   ((-0.224, 0, 2.22), (-0.222, 0, 1.92), "rag.F1"),
}


def catmull(ctrl, n):
    """Catmull-Rom 把控制点（任意维元组）重采样成 n 个。"""
    m = len(ctrl)
    out = []
    for i in range(n):
        u = i / (n - 1) * (m - 1)
        k = min(int(u), m - 2)
        t = u - k
        p0, p1, p2, p3 = ctrl[max(k - 1, 0)], ctrl[k], ctrl[k + 1], ctrl[min(k + 2, m - 1)]
        out.append(tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)
                         for a, b, c, d in zip(p0, p1, p2, p3)))
    return out


class Mesh:
    """攒顶点 / 面 / 材质号 / 骨骼权重。"""
    MATS = ["ink", "ink_edge", "ferrule", "glint", "ink_wet"]

    def __init__(self):
        self.v, self.f, self.fm, self.w = [], [], [], []

    def tube(self, pts, seg=8, mat="ink", weights=None, rough=0.0, seed=0.0, cap=(True, True), groove=0.0):
        """pts: [(x, y, z, rn, rs)]，rn = 侧视平面内的半径，rs = 纵深方向半径。
        weights: 每个环一个 {骨名: 权重}，或者单个 dict。
        rough: 表面噪声幅度（相对半径）；groove: 沿长度方向的筋槽（按环上角度调半径）。"""
        n = len(pts)
        base = len(self.v)
        S = Vector((0, 1, 0))
        for i, (x, y, z, rn, rs) in enumerate(pts):
            p = Vector((x, y, z))
            a = Vector(pts[max(i - 1, 0)][:3])
            b = Vector(pts[min(i + 1, n - 1)][:3])
            T = (b - a).normalized()
            s = (S - T * S.dot(T)).normalized()
            N = T.cross(s)
            w = weights[i] if isinstance(weights, list) else weights
            for j in range(seg):
                th = 2 * math.pi * j / seg
                k = 1.0
                if rough:
                    k += rough * noise.noise(Vector((x * 9 + seed, z * 9 + j * 1.9, y * 9 + seed * 3)))
                if groove:
                    k += groove * math.sin(j * 2.6 + seed) * (0.6 + 0.4 * noise.noise(Vector((z * 4, j, seed))))
                self.v.append(p + N * (math.cos(th) * rn * k) + s * (math.sin(th) * rs * k))
                self.w.append(w)
        mi = self.MATS.index(mat)
        for i in range(n - 1):
            for j in range(seg):
                q = base + i * seg + j
                r = base + i * seg + (j + 1) % seg
                self.f.append((q, r, r + seg, q + seg))
                self.fm.append(mi)
        if cap[0]:
            self.f.append(tuple(base + j for j in reversed(range(seg))))
            self.fm.append(mi)
        if cap[1]:
            self.f.append(tuple(base + (n - 1) * seg + j for j in range(seg)))
            self.fm.append(mi)

    def path(self, ctrl, n, seg=8, mat="ink", chain=None, **kw):
        """ctrl: [(x, y, z, rn, rs)] 控制点；chain: [(骨名, 该骨管到第几个控制点为止)] 关节处线性过渡。"""
        pts = catmull(ctrl, n)
        ws = []
        m = len(ctrl) - 1
        for i in range(n):
            u = i / (n - 1) * m
            ws.append(blend_chain(chain, u))
        self.tube(pts, seg=seg, mat=mat, weights=ws, **kw)

    def strand(self, start, length, r0, bone, rng, sway=0.02, seg=4, bead=False, mat="ink_edge", lean=0.0, n=6):
        """一缕往下滴的墨丝：上粗下尖，略带弯；bead=True 时末端坠一滴。"""
        x, y, z = start
        ph = rng.uniform(0, 6.28)
        pts = []
        for i in range(n):
            t = i / (n - 1)
            r = r0 * (1 - t) ** 0.7 + 0.0025
            if bead and i == n - 2:
                r = r0 * 0.75
            pts.append((x + lean * t * length + sway * math.sin(ph + t * 3.3) * t, y + sway * 0.5 * math.cos(ph + t * 2.1) * t,
                        z - length * t, r, r * 0.8))
        self.tube(pts, seg=seg, mat=mat, weights={bone: 1.0})

    def blob(self, c, r, bone, rng, mat="ink", squash=(1, 1, 1), rough=0.25):
        rings, seg = 4, 6
        base = len(self.v)
        for i in range(rings + 1):
            phi = math.pi * i / rings
            for j in range(seg):
                th = 2 * math.pi * j / seg
                k = 1 + rng.uniform(-rough, rough)
                self.v.append(Vector(c) + Vector((math.sin(phi) * math.cos(th) * r * squash[0] * k,
                                                  math.sin(phi) * math.sin(th) * r * squash[1] * k,
                                                  math.cos(phi) * r * squash[2] * k)))
                self.w.append({bone: 1.0})
        mi = self.MATS.index(mat)
        for i in range(rings):
            for j in range(seg):
                a = base + i * seg + j
                b = base + i * seg + (j + 1) % seg
                self.f.append((a, b, b + seg, a + seg))
                self.fm.append(mi)


def blend_chain(chain, u, width=0.6):
    """chain: [(骨名, 末端控制点序号)]；在每个交界 ±width 个控制点内线性过渡。"""
    prev_end = 0.0
    for idx, (name, end) in enumerate(chain):
        if u <= end or idx == len(chain) - 1:
            w = {name: 1.0}
            if idx > 0 and u - prev_end < width:           # 靠近上一个关节
                t = 0.5 + 0.5 * (u - prev_end) / width
                w = {name: t, chain[idx - 1][0]: 1 - t}
            elif idx < len(chain) - 1 and end - u < width:  # 靠近下一个关节
                t = 0.5 + 0.5 * (end - u) / width
                w = {name: t, chain[idx + 1][0]: 1 - t}
            return w
        prev_end = end
    return {chain[-1][0]: 1.0}


def model(rng):
    """所有控制点都是从概念图逐行量出来的（见文件头的换算），不是凭印象。"""
    M = Mesh()
    # ---- 躯干：不是一个“身子”，是挂在一根细脊上的一块破肩——肩最宽（20cm），往下急收成 3cm 的细腰
    torso = [  # x, y, z, 前后半宽, 纵深半宽
        (-0.085, 0, 1.86, 0.016, 0.015),
        (-0.090, 0, 1.95, 0.013, 0.013),
        (-0.097, 0, 2.08, 0.013, 0.013),
        (-0.104, 0, 2.20, 0.030, 0.024),
        (-0.108, 0, 2.30, 0.040, 0.030),
        (-0.113, 0, 2.42, 0.058, 0.040),
        (-0.125, 0, 2.52, 0.092, 0.056),
        (-0.128, 0, 2.575, 0.102, 0.060),     # 肩
        (-0.140, 0, 2.622, 0.072, 0.048),
        (-0.165, 0, 2.645, 0.040, 0.032),
        (-0.190, 0, 2.665, 0.028, 0.026),
    ]
    M.path(torso, 22, seg=8, chain=[("hips", 2), ("spine", 5), ("chest", 10)], rough=0.30, seed=1.0, groove=0.30)
    # 胯：细腰落在后腿根上，一道墨桥搭到前腿根，中间是空的（两腿是个拱）
    M.path([(-0.082, 0.03, 1.875, 0.022, 0.022), (-0.13, 0, 1.885, 0.017, 0.020), (-0.18, -0.03, 1.872, 0.017, 0.020),
            (-0.215, -0.06, 1.85, 0.022, 0.022)], 8, seg=6, chain=[("hips", 3)], rough=0.15, seed=5.0)
    # ---- 颈：很细、几乎竖直，从肩的前角立起来，顶上接头的后端
    neck = [(-0.190, 0, 2.660, 0.032, 0.028), (-0.204, 0, 2.72, 0.024, 0.021), (-0.212, 0, 2.80, 0.020, 0.018),
            (-0.228, 0, 2.88, 0.017, 0.016), (-0.236, 0, 2.94, 0.020, 0.018), (-0.250, 0, 2.975, 0.024, 0.02)]
    M.path(neck, 14, seg=7, chain=[("chest", 0.4), ("neck1", 2), ("neck2", 4.4), ("head", 5)], rough=0.14, seed=2.0)
    # ---- 头 + 喙：一根整体。头只是喙根上一团乱墨，没有脸；喙直、细、略往下指，尖端像笔锋
    hb = [
        (-0.236, 0, 2.975, 0.020, 0.018),
        (-0.275, 0, 2.985, 0.042, 0.036),
        (-0.340, 0, 2.987, 0.050, 0.040),     # 头最高处
        (-0.410, 0, 2.977, 0.052, 0.040),
        (-0.480, 0, 2.955, 0.044, 0.034),
        (-0.560, 0, 2.932, 0.032, 0.026),
        (-0.640, 0, 2.916, 0.025, 0.021),     # 喙根
        (-0.820, 0, 2.892, 0.019, 0.016),
        (-0.940, 0, 2.868, 0.0125, 0.012),
        (-1.060, 0, 2.853, 0.0115, 0.011),
        (-1.185, 0, 2.838, 0.012, 0.011),
        (-1.240, 0, 2.830, 0.012, 0.011),
    ]
    M.path(hb, 26, seg=8, chain=[("head", 6), ("beak1", 9), ("beak2", 11)], rough=0.10, seed=3.0, cap=(True, False))
    # 笔箍（概念图喙尖前那一圈浅色）+ 笔锋
    M.tube([(-1.240, 0, 2.830, 0.0135, 0.0125), (-1.275, 0, 2.826, 0.0155, 0.014)], seg=8, mat="ferrule", weights={"beak2": 1.0})
    tip = [(-1.275, 0, 2.826, 0.016, 0.014), (-1.310, 0, 2.822, 0.0215, 0.016), (-1.345, 0, 2.817, 0.018, 0.013),
           (-1.385, 0, 2.813, 0.010, 0.008), (-1.415, 0, 2.810, 0.002, 0.002)]
    M.tube(catmull(tip, 9), seg=8, weights={"beak2": 1.0})
    # 头上的乱墨：顶后翘起一撮，颔下垂着一丛（X -0.50…-0.36 最密）、其中一滴最长
    for (x, z, L, r) in ((-0.30, 2.945, 0.035, 0.007), (-0.36, 2.935, 0.06, 0.009), (-0.385, 2.93, 0.075, 0.009),
                         (-0.41, 2.93, 0.15, 0.008), (-0.43, 2.93, 0.085, 0.010), (-0.455, 2.925, 0.07, 0.009),
                         (-0.48, 2.92, 0.045, 0.007), (-0.52, 2.915, 0.03, 0.006), (-0.44, 2.93, 0.05, 0.012),
                         (-0.40, 2.93, 0.05, 0.012)):
        M.strand((x, rng.uniform(-0.025, 0.025), z), L, r, "head", rng, sway=0.008, bead=(L > 0.12))
    wisp = [(-0.245, 0, 3.005, 0.012, 0.011), (-0.225, 0, 3.035, 0.008, 0.007), (-0.205, 0, 3.058, 0.006, 0.005),
            (-0.188, 0, 3.060, 0.004, 0.004), (-0.178, 0, 3.075, 0.002, 0.002)]
    M.tube(catmull(wisp, 8), seg=4, mat="ink_edge", weights={"head": 1.0})
    for (x0, dx) in ((-0.30, 0.02), (-0.37, -0.012), (-0.27, 0.03)):
        M.tube(catmull([(x0, 0.01, 3.025, 0.007, 0.006), (x0 + dx * 0.6, 0.01, 3.045, 0.004, 0.004),
                        (x0 + dx * 1.5, 0.01, 3.052, 0.002, 0.002)], 5), seg=4, mat="ink_edge", weights={"head": 1.0})
    # 头侧那一点湿光（概念图上像眼的位置有一粒亮；不是眼睛，是墨面的反光）
    M.blob((-0.385, -0.036, 2.992), 0.010, "head", rng, mat="glint", squash=(1.5, 0.4, 0.7), rough=0.0)

    # ---- 腿：极细的高跷（最细处 2cm），膝是鼓出来的墨结，脚只是一小团
    def leg(sfx, y, ctrl, kn):
        ctrl5 = [(x, y, z, r, r * 0.9) for (x, z, r) in ctrl]
        M.path(ctrl5, 28, seg=6, chain=[("thigh" + sfx, kn), ("shin" + sfx, len(ctrl) - 1)], rough=0.18, seed=y * 40)
        # 缠在腿上的第二股墨筋（概念图的腿不是光杆，是两三股拧在一起）
        off = [(x + 0.012 * math.sin(i * 1.9 + y * 30), y + 0.012 * math.cos(i * 1.9), z, r * 0.55, r * 0.55)
               for i, (x, z, r) in enumerate(ctrl)]
        M.path(off, 20, seg=3, mat="ink_edge", chain=[("thigh" + sfx, kn), ("shin" + sfx, len(ctrl) - 1)], rough=0.3, seed=y * 77)
        kx, kz = ctrl[kn][0], ctrl[kn][1]
        ax, az = ctrl[-1][0], ctrl[-1][1]
        # 膝结 + 垂两三滴
        M.blob((kx, y, kz + 0.012), 0.026, "shin" + sfx, rng, squash=(0.85, 0.8, 1.5))
        M.blob((kx + 0.012, y, kz - 0.04), 0.016, "shin" + sfx, rng, squash=(0.9, 0.9, 1.4))
        for _ in range(3):
            M.strand((kx + rng.uniform(-0.015, 0.015), y + rng.uniform(-0.015, 0.015), kz - 0.03), rng.uniform(0.05, 0.14),
                     0.006, "shin" + sfx, rng, sway=0.008, bead=rng.random() < 0.4)
        # 腿根的墨结
        M.blob((ctrl[0][0], y, ctrl[0][1] - 0.035), 0.034, "thigh" + sfx, rng, squash=(0.85, 0.85, 1.5))
        for _ in range(3):
            M.strand((ctrl[0][0] + rng.uniform(-0.02, 0.02), y, ctrl[0][1] - 0.06), rng.uniform(0.08, 0.2), 0.007,
                     "thigh" + sfx, rng, sway=0.01)
        # 脚：一团 + 三根前趾一根后趾（贴地）
        M.blob((ax, y, 0.04), 0.036, "foot" + sfx, rng, squash=(1.15, 1.0, 1.0))
        for (dx, dy, L) in ((-1.0, -0.5, 0.085), (-1.0, 0.0, 0.10), (-1.0, 0.55, 0.08), (1.0, 0.1, 0.06)):
            d = Vector((dx, dy, 0)).normalized()
            p0 = Vector((ax, y, 0.03))
            p1 = p0 + d * L
            M.tube([(p0.x, p0.y, p0.z, 0.014, 0.014), ((p0.x + p1.x) / 2, (p0.y + p1.y) / 2, 0.02, 0.010, 0.010),
                    (p1.x, p1.y, 0.007, 0.003, 0.004)], seg=5, weights={"foot" + sfx: 1.0})
        # 胫上挂下来的墨丝，靠近脚踝的几缕一直拖到地（概念图脚边那层“网”）
        shin = ctrl[kn:]

        def on_shin(t):                      # 沿胫的折线取点（腿是弯的，不能拿膝—踝直线插值）
            u = t * (len(shin) - 1)
            k = min(int(u), len(shin) - 2)
            f = u - k
            return shin[k][0] + (shin[k + 1][0] - shin[k][0]) * f, shin[k][1] + (shin[k + 1][1] - shin[k][1]) * f

        for t, L in ((0.18, 0.16), (0.4, 0.12), (0.6, 0.1), (0.8, None), (0.9, None), (0.96, None)):
            x, z = on_shin(t)
            M.strand((x, y, z), (z - 0.004) if L is None else L, 0.0055, "shin" + sfx, rng,
                     sway=0.010, lean=rng.uniform(-0.35, 0.35) if L is None else 0.0, n=7)

    leg(".F", YF, [(-0.215, 1.85, 0.030), (-0.222, 1.76, 0.022), (-0.249, 1.68, 0.022), (-0.285, 1.54, 0.014),
                   (-0.334, 1.39, 0.011), (-0.352, 1.25, 0.011), (-0.380, 1.10, 0.011), (-0.384, 1.02, 0.014),
                   (-0.380, 0.95, 0.021), (-0.361, 0.88, 0.013), (-0.337, 0.78, 0.013), (-0.307, 0.59, 0.011),
                   (-0.286, 0.37, 0.011), (-0.272, 0.18, 0.011), (-0.268, 0.08, 0.019)], 8)
    leg(".B", YB, [(-0.088, 1.85, 0.034), (-0.100, 1.76, 0.032), (-0.100, 1.68, 0.020), (-0.082, 1.54, 0.012),
                   (-0.049, 1.39, 0.011), (-0.030, 1.25, 0.011), (-0.003, 1.10, 0.011), (0.020, 0.98, 0.012),
                   (0.042, 0.88, 0.021), (0.075, 0.80, 0.013), (0.118, 0.72, 0.012), (0.167, 0.59, 0.011),
                   (0.207, 0.44, 0.011), (0.249, 0.30, 0.013), (0.270, 0.20, 0.015), (0.282, 0.08, 0.019)], 8)

    # ---- 长墨绦（带骨）：背后一条最长，像翅的残迹，一直垂到大腿中段；胸前一条贴着身前垂到胯上
    def rag(ctrl, chain, n=14, seg=4):
        M.path(ctrl, n, seg=seg, mat="ink_edge", chain=chain, rough=0.3, seed=ctrl[0][0] * 31)

    rag([(-0.035, 0.03, 2.57, 0.016, 0.024), (-0.010, 0.04, 2.45, 0.011, 0.018), (0.004, 0.04, 2.30, 0.008, 0.014),
         (0.008, 0.04, 2.10, 0.006, 0.012), (-0.004, 0.04, 1.85, 0.005, 0.010), (0.004, 0.04, 1.60, 0.004, 0.007),
         (0.0, 0.04, 1.38, 0.002, 0.002)], [("rag.B1", 3), ("rag.B2", 4.6), ("rag.B3", 6)], n=20)
    rag([(-0.05, -0.04, 2.52, 0.012, 0.018), (-0.03, -0.05, 2.35, 0.008, 0.012), (-0.04, -0.05, 2.12, 0.005, 0.009),
         (-0.05, -0.05, 1.95, 0.002, 0.002)], [("rag.B1", 1.8), ("rag.B2", 3)])
    rag([(-0.214, -0.02, 2.58, 0.013, 0.020), (-0.224, -0.03, 2.42, 0.008, 0.014), (-0.222, -0.03, 2.22, 0.006, 0.010),
         (-0.226, -0.03, 2.05, 0.005, 0.008), (-0.222, -0.03, 1.92, 0.002, 0.002)], [("rag.F1", 2), ("rag.F2", 4)])
    rag([(-0.185, 0.02, 2.50, 0.010, 0.014), (-0.190, 0.02, 2.36, 0.006, 0.009), (-0.186, 0.02, 2.24, 0.002, 0.002)],
        [("rag.F1", 2)], n=8)
    # ---- 肩下往下滴的墨丝：肩沿最密，细腰两侧稀稀几根一直垂到胯（概念图躯干两边的“破絮”）
    for i in range(34):
        z = 2.62 - (rng.random() ** 1.3) * 0.45
        tz = min(max((z - 2.2) / 0.4, 0.0), 1.0)
        half = 0.03 + 0.075 * tz
        x = -0.12 + rng.uniform(-1, 1) * half
        bone = "chest" if z > 2.36 else "spine"
        M.strand((x, rng.uniform(-0.045, 0.045), z), rng.uniform(0.10, 0.42), rng.uniform(0.004, 0.008), bone, rng,
                 sway=0.012, lean=rng.uniform(-0.04, 0.04), bead=rng.random() < 0.2, n=7)
    for (x, z0, L) in ((-0.128, 2.2, 0.26), (-0.07, 2.22, 0.3), (-0.105, 2.15, 0.22), (-0.075, 2.0, 0.12)):
        M.strand((x, rng.uniform(-0.02, 0.02), z0), L, 0.005, "spine", rng, sway=0.008, n=7)
    return M


def make_materials():
    """明度按 docs/08 §2.1：洇影主体 0.4–1.4，晕边 1.8–2.8，微光 6.5–8.0（这里只给笔箍和那粒湿光用到 ~4.5）。
    ink 带一点湿反光，天光打下来自然分出暗 / 灰 / 亮三个面。"""
    spec = {
        "ink":      dict(base=(0.0045, 0.0050, 0.0062), rough=0.38),
        "ink_edge": dict(base=(0.010, 0.011, 0.014), rough=0.6),
        "ferrule":  dict(base=(0.16, 0.16, 0.15), rough=0.4),
        "glint":    dict(base=(0.20, 0.21, 0.22), rough=0.2),
        "ink_wet":  dict(base=(0.003, 0.0035, 0.0045), rough=0.08),
    }
    out = {}
    for name, s in spec.items():
        m = bpy.data.materials.new("ruomohe_" + name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*s["base"], 1)
        b.inputs["Roughness"].default_value = s["rough"]
        out[name] = m
    return out


def build(collection=None, seed=11, with_puddle=True):
    rng = random.Random(seed)
    col = collection or bpy.context.scene.collection
    M = model(rng)
    me = bpy.data.meshes.new("ruomohe")
    me.from_pydata([tuple(v) for v in M.v], [], M.f)
    mats = make_materials()
    for n in Mesh.MATS:
        me.materials.append(mats[n])
    me.polygons.foreach_set("material_index", M.fm)
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    ob = bpy.data.objects.new("ruomohe", me)
    col.objects.link(ob)
    # 骨架
    ad = bpy.data.armatures.new("ruomohe_rig")
    arm = bpy.data.objects.new("ruomohe_rig", ad)
    col.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (h, t, parent) in BONES.items():
        eb = ad.edit_bones.new(name)
        eb.head, eb.tail = h, t
        if parent:
            eb.parent = ad.edit_bones[parent]
            eb.use_connect = (Vector(h) - Vector(BONES[parent][1])).length < 1e-4
    bpy.ops.object.mode_set(mode="OBJECT")
    groups = {n: ob.vertex_groups.new(name=n) for n in BONES}
    for i, w in enumerate(M.w):
        tot = sum(w.values())
        for n, val in w.items():
            groups[n].add([i], val / tot, "REPLACE")
    ob.parent = arm
    mod = ob.modifiers.new("rig", "ARMATURE")
    mod.object = arm
    puddle = None
    if with_puddle:
        puddle = build_puddle(col, mats, rng)
    return ob, arm, puddle


def build_puddle(col, mats, rng):
    """脚下洇开的墨潭（不属于角色网格：游戏里是贴地的贴花 / VFX）。"""
    verts, faces = [], []
    for (cx, cy, rx, ry) in ((-0.30, YF, 0.36, 0.20), (0.25, YB, 0.34, 0.18), (-0.02, 0.0, 0.30, 0.12)):
        base = len(verts)
        verts.append((cx, cy, 0.004))
        n = 18
        for j in range(n):
            th = 2 * math.pi * j / n
            k = 1 + 0.35 * noise.noise(Vector((cx * 7 + math.cos(th) * 1.3, math.sin(th) * 1.3, 0.5)))
            verts.append((cx + math.cos(th) * rx * k, cy + math.sin(th) * ry * k, 0.004))
        for j in range(n):
            faces.append((base, base + 1 + j, base + 1 + (j + 1) % n))
    me = bpy.data.meshes.new("ruomohe_puddle")
    me.from_pydata(verts, [], faces)
    me.materials.append(mats["ink_wet"])
    ob = bpy.data.objects.new("ruomohe_puddle", me)
    col.objects.link(ob)
    return ob


# ---------------------------------------------------------------- 独立运行：导出 / 出图

def _scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(os.environ.get("SAMPLES", "32"))
    sc.cycles.use_denoising = False
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.30, 0.32, 0.35, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    return sc


def _ortho(sc, center, scale, res, yaw=0.0, pitch=0.0):
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = scale
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch))) * 20
    cam.location = Vector(center) + d
    cam.rotation_euler = (math.radians(90) - pitch, 0, yaw)
    sc.render.resolution_x, sc.render.resolution_y = res
    return cam


def _rim(sc):
    l = bpy.data.lights.new("rim", "SUN")
    l.energy = 1.6
    l.color = (0.8, 0.85, 0.95)
    o = bpy.data.objects.new("rim", l)
    o.rotation_euler = (math.radians(-55), 0, math.radians(205))
    sc.collection.objects.link(o)


def _render(sc, path, transparent=True):
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def pose_test(arm):
    """绑骨检查用的姿势：压颈探喙、前腿提起、长绦后摆。"""
    R = {"neck1": (0, 0, 16), "neck2": (0, 0, 12), "head": (0, 0, -20), "chest": (0, 0, 10), "spine": (0, 0, 6),
         "thigh.F": (0, 0, 34), "shin.F": (0, 0, -62), "foot.F": (0, 0, 18), "thigh.B": (0, 0, -8), "shin.B": (0, 0, 6),
         "rag.B1": (0, 0, -14), "rag.B2": (0, 0, -16), "rag.B3": (0, 0, -14), "rag.F1": (0, 0, -10), "rag.F2": (0, 0, -12)}
    from mathutils import Matrix
    for name, (_, _, deg) in R.items():
        pb = arm.pose.bones[name]
        # 绕世界 Y 轴（纵深）转 = 侧视平面内转
        rest = pb.bone.matrix_local.to_3x3()
        q = (rest.inverted() @ Matrix.Rotation(math.radians(deg), 3, "Y") @ rest).to_quaternion()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = q


def main():
    mode, out = sys.argv[1], os.path.abspath(sys.argv[2])
    sc = _scene()
    ob, arm, puddle = build()
    if mode == "glb":
        os.makedirs(out, exist_ok=True)
        if puddle:
            bpy.data.objects.remove(puddle)
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "ruomohe.blend"))
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, "ruomohe.glb"), export_yup=True)
        json.dump({"name": "濡墨鹤", "height_m": HEIGHT_M, "facing": "left(-X)", "tris": tris, "verts": len(ob.data.vertices),
                   "bones": {k: {"head": v[0], "tail": v[1], "parent": v[2]} for k, v in BONES.items()},
                   "materials": Mesh.MATS, "px_per_m_game": 640 / 18.8,
                   "height_px_game": round(HEIGHT_M * 640 / 18.8)},
                  open(os.path.join(out, "ruomohe_rig.json"), "w"), ensure_ascii=False, indent=1)
        print("tris", tris, "verts", len(ob.data.vertices))
        return
    _rim(sc)
    if mode == "sheet":
        # 和概念图裁片 (840..1260, 160..720) 同一取景、2 倍像素，可直接叠图
        k = 2
        cx = ((840 + 1260) / 2 - 1095) / PX_PER_M_CONCEPT
        cz = (693 - (160 + 720) / 2) / PX_PER_M_CONCEPT
        _ortho(sc, (cx, 0, cz), 560 / PX_PER_M_CONCEPT, (420 * k, 560 * k))   # ortho_scale 管的是长边
        _render(sc, out)
    elif mode == "pose":
        pose_test(arm)
        _ortho(sc, (-0.35, 0, 1.55), 3.3, (840, 1000))
        _render(sc, out)
    elif mode == "turn":
        os.makedirs(out, exist_ok=True)
        l = bpy.data.lights.new("key", "SUN")
        l.energy = 2.5
        o = bpy.data.objects.new("key", l)
        o.rotation_euler = (math.radians(50), 0, math.radians(-30))
        sc.collection.objects.link(o)
        for name, yaw in (("侧", 0), ("前34", -50), ("正面", -90), ("背34", 130)):
            for c in [c for c in sc.collection.objects if c.type == "CAMERA"]:
                bpy.data.objects.remove(c)
            _ortho(sc, (-0.45, 0, 1.55), 3.4, (700, 1000), yaw=math.radians(yaw), pitch=math.radians(8))
            _render(sc, os.path.join(out, f"turn_{name}.png"))


if __name__ == "__main__":
    main()
