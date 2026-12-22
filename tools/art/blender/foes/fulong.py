"""负笼（d004 方案 D · 杂兵 · 守位 / 硬面屏障）：建模 + 骨架 + 动作 + 烘帧。

两只歪叠、交叉封条封死的竹箱笼泡成墨墩，箱后鼓出一截无头弧背，背上垂下一条拖地的粗墨臂，箱下两条短粗墨墩腿。
正面（箱面）朝左；箱子始终紧闭（不张嘴，避开宝箱怪）。概念图取 c006 #10 的侧视摆法，封条 X 参考 #12。

  SAMPLES=12 ../../bin/blender-py fulong.py 输出目录 [动作 ...] [--render 0] [--still 图.png]
不写动作 = 全部。输出：<动作>_###.png + <动作>.json + spec.json（交给 pack_foe.py）。

尺寸（主角 1.75 米为尺）：高 1.55 米、宽 1.25 米；动作 12 fps；时长、判定按设计稿：
  垂绳钝拍 chuisheng（轻 · 亮金芒）：起手 0.22 / 预警 0.52 / 出手 0.18 / 收招 0.50（+0.30 收臂），前方 1.8 米 × 高 1.5 米
  叠箱压进 diexiang（重 · 不亮）：起手 0.28 / 预警 0.48 / 出手 0.38（前撞 2.4 米）/ 收招 0.65，高 1.55 米
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foekit as K  # noqa: E402

NAME = "fulong"
HEIGHT = 1.55
FPS = 12

# ---------------------------------------------------------------- 形
BOX1 = dict(cx=-0.22, z0=0.30, z1=0.84, hw=0.40, hd=0.30, tilt=0.0)      # 下箱
BOX2 = dict(cx=-0.19, z0=0.86, z1=1.33, hw=0.38, hd=0.28, tilt=-4.5)     # 上箱：歪一点（顶往后仰）
BONES = {
    "root": ((0, 0, 0), (0, 0, 0.25), None),
    "body": ((0, 0, 0.30), (0, 0, 0.85), "root"),
    "boxdrop": ((-0.57, 0, 0.0), (-0.57, 0, 0.86), "body"),        # 只在死的时候用：把上箱的支点甩到地上（平时不动）
    "box2": ((-0.57, 0, 0.86), (-0.57, 0, 1.33), "boxdrop"),       # 支点在上箱前下角：死的时候从前沿翻下去
    "back1": ((0.32, 0, 0.40), (0.42, 0, 0.95), "body"),
    "back2": ((0.42, 0, 0.95), (0.08, 0, 1.47), "back1"),
    "arm1": ((0.48, 0, 1.22), (0.60, 0, 0.85), "back2"),
    "arm2": ((0.60, 0, 0.85), (0.66, 0, 0.45), "arm1"),
    "arm3": ((0.66, 0, 0.45), (0.70, 0, 0.07), "arm2"),
    "legF1": ((-0.30, 0, 0.36), (-0.33, 0, 0.18), "body"),
    "legF2": ((-0.33, 0, 0.18), (-0.31, 0, 0.0), "legF1"),
    "legB1": ((0.10, 0, 0.36), (0.12, 0, 0.18), "body"),
    "legB2": ((0.12, 0, 0.18), (0.11, 0, 0.0), "legB1"),
    # 不蒙皮的辅助骨：判定框的两个角
    "hbH": ((-0.63, 0, 0.02), (0.60, 0, 1.50), "root"),             # 挨打框（整个墩子；挂 root：身子前倾时框不跟着转窄）
    "hbC": ((-1.85, 0, 0.0), (-0.40, 0, 1.50), "root"),             # 垂绳钝拍：前方 1.8 米 × 高 1.5 米
    "hbD": ((-0.85, 0, 0.0), (0.10, 0, 1.55), "root"),              # 叠箱压进：整摞箱子连箱面前一截（挂 root 跟着冲；0.95 米宽，一帧冲 0.6 米也不漏）
}
STRETCH = ("arm1", "arm2", "arm3")
KP = {
    "core": ("body", 0.6), "back_pt": ("back2", 0.35), "arm_tip": ("arm3", 1.0), "glint_at": ("arm3", 0.92),
    "foot_f": ("legF2", 1.0), "foot_b": ("legB2", 1.0), "box_top": ("box2", 1.0), "box_front": ("hbD", 0.0),
    "hurt_a": ("hbH", 0.0), "hurt_b": ("hbH", 1.0), "cs_a": ("hbC", 0.0), "cs_b": ("hbC", 1.0),
    "dx_a": ("hbD", 0.0), "dx_b": ("hbD", 1.0),
}


def rot2(x, z, cx, cz, deg):
    a = math.radians(deg)
    dx, dz = x - cx, z - cz
    return cx + dx * math.cos(a) - dz * math.sin(a), cz + dx * math.sin(a) + dz * math.cos(a)


def crate(M, b, bone, rng, seal_tail=False):
    """一只竹箱笼：圆角箱身 + 箱盖沿 + 三道篾箍 + 侧面竖篾 + 两根角竹 + 交叉封条（朝镜头那面）。全是圆角，没有直角色块。"""
    cx, z0, z1, hw, hd, tl = b["cx"], b["z0"], b["z1"], b["hw"], b["hd"], b["tilt"]
    pz = z0

    def P(x, z):
        return rot2(x, z, cx, pz, tl)

    def vslab(x, za, zb, w, d, y=0.0, mat="ink", sq=0.25, rough=0.0, chamfer=0.012):
        (xa, zaa), (xb, zbb) = P(x, za), P(x, zb)
        dx, dz = xb - xa, zbb - zaa
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        c = min(chamfer, L * 0.3)
        pts = [(xa, y, zaa, w * 0.86, d * 0.86), (xa + ux * c, y, zaa + uz * c, w, d),
               (xb - ux * c, y, zbb - uz * c, w, d), (xb, y, zbb, w * 0.86, d * 0.86)]
        M.slab(pts, seg=12, mat=mat, weights={bone: 1.0}, sq=sq, rough=rough, seed=rng.random() * 9)

    # 箱身（上下倒角）
    vslab(cx, z0, z1, hw, hd, mat="ink", sq=0.16, rough=0.015, chamfer=0.03)
    # 箱盖：顶上一圈略宽的沿
    vslab(cx, z1 - 0.075, z1 + 0.012, hw + 0.022, hd + 0.022, mat="ink", sq=0.14, chamfer=0.018)
    # 篾箍：底、中两道（顶上那道就是箱盖）
    for zz in (z0 + 0.035, (z0 + z1) * 0.5):
        vslab(cx, zz - 0.022, zz + 0.022, hw + 0.012, hd + 0.012, mat="ink_edge", sq=0.14, chamfer=0.008)
    # 朝镜头那面（-Y）的竖篾：成组、疏密不匀，留出大块休息区
    yf = -hd - 0.006
    xs = [cx - hw + 0.07, cx - hw + 0.15, cx - 0.06, cx + 0.02, cx + hw - 0.14, cx + hw - 0.07]
    for x in xs:
        vslab(x + rng.uniform(-0.01, 0.01), z0 + 0.06, z1 - 0.08, 0.018, 0.006, y=yf, mat="ink", sq=0.4, chamfer=0.006)
    # 角竹：前后两根竖的粗篾（比箱身探出一点）
    for x in (cx - hw + 0.012, cx + hw - 0.012):
        vslab(x, z0 - 0.01, z1 + 0.02, 0.026, hd + 0.012, mat="ink_edge", sq=0.45, chamfer=0.01)
    # 交叉封条（泡灰的旧纸，V 2.2–3.0）：两条斜贴在朝镜头那面
    inset = 0.06
    ys = yf - 0.010
    for (xa, za, xb, zb) in ((cx - hw + inset, z1 - inset - 0.04, cx + hw - inset, z0 + inset),
                             (cx - hw + inset, z0 + inset, cx + hw - inset, z1 - inset - 0.04)):
        (pa, qa), (pb, qb) = P(xa, za), P(xb, zb)
        n = 7
        pts = []
        for i in range(n):
            t = i / (n - 1)
            w = 0.038 * (1.0 + 0.10 * math.sin(t * 9 + rng.random() * 3))
            pts.append((pa + (pb - pa) * t, ys - 0.002 * math.sin(t * 3.1), qa + (qb - qa) * t, w, 0.004))
        M.slab(pts, seg=8, mat="paper", weights={bone: 1.0}, sq=0.35)
    # 封条交叉处一块方形压签（小圆角）
    (mx, mz) = P(cx, (z0 + z1 - 0.04) * 0.5)
    M.slab([(mx, ys - 0.006, mz - 0.05, 0.05, 0.004), (mx, ys - 0.006, mz + 0.05, 0.05, 0.004)],
           seg=8, mat="paper", weights={bone: 1.0}, sq=0.3)
    if seal_tail:
        # 一截撕开的封条尾巴，垂在箱角，跟着晃（自己的小骨）
        (tx, tz) = P(cx + hw - inset, z0 + inset)
        M.strand((tx + 0.01, ys - 0.004, tz + 0.02), 0.20, 0.022, bone, rng, sway=0.015, seg=6, mat="paper", lean=0.12, n=6)


def build_mesh(rng):
    M = K.Mesh()
    crate(M, BOX1, "body", rng, seal_tail=True)
    crate(M, BOX2, "box2", rng)
    # 两只箱之间的捆绳：从后侧绕下来，紧贴箱后沿
    M.path([(0.20, -0.10, 0.32, 0.012, 0.012), (0.205, -0.12, 0.85, 0.012, 0.012), (0.185, -0.08, 1.33, 0.012, 0.012),
            (0.10, -0.05, 1.37, 0.012, 0.012)], 14, seg=6, mat="ink_edge",
           chain=[("body", 3)])
    # 箱顶青苔（压成晕边那档的中形，成团，不铺满）
    for (x, r) in ((-0.42, 0.07), (-0.30, 0.05), (-0.08, 0.06)):
        (px, pz) = rot2(x, BOX2["z1"] + 0.02, BOX2["cx"], BOX2["z0"], BOX2["tilt"])
        M.blob((px, -0.05, pz), r, "box2", rng, mat="ink_edge", squash=(1.3, 2.6, 0.45), rough=0.3, rings=4, seg=10)
    for (x, r) in ((-0.55, 0.05), (-0.12, 0.045)):
        M.blob((x, -0.20, BOX1["z1"] + 0.005), r, "body", rng, mat="ink_edge", squash=(1.4, 1.6, 0.4), rough=0.3, rings=4, seg=10)

    # 箱后的墨背：从箱底后侧鼓起，弧到箱顶后沿（无头的弧肩），前高后弧
    back = [(0.30, 0.02, 0.34, 0.15, 0.22), (0.40, 0.02, 0.62, 0.20, 0.25), (0.42, 0.02, 0.98, 0.21, 0.26),
            (0.32, 0.02, 1.30, 0.20, 0.24), (0.12, 0.02, 1.45, 0.15, 0.20), (-0.08, 0.04, 1.40, 0.07, 0.14)]
    M.path(back, 20, seg=14, mat="ink", chain=[("body", 1.6), ("back1", 2.6), ("back2", 5)], rough=0.14, seed=3.1)
    # 背上鼓起的墨瘤（打散管子的光滑感，成团不碎）
    for (x, z, r, bn) in ((0.50, 0.52, 0.13, "back1"), (0.53, 0.86, 0.14, "back1"), (0.50, 1.14, 0.13, "back2"),
                          (0.38, 1.34, 0.13, "back2"), (0.20, 1.45, 0.11, "back2")):
        M.blob((x, 0.0, z), r, bn, rng, mat="ink", squash=(1.0, 1.7, 1.15), rough=0.12, rings=6, seg=12)
    # 背和箱子交界处的墨（把箱子“含”住）
    M.blob((0.16, 0.0, 0.50), 0.20, {"body": 1.0}, rng, mat="ink", squash=(1.0, 1.3, 1.25), rough=0.2, rings=6, seg=12)
    M.blob((0.14, 0.02, 1.08), 0.16, {"back1": 1.0}, rng, mat="ink", squash=(1.0, 1.4, 1.5), rough=0.2, rings=6, seg=12)
    # 背上淌下来的墨丝
    for (x, z, L) in ((0.66, 1.00, 0.26), (0.68, 0.72, 0.20), (0.52, 1.40, 0.22), (0.62, 0.46, 0.24), (0.34, 1.55, 0.16),
                      (0.42, 0.34, 0.18), (0.30, 0.30, 0.14)):
        M.strand((x, -0.02, z), L, 0.03, "back1" if z < 1.0 else "back2", rng, sway=0.02, bead=True, n=6)
    # 箱底往下渗的墨（箱子泡在墨里）
    for (x, L) in ((-0.52, 0.12), (-0.05, 0.09), (0.12, 0.14)):
        M.strand((x, -0.24, BOX1["z0"] + 0.01), L, 0.018, "body", rng, sway=0.01, bead=True, n=5, own_bone=False)

    # 粗墨臂：从后肩垂到地，末端一团墨手拖在水里
    arm = [(0.48, 0.10, 1.22, 0.105, 0.10), (0.56, 0.10, 0.98, 0.095, 0.095), (0.60, 0.10, 0.85, 0.09, 0.09),
           (0.64, 0.10, 0.62, 0.082, 0.082), (0.66, 0.10, 0.45, 0.078, 0.078), (0.69, 0.10, 0.22, 0.075, 0.075),
           (0.70, 0.10, 0.08, 0.08, 0.08)]
    M.path(arm, 24, seg=12, mat="ink", chain=[("arm1", 2), ("arm2", 4), ("arm3", 6)], rough=0.08, seed=7.7)
    M.blob((0.70, 0.10, 0.08), 0.10, "arm3", rng, mat="ink_wet", squash=(1.25, 1.0, 0.75), rough=0.25)
    for k in range(3):
        M.strand((0.66 + k * 0.04, 0.10 + (k - 1) * 0.03, 0.05), 0.06, 0.018, "arm3", rng, sway=0.01, n=4, own_bone=False)

    # 两条墨墩腿：短、粗，脚下洇开
    for (pre, x) in (("legF", -0.30), ("legB", 0.10)):
        M.path([(x, 0.0, 0.40, 0.12, 0.13), (x - 0.03, 0.0, 0.18, 0.11, 0.12), (x - 0.01, 0.0, 0.04, 0.13, 0.14)], 10, seg=12,
               mat="ink", chain=[(pre + "1", 1), (pre + "2", 2)], rough=0.12, seed=x * 10)
        M.blob((x - 0.01, 0.0, 0.03), 0.14, pre + "2", rng, mat="ink_wet", squash=(1.35, 1.2, 0.30), rough=0.3)
        M.strand((x + 0.08, 0.0, 0.30), 0.10, 0.02, pre + "1", rng, sway=0.01, n=5, own_bone=False)
    return M


# ---------------------------------------------------------------- 动作
def walk_clip():
    """沉步挪移：1.33 秒一循环、往前 0.5 米；两腿交替（支撑腿往后蹬，脚贴地），落脚时身子往下一沉。"""
    L, move = 4.0 / 3.0, -0.5
    keys = []
    n = 16
    for i in range(n + 1):
        t = L * i / n
        ph = i / n
        pose = {}
        for pre, off in (("legF", 0.0), ("legB", 0.5)):
            q = (ph + off) % 1.0
            if q < 0.55:              # 支撑：脚相对身子往后走 0.25 米
                u = q / 0.55
                a = -20.0 + 40.0 * u
                bend = 0.0
            else:                     # 迈步：抬起往前
                u = (q - 0.55) / 0.45
                a = 20.0 - 40.0 * (0.5 - 0.5 * math.cos(math.pi * u))
                bend = -38.0 * math.sin(math.pi * u)
            pose[pre + "1"] = a + (-bend * 0.35)
            pose[pre + "2"] = bend
        drop = -0.035 * (0.5 + 0.5 * math.cos(4 * math.pi * ph))
        pose["body"] = 2.2 * math.sin(2 * math.pi * ph + 0.6)
        pose["box2"] = -1.4 * math.sin(2 * math.pi * ph + 1.3)
        pose["back1"] = 1.5 * math.sin(4 * math.pi * ph + 0.9)
        pose["back2"] = 2.5 * math.sin(4 * math.pi * ph + 1.6)
        pose["arm1"] = 6.0 + 4.0 * math.sin(2 * math.pi * ph + 2.0)
        keys.append({"t": t, "pose": pose, "root": (0.0, drop), "ease": "lin"})
    return {"len": L, "loop": True, "move": move, "keys": keys,
            "events": [(0.0, "stamp@foot_f"), (L * 0.5, "stamp@foot_b")]}


def idle_clip():
    L = 2.0
    keys = []
    for i in range(9):
        ph = i / 8
        keys.append({"t": L * ph, "ease": "lin", "root": (0.0, -0.008 * (1 - math.cos(2 * math.pi * ph))), "pose": {
            "body": 0.6 * math.sin(2 * math.pi * ph), "box2": -0.8 * math.sin(2 * math.pi * ph + 0.7),
            "back1": 1.4 * math.sin(2 * math.pi * ph + 0.4), "back2": 2.6 * math.sin(2 * math.pi * ph + 1.0),
            "arm1": 3.0 * math.sin(2 * math.pi * ph + 1.9), "arm2": 2.0 * math.sin(2 * math.pi * ph + 2.6)}})
    return {"len": L, "loop": True, "move": 0.0, "keys": keys}


REST = {}


def chuisheng_clip():
    """垂绳钝拍（轻 · 亮金芒）：粗墨臂从背后慢慢抬过箱顶（0.22）→ 举着、身子前倾、臂梢亮金芒（0.52）→ 往前重拍砸地（0.18）
    → 墨臂陷在水里微晃（0.50）→ 收回背后（0.30）。"""
    up = {"body": 4.0, "back1": 4.0, "back2": 8.0, "arm1": 166.0, "arm2": 28.0, "arm3": 26.0, "legF1": 3.0, "legB1": -4.0}
    hold = {"body": 8.0, "back1": 5.0, "back2": 10.0, "arm1": 178.0, "arm2": 36.0, "arm3": 34.0, "legF1": 5.0, "legB1": -7.0,
            "legB2": 4.0}
    slam = {"body": 11.0, "back1": 6.0, "back2": 6.0, "arm1": 268.0, "arm2": 4.0, "arm3": -6.0, "legF1": 8.0, "legF2": -4.0,
            "legB1": -10.0, "legB2": 6.0}
    lie = dict(slam, arm2=7.0, arm3=-12.0, body=9.0)
    lie2 = dict(slam, arm2=2.0, arm3=-4.0, body=8.5, arm1=266.0)
    s_up = {"arm1": 1.10, "arm2": 1.10, "arm3": 1.10}
    s_slam = {"arm1": 1.72, "arm2": 1.72, "arm3": 1.72}
    return {"len": 1.72, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.22, "pose": up, "scale": s_up, "ease": "io"},
        {"t": 0.62, "pose": hold, "scale": dict(s_up, arm1=1.14), "ease": "io", "root": (0.03, -0.02)},
        {"t": 0.74, "pose": dict(hold, arm1=182.0, body=7.0), "scale": dict(s_up, arm1=1.16), "ease": "io", "root": (0.04, -0.03)},
        {"t": 0.86, "pose": slam, "scale": s_slam, "ease": "in", "root": (-0.04, -0.05)},
        {"t": 0.92, "pose": dict(slam, arm2=10.0, arm3=-14.0), "scale": s_slam, "ease": "out", "root": (-0.04, -0.06)},
        {"t": 1.10, "pose": lie, "scale": s_slam, "ease": "io", "root": (-0.03, -0.05)},
        {"t": 1.42, "pose": lie2, "scale": dict(arm1=1.66, arm2=1.66, arm3=1.66), "ease": "io", "root": (-0.02, -0.04)},
        {"t": 1.72, "pose": {}, "scale": {}, "ease": "io"},
    ], "hits": [{"id": "chuisheng", "t0": 0.74, "t1": 0.92, "dmg": 1, "heavy": False, "glint": True,
                 "box": {"kp": ["cs_a", "cs_b"], "grow": 0.0}}],
        "events": [(0.22, "glint@glint_at"), (0.86, "slam@arm_tip")]}


def diexiang_clip():
    """叠箱压进（重 · 不亮金芒）：双墩足下沉、箱体闷响（0.28）→ 底缘翻墨浪、身子往后攒劲（0.48）→ 扛箱强推前撞 2.4 米（0.38）
    → 前倾刹停、后背大开（0.65）。根位移画进图里，结束时游戏把节点挪过去。"""
    sink = {"body": -3.0, "legF1": -12.0, "legF2": 22.0, "legB1": -8.0, "legB2": 20.0, "back1": -3.0, "back2": -6.0,
            "arm1": -14.0, "arm2": -6.0}
    coil = {"body": -6.0, "legF1": -16.0, "legF2": 28.0, "legB1": -14.0, "legB2": 26.0, "back1": -5.0, "back2": -8.0,
            "arm1": -30.0, "arm2": -10.0, "arm3": 8.0, "box2": 1.0}
    push = {"body": 11.0, "legF1": -26.0, "legF2": 12.0, "legB1": 30.0, "legB2": -10.0, "back1": 6.0, "back2": 8.0,
            "arm1": 10.0, "arm2": 6.0, "box2": -2.5}
    push2 = {"body": 13.0, "legF1": 24.0, "legF2": -6.0, "legB1": -20.0, "legB2": 14.0, "back1": 7.0, "back2": 10.0,
             "arm1": 16.0, "arm2": 10.0, "box2": -3.0}
    brake = {"body": 15.0, "legF1": -22.0, "legF2": 8.0, "legB1": 18.0, "legB2": -6.0, "back1": 9.0, "back2": 14.0,
             "arm1": 24.0, "arm2": 14.0, "arm3": 8.0, "box2": 2.0}
    slump = {"body": 12.0, "legF1": -14.0, "legF2": 6.0, "legB1": 14.0, "legB2": -2.0, "back1": 8.0, "back2": 12.0,
             "arm1": 14.0, "arm2": 8.0, "box2": 1.0}
    return {"len": 1.79, "loop": False, "move": -2.4, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.28, "pose": sink, "root": (0.0, -0.07), "ease": "in"},
        {"t": 0.62, "pose": coil, "root": (0.06, -0.09), "ease": "io"},
        {"t": 0.76, "pose": dict(coil, body=-7.0), "root": (0.08, -0.09), "ease": "io"},
        {"t": 0.90, "pose": push, "root": (-0.85, -0.02), "ease": "in"},
        {"t": 1.02, "pose": push2, "root": (-1.75, -0.01), "ease": "lin"},
        {"t": 1.14, "pose": brake, "root": (-2.30, -0.04), "ease": "out"},
        {"t": 1.30, "pose": dict(brake, body=17.0), "root": (-2.40, -0.07), "ease": "out"},
        {"t": 1.60, "pose": slump, "root": (-2.40, -0.05), "ease": "io"},
        {"t": 1.79, "pose": {}, "root": (-2.40, 0.0), "ease": "io"},
    ], "hits": [{"id": "diexiang", "t0": 0.76, "t1": 1.14, "dmg": 1, "heavy": True,
                 "box": {"kp": ["dx_a", "dx_b"], "grow": 0.0, "ground": True}}],
        "events": [(0.28, "shake"), (0.40, "splash@foot_f"), (0.80, "splash@foot_b"), (1.14, "sweep@box_front")]}


def hit_front_clip():
    """正面受击：一刀砍在箱面上，闷震一下，纹丝不退（不溅墨）。"""
    return {"len": 0.42, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.05, "pose": {"body": -2.6, "box2": -1.6, "back2": -3.0, "arm1": -5.0}, "root": (0.025, -0.01), "ease": "snap"},
        {"t": 0.14, "pose": {"body": 1.0, "box2": 1.2, "back2": 2.0, "arm1": 3.0}, "root": (0.0, 0.0), "ease": "io"},
        {"t": 0.26, "pose": {"body": -0.5, "box2": -0.6, "back2": -1.0}, "ease": "io"},
        {"t": 0.42, "pose": {}, "ease": "io"},
    ]}


def hit_clip():
    """背面受创：软背挨了刀，身子往前一扑，背上崩出墨屑。"""
    return {"len": 0.58, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.06, "pose": {"body": 7.0, "back1": 10.0, "back2": 14.0, "arm1": 20.0, "arm2": 8.0, "box2": -2.0, "legB1": -8.0},
         "root": (-0.06, -0.02), "ease": "snap"},
        {"t": 0.22, "pose": {"body": 4.0, "back1": 5.0, "back2": 7.0, "arm1": 10.0, "box2": 1.0}, "root": (-0.05, -0.03), "ease": "out"},
        {"t": 0.58, "pose": {}, "root": (0.0, 0.0), "ease": "io"},
    ], "events": [(0.0, "spit@back_pt")]}


def turn_clip():
    """沉身挪着转过来（转身在播完时由游戏翻朝向）：原地跺两下、身子压低。"""
    return {"len": 0.66, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.16, "pose": {"legF1": -14.0, "legF2": 30.0, "body": -3.0, "back2": -5.0}, "root": (0.0, -0.04), "ease": "io"},
        {"t": 0.33, "pose": {"legB1": 12.0, "legB2": 28.0, "body": 3.0, "back2": 4.0}, "root": (0.0, -0.05), "ease": "io"},
        {"t": 0.50, "pose": {"body": -1.0, "back2": -2.0}, "root": (0.0, -0.03), "ease": "io"},
        {"t": 0.66, "pose": {}, "ease": "io"},
    ], "events": [(0.16, "stamp@foot_f"), (0.33, "stamp@foot_b")]}


def death_clip():
    """箱散化墨：上箱从前沿翻下去砸在地上，下箱往后坐塌，墨背软塌、墨臂瘫进水里，腿一软；之后游戏里接着化墨。"""
    a = {"body": -6.0, "box2": 14.0, "boxdrop": 4.0, "back1": -10.0, "back2": -18.0, "arm1": -20.0, "arm2": 10.0,
         "legF1": -10.0, "legF2": 20.0, "legB1": 12.0, "legB2": 20.0}
    b = {"body": -12.0, "box2": 30.0, "boxdrop": 34.0, "back1": -24.0, "back2": -40.0, "arm1": -38.0, "arm2": 22.0, "arm3": 18.0,
         "legF1": -24.0, "legF2": 46.0, "legB1": 26.0, "legB2": 40.0}
    c = {"body": -14.0, "box2": 4.0, "boxdrop": 92.0, "back1": -30.0, "back2": -52.0, "arm1": -46.0, "arm2": 28.0, "arm3": 26.0,
         "legF1": -30.0, "legF2": 60.0, "legB1": 34.0, "legB2": 52.0}
    return {"len": 1.5, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.18, "pose": a, "root": (0.02, -0.05), "ease": "out"},
        {"t": 0.55, "pose": b, "root": (0.06, -0.14), "ease": "io", "scale": {"back2": 0.88}},
        {"t": 0.78, "pose": c, "root": (0.07, -0.20), "ease": "in", "scale": {"back2": 0.72, "back1": 0.86}},
        {"t": 0.92, "pose": dict(c, boxdrop=86.0, box2=7.0), "root": (0.07, -0.21), "ease": "out", "scale": {"back2": 0.66, "back1": 0.82}},
        {"t": 1.5, "pose": dict(c, boxdrop=90.0, box2=2.0), "root": (0.07, -0.21), "ease": "io", "scale": {"back2": 0.62, "back1": 0.8}},
    ], "events": [(0.0, "burst@core"), (0.78, "slam@box_top"), (0.78, "splash@foot_f")]}


CLIPS = {"idle": idle_clip(), "walk": walk_clip(), "chuisheng": chuisheng_clip(), "diexiang": diexiang_clip(),
         "hit_front": hit_front_clip(), "hit": hit_clip(), "turn": turn_clip(), "death": death_clip()}
for c in CLIPS.values():
    c.setdefault("fps", FPS)

# 软的：墨臂（只在待机 / 走 / 挨打时垂；出招时臂由关键帧摆，弹簧只给一点拖拽）、封条尾巴、墨丝
DRIPS_FROM = 0


def springs_for(clip, allb):
    drips = [b for b in allb if b.startswith("drip")]
    soft = [{"bones": drips, "hz": 1.8, "zeta": 0.3, "g": 0.7, "drag": 1.2, "limit": 70.0}]
    if clip in ("idle", "walk", "hit", "hit_front", "turn"):
        soft.append({"bones": ["arm1", "arm2", "arm3"], "hz": 1.1, "zeta": 0.45, "g": 0.25, "drag": 0.6, "limit": 30.0})
    elif clip == "diexiang":
        soft.append({"bones": ["arm2", "arm3"], "hz": 1.3, "zeta": 0.45, "g": 0.15, "drag": 0.8, "limit": 40.0})
    return soft


SPEC = {"name": NAME, "height_m": HEIGHT,
        "hurt": {"body": {"kp": ["hurt_a", "hurt_b"], "grow": 0.0, "ground": True}},
        "kp_keep": ["core", "back_pt", "arm_tip", "glint_at", "foot_f", "foot_b", "box_top", "box_front"]}
VIEW = (-3.7, 1.6, -0.12, 3.0)


def main():
    args = sys.argv[1:]
    out = args[0]
    render_on = True
    still = None
    names = []
    i = 1
    while i < len(args):
        if args[i] == "--render":
            render_on = args[i + 1] != "0"
            i += 2
        elif args[i] == "--still":
            still = args[i + 1]
            i += 2
        else:
            names.append(args[i])
            i += 1
    names = names or list(CLIPS)
    rng = random.Random(20261217)
    sc = K.new_scene()
    M = build_mesh(rng)
    ob, arm, allb = K.build(M, BONES, NAME, stretch=STRETCH)
    # 封条纸：压到 V 2.2–3.0（洇过墨的旧纸，不发白）
    m = ob.data.materials[K.Mesh.MATS.index("paper")]
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.040, 0.040, 0.037, 1)
    # 泡透的竹和墨背都是哑光的（不要漆皮那种高光）
    for nm, r in (("ink", 0.62), ("ink_edge", 0.75)):
        ob.data.materials[K.Mesh.MATS.index(nm)].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = r
    print("faces", len(M.f), "verts", len(M.v))
    os.makedirs(out, exist_ok=True)
    K.ortho_camera(sc, VIEW, K.PPM_DUEL)
    if still:
        K.pose_still(sc, ob, arm, allb, {}, still, stretch=STRETCH)
        return
    json.dump(SPEC, open(os.path.join(out, "spec.json"), "w"), ensure_ascii=False, indent=1)
    for n in names:
        K.bake(sc, ob, arm, allb, CLIPS, [n], out, KP, VIEW, springs=springs_for(n, allb), fps=FPS,
               render_on=render_on, stretch=STRETCH)


if __name__ == "__main__":
    main()
