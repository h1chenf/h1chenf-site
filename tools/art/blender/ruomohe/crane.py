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
    # 地上的墨点不跟身子走：单独一根不认父的骨，做动作时按住在地上（提腿、起跳时也不会被带起来）
    "ground":   ((0.0, 0.3, 0.0), (0.0, 0.3, 0.1), None),
    "hips":     ((-0.12, 0, 1.85), (-0.097, 0, 2.08), "root"),
    "spine":    ((-0.097, 0, 2.08), (-0.110, 0, 2.36), "hips"),
    "chest":    ((-0.110, 0, 2.36), (-0.160, 0, 2.62), "spine"),
    # 颈 4 节（12-17 为招式加：能折成 Z 字、能拉长；拉长时只拉自己那一节，头和喙不跟着变形，见 STRETCH）
    "neck1":    ((-0.160, 0, 2.62), (-0.200, 0, 2.70), "chest"),
    "neck2":    ((-0.200, 0, 2.70), (-0.210, 0, 2.79), "neck1"),
    "neck3":    ((-0.210, 0, 2.79), (-0.222, 0, 2.88), "neck2"),
    "neck4":    ((-0.222, 0, 2.88), (-0.240, 0, 2.965), "neck3"),
    "head":     ((-0.240, 0, 2.965), (-0.60, 0, 2.925), "neck4"),
    "beak1":    ((-0.60, 0, 2.925), (-1.00, 0, 2.860), "head"),
    "beak2":    ((-1.00, 0, 2.860), (-1.415, 0, 2.81), "beak1"),
    "thigh.F":  ((-0.205, YF, 1.84), (-0.380, YF, 0.99), "hips"),
    "shin.F":   ((-0.380, YF, 0.99), (-0.262, YF, 0.08), "thigh.F"),
    "foot.F":   ((-0.262, YF, 0.08), (-0.38, YF, 0.02), "shin.F"),
    "thigh.B":  ((-0.088, YB, 1.85), (0.030, YB, 0.94), "hips"),
    "shin.B":   ((0.030, YB, 0.94), (0.274, YB, 0.08), "thigh.B"),
    "foot.B":   ((0.274, YB, 0.08), (0.16, YB, 0.02), "shin.B"),
    # 垂挂的长墨绦（做摆动用）：背后那条最长（翅的残迹），胸前一条
    "rag.B1":   ((-0.02, 0, 2.56), (0.005, 0, 2.20), "chest"),
    "rag.B2":   ((0.005, 0, 2.20), (0.00, 0, 1.78), "rag.B1"),
    "rag.B3":   ((0.00, 0, 1.78), (0.00, 0, 1.38), "rag.B2"),
    "rag.F1":   ((-0.222, 0, 2.56), (-0.224, 0, 2.22), "chest"),
    "rag.F2":   ((-0.224, 0, 2.22), (-0.222, 0, 1.92), "rag.F1"),
}
STRETCH = ("neck1", "neck2", "neck3", "neck4")     # 可以沿骨长拉长的骨；它们的子骨不继承缩放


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
        self.drips = []     # 每缕墨丝自己挂一根小骨：(名, 头, 尾, 父骨)。做动作时让它们按重力垂下来，倒挂、前倾时不会翘起来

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
            r = r0 * (1 - t ** 2.2) ** 0.6 + 0.0025
            if bead and i == n - 2:
                r = r0 * 0.75
            pts.append((x + lean * t * length + sway * math.sin(ph + t * 3.3) * t, y + sway * 0.5 * math.cos(ph + t * 2.1) * t,
                        z - length * t, r, r * 0.8))
        name = "drip%02d" % len(self.drips)
        self.drips.append((name, (x, y, z), (x + lean * length, y, z - length), bone))
        self.tube(pts, seg=seg, mat=mat, weights={name: 1.0})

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
        (-0.085, 0, 1.86, 0.018, 0.016),
        (-0.090, 0, 1.95, 0.018, 0.016),
        (-0.098, 0, 2.05, 0.022, 0.018),
        (-0.103, 0, 2.16, 0.026, 0.022),
        (-0.102, 0, 2.28, 0.040, 0.028),
        (-0.110, 0, 2.40, 0.058, 0.038),
        (-0.125, 0, 2.52, 0.092, 0.056),
        (-0.128, 0, 2.575, 0.102, 0.060),     # 肩
        (-0.140, 0, 2.622, 0.072, 0.048),
        (-0.165, 0, 2.645, 0.040, 0.032),
        (-0.190, 0, 2.665, 0.028, 0.026),
    ]
    M.path(torso, 22, seg=8, chain=[("hips", 2), ("spine", 5), ("chest", 10)], rough=0.30, seed=1.0, groove=0.30)
    # 胯：细腰落在后腿根上，一道墨桥搭到前腿根，中间是空的（两腿是个拱）
    M.path([(-0.078, 0.03, 1.866, 0.024, 0.022), (-0.13, 0, 1.872, 0.019, 0.019), (-0.18, -0.03, 1.865, 0.019, 0.019),
            (-0.215, -0.06, 1.85, 0.025, 0.022)], 8, seg=6, chain=[("hips", 3)], rough=0.25, seed=5.0)
    # 两条大腿根是宽的（原画 z1.81：前腿根 -25..-15cm、后腿根 -13..-4cm，中间只空 2cm），胯是一块墨，不是一根横梁
    for (x, y, z, r, b) in ((-0.205, -0.05, 1.815, 0.044, "thigh.F"), (-0.175, -0.04, 1.84, 0.030, "thigh.F"),
                            (-0.085, 0.03, 1.815, 0.040, "thigh.B"), (-0.110, 0.02, 1.845, 0.028, "thigh.B")):
        M.blob((x, y, z), r, b, rng, squash=(1.15, 0.8, 1.1), rough=0.35)
    # ---- 颈：很细、几乎竖直，从肩的前角立起来，顶上接头的后端
    # 12-17 按背景相对阈值重量（原来只量了最黑的芯，颈、喙、腿都细了 1.3–1.8 倍）
    neck = [(-0.165, 0, 2.600, 0.050, 0.042), (-0.190, 0, 2.660, 0.044, 0.038), (-0.204, 0, 2.72, 0.034, 0.029), (-0.210, 0, 2.80, 0.028, 0.024),
            (-0.219, 0, 2.86, 0.027, 0.023), (-0.230, 0, 2.93, 0.030, 0.025), (-0.250, 0, 2.975, 0.034, 0.028)]
    M.path(neck, 24, seg=7, chain=[("chest", 0.4), ("neck1", 1.7), ("neck2", 2.9), ("neck3", 4.3), ("neck4", 5.8), ("head", 6)],
           rough=0.14, seed=2.0)
    # ---- 头 + 喙：一根整体。头只是喙根上一团乱墨，没有脸；喙直、细、略往下指，尖端像笔锋
    hb = [(x, 0, z, r, r * 0.85) for (x, z, r) in (
        (-0.236, 2.985, 0.024),
        (-0.275, 2.995, 0.050),
        (-0.340, 3.000, 0.060),     # 头最高处
        (-0.410, 2.985, 0.060),
        (-0.490, 2.960, 0.050),
        (-0.565, 2.935, 0.040),
        (-0.640, 2.913, 0.034),     # 喙根
        (-0.711, 2.902, 0.028),
        (-0.784, 2.890, 0.024),
        (-0.857, 2.878, 0.019),
        (-0.930, 2.870, 0.019),
        (-1.003, 2.862, 0.018),
        (-1.076, 2.855, 0.017),
        (-1.150, 2.843, 0.016),
        (-1.230, 2.833, 0.017),
    )]
    M.path(hb, 40, seg=8, chain=[("head", 6), ("beak1", 11), ("beak2", 14)], rough=0.10, seed=3.0, cap=(True, False))
    # 笔箍（概念图喙尖前那一圈浅色）+ 笔锋
    M.tube([(-1.230, 0, 2.833, 0.0185, 0.016), (-1.262, 0, 2.829, 0.021, 0.018)], seg=8, mat="ferrule", weights={"beak2": 1.0})
    tip = [(-1.262, 0, 2.829, 0.022, 0.019), (-1.295, 0, 2.823, 0.030, 0.022), (-1.330, 0, 2.817, 0.026, 0.019),
           (-1.370, 0, 2.812, 0.015, 0.011), (-1.400, 0, 2.809, 0.006, 0.005), (-1.415, 0, 2.808, 0.002, 0.002)]
    M.tube(catmull(tip, 9), seg=8, weights={"beak2": 1.0})
    # 头上的乱墨：顶后翘起一撮，颔下垂着一丛（X -0.50…-0.36 最密）、其中一滴最长
    # 12-18 按 B1 再改：颔下不是一排圆“牙”，是一圈乱毛 + 两三缕细墨丝。墨团压扁、小一号，只把下沿弄毛；
    # 墨丝细（1 厘米上下，游戏里 2 像素）、不坠墨珠，长短悬殊（最长一缕到颈中段，其余多是短毛）
    hr = random.Random(1218)     # 头下这丛用自己的随机数，后面腿、身子的随机形状和以前一样
    for i in range(22):
        x = -0.27 - 0.26 * (i / 21) + hr.uniform(-0.012, 0.012)
        z = 2.957 - 0.038 * (i / 21) - hr.uniform(0.0, 0.008)
        M.blob((x, hr.uniform(-0.025, 0.025), z), hr.uniform(0.012, 0.022), "head", hr, squash=(1.5, 1.0, 0.5), rough=0.5)
    for (x, z, L, r) in ((-0.285, 2.947, 0.045, 0.005), (-0.37, 2.932, 0.075, 0.0055), (-0.415, 2.924, 0.19, 0.006),
                         (-0.47, 2.917, 0.05, 0.005)):
        M.strand((x, hr.uniform(-0.03, 0.03), z), L, r, "head", hr, sway=0.014, lean=hr.uniform(-0.06, 0.08), n=8)
    # 乱毛：一撮撮很短的细丝，斜着往下乱支（原画颔下是一圈密的乱毛，靠颈那头最密最长）
    for i in range(36):
        u = hr.random() ** 1.3
        x = -0.27 - 0.25 * u
        z = 2.952 - 0.035 * u - hr.uniform(0.0, 0.006)
        M.strand((x, hr.uniform(-0.03, 0.03), z), hr.uniform(0.025, 0.085) * (1.1 - 0.6 * u), hr.uniform(0.0015, 0.003), "head", hr,
                 sway=0.008, lean=hr.uniform(-0.5, 0.5), n=6)
    # 头顶也不是光的：后半截支着几根短毛
    for i in range(7):
        x0 = -0.25 - 0.16 * hr.random()
        z0 = 3.0 + 0.018 * (1 - abs(x0 + 0.33) / 0.08)
        dx, dz = hr.uniform(-0.012, 0.03), hr.uniform(0.012, 0.03)
        M.tube(catmull([(x0, 0.0, z0 - 0.01, 0.004, 0.004), (x0 + dx * 0.5, 0.0, z0 + dz * 0.5, 0.0025, 0.0025),
                        (x0 + dx, 0.0, z0 + dz, 0.001, 0.001)], 4), seg=4, mat="ink_edge", weights={"head": 1.0})
    for _ in range(568):        # 旧版这一丛用掉的 568 个随机数，照样跳过
        rng.random()
    # 后脑勺往颈后乱开的几缕
    for (x, z, L) in ((-0.245, 2.99, 0.07), (-0.255, 2.975, 0.11), (-0.262, 2.96, 0.05)):
        M.strand((x, rng.uniform(-0.02, 0.02), z), L, 0.007, "head", rng, sway=0.01, lean=0.25, n=7)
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
        M.path(ctrl5, 64, seg=6, chain=[("thigh" + sfx, kn), ("shin" + sfx, len(ctrl) - 1)], rough=0.18, seed=y * 40)
        # 缠在腿上的第二股墨筋（概念图的腿不是光杆，是两三股拧在一起）
        off = [(x + 0.012 * math.sin(i * 1.9 + y * 30), y + 0.012 * math.cos(i * 1.9), z, r * 0.55, r * 0.55)
               for i, (x, z, r) in enumerate(ctrl)]
        M.path(off, 40, seg=3, mat="ink_edge", chain=[("thigh" + sfx, kn), ("shin" + sfx, len(ctrl) - 1)], rough=0.3, seed=y * 77)
        kx, kz = ctrl[kn][0], ctrl[kn][1]
        ax, az = ctrl[-1][0], ctrl[-1][1]
        # 膝结 + 垂两三滴
        M.blob((kx, y, kz + 0.012), 0.034, "shin" + sfx, rng, squash=(0.9, 0.85, 1.5))
        M.blob((kx + 0.012, y, kz - 0.045), 0.022, "shin" + sfx, rng, squash=(0.9, 0.9, 1.4))
        for _ in range(3):
            M.strand((kx + rng.uniform(-0.015, 0.015), y + rng.uniform(-0.015, 0.015), kz - 0.03), rng.uniform(0.05, 0.14),
                     0.008, "shin" + sfx, rng, sway=0.008, bead=rng.random() < 0.4)
        # 腿根的墨结
        M.blob((ctrl[0][0], y, ctrl[0][1] - 0.035), 0.040, "thigh" + sfx, rng, squash=(0.9, 0.85, 1.5))
        for _ in range(3):
            M.strand((ctrl[0][0] + rng.uniform(-0.02, 0.02), y, ctrl[0][1] - 0.06), rng.uniform(0.08, 0.2), 0.007,
                     "thigh" + sfx, rng, sway=0.01)
        # 脚：胫到脚踝鼓成一团不齐的墨（几团错开的小块，不是一只靴子），三根前趾一根后趾摊在地上，脚边溅几点墨
        M.blob((ax, y, 0.040), 0.032, "foot" + sfx, rng, squash=(1.4, 1.0, 1.25), rough=0.5)
        M.blob((ax - 0.03, y, 0.022), 0.026, "foot" + sfx, rng, squash=(1.3, 1.0, 0.8), rough=0.5)
        for (dx, dz, r) in ((-0.022, 0.13, 0.020), (0.020, 0.17, 0.017), (-0.012, 0.22, 0.014), (0.016, 0.08, 0.022)):
            M.blob((ax + dx, y + rng.uniform(-0.01, 0.01), dz), r, "shin" + sfx, rng, squash=(0.9, 0.9, 1.6), rough=0.4)
        for (dx, dy, L) in ((-1.0, -0.55, 0.08), (-1.0, 0.05, 0.10), (-1.0, 0.6, 0.075), (1.0, 0.1, 0.06)):
            d = Vector((dx, dy, 0)).normalized()
            p0 = Vector((ax, y, 0.022))
            p1 = p0 + d * L
            pm = (p0 + p1) / 2
            M.tube([(p0.x, p0.y, p0.z, 0.020, 0.016), (pm.x, pm.y, 0.012, 0.014, 0.010),
                    (p1.x, p1.y, 0.005, 0.007, 0.005), (p1.x + d.x * 0.015, p1.y + d.y * 0.015, 0.004, 0.002, 0.002)],
                   seg=5, weights={"foot" + sfx: 1.0}, rough=0.25, seed=dx + dy)
        for _ in range(9):
            r = rng.uniform(0.012, 0.035)
            M.blob((ax + rng.uniform(-0.18, 0.13), y + rng.uniform(-0.06, 0.06), 0.004), r, "ground", rng,
                   squash=(1.5, 1.0, 0.18), rough=0.4, mat="ink_wet")
        # 胫上挂下来的墨丝，靠近脚踝的几缕一直拖到地（概念图脚边那层“网”）
        shin = ctrl[kn:]

        def on_shin(t):                      # 沿胫的折线取点（腿是弯的，不能拿膝—踝直线插值）
            u = t * (len(shin) - 1)
            k = min(int(u), len(shin) - 2)
            f = u - k
            return shin[k][0] + (shin[k + 1][0] - shin[k][0]) * f, shin[k][1] + (shin[k + 1][1] - shin[k][1]) * f

        for t, L in ((0.18, 0.16), (0.4, 0.12), (0.6, 0.1), (0.8, None), (0.9, None), (0.96, None)):
            x, z = on_shin(t)
            M.strand((x, y, z), (z - 0.004) if L is None else L, 0.0075, "shin" + sfx, rng,
                     sway=0.010, lean=rng.uniform(-0.35, 0.35) if L is None else 0.0, n=7)
        # 胫下半截贴着腿垂的两股细墨（原画脚边那两三根平行的线），一直拖进墨潭
        for sgn, t0 in ((1, 0.5), (-1, 0.68), (1, 0.8)):
            x, z = on_shin(t0)
            M.strand((x + sgn * 0.008, y + 0.012, z), z - 0.004, 0.0045, "shin" + sfx, rng, sway=0.012,
                     lean=sgn * rng.uniform(0.04, 0.09), bead=True, n=10)

    leg(".F", YF, [(-0.205, 1.84, 0.036), (-0.215, 1.78, 0.032), (-0.236, 1.72, 0.027), (-0.250, 1.66, 0.025),
                   (-0.270, 1.60, 0.021), (-0.286, 1.54, 0.018), (-0.310, 1.48, 0.018), (-0.325, 1.42, 0.015),
                   (-0.340, 1.36, 0.013), (-0.337, 1.29, 0.020), (-0.347, 1.23, 0.018), (-0.362, 1.17, 0.015),
                   (-0.371, 1.11, 0.013), (-0.383, 1.05, 0.018), (-0.380, 0.99, 0.033), (-0.368, 0.93, 0.032),
                   (-0.350, 0.87, 0.021), (-0.337, 0.81, 0.021), (-0.328, 0.75, 0.018), (-0.322, 0.69, 0.014),
                   (-0.313, 0.63, 0.015), (-0.305, 0.57, 0.012), (-0.298, 0.50, 0.012), (-0.292, 0.41, 0.012),
                   (-0.287, 0.32, 0.013), (-0.278, 0.24, 0.014), (-0.270, 0.19, 0.018), (-0.266, 0.14, 0.026),
                   (-0.262, 0.08, 0.033), (-0.264, 0.04, 0.036)], 14)
    leg(".B", YB, [(-0.088, 1.85, 0.036), (-0.100, 1.72, 0.032), (-0.098, 1.62, 0.022), (-0.076, 1.54, 0.016),
                   (-0.060, 1.45, 0.015), (-0.045, 1.36, 0.013), (-0.031, 1.27, 0.019), (-0.014, 1.17, 0.013),
                   (0.000, 1.08, 0.012), (0.016, 1.00, 0.018), (0.030, 0.94, 0.027), (0.050, 0.87, 0.017),
                   (0.085, 0.81, 0.018), (0.112, 0.75, 0.024), (0.133, 0.69, 0.019), (0.150, 0.63, 0.013),
                   (0.167, 0.57, 0.016), (0.192, 0.50, 0.014), (0.210, 0.44, 0.016), (0.228, 0.38, 0.021),
                   (0.243, 0.32, 0.018), (0.262, 0.26, 0.026), (0.280, 0.20, 0.034), (0.286, 0.14, 0.032),
                   (0.276, 0.08, 0.035), (0.272, 0.04, 0.038)], 10)

    # ---- 驼肩下面不是实心的身子，是一副“墨笼”：前沿一根、前二一根、中间墨柱、后沿一根弯弧、再往后一缕长丝，
    # 中间留着透光的缝（12-17 用户：“保持躯干部分中间留空”）。位置按 B1 减去去人物底图逐行量（厘米，相对两脚中点）：
    # 前沿 -24..-21、前二 -19..-16、墨柱 -17..-5 → -13..-7、后沿 -2..+2、长丝 +3..+7；墨柱和后沿之间空约 5cm。
    def rag(ctrl, chain, n=14, seg=4):
        # 干笔拉出来的线不直：每个控制点左右抖几毫米、粗细抖两三成
        ctrl = [ctrl[0]] + [(x + rng.uniform(-0.005, 0.005), y, z, rn * rng.uniform(0.75, 1.15), rs) for (x, y, z, rn, rs) in ctrl[1:]]
        M.path(ctrl, n, seg=seg, mat="ink_edge", chain=chain, rough=0.3, seed=ctrl[0][0] * 31)

    # 后沿弯弧（像一根肋）：肩后角 → 往后鼓到 +1cm → 收回胯后
    rag([(-0.030, 0.035, 2.56, 0.014, 0.012), (-0.008, 0.04, 2.45, 0.013, 0.011), (0.000, 0.04, 2.35, 0.012, 0.010),
         (0.012, 0.04, 2.24, 0.010, 0.009), (0.010, 0.04, 2.10, 0.010, 0.009), (-0.006, 0.04, 2.00, 0.010, 0.008),
         (-0.026, 0.035, 1.92, 0.008, 0.007), (-0.045, 0.03, 1.87, 0.004, 0.004)], [("rag.B1", 2.5), ("rag.B2", 5), ("rag.B3", 7)], n=18)
    # 最后面那缕长丝（翅的残迹）：从后沿外侧分出来，一直垂到大腿中段
    rag([(-0.010, 0.05, 2.50, 0.009, 0.008), (0.030, 0.05, 2.40, 0.010, 0.009), (0.052, 0.05, 2.28, 0.010, 0.008),
         (0.045, 0.05, 2.15, 0.008, 0.007), (0.032, 0.05, 2.00, 0.007, 0.006), (0.030, 0.05, 1.80, 0.006, 0.005),
         (0.022, 0.05, 1.60, 0.004, 0.004), (0.016, 0.05, 1.38, 0.002, 0.002)], [("rag.B1", 2), ("rag.B2", 4), ("rag.B3", 7)], n=22)
    # 前沿（前胸的轮廓线）与前二
    rag([(-0.200, -0.03, 2.62, 0.014, 0.012), (-0.218, -0.03, 2.50, 0.016, 0.013), (-0.226, -0.03, 2.38, 0.015, 0.012), (-0.226, -0.03, 2.22, 0.015, 0.011),
         (-0.217, -0.03, 2.06, 0.012, 0.010), (-0.210, -0.03, 1.92, 0.010, 0.008), (-0.204, -0.03, 1.84, 0.003, 0.003)],
        [("rag.F1", 2), ("rag.F2", 5)], n=16)
    rag([(-0.175, 0.01, 2.54, 0.010, 0.009), (-0.180, 0.01, 2.44, 0.011, 0.009), (-0.178, 0.01, 2.30, 0.010, 0.008), (-0.172, 0.01, 2.15, 0.009, 0.008),
         (-0.170, 0.01, 2.00, 0.009, 0.007), (-0.166, 0.01, 1.90, 0.006, 0.005), (-0.163, 0.01, 1.85, 0.002, 0.002)],
        [("rag.F1", 1.5), ("rag.F2", 5)], n=14)
    # ---- 驼肩下沿挂的短墨丝，只落在墨柱的宽度里，不去填缝
    for i in range(26):
        z = rng.uniform(2.44, 2.56)
        x = rng.uniform(-0.165, -0.06)
        bone = "chest" if z > 2.36 else "spine"
        M.strand((x, rng.uniform(-0.04, 0.04), z), rng.uniform(0.04, 0.18), rng.uniform(0.004, 0.008), bone, rng,
                 sway=0.008, lean=rng.uniform(-0.03, 0.03), bead=rng.random() < 0.2, n=7)
    # 驼肩背上的毛边：几团糙墨 + 往后翘的碎丝（原画肩后角是毛的，不是光滑的蛋）
    for (x, z, r) in ((-0.045, 2.60, 0.020), (-0.030, 2.56, 0.016), (-0.07, 2.635, 0.018), (-0.20, 2.60, 0.016),
                      (-0.215, 2.55, 0.014)):
        M.blob((x, rng.uniform(-0.03, 0.03), z), r, "chest", rng, squash=(1.0, 1.0, 1.3), rough=0.5)
    for (x, z, L, ln) in ((-0.04, 2.62, 0.06, 0.5), (-0.03, 2.58, 0.09, 0.35), (-0.06, 2.645, 0.05, 0.7)):
        M.strand((x, rng.uniform(-0.02, 0.02), z), L, 0.005, "chest", rng, sway=0.008, lean=ln, n=6)
    # 墨柱里面的几道竖丝（柱身上的干笔纹），和胯下两三根
    for (x, z0, L, r) in ((-0.145, 2.40, 0.48, 0.007), (-0.058, 2.36, 0.40, 0.006), (-0.105, 2.15, 0.22, 0.007),
                          (-0.090, 2.05, 0.20, 0.006), (-0.030, 1.98, 0.10, 0.005), (-0.120, 1.95, 0.18, 0.005)):
        M.strand((x, rng.uniform(-0.02, 0.02), z0), L, r, "spine" if z0 > 2.0 else "hips", rng, sway=0.008, bead=L > 0.25, n=8)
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
            if parent in STRETCH:
                eb.inherit_scale = "NONE"
    for name, h, t, parent in M.drips:
        eb = ad.edit_bones.new(name)
        eb.head, eb.tail = h, t
        eb.parent = ad.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    groups = {n: ob.vertex_groups.new(name=n) for n in list(BONES) + [d[0] for d in M.drips]}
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
    R = {"neck1": (0, 0, 8), "neck2": (0, 0, 8), "neck3": (0, 0, 6), "neck4": (0, 0, 6), "head": (0, 0, -20), "chest": (0, 0, 10), "spine": (0, 0, 6),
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
                   "drip_bones": len([b for b in arm.data.bones if b.name.startswith("drip")]),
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
