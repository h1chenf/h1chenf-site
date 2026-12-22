"""倾担（d004 方案 F · 城外区②常规精英 · 双态节奏考官）：建模 + 骨架 + 动作 + 烘帧。

一架走不平山道的活体大扁担：中间一道被压弯的瘦拱墨脊、两条细长支腿，顶上架一根 2.8 米的弯弓粗黑扁担；
两头各吊一只破白纸灯笼的空架，灯笼外面裹一只墨囊——灌满墨的那头鼓成拖地的重墨包袱（灯笼整个包在里面），
放空的那头墨囊瘪成一块破布搭在灯笼顶上，露出泡湿的冷灰灯笼纸（没点，不发光）。概念图取 c006 #16。
“倾墨换秤”就是墨顺着扁担顶从重头倒流到轻头：两头的墨囊一个瘪一个鼓，重头换到另一边。

做法（省一半烘图）：模型两头一样、身子左右对称；图集里永远是“重头朝前（-X）”。换秤这段烘成“前头放空、后头灌满”，
游戏里播完把朝向翻过来——翻过来正好又是“重头朝前”。所以：
  主角在重头那边 → 沉囊夯地（重 · 不亮）；在轻头那边 → 轻笼抽鞭（轻 · 亮金芒，往身后抽）；换秤 = 把重头换到另一边。

  SAMPLES=8 ../../bin/blender-py qingdan.py 输出目录 [动作 ...] [--render 0] [--still 图.png [动作 时刻]]
不写动作 = 全部。输出：<动作>_###.png + <动作>.json + spec.json（交给 pack_foe.py）。

尺寸（主角 1.75 米为尺）：总高约 2.1 米，扁担 2.8 米；动作 12 fps；时长、判定按设计稿：
  沉囊夯地 hangnang：起手 0.30 / 预警 0.52（重囊停在高处）/ 出手 0.22 / 收招 0.65；砸点 1.6×2.0 米 + 贴地墨浪往前 2.4×0.65 米
  轻笼抽鞭 choubian：起手 0.16 / 预警 0.44（灯笼底亮金芒）/ 出手 0.18 / 收招 0.42；身后 2.6×1.8 米弧带
  倾墨换秤 huancheng：起手 0.25（踮高、扁担举平到 1.85 米）/ 预警 0.65（墨沿担顶倒流）/ 出手 0.25 / 收招 0.50；
    新重头砸区 1.5×1.9 米，旧重头翘扫 1.6–2.6 米高
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foekit as K  # noqa: E402

NAME = "qingdan"
HEIGHT = 2.1
FPS = 12
SPEC_K = float(os.environ.get("SPEC_K", "0.5"))    # 墨的镜面反射倍数（压主体明度到 08 §2.1）

# 自己加的两种材质：没点的破白纸灯笼（泡湿冷灰纸，按 08 压到 V 4–5，不发光）；换秤时担顶倒流的那道浓黑湿墨（高光线 V≈5.8）
K.INK_SPEC["lantern"] = dict(base=(0.20, 0.205, 0.21), rough=0.9)
K.INK_SPEC["flow"] = dict(base=(0.002, 0.002, 0.0025), rough=0.06)
K.Mesh.MATS = K.Mesh.MATS + ["lantern", "flow"]

PIV = 1.70           # 扁担支点（脊顶）高
HALF = 1.39          # 半根扁担长（水平）
DROOP = 0.12         # 两头比支点低多少（弯弓）
ROPE = 0.22          # 吊绳
SACK_L = 0.88        # 灌满的墨囊长
LANT_TOP = 0.10      # 灯笼顶离绳头
LANT_L = 0.42

TIP = (HALF, PIV - DROOP)


def end_bones(s, pre):
    """一头：s = -1 前（-X）/ +1 后。"""
    x = s * HALF
    zt = PIV - DROOP
    return {
        "rope%s1" % pre: ((x, 0, zt), (x, 0, zt - ROPE * 0.5), "pole_" + pre),
        "rope%s2" % pre: ((x, 0, zt - ROPE * 0.5), (x, 0, zt - ROPE), "rope%s1" % pre),
        "sack_" + pre: ((x, 0, zt - ROPE), (x, 0, zt - ROPE - SACK_L), "rope%s2" % pre),
        "lant_" + pre: ((x, 0, zt - ROPE - LANT_TOP), (x, 0, zt - ROPE - LANT_TOP - LANT_L), "rope%s2" % pre),
    }


BONES = {
    "root": ((0, 0, 0), (0, 0, 0.25), None),
    "hip": ((0, 0, 0.88), (0, 0, 1.08), "root"),
    "spine1": ((0, 0, 1.08), (0, 0, 1.38), "hip"),
    "spine2": ((0, 0, 1.38), (0, 0, PIV - 0.02), "spine1"),
    "beam": ((0, 0, PIV), (0, 0, PIV + 0.2), "spine2"),
    "pole_f": ((0, 0, PIV), (-HALF, 0, PIV - DROOP), "beam"),
    "pole_b": ((0, 0, PIV), (HALF, 0, PIV - DROOP), "beam"),
    "flow_f": ((-HALF, 0, PIV - DROOP + 0.05), (0, 0, PIV + 0.05), "pole_f"),
    "flow_b": ((0, 0, PIV + 0.05), (HALF, 0, PIV - DROOP + 0.05), "pole_b"),
    "thighF": ((-0.03, 0, 0.90), (-0.22, 0, 0.48), "root"),
    "shinF": ((-0.22, 0, 0.48), (-0.29, 0, 0.07), "thighF"),
    "footF": ((-0.29, 0, 0.07), (-0.42, 0, 0.01), "shinF"),
    "thighB": ((0.03, 0, 0.90), (0.22, 0, 0.48), "root"),
    "shinB": ((0.22, 0, 0.48), (0.29, 0, 0.07), "thighB"),
    "footB": ((0.29, 0, 0.07), (0.42, 0, 0.01), "shinB"),
    "wave": ((-1.70, 0, 0.0), (-4.30, 0, 0.0), "root"),
    # 不蒙皮的辅助骨：判定框的两个角（挂 root）
    "hbS": ((-2.20, 0, 0.0), (-0.60, 0, 2.0), "root"),      # 沉囊夯地砸点 1.6×2.0
    "hbW": ((-4.60, 0, 0.0), (-2.20, 0, 0.65), "root"),     # 贴地墨浪 2.4×0.65
    "hbC": ((0.30, 0, 0.20), (2.90, 0, 2.00), "root"),      # 轻笼抽鞭：身后 2.6×1.8
    "hbB": ((0.60, 0, 0.0), (2.10, 0, 1.90), "root"),       # 换秤：新重头（身后）砸区 1.5×1.9
    "hbU": ((-2.00, 0, 1.60), (-0.60, 0, 2.60), "root"),    # 换秤：旧重头翘扫 1.6–2.6 米高
}
BONES.update(end_bones(-1, "f"))
BONES.update(end_bones(1, "b"))
UNIFORM = ("sack_f", "sack_b", "wave")      # 这些骨按比例整体缩放（墨囊鼓瘪、墨浪涌出）
STRETCH = ()
KP = {
    "core": ("spine1", 0.5), "spine_top": ("spine2", 1.0), "beam_c": ("beam", 0.0), "hip": ("hip", 0.0),
    "foot_f": ("footF", 1.0), "foot_b": ("footB", 1.0), "knee_f": ("shinF", 0.0), "knee_b": ("shinB", 0.0),
    "tip_f": ("pole_f", 1.0), "tip_b": ("pole_b", 1.0),
    "sack_f": ("sack_f", 0.55), "sack_b": ("sack_b", 0.55), "sackbot_f": ("sack_f", 1.0), "sackbot_b": ("sack_b", 1.0),
    "glint_at": ("lant_b", 1.0), "lantbot_f": ("lant_f", 1.0),
    "wave1": ("wave", 0.25), "wave2": ("wave", 0.6), "wave3": ("wave", 0.95),
    "s_a": ("hbS", 0.0), "s_b": ("hbS", 1.0), "w_a": ("hbW", 0.0), "w_b": ("hbW", 1.0),
    "c_a": ("hbC", 0.0), "c_b": ("hbC", 1.0), "b_a": ("hbB", 0.0), "b_b": ("hbB", 1.0),
    "u_a": ("hbU", 0.0), "u_b": ("hbU", 1.0),
}

# 墨囊、墨浪按比例缩放：foekit 的 Poser 只沿骨长方向拉，这里在它后面补一刀（只动本脚本里的骨）
_orig_apply = K.Poser.apply


def _apply(self, ang, root_xz=(0.0, 0.0), root_rot=0.0, scales=None):
    _orig_apply(self, ang, root_xz, root_rot, scales)
    for bn in UNIFORM:
        s = (scales or {}).get(bn, 1.0)
        self.arm.pose.bones[bn].scale = (s, s, s)


K.Poser.apply = _apply


# ---------------------------------------------------------------- 形
def lantern(M, x, z_top, bone, rng):
    """没点的破白纸灯笼：上下两道墨木圈、鼓肚纸身、正面几根竹篾、一块撕开垂下的纸、底下一截挂钩。"""
    zt = z_top
    zb = z_top - LANT_L
    # 上盖：小圆角墨木圈 + 吊环
    M.slab([(x, 0, zt + 0.02, 0.10, 0.10), (x, 0, zt - 0.03, 0.125, 0.125)], seg=14, mat="ink", weights={bone: 1.0}, sq=0.45)
    M.path([(x, 0, zt + 0.02, 0.012, 0.012), (x - 0.03, 0, zt + 0.07, 0.01, 0.01), (x + 0.03, 0, zt + 0.09, 0.01, 0.01),
            (x, 0, zt + 0.10, 0.01, 0.01)], 8, seg=6, mat="ink_edge", weights={bone: 1.0})
    # 纸身：鼓肚，左右（纵深）一样圆
    prof = [(0.00, 0.112), (0.05, 0.14), (0.14, 0.158), (0.24, 0.160), (0.33, 0.148), (0.40, 0.118)]
    pts = [(x, 0, zt - 0.03 - d, r, r) for d, r in prof]
    M.tube(pts, seg=18, mat="lantern", weights={bone: 1.0}, rough=0.03, seed=rng.random() * 9, cap=(False, False))
    # 正面竹篾（成组、留出大块纸面休息区）
    for k, xo in enumerate((-0.10, -0.035, 0.06, 0.12)):
        zz = [zt - 0.04, zt - 0.20, zt - 0.40]
        M.path([(x + xo * 0.8, -0.118, zz[0], 0.006, 0.004), (x + xo, -0.158, zz[1], 0.006, 0.004),
                (x + xo * 0.78, -0.118, zz[2], 0.006, 0.004)], 7, seg=5, mat="ink_edge", weights={bone: 1.0})
    # 两道横篾
    for d, r in ((0.14, 0.162), (0.28, 0.157)):
        M.tube([(x - r * 0.98, -0.02, zt - 0.03 - d, 0.007, 0.006), (x, -r - 0.004, zt - 0.03 - d, 0.007, 0.006),
                (x + r * 0.98, -0.02, zt - 0.03 - d, 0.007, 0.006)], seg=5, mat="ink_edge", weights={bone: 1.0})
    # 撕开的破口：正面一道泡黑的裂口（暗纸，不挖洞）
    M.path([(x + 0.03, -0.158, zt - 0.08, 0.008, 0.004), (x + 0.07, -0.163, zt - 0.13, 0.012, 0.004),
            (x + 0.03, -0.165, zt - 0.19, 0.016, 0.004), (x + 0.06, -0.163, zt - 0.25, 0.010, 0.004),
            (x + 0.04, -0.158, zt - 0.30, 0.006, 0.004)], 12, seg=6, mat="ink_edge", weights={bone: 1.0})
    # 下圈 + 挂钩
    M.slab([(x, 0, zb + 0.03, 0.115, 0.115), (x, 0, zb - 0.01, 0.10, 0.10)], seg=14, mat="ink", weights={bone: 1.0}, sq=0.45)
    M.path([(x, 0, zb - 0.01, 0.014, 0.014), (x, 0, zb - 0.07, 0.012, 0.012), (x + 0.02, 0, zb - 0.10, 0.01, 0.01)], 6, seg=6,
           mat="ink", weights={bone: 1.0})
    # 一块撕下来垂着的纸
    M.strand((x - 0.13, -0.05, zt - 0.20), 0.18, 0.03, bone, rng, sway=0.012, seg=6, mat="lantern", lean=-0.2, n=6)


def sack(M, x, z_top, bone, rng):
    """灌满墨的重囊：上面扎口吊着，往下张开成一大块垂坠的湿墨包袱（竖褶），下摆破成一条条拖在地上、洇进墨潭。
    整只按比例缩（放空时瘪成一小块破布搭在灯笼顶上）。"""
    prof = [(0.00, 0.07, 0.07), (0.08, 0.13, 0.12), (0.22, 0.21, 0.19), (0.42, 0.29, 0.25), (0.62, 0.35, 0.29),
            (0.78, 0.39, 0.31), (0.86, 0.40, 0.30), (0.885, 0.30, 0.22), (0.895, 0.06, 0.05)]
    pts = [(x + 0.04 * math.sin(d * 4.0 + 0.5), 0, z_top - d, rn, rs) for d, rn, rs in prof]
    M.tube(pts, seg=20, mat="ink", weights={bone: 1.0}, rough=0.16, seed=rng.random() * 9, groove=0.16)
    # 扎口：绳结一团，几道勒出来的褶
    M.blob((x, 0, z_top - 0.03), 0.07, bone, rng, mat="ink_edge", squash=(1.2, 1.1, 0.7), rough=0.35)
    M.path([(x - 0.08, -0.09, z_top - 0.07, 0.016, 0.014), (x, -0.12, z_top - 0.09, 0.016, 0.014),
            (x + 0.09, -0.08, z_top - 0.07, 0.016, 0.014)], 7, seg=6, mat="ink_edge", weights={bone: 1.0})
    # 竖褶：几道鼓出来的大褶（中形，成组）
    for k, (a, w) in enumerate(((-0.95, 0.05), (-0.35, 0.06), (0.25, 0.05), (0.9, 0.045))):
        top = 0.12 + 0.05 * k % 2
        M.path([(x + 0.13 * math.sin(a), -0.12 * math.cos(a) - 0.01, z_top - top, w * 0.4, w * 0.4),
                (x + 0.26 * math.sin(a), -0.23 * math.cos(a) - 0.02, z_top - 0.42, w * 0.8, w * 0.7),
                (x + 0.37 * math.sin(a), -0.29 * math.cos(a) - 0.02, z_top - 0.78, w, w * 0.8)], 9, seg=8, mat="ink", weights={bone: 1.0},
               rough=0.2, seed=k * 1.3)
    # 湿反光：只在顶上那一块（成团，不碎）
    M.blob((x - 0.06, -0.16, z_top - 0.40), 0.10, bone, rng, mat="ink_wet", squash=(0.9, 0.5, 1.6), rough=0.15)
    # 破下摆：一条条垂到地上、往两边摊开
    for k in range(9):
        a = -1.25 + k * 0.31
        L = 0.07 + 0.06 * rng.random()
        M.strand((x + 0.36 * math.sin(a), -0.27 * math.cos(a), z_top - 0.80), L, 0.05, bone, rng, sway=0.02, bead=(k % 3 == 0),
                 n=5, own_bone=False, mat="ink_edge", lean=0.5 * math.sin(a))
    # 底下洇开的墨潭（压扁的一摊）
    M.blob((x, -0.02, z_top - 0.875), 0.40, bone, rng, mat="ink_wet", squash=(1.25, 0.9, 0.07), rough=0.35, rings=4, seg=16)


def build_mesh(rng):
    M = K.Mesh()
    # 扁担：两半各一根带竹节的粗竹（圆角，竹节一圈圈鼓出），弯弓（中间高两头低）
    for s, pre in ((-1, "f"), (1, "b")):
        x1, z1 = s * HALF, PIV - DROOP
        n = 9
        pts = []
        for i in range(n):
            t = i / (n - 1)
            r = 0.050 - 0.010 * t
            pts.append((x1 * t, 0, PIV + (z1 - PIV) * t, r, r * 0.95))
        M.tube(pts, seg=12, mat="ink_edge", weights={"pole_" + pre: 1.0}, rough=0.04, seed=s * 3.3)
        for k in (0.22, 0.47, 0.72, 0.93):
            xx, zz = x1 * k, PIV + (z1 - PIV) * k
            r = 0.050 - 0.010 * k + 0.008
            M.tube([(xx - s * 0.012, 0, zz + 0.001, r * 0.94, r * 0.94), (xx, 0, zz, r, r), (xx + s * 0.012, 0, zz - 0.001, r * 0.94, r * 0.94)],
                   seg=12, mat="ink", weights={"pole_" + pre: 1.0})
        # 两头的端头箍 + 绳圈
        M.tube([(x1 - s * 0.04, 0, z1 + 0.003, 0.046, 0.046), (x1 + s * 0.01, 0, z1 - 0.001, 0.046, 0.046)], seg=12, mat="ink",
               weights={"pole_" + pre: 1.0})
        # 吊绳
        M.path([(x1, 0, z1, 0.016, 0.016), (x1, 0, z1 - ROPE * 0.5, 0.014, 0.014), (x1, 0, z1 - ROPE, 0.014, 0.014)], 8, seg=6,
               mat="ink_edge", chain=[("rope%s1" % pre, 1), ("rope%s2" % pre, 2)])
        lantern(M, x1, z1 - ROPE - LANT_TOP, "lant_" + pre, rng)
        sack(M, x1, z1 - ROPE, "sack_" + pre, rng)
        # 担顶倒流的浓黑湿墨（平时缩没）
        M.tube([(x1 if pre == "f" else 0.0, -0.008, (z1 if pre == "f" else PIV) + 0.052, 0.022, 0.03),
                ((0.0 if pre == "f" else x1), -0.008, (PIV if pre == "f" else z1) + 0.052, 0.022, 0.03)],
               seg=10, mat="flow", weights={"flow_" + pre: 1.0})
    # 支点：扁担压在脊顶的一团肩墨（被压弯的“拱”顶）
    M.blob((0, 0, PIV - 0.04), 0.11, {"spine2": 0.5, "beam": 0.5}, rng, mat="ink", squash=(1.3, 1.0, 0.8), rough=0.2)
    # 瘦拱墨脊：一节节的椎墨
    spine = [(0, 0, 0.86, 0.075, 0.07), (0.01, 0, 1.08, 0.06, 0.058), (-0.01, 0, 1.30, 0.055, 0.052), (0, 0, 1.50, 0.065, 0.06),
             (0, 0, PIV - 0.05, 0.08, 0.07)]
    M.path(spine, 16, seg=12, mat="ink", chain=[("hip", 1), ("spine1", 2.4), ("spine2", 4)], rough=0.22, seed=1.7)
    for (xo, z, r, bn) in ((0.04, 0.98, 0.055, "hip"), (-0.045, 1.16, 0.05, "spine1"), (0.05, 1.30, 0.045, "spine1"),
                           (-0.04, 1.46, 0.055, "spine2"), (0.03, 1.58, 0.06, "spine2")):
        M.blob((xo, -0.01, z), r, bn, rng, mat="ink", squash=(1.0, 1.0, 1.3), rough=0.35, rings=5, seg=10)
    M.blob((0, 0, 0.88), 0.10, "hip", rng, mat="ink", squash=(1.4, 1.0, 0.8), rough=0.2)
    # 脊上淌下的墨丝
    for (x, z, L, bn) in ((-0.06, 1.55, 0.18, "spine2"), (0.07, 1.30, 0.14, "spine1"), (-0.05, 1.05, 0.16, "hip"),
                          (0.10, 1.62, 0.12, "spine2")):
        M.strand((x, -0.04, z), L, 0.02, bn, rng, sway=0.015, bead=True, n=6)
    # 两条细长支腿：大腿、小腿、脚，膝盖一个墨结，脚下洇开
    for s, pre in ((-1, "F"), (1, "B")):
        leg = [(s * 0.03, 0, 0.90, 0.045, 0.042), (s * 0.13, 0, 0.70, 0.036, 0.034), (s * 0.22, 0, 0.48, 0.034, 0.032),
               (s * 0.26, 0, 0.28, 0.03, 0.028), (s * 0.29, 0, 0.07, 0.028, 0.026)]
        M.path(leg, 18, seg=10, mat="ink", chain=[("thigh" + pre, 2), ("shin" + pre, 4)], rough=0.12, seed=s * 2.1)
        M.blob((s * 0.22, 0, 0.48), 0.05, {"thigh" + pre: 0.5, "shin" + pre: 0.5}, rng, mat="ink", squash=(1.1, 1.0, 1.2), rough=0.2)
        M.path([(s * 0.29, 0, 0.07, 0.03, 0.03), (s * 0.36, 0, 0.03, 0.026, 0.03), (s * 0.42, 0, 0.012, 0.02, 0.026)], 8, seg=8,
               mat="ink", chain=[("foot" + pre, 2)])
        M.blob((s * 0.36, 0, 0.006), 0.07, "foot" + pre, rng, mat="ink", squash=(1.7, 1.3, 0.12), rough=0.4)
        M.strand((s * 0.2, -0.02, 0.55), 0.12, 0.016, "thigh" + pre, rng, sway=0.01, n=5, own_bone=False)
    # 贴地墨浪（平时缩没；沉囊砸地时从砸点往前涌出 2.4 米）：一道前倾的低浪，浪头卷一点
    n = 12
    pts = []
    for i in range(n):
        t = i / (n - 1)
        h = 0.65 * (math.sin(math.pi * min(t / 0.85, 1.0)) ** 0.8) * (1.0 - 0.35 * t) + 0.02
        pts.append((-1.70 - 2.6 * t, 0.0, h * 0.5, h * 0.5, 0.28 * (1.0 - 0.3 * t)))
    M.tube(pts, seg=14, mat="ink_wet", weights={"wave": 1.0}, rough=0.18, seed=4.4)
    for k in range(5):
        x = -2.3 - k * 0.42
        M.blob((x, -0.05, 0.45 - k * 0.06), 0.06 - k * 0.006, "wave", rng, mat="ink_edge", squash=(1.4, 1.0, 0.8), rough=0.3)
    return M


# ---------------------------------------------------------------- 姿势
# 角度：画面逆时针为正。beam +20 = 前头（-X）往下压（重头朝前拖地）。身子微微朝重头那边弓。
IDLE = {"beam": 20.0, "hip": -8.0, "spine1": 14.0, "spine2": 8.0}
EMPTY = 0.30          # 放空的墨囊缩到这么大


def mirror(p):
    """左右镜像的姿势（换秤收尾 = 镜像的待机）：所有角度取反，前后两腿 / 两头对调。"""
    out = {}
    swap = {"thighF": "thighB", "thighB": "thighF", "shinF": "shinB", "shinB": "shinF", "footF": "footB", "footB": "footF",
            "pole_f": "pole_b", "pole_b": "pole_f"}
    for k, v in p.items():
        out[swap.get(k, k)] = -v
    return out


def idle_clip():
    L = 2.0
    keys = []
    for i in range(9):
        ph = i / 8
        w = math.sin(2 * math.pi * ph)
        keys.append({"t": L * ph, "ease": "lin", "root": (0.0, -0.012 * (1 - math.cos(2 * math.pi * ph))),
                     "scale": {"sack_f": 1.0 + 0.015 * w, "sack_b": EMPTY, "wave": 0.01, "flow_f": 0.01, "flow_b": 0.01},
                     "pose": dict(IDLE, beam=IDLE["beam"] + 1.6 * w, spine1=IDLE["spine1"] + 0.8 * math.sin(2 * math.pi * ph + 0.8),
                                  spine2=IDLE["spine2"] + 1.2 * math.sin(2 * math.pi * ph + 1.4),
                                  pole_f=-1.0 * math.sin(2 * math.pi * ph + 0.5), pole_b=1.0 * math.sin(2 * math.pi * ph + 0.5))})
    return {"len": L, "loop": True, "move": 0.0, "keys": keys}


def walk_clip():
    """摇晃迈步：1.5 秒一循环、往前 0.6 米；细长腿交替，落脚身子一沉，扁担一上一下晃，重囊在地上拖。"""
    L, move = 1.5, -0.6
    keys = []
    n = 16
    for i in range(n + 1):
        t = L * i / n
        ph = i / n
        pose = dict(IDLE)
        for pre, off, s in (("F", 0.0, -1), ("B", 0.5, 1)):
            q = (ph + off) % 1.0
            if q < 0.55:              # 支撑：脚相对身子往后
                u = q / 0.55
                a = -13.0 + 26.0 * u
                bend = 0.0
            else:                     # 迈步：抬起往前
                u = (q - 0.55) / 0.45
                a = 13.0 - 26.0 * (0.5 - 0.5 * math.cos(math.pi * u))
                bend = 30.0 * math.sin(math.pi * u)
            # 往前走（-X）：大腿逆时针转 = 脚往后；两条腿的静止方向本来就左右对称，所以同一个角度
            pose["thigh" + pre] = a - bend * 0.4
            pose["shin" + pre] = bend * (1.0 if pre == "F" else 1.0)
            pose["foot" + pre] = -bend * 0.4
        bob = math.cos(4 * math.pi * ph)
        pose["beam"] = IDLE["beam"] + 3.0 * math.sin(2 * math.pi * ph + 0.4)
        pose["spine1"] = IDLE["spine1"] + 2.0 * math.sin(2 * math.pi * ph + 0.2)
        pose["spine2"] = IDLE["spine2"] + 2.4 * math.sin(2 * math.pi * ph + 0.9)
        pose["hip"] = IDLE["hip"] + 1.5 * math.sin(2 * math.pi * ph)
        pose["pole_f"] = -1.6 * math.sin(4 * math.pi * ph + 0.6)
        pose["pole_b"] = 1.6 * math.sin(4 * math.pi * ph + 0.6)
        keys.append({"t": t, "pose": pose, "root": (0.0, -0.03 * (0.5 + 0.5 * bob)), "ease": "lin",
                     "scale": {"sack_f": 1.0, "sack_b": EMPTY, "wave": 0.01, "flow_f": 0.01, "flow_b": 0.01}})
    return {"len": L, "loop": True, "move": move, "keys": keys,
            "events": [(0.0, "stamp@foot_f"), (L * 0.5, "stamp@foot_b"), (L * 0.25, "sweep@sackbot_f")]}


SC0 = {"sack_f": 1.0, "sack_b": EMPTY, "wave": 0.01, "flow_f": 0.01, "flow_b": 0.01}


def hangnang_clip():
    """沉囊夯地（重 · 不亮）：细腿半屈、把重墨包袱抡高过肩（0.30）→ 重囊停在 2.2 米高处、浓墨往下淌（0.52）
    → 重夯砸地、涌出贴地墨浪（0.22）→ 墨囊陷在潭里回喘（0.65）。"""
    crouch = {"thighF": 12.0, "shinF": -24.0, "footF": 10.0, "thighB": -12.0, "shinB": 24.0, "footB": -10.0}
    up = dict(crouch, beam=-38.0, spine1=-8.0, spine2=-10.0, hip=-2.0, pole_f=-6.0, pole_b=4.0)
    hold = dict(up, beam=-44.0, spine1=-11.0, spine2=-12.0, pole_f=-7.0)
    slam = {"beam": 46.0, "spine1": 14.0, "spine2": 14.0, "hip": 4.0, "pole_f": 9.0, "pole_b": -4.0,
            "thighF": 16.0, "shinF": -28.0, "footF": 12.0, "thighB": -6.0, "shinB": 14.0, "footB": -6.0}
    after = dict(slam, beam=40.0, spine1=12.0, spine2=11.0, pole_f=4.0)
    sc_wave = lambda w: dict(SC0, wave=w)
    return {"len": 1.69, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": IDLE, "scale": sc_wave(0.01)},
        {"t": 0.30, "pose": up, "root": (0.04, -0.10), "ease": "io", "scale": sc_wave(0.01)},
        {"t": 0.70, "pose": hold, "root": (0.05, -0.12), "ease": "out", "scale": sc_wave(0.01)},
        {"t": 0.82, "pose": dict(hold, beam=-46.0), "root": (0.05, -0.13), "ease": "io", "scale": sc_wave(0.01)},
        {"t": 0.97, "pose": slam, "root": (-0.05, -0.14), "ease": "in", "scale": sc_wave(0.01)},
        {"t": 1.04, "pose": dict(slam, beam=48.0), "root": (-0.05, -0.15), "ease": "out", "scale": sc_wave(0.45)},
        {"t": 1.16, "pose": after, "root": (-0.04, -0.13), "ease": "out", "scale": sc_wave(1.0)},
        {"t": 1.30, "pose": after, "root": (-0.03, -0.12), "ease": "io", "scale": sc_wave(0.85)},
        {"t": 1.45, "pose": dict(after, beam=34.0), "root": (-0.02, -0.08), "ease": "io", "scale": sc_wave(0.3)},
        {"t": 1.69, "pose": IDLE, "root": (0.0, 0.0), "ease": "io", "scale": sc_wave(0.01)},
    ], "hits": [{"id": "hangnang", "t0": 0.88, "t1": 1.06, "dmg": 2, "heavy": True, "box": {"kp": ["s_a", "s_b"], "grow": 0.0}},
                {"id": "wave", "t0": 1.04, "t1": 1.24, "dmg": 1, "heavy": True, "box": {"kp": ["w_a", "w_b"], "grow": 0.0, "ground": True}}],
        "events": [(0.30, "drip@sackbot_f"), (0.55, "drip@sackbot_f"), (0.97, "shake"), (1.0, "slam@sackbot_f"),
                   (1.06, "splash@wave1"), (1.12, "splash@wave2"), (1.18, "sweep@wave3")]}


def choubian_clip():
    """轻笼抽鞭（轻 · 亮金芒，往身后抽）：弯担猛颤、后头吊绳绷直（0.16）→ 灯笼底亮金芒（0.44）
    → 借竹竿的韧性往后下方快抽一道长弧（0.18）→ 高高翘起回弹（0.42）。"""
    quiver = dict(IDLE, beam=26.0, spine1=6.0, spine2=8.0, pole_b=6.0, pole_f=-3.0)
    cock = dict(IDLE, beam=30.0, spine1=9.0, spine2=11.0, pole_b=9.0, pole_f=-4.0,
                thighF=6.0, shinF=-10.0, thighB=-4.0, shinB=8.0)
    lash = dict(IDLE, beam=-26.0, spine1=-6.0, spine2=-8.0, pole_b=-12.0, pole_f=3.0,
                thighF=-5.0, shinF=8.0, thighB=8.0, shinB=-14.0)
    rebound = dict(IDLE, beam=30.0, spine1=6.0, spine2=8.0, pole_b=10.0)
    return {"len": 1.20, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": IDLE, "scale": SC0},
        {"t": 0.08, "pose": dict(quiver, pole_b=-4.0), "ease": "snap", "scale": SC0},
        {"t": 0.16, "pose": quiver, "ease": "io", "scale": SC0},
        {"t": 0.50, "pose": cock, "ease": "io", "root": (0.0, -0.04), "scale": SC0},
        {"t": 0.60, "pose": dict(cock, beam=32.0), "ease": "io", "root": (0.0, -0.05), "scale": SC0},
        {"t": 0.72, "pose": lash, "ease": "snap", "root": (0.02, -0.06), "scale": SC0},
        {"t": 0.80, "pose": dict(lash, beam=-30.0, pole_b=-16.0), "ease": "out", "root": (0.02, -0.06), "scale": SC0},
        {"t": 0.98, "pose": rebound, "ease": "out", "root": (0.0, -0.02), "scale": SC0},
        {"t": 1.20, "pose": IDLE, "ease": "io", "scale": SC0},
    ], "hits": [{"id": "choubian", "t0": 0.60, "t1": 0.78, "dmg": 1, "heavy": False, "glint": True,
                 "box": {"kp": ["c_a", "c_b"], "grow": 0.0}}],
        "events": [(0.16, "glint@glint_at"), (0.74, "spit@glint_at")]}


LEVEL = {"beam": 0.0, "spine1": 0.0, "spine2": 0.0, "hip": 0.0, "pole_f": 2.0, "pole_b": -2.0,
         "thighF": -4.0, "shinF": 6.0, "footF": -8.0, "thighB": 4.0, "shinB": -6.0, "footB": 8.0}


def huancheng_clip():
    """倾墨换秤：双细腿踮高、弯担举平到 1.85 米（0.25）→ 浓墨沿担顶从前头哗地倒流到后头（0.65，中脊空门大开）
    → 后头（新重头）骤然砸地、前头（旧重头）放空反扫上天（0.25）→ 稳住新倾角（0.50）。收尾 = 镜像的待机（游戏里翻朝向）。"""
    end = dict(mirror(IDLE))
    slam = dict(mirror({"beam": 34.0, "spine1": 10.0, "spine2": 10.0, "hip": 3.0, "pole_f": 6.0, "pole_b": -6.0,
                        "thighF": 10.0, "shinF": -18.0, "footF": 8.0, "thighB": -4.0, "shinB": 8.0, "footB": -4.0}))
    return {"len": 1.65, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": IDLE, "scale": {"sack_f": 1.0, "sack_b": EMPTY, "flow_f": 0.01, "flow_b": 0.01, "wave": 0.01}},
        {"t": 0.25, "pose": LEVEL, "root": (0.0, 0.16), "ease": "io",
         "scale": {"sack_f": 1.0, "sack_b": EMPTY, "flow_f": 0.05, "flow_b": 0.01, "wave": 0.01}},
        {"t": 0.48, "pose": dict(LEVEL, beam=-1.5), "root": (0.0, 0.17), "ease": "lin",
         "scale": {"sack_f": 0.82, "sack_b": 0.42, "flow_f": 1.0, "flow_b": 0.35, "wave": 0.01}},
        {"t": 0.72, "pose": dict(LEVEL, beam=-3.0), "root": (0.0, 0.17), "ease": "lin",
         "scale": {"sack_f": 0.55, "sack_b": 0.72, "flow_f": 1.0, "flow_b": 1.0, "wave": 0.01}},
        {"t": 0.90, "pose": dict(LEVEL, beam=-5.0), "root": (0.0, 0.17), "ease": "lin",
         "scale": {"sack_f": 0.36, "sack_b": 0.94, "flow_f": 0.6, "flow_b": 1.0, "wave": 0.01}},
        {"t": 1.06, "pose": slam, "root": (0.03, -0.08), "ease": "in",
         "scale": {"sack_f": EMPTY, "sack_b": 1.0, "flow_f": 0.01, "flow_b": 0.3, "wave": 0.01}},
        {"t": 1.15, "pose": dict(slam, beam=-36.0), "root": (0.03, -0.09), "ease": "out",
         "scale": {"sack_f": EMPTY, "sack_b": 1.02, "flow_f": 0.01, "flow_b": 0.01, "wave": 0.01}},
        {"t": 1.40, "pose": dict(end, beam=-24.0), "root": (0.01, -0.03), "ease": "io",
         "scale": {"sack_f": EMPTY, "sack_b": 1.0, "flow_f": 0.01, "flow_b": 0.01, "wave": 0.01}},
        {"t": 1.65, "pose": end, "root": (0.0, 0.0), "ease": "io",
         "scale": {"sack_f": EMPTY, "sack_b": 1.0, "flow_f": 0.01, "flow_b": 0.01, "wave": 0.01}},
    ], "hits": [{"id": "slam_b", "t0": 0.92, "t1": 1.12, "dmg": 2, "heavy": True, "box": {"kp": ["b_a", "b_b"], "grow": 0.0, "ground": True}},
                {"id": "sweep_f", "t0": 0.92, "t1": 1.12, "dmg": 1, "heavy": True, "box": {"kp": ["u_a", "u_b"], "grow": 0.0}}],
        "events": [(0.30, "drip@tip_f"), (0.55, "drip@beam_c"), (0.80, "drip@tip_b"), (1.06, "shake"), (1.08, "slam@sackbot_b"),
                   (1.10, "splash@sackbot_b")]}


def break_clip():
    """中脊被打断：举平倒墨时挨了上挑 / 空中斩，扁担一歪、墨倒流回去，人往一边歪倒在地（1.8 秒大硬直），再撑起来。"""
    hit = dict(LEVEL, beam=12.0, spine1=-14.0, spine2=-18.0, hip=-6.0)
    # 落地时双膝往外撑跪（前膝往前、后膝往后）、脊柱往前塌，但重头那一端的竹梢不能低于 1.1 米：墨囊拖地坐着，不能沉进地里
    legs_fall = {"thighF": -50.0, "shinF": 90.0, "footF": -40.0, "thighB": 50.0, "shinB": -90.0, "footB": 40.0}
    legs_down = {"thighF": -48.0, "shinF": 88.0, "footF": -40.0, "thighB": 48.0, "shinB": -88.0, "footB": 40.0}
    fall = dict(legs_fall, beam=0.0, spine1=20.0, spine2=24.0, hip=10.0, pole_f=2.0, pole_b=-8.0)
    down = dict(legs_down, beam=0.0, spine1=16.0, spine2=20.0, hip=8.0, pole_f=2.0, pole_b=-9.0)
    breathe = dict(down, spine2=17.0, beam=1.0, pole_b=-7.0)
    rise = dict(IDLE, thighF=-32.0, shinF=44.0, footF=-12.0, thighB=32.0, shinB=-44.0, footB=12.0, spine1=12.0, spine2=12.0)
    return {"len": 2.9, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": LEVEL, "root": (0.0, 0.17), "scale": {"sack_f": 0.7, "sack_b": 0.6, "flow_f": 0.8, "flow_b": 0.5, "wave": 0.01}},
        {"t": 0.10, "pose": hit, "root": (0.05, 0.12), "ease": "snap", "scale": {"sack_f": 0.75, "sack_b": 0.55, "flow_f": 0.5, "flow_b": 0.2, "wave": 0.01}},
        {"t": 0.45, "pose": fall, "root": (-0.10, -0.36), "ease": "in", "scale": {"sack_f": 0.95, "sack_b": 0.38, "flow_f": 0.01, "flow_b": 0.01, "wave": 0.01}},
        {"t": 0.55, "pose": down, "root": (-0.08, -0.34), "ease": "out", "scale": {"sack_f": 1.02, "sack_b": EMPTY, "flow_f": 0.01, "flow_b": 0.01, "wave": 0.01}},
        {"t": 1.40, "pose": breathe, "root": (-0.08, -0.33), "ease": "io", "scale": {"sack_f": 1.0, "sack_b": EMPTY, "flow_f": 0.01, "flow_b": 0.01, "wave": 0.01}},
        {"t": 2.25, "pose": down, "root": (-0.08, -0.34), "ease": "io", "scale": {"sack_f": 1.0, "sack_b": EMPTY, "flow_f": 0.01, "flow_b": 0.01, "wave": 0.01}},
        {"t": 2.60, "pose": rise, "root": (-0.03, -0.16), "ease": "io", "scale": SC0},
        {"t": 2.90, "pose": IDLE, "root": (0.0, 0.0), "ease": "io", "scale": SC0},
    ], "events": [(0.05, "burst@beam_c"), (0.45, "shake"), (0.50, "slam@sackbot_f"), (0.52, "splash@foot_f")]}


def hit_clip():
    """挨刀晃担（只在待机 / 走时）。"""
    return {"len": 0.45, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": IDLE, "scale": SC0},
        {"t": 0.06, "pose": dict(IDLE, beam=IDLE["beam"] + 7.0, spine1=-3.0, spine2=-4.0, pole_f=-4.0, pole_b=4.0), "root": (0.04, -0.02),
         "ease": "snap", "scale": SC0},
        {"t": 0.20, "pose": dict(IDLE, beam=IDLE["beam"] - 3.0, spine1=6.0, spine2=7.0, pole_f=2.0, pole_b=-2.0), "root": (0.01, -0.01),
         "ease": "io", "scale": SC0},
        {"t": 0.45, "pose": IDLE, "ease": "io", "scale": SC0},
    ], "events": [(0.0, "spit@core")]}


def death_clip():
    """扁担折断化墨：扁担从中间一折两半往下耷，重囊砸地崩开，细腿一软跪下去，脊塌下来。之后游戏里接着化墨。"""
    a = dict(IDLE, pole_f=-24.0, pole_b=26.0, spine1=-6.0, spine2=-10.0)
    b = {"beam": 26.0, "pole_f": -52.0, "pole_b": 58.0, "spine1": 22.0, "spine2": 30.0, "hip": 14.0,
         "thighF": 40.0, "shinF": -84.0, "footF": 36.0, "thighB": -34.0, "shinB": 90.0, "footB": -40.0}
    c = dict(b, pole_f=-62.0, pole_b=70.0, spine1=34.0, spine2=44.0, beam=30.0)
    return {"len": 1.9, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": IDLE, "scale": SC0},
        {"t": 0.12, "pose": a, "root": (0.0, 0.02), "ease": "snap", "scale": dict(SC0, sack_f=1.08)},
        {"t": 0.60, "pose": b, "root": (-0.04, -0.42), "ease": "in", "scale": dict(SC0, sack_f=1.12)},
        {"t": 0.75, "pose": dict(b, pole_f=-58.0), "root": (-0.05, -0.47), "ease": "out", "scale": dict(SC0, sack_f=0.8)},
        {"t": 1.9, "pose": c, "root": (-0.06, -0.52), "ease": "io", "scale": dict(SC0, sack_f=0.62, sack_b=0.24)},
    ], "events": [(0.08, "burst@beam_c"), (0.60, "slam@sackbot_f"), (0.62, "burst@sack_f"), (0.70, "splash@foot_b")]}


def _beam_world(clip):
    """姿势里 beam 写的是扁担在画面上的倾角；骨架里扁担挂在脊顶下面，要减掉脊柱一路的转角。"""
    for k in clip["keys"]:
        p = k["pose"]
        if "beam" in p:
            p = dict(p)
            p["beam"] = p["beam"] - p.get("hip", 0.0) - p.get("spine1", 0.0) - p.get("spine2", 0.0)
            k["pose"] = p
    return clip


CLIPS = {"idle": idle_clip(), "walk": walk_clip(), "hangnang": hangnang_clip(), "choubian": choubian_clip(),
         "huancheng": huancheng_clip(), "break": break_clip(), "hit": hit_clip(), "death": death_clip()}
for c in CLIPS.values():
    c.setdefault("fps", FPS)
    _beam_world(c)


def springs_for(clip, allb):
    drips = [b for b in allb if b.startswith("drip")]
    out = [{"bones": drips, "hz": 1.8, "zeta": 0.3, "g": 0.7, "drag": 1.2, "limit": 70.0}]
    hz = 2.2 if clip in ("hangnang", "choubian", "huancheng", "break", "death") else 1.5
    for pre in ("f", "b"):
        out.append({"bones": ["rope%s1" % pre, "rope%s2" % pre], "hz": hz, "zeta": 0.32, "g": 0.95, "drag": 1.4, "limit": 85.0})
    return out


SPEC = {"name": NAME, "height_m": HEIGHT,
        "hurt": {"body": {"kp": ["foot_f", "foot_b", "spine_top", "hip"], "grow": 0.10, "ground": True},
                 "spine": {"kp": ["spine_top", "beam_c"], "grow": 0.28}},
        "kp_keep": ["core", "spine_top", "beam_c", "hip", "foot_f", "foot_b", "tip_f", "tip_b", "sack_f", "sack_b",
                    "sackbot_f", "sackbot_b", "glint_at", "lantbot_f", "wave1", "wave2", "wave3"]}
VIEW = (-4.8, 3.3, -0.12, 3.0)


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
    for nm, r in (("ink", 0.6), ("ink_edge", 0.72)):
        bsdf = ob.data.materials[K.Mesh.MATS.index(nm)].node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = r
        # 主体压回 08 §2.1 的 0.4–1.4：大块墨囊、竹竿朝天那面反天光反得太亮（实测中位 1.7–1.9），把镜面反射压到 SPEC_K 倍
        for key in ("Specular IOR Level", "Specular"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = 0.5 * SPEC_K
                break
    print("faces", len(M.f), "verts", len(M.v))
    os.makedirs(out, exist_ok=True)
    K.ortho_camera(sc, VIEW, K.PPM_DUEL)
    if still:
        clip = names[0] if names else "idle"
        tt = float(names[1]) if len(names) > 1 else 0.0
        ang, root, rot, scales = K.sample_clip(CLIPS[clip], tt)
        K.pose_still(sc, ob, arm, allb, ang, still, stretch=STRETCH, root_xz=root, rot=rot, scales=scales)
        return
    json.dump(SPEC, open(os.path.join(out, "spec.json"), "w"), ensure_ascii=False, indent=1)
    for n in names:
        K.bake(sc, ob, arm, allb, CLIPS, [n], out, KP, VIEW, springs=springs_for(n, allb), fps=FPS,
               render_on=render_on, stretch=STRETCH)


if __name__ == "__main__":
    main()
