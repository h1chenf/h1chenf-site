"""油画生产线 · 验证 1：残亭左右各接一屏的 3D 结构（只给 Qwen 当结构图、给切层当遮罩）。

游戏镜头一屏在活动层上宽 18.8 米：残亭这屏是 x ∈ [-9.4, 9.4]，左屏 [-28.2, -9.4]，右屏 [9.4, 28.2]。
左屏：条石墙接着残亭左边那垛高墙往左走，过 -14 米塌成台阶状的缺口，之后只剩一道矮护墙；路边一座小石龛（土地龛）；
      前景一棵从崖下长上来的枯树（只做暗色剪影，不进结构图，实时画在角色前面，见 build_fg_tree）。
右屏：残亭右边的三级垒石往右接成一道残墙，高—塌—矮—断；断口以后是开阔的台沿，留一段空地放验证 2 的石堆。

和 stage.py 同一套坐标（x 右、y 往里、z 上），同一套石块 / 苔 / 草的造法。
"""
import math

from mathutils import Vector

import importlib.util
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("oil_stage", os.path.join(_HERE, "stage.py"))
stage = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stage)

FLOOR_FRONT, FLOOR_BACK = stage.FLOOR_FRONT, stage.FLOOR_BACK
EXT = ((-31.0, -11.0), (11.0, 31.0))      # 两段新地面（残亭那屏的地面铺到 ±11）
PILE_X = (22.6, 26.2)                     # 验证 2：石堆放这一段（台沿后面留空）
PILE_Y = 0.7                              # 石堆中心的纵深


def build_ext_ground(B, S, rng):
    """接着残亭的湿石台、台沿毛石和挡墙往两边铺（做法和 stage.build_ground 一样）。"""
    for (xa, xb) in EXT:
        y = FLOOR_FRONT
        while y < FLOOR_BACK:
            d = min(rng.uniform(0.4, 0.75), FLOOR_BACK - y)
            x = xa - rng.uniform(0, 0.4)
            while x < xb:
                w = rng.uniform(0.8, 1.7)
                stage.rock(S, "flag", (w - 0.012, d - 0.012, 0.24), (x + w / 2, y + d / 2, -0.12 + rng.uniform(-0.006, 0.004)), rng,
                           rot=(rng.uniform(-0.004, 0.004), rng.uniform(-0.004, 0.004), 0), n=3, rnd=0.10, rough=0.006, chips=0,
                           tint=rng.uniform(0.88, 1.12), skew=0.0, edge=0.10)
                x += w
            y += d
        cx, wx = (xa + xb) / 2, xb - xa + 0.2
        B.box("dark_in", (wx, FLOOR_BACK - FLOOR_FRONT - 0.2, 0.1), (cx, (FLOOR_FRONT + FLOOR_BACK) / 2, -0.2))
        B.box("dark_in", (wx, 0.4, 3.2), (cx, FLOOR_FRONT + 0.15, -1.8))
        x = xa
        while x < xb:
            w = rng.uniform(0.45, 1.3)
            stage.rock(S, "rock_dark", (w * 1.02, 0.62, 0.40), (x + w / 2, FLOOR_FRONT - 0.10 + rng.uniform(-0.04, 0.04), -0.17 + rng.uniform(-0.02, 0.03)), rng,
                       rot=(rng.uniform(-0.04, 0.04), rng.uniform(-0.03, 0.03), rng.uniform(-0.07, 0.07)), n=4, rnd=0.18, rough=0.04, chips=3, tint=rng.uniform(0.8, 1.25))
            x += w
        z = -0.36
        for course in range(5):
            h = rng.uniform(0.34, 0.52)
            x = xa - (0.35 if course % 2 else 0.0)
            while x < xb:
                w = rng.uniform(0.4, 1.4)
                stage.rock(S, "rock_dark", (w * 1.03, 0.6, h * rng.uniform(0.85, 1.2)), (x + w / 2, FLOOR_FRONT - 0.20 + rng.uniform(-0.07, 0.07), z - h / 2), rng,
                           rot=(rng.uniform(-0.05, 0.05), 0, rng.uniform(-0.08, 0.08)), n=4, rnd=0.16, rough=0.05, chips=4, tint=rng.uniform(0.65, 1.2), flat_bottom=False)
                x += w
            z -= h * 0.95


def _wave(x, a, k):
    return a * math.sin(x * k) + 0.5 * a * math.sin(x * k * 2.7 + 1.3)


def build_ext_stones(B, S, rng):
    # ---------------- 右屏：残墙（后级，接 stage 里 top_c 在 10.6 米处的 ~2.3 米）
    def top_r_back(x):
        if x < 10.6: return 0.0
        if x < 14.0: return 2.45 + 0.25 * (x - 10.6) / 3.4 + _wave(x, 0.18, 1.7)          # 高的一段
        if x < 15.6: return max(0.45, 2.7 - 1.45 * (x - 14.0)) + _wave(x, 0.08, 4.0)       # 塌成台阶
        if x < 18.2: return 0.42 + _wave(x, 0.12, 2.9)                                    # 缺口：只剩墙根
        if x < 21.0: return 1.45 + _wave(x, 0.15, 2.1)                                    # 矮的一段
        if x < 21.8: return max(0.3, 1.45 - 1.4 * (x - 21.0))
        if PILE_X[0] - 0.4 < x < PILE_X[1] + 0.4: return 0.0                              # 石堆那一段：台沿后面空着
        return 0.26 + _wave(x, 0.06, 3.3)                                                 # 断口以后：矮台沿
    stage.stack(S, rng, 10.6, 31.0, 0.12, 1.0, top_r_back, w_rng=(0.34, 0.62), h_rng=(0.30, 0.52), d_row=0.44, rnd=0.11, rough=0.025, chips=3,
                moss=0.5, tufts=0.25, Bk=B)

    def top_r_mid(x):                       # 中级：接着 stage 的 top_b 再走两米，收住
        if x < 10.6: return 0.0
        if x < 12.6: return 1.25 + _wave(x, 0.08, 2.3)
        if x < 13.4: return max(0.0, 1.25 - 1.5 * (x - 12.6))
        return 0.0
    stage.stack(S, rng, 10.6, 13.4, -0.45, 0.12, top_r_mid, w_rng=(0.36, 0.66), h_rng=(0.28, 0.44), d_row=0.57, rnd=0.13, rough=0.03, chips=3,
                moss=0.6, tufts=0.3, Bk=B)

    def top_r_front(x):                     # 前级矮石坎：再走一米多就断，路面敞开
        if x < 10.6: return 0.0
        if x < 11.8: return 0.78 + _wave(x, 0.05, 3.1)
        if x < 12.3: return max(0.0, 0.78 - 1.5 * (x - 11.8))
        return 0.0
    stage.stack(S, rng, 10.6, 12.3, -1.30, -0.45, top_r_front, w_rng=(0.26, 0.56), h_rng=(0.22, 0.36), d_row=0.42, rnd=0.16, rough=0.035, chips=4,
                moss=0.55, tufts=0.3, Bk=B)
    # 缺口处塌下来的石块：散在墙根和台面后半（不挡活动线）
    for _ in range(16):
        x = rng.uniform(14.6, 18.4)
        yy = rng.uniform(-0.2, 0.9)
        s = rng.uniform(0.14, 0.34)
        stage.rock(S, "rock", (s * 1.5, s * 1.25, s), (x, yy, s * 0.42), rng, rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3)),
                   n=3, rnd=0.25, rough=0.06, chips=3, tint=rng.uniform(0.8, 1.2))
        if rng.random() < 0.35:
            stage.moss_clump(S, x, yy, s * 0.8, rng, r=0.1, n=4)
    for _ in range(7):
        x = rng.uniform(14.8, 18.0)
        stage.grass(S, x, rng.uniform(0.3, 0.9), 0.02, rng, n=rng.randint(4, 7), h=rng.uniform(0.14, 0.24))

    # ---------------- 左屏：条石墙（接 stage 里 top_back / top_ret 在 -10.6 米处的 ~2.8–2.9 米）
    def top_l_back(x):
        if x > -10.6: return 0.0
        if x > -14.0: return 2.75 + _wave(x, 0.2, 1.6)
        if x > -16.2: return max(0.5, 2.75 - 1.05 * (-14.0 - x)) + _wave(x, 0.06, 4.0)     # 台阶状塌口
        if -20.4 < x < -18.6: return 0.0                                                   # 石龛那一段
        if -27.3 < x < -25.9: return 2.0 + 0.35 * (x + 27.3) / 1.4 + _wave(x, 0.1, 5.0)   # 左头一截没塌的墙墩，给这一屏收个边
        return 0.42 + _wave(x, 0.14, 2.2)                                                 # 矮护墙
    stage.stack(S, rng, -31.0, -10.6, 0.45, 1.15, top_l_back, w_rng=(0.34, 0.6), h_rng=(0.32, 0.58), d_row=0.6, rnd=0.09, rough=0.02, chips=2,
                moss=0.35, tufts=0.15, Bk=B)

    def top_l_ret(x):                       # 往镜头这边伸的那段：再走两米多就收住
        if x > -10.6: return 0.0
        if x > -12.8: return 2.85 + _wave(x, 0.2, 1.7)
        if x > -13.8: return max(0.0, 2.85 - 2.9 * (-12.8 - x))
        return 0.0
    stage.stack(S, rng, -13.8, -10.6, -0.50, 0.45, top_l_ret, w_rng=(0.34, 0.62), h_rng=(0.32, 0.58), d_row=0.62, rnd=0.09, rough=0.02, chips=2,
                moss=0.3, tufts=0.12, Bk=B)
    # 护墙缺口处掉下的几块
    for _ in range(8):
        x = rng.uniform(-16.4, -13.6)
        yy = rng.uniform(-0.3, 0.4)
        s = rng.uniform(0.15, 0.32)
        stage.rock(S, "rock", (s * 1.5, s * 1.3, s), (x, yy, s * 0.42), rng, rot=(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3)),
                   n=3, rnd=0.22, rough=0.05, chips=3, tint=rng.uniform(0.8, 1.15))

    # 土地龛：路边一座齐腰高的小石龛（两块立石 + 后壁 + 压顶石板 + 底座），龛里黑，顶上长苔
    cx, cy = -19.5, 0.95
    stage.rock(S, "rock", (1.25, 0.8, 0.32), (cx, cy, 0.16), rng, n=4, rnd=0.12, rough=0.02, chips=2, tint=0.95)             # 底座
    for sx in (-0.42, 0.42):
        stage.rock(S, "rock", (0.24, 0.62, 0.78), (cx + sx, cy, 0.32 + 0.39), rng, n=4, rnd=0.10, rough=0.02, chips=2, tint=1.05)
    stage.rock(S, "rock_dark", (0.72, 0.16, 0.78), (cx, cy + 0.26, 0.32 + 0.39), rng, n=3, rnd=0.08, rough=0.02, chips=1, tint=0.7)
    B.box("dark_in", (0.6, 0.4, 0.7), (cx, cy + 0.05, 0.32 + 0.36))
    stage.rock(S, "rock", (1.15, 0.86, 0.17), (cx, cy - 0.02, 1.10 + 0.085), rng, rot=(0, 0.04, 0.03), n=4, rnd=0.12, rough=0.02, chips=3, tint=1.1)   # 压顶
    stage.moss_clump(S, cx - 0.2, cy, 1.27, rng, r=0.22, n=7)
    stage.grass(S, cx + 0.35, cy - 0.1, 1.27, rng, n=6, h=0.2)
    stage.moss_clump(S, cx + 0.6, cy - 0.35, 0.3, rng, r=0.15, n=5)


def build_fg_tree(B, rng, root=(-27.6, -3.4, -5.2)):
    """前景枯树：从崖下长上来的一棵老树，贴着左屏的左边往上、往右探出几根枝，压在画面左上角（08 §2.1：前景压边只放画面边角，
    不挡活动线）。只做形（暗色剪影），边由前景层的 shader 挖成干笔破边；实时画在角色前面，不进 Qwen 的画。"""
    def limb(a, d, length, r, depth, side):
        """一根枝：分三段弯着长，越往外越往下垂；沿途长几根短杈，末梢分叉"""
        p, dd = a, d.normalized()
        n = 3
        for i in range(n):
            bend = Vector((rng.uniform(-0.18, 0.18) + 0.12 * side, 0.0, rng.uniform(-0.15, 0.12) - 0.10 * (3 - depth) * (i + 1) / n))
            dd = (dd + bend).normalized()
            q = p + dd * (length / n) * rng.uniform(0.85, 1.15)
            r0, r1 = r * (1 - 0.22 * i / n), r * (1 - 0.22 * (i + 1) / n)
            B.cyl("ink", p, q, r0, seg=6 if r0 > 0.03 else 4, r2=r1)
            if depth > 0 and i < n - 1 and rng.random() < 0.55:      # 沿途的短杈
                sd = (dd + Vector((rng.uniform(-0.8, 0.8), 0, rng.uniform(-0.2, 0.7)))).normalized()
                limb(q, sd, length * rng.uniform(0.25, 0.45), r1 * 0.55, depth - 1, -side)
            p = q
        if depth > 0:
            for k in range(2 if depth > 1 else rng.choice((2, 3))):
                sd = (dd + Vector((rng.uniform(-0.7, 0.7), 0, rng.uniform(-0.25, 0.6)))).normalized()
                limb(p, sd, length * rng.uniform(0.5, 0.72), r * 0.55, depth - 1, side if k == 0 else -side)
        elif rng.random() < 0.4:                                   # 断茬
            B.cyl("ink", p, p + dd * 0.12, r * 0.5, seg=4, r2=r * 0.15)

    # 主干：从崖下斜着长上来，先往左歪、再往右拧，越往上越细
    a = Vector(root)
    d = Vector((0.05, 0.0, 1.0)).normalized()
    pts, rad = [a], 0.38
    for k in range(6):
        d = (d + Vector(((-0.10 if k < 2 else 0.17), 0.0, 0.0)) + Vector((rng.uniform(-0.04, 0.04), 0, 0))).normalized()
        b = pts[-1] + d * (1.75 - 0.12 * k)
        r1 = rad * 0.86
        B.cyl("ink", pts[-1], b, rad, seg=9, r2=r1)
        # 树皮上的疙瘩，轮廓不是一根光管子
        if rng.random() < 0.6:
            m = pts[-1].lerp(b, rng.uniform(0.3, 0.7))
            B.cyl("ink", m - d * 0.18, m + d * 0.18, r1 * 1.22, seg=7, r2=r1 * 1.05)
        pts.append(b)
        rad = r1
    # 三根大枝：两根往右探到路的上空（高过人头很多），一根往上
    limb(pts[4], Vector((0.75, 0.0, 0.9)), 3.4, rad * 1.1, 3, 1)
    limb(pts[5], Vector((1.0, 0.0, 0.75)), 4.0, rad * 0.95, 3, 1)
    limb(pts[6], Vector((0.2, 0.0, 1.0)), 2.4, rad * 0.8, 3, -1)
