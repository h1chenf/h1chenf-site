"""伏闩（d004 方案 A · 杂兵 · 伏击 / 下段突袭）：建模 + 骨架 + 动作 + 烘帧。

横躺在门槛下、像一根泡烂的黑门闩：低扁的粗横方杠，前端断口裂缝里透一点很弱的核光，闩背上一块闩头，
后尾拖一条泡水的软门绳；底下两对贴地的短钝滑楔（不是板凳腿）。路过时“咔哒”一缩，贴地平冲，逼主角起跳。
概念图取 c006 #01（脚压成滑楔）。正面（断口）朝左。

  SAMPLES=12 ../../bin/blender-py fushuan.py 输出目录 [动作 ...] [--render 0] [--still 图.png]

尺寸：高 0.70 米（含闩头）× 长 1.85 米，尾绳另拖约 0.8 米。12 fps。时长、判定按设计稿：
  插闩平冲 chongshuan（重 · 不亮）：起手 0.25 / 预警 0.40 / 出手 0.35（贴地平推 3.6 米）/ 收招 0.55；判定高 0.75 米贴地带
  甩绳磕扫 shuaisheng（轻 · 亮金芒）：起手 0.15 / 预警 0.45 / 出手 0.16 / 收招 0.40；判定水平 1.5 米 × 高 1.1 米（身后、身侧）
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import foekit as K  # noqa: E402

NAME = "fushuan"
HEIGHT = 0.60
FPS = 12
XF, XR = -0.92, 0.93          # 闩的前后端
ZB, ZT = 0.09, 0.45           # 闩的底、顶（几乎贴地：底下只露一线滑楔，别读成板凳）
BONES = {
    "root": ((0, 0, 0), (0, 0, 0.2), None),
    "barF": ((0.0, 0, 0.27), (XF, 0, 0.27), "root"),          # 前半截（断口那头）
    "barR": ((0.0, 0, 0.27), (XR, 0, 0.27), "root"),          # 后半截（闩头、尾绳那头）
    "skF": ((-0.52, 0, 0.12), (-0.60, 0, 0.0), "barF"),       # 前一对滑楔
    "skB": ((0.55, 0, 0.12), (0.47, 0, 0.0), "barR"),         # 后一对滑楔
    "t1": ((XR - 0.02, 0, 0.31), (1.10, 0, 0.20), "barR"),    # 尾绳三节
    "t2": ((1.10, 0, 0.20), (1.30, 0, 0.05), "t1"),
    "t3": ((1.30, 0, 0.05), (1.68, 0, 0.02), "t2"),
    "hbH": ((XF - 0.02, 0, 0.0), (XR + 0.02, 0, 0.58), "root"),       # 挨打框
    "hbC": ((XF - 0.12, 0, 0.0), (XR - 0.25, 0, 0.83), "root"),       # 插闩平冲：贴地横带（跟着闩走；冲时根压低 0.08，框顶落在 0.75 米）
    "hbS": ((0.15, 0, 0.0), (1.65, 0, 1.10), "root"),                  # 甩绳磕扫：身后 1.5 米 × 高 1.1 米
}
STRETCH = ("t1", "t2")
KP = {
    "core": ("barF", 0.92), "mid": ("barR", 0.0), "tail_tip": ("t3", 1.0), "glint_at": ("t3", 0.55),
    "nose": ("barF", 1.0), "fx_at": ("barF", 0.95), "skid_f": ("skF", 1.0), "skid_b": ("skB", 1.0),
    "hurt_a": ("hbH", 0.0), "hurt_b": ("hbH", 1.0), "cs_a": ("hbC", 0.0), "cs_b": ("hbC", 1.0),
    "sw_a": ("hbS", 0.0), "sw_b": ("hbS", 1.0),
}


def build_mesh(rng):
    M = K.Mesh()
    hw, hd = (ZT - ZB) * 0.5, 0.15
    zc = (ZB + ZT) * 0.5
    # 闩身：一根泡烂的方木，截面圆角方（倒过角），沿长度有点歪扭、粗细不匀；前半截/后半截各跟各的骨
    n = 14
    pts, ws = [], []
    for i in range(n):
        u = i / (n - 1)
        x = XF + (XR - XF) * u
        sag = -0.012 * math.sin(math.pi * u)
        w = hw * (1.0 + 0.05 * math.sin(u * 7.3 + 0.4)) * (0.93 if i in (0, n - 1) else 1.0)
        d = hd * (1.0 + 0.06 * math.sin(u * 5.1 + 1.2)) * (0.93 if i in (0, n - 1) else 1.0)
        pts.append((x, 0.0, zc + sag, w, d))
        ws.append({"barF": 1.0} if x < -0.08 else ({"barR": 1.0} if x > 0.08 else {"barF": 0.5, "barR": 0.5}))
    # slab 沿路径排截面：路径是水平的，hw 管上下（侧视平面里）、hd 管纵深
    M.slab(pts, seg=32, mat="ink", weights=ws, sq=0.10, rough=0.05, seed=2.0)
    # 闩背上翘起、剥开的烂木片（打破光滑的顶边，成组集中在前后两段）
    for (x0, L, lift, b) in ((-0.78, 0.30, 0.05, "barF"), (-0.42, 0.22, 0.03, "barF"), (0.05, 0.26, 0.04, "barR"),
                             (0.66, 0.20, 0.05, "barR")):
        seg = []
        for i in range(5):
            u = i / 4
            seg.append((x0 + L * u, -0.02 + 0.04 * rng.random(), ZT + 0.004 + lift * u * u, 0.018 * (1 - 0.5 * u), 0.07 * (1 - 0.3 * u)))
        M.slab(seg, seg=10, mat="ink", weights={b: 1.0}, sq=0.15, rough=0.1, seed=x0)
    # 木纹：几道浅浅的长裂槽（朝镜头那面，成组不铺满）
    for (z, x0, x1) in ((zc + 0.07, -0.70, -0.05), (zc - 0.04, -0.20, 0.62), (zc + 0.02, 0.25, 0.80)):
        seg = []
        for i in range(6):
            u = i / 5
            seg.append((x0 + (x1 - x0) * u, -hd + 0.001, z + 0.01 * math.sin(u * 4 + x0), 0.008, 0.006))
        M.slab(seg, seg=8, mat="ink_wet", weights={"barF": 1.0} if x1 < 0 else {"barR": 1.0}, sq=0.4)
    # 前端断口：一圈参差的木茬（向前翘），中间一道裂缝透核光
    for (z, L, tilt) in ((ZT - 0.04, 0.13, 0.03), (ZT - 0.13, 0.07, -0.01), (ZB + 0.12, 0.10, -0.02), (ZB + 0.04, 0.05, -0.03)):
        M.tube([(XF + 0.03, -0.06 + 0.12 * rng.random(), z, 0.04, 0.035),
                (XF - L * 0.5, -0.04 + 0.08 * rng.random(), z + tilt * 0.5, 0.026, 0.022),
                (XF - L, -0.03 + 0.06 * rng.random(), z + tilt, 0.006, 0.006)], seg=7, mat="ink", weights={"barF": 1.0})
    M.blob((XF - 0.005, -0.03, zc + 0.02), 0.028, "barF", rng, mat="core", squash=(0.6, 1.0, 1.6), rough=0.15, rings=4, seg=8)
    # 闩头：闩背靠后一块凸起的方块（圆角），上面一道箍
    M.slab([(0.48, 0.0, ZT - 0.03, 0.10, 0.10), (0.48, 0.0, ZT + 0.004, 0.115, 0.115), (0.48, 0.0, ZT + 0.105, 0.115, 0.115),
            (0.48, 0.0, ZT + 0.13, 0.095, 0.095)], seg=24, mat="ink", weights={"barR": 1.0}, sq=0.10, rough=0.06, seed=4.0)
    M.slab([(0.48, 0.0, ZT + 0.045, 0.122, 0.122), (0.48, 0.0, ZT + 0.07, 0.122, 0.122)], seg=24, mat="ink_edge",
           weights={"barR": 1.0}, sq=0.10)
    # 两道铁箍锈成墨（闩身前后各一道，略鼓）
    for x, b in ((-0.62, "barF"), (0.70, "barR")):
        M.slab([(x - 0.025, 0.0, zc, hw + 0.012, hd + 0.012), (x + 0.025, 0.0, zc, hw + 0.012, hd + 0.012)], seg=14,
               mat="ink_edge", weights={b: 1.0}, sq=0.18)
    # 底沿往下淌的墨丝（成串，前密后疏）
    for (x, L) in ((-0.80, 0.075), (-0.74, 0.045), (-0.18, 0.06), (0.30, 0.04), (0.78, 0.065)):
        M.strand((x, -0.10 + 0.05 * rng.random(), ZB + 0.012), L, 0.022, "barF" if x < 0 else "barR", rng, sway=0.012,
                 bead=True, n=6, own_bone=False)
    # 两对滑楔：短、钝、贴地的低楔（像雪橇的滑脚），只从闩底露出一线；前高后低，往后斜着插进水里
    for (bone, x) in (("skF", -0.56), ("skB", 0.52)):
        for (dy, dx) in ((-0.08, -0.03), (0.08, 0.04)):
            M.slab([(x + dx + 0.13, dy, ZB + 0.02, 0.020, 0.05), (x + dx + 0.07, dy, ZB - 0.005, 0.045, 0.055),
                    (x + dx - 0.03, dy, 0.035, 0.035, 0.05), (x + dx - 0.12, dy, 0.012, 0.012, 0.04)],
                   seg=16, mat="ink", weights={bone: 1.0}, sq=0.12, rough=0.08, seed=x + dy)
        M.blob((x, 0.0, 0.015), 0.10, bone, rng, mat="ink_wet", squash=(1.7, 1.4, 0.22), rough=0.3)
    # 尾绳：泡水的麻绳，从闩尾的孔里出来垂到地、往后拖一截，绳头一个结
    rope = [(XR - 0.02, 0.0, 0.31, 0.028, 0.028), (1.02, 0.0, 0.27, 0.027, 0.027), (1.10, 0.0, 0.20, 0.026, 0.026),
            (1.20, 0.0, 0.12, 0.025, 0.025), (1.30, 0.0, 0.06, 0.024, 0.024), (1.48, 0.0, 0.03, 0.023, 0.023),
            (1.68, 0.0, 0.025, 0.022, 0.022)]
    M.path(rope, 26, seg=8, mat="ink_edge", chain=[("t1", 2), ("t2", 4), ("t3", 6)], groove=0.35, seed=1.3)
    M.blob((1.68, 0.0, 0.035), 0.045, "t3", rng, mat="ink_edge", squash=(1.3, 1.1, 0.9), rough=0.35)
    M.strand((1.70, 0.0, 0.04), 0.05, 0.012, "t3", rng, sway=0.01, n=4, own_bone=False)
    # 闩下的墨潭（贴地压扁的一大摊，和水洼洇在一起）
    M.blob((0.0, 0.05, 0.012), 0.55, {"barF": 0.5, "barR": 0.5}, rng, mat="ink_wet", squash=(1.9, 0.55, 0.03), rough=0.25,
           rings=4, seg=16)
    return M


def idle_clip(alert):
    """alert=False：伪装静伏（几乎不动，只有尾绳在水里漂）；alert=True：醒着，压低、微微抖。"""
    L = 2.0 if not alert else 1.0
    keys = []
    for i in range(9):
        ph = i / 8
        s = math.sin(2 * math.pi * ph)
        if alert:
            pose = {"barF": 1.0 * s, "barR": 1.0 * s, "t1": 4 * math.sin(2 * math.pi * ph + 1), "t2": 5 * s}
            root = (0.0, 0.010 * math.sin(4 * math.pi * ph))
        else:
            pose = {"t2": 3 * s, "t3": 4 * math.sin(2 * math.pi * ph + 1.3)}
            root = (0.0, -0.004 * (1 - math.cos(2 * math.pi * ph)))
        keys.append({"t": L * ph, "pose": pose, "root": root, "ease": "lin"})
    return {"len": L, "loop": True, "move": 0.0, "keys": keys}


def wake_clip():
    """唤醒缩紧：像被人从里面反手插死，“咔哒”往后一缩，尾绳绷直离水。"""
    return {"len": 0.6, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.10, "pose": {"barF": -3.0, "barR": -3.0, "t1": 40.0, "t2": 10.0, "t3": -8.0}, "root": (0.18, 0.02), "ease": "snap"},
        {"t": 0.30, "pose": {"barF": -1.0, "barR": -1.0, "t1": 30.0, "t2": 6.0, "t3": -4.0}, "root": (0.14, 0.0), "ease": "out"},
        {"t": 0.60, "pose": {"t1": 12.0}, "root": (0.0, 0.0), "ease": "io"},
    ], "events": [(0.10, "splash@nose"), (0.10, "drip@tail_tip")]}


def walk_clip():
    """贴地滑行：前后两对滑楔交替蹭着地往前推，闩身轻轻起伏；1.0 秒一循环往前 0.6 米。"""
    L, move = 1.0, -0.6
    keys = []
    for i in range(9):
        ph = i / 8
        s = math.sin(2 * math.pi * ph)
        c = math.cos(2 * math.pi * ph)
        keys.append({"t": L * ph, "ease": "lin", "root": (0.0, 0.015 * max(s, 0.0)), "pose": {
            "barF": 1.2 * s, "barR": 1.2 * s, "skF": 14.0 * c, "skB": -14.0 * c,
            "t1": 10.0 + 5.0 * s, "t2": 6.0 * c, "t3": 5.0 * s}})
    return {"len": L, "loop": True, "move": move, "keys": keys, "events": [(0.0, "sweep@skid_f")]}


def tui_clip():
    """后缩：贴着水往后退一身位（给平冲腾地方）。"""
    return {"len": 0.5, "loop": False, "move": 0.8, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.12, "pose": {"barF": -2.0, "barR": -2.0, "skF": -12.0, "skB": -12.0, "t1": 20.0}, "root": (0.18, 0.01), "ease": "out"},
        {"t": 0.36, "pose": {"barF": 1.0, "barR": 1.0, "skF": 6.0, "skB": 6.0, "t1": 30.0, "t2": 10.0}, "root": (0.72, 0.0), "ease": "io"},
        {"t": 0.5, "pose": {"t1": 18.0}, "root": (0.8, 0.0), "ease": "io"},
    ], "events": [(0.12, "sweep@skid_b")]}


def chongshuan_clip():
    """插闩平冲（重 · 不亮）：后缩蓄力、湿木闷响（0.25）→ 贴水压扁、尾绳后绷（0.40）→ 贴地极速平推 3.6 米、溅开黑水（0.35）
    → 前头栽进墨潭微颤（0.55）。"""
    coil = {"barF": -2.0, "barR": -2.0, "skF": -18.0, "skB": -16.0, "t1": 52.0, "t2": -10.0, "t3": -12.0}
    flat = {"barF": 1.5, "barR": 1.5, "skF": -30.0, "skB": -28.0, "t1": 72.0, "t2": -18.0, "t3": -10.0}
    dash = {"barF": 2.0, "barR": 2.0, "skF": -40.0, "skB": -38.0, "t1": 88.0, "t2": -4.0, "t3": 0.0}
    dive = {"barF": 4.0, "barR": 4.0, "skF": 10.0, "skB": 4.0, "t1": 30.0, "t2": 16.0, "t3": 10.0}
    return {"len": 1.55, "loop": False, "move": -3.6, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.25, "pose": coil, "root": (0.22, 0.0), "ease": "out"},
        {"t": 0.58, "pose": flat, "root": (0.28, -0.08), "ease": "io"},
        {"t": 0.65, "pose": dict(flat, barF=2.0), "root": (0.30, -0.09), "ease": "io"},
        {"t": 0.80, "pose": dash, "root": (-1.50, -0.07), "ease": "in"},
        {"t": 1.00, "pose": dash, "root": (-3.45, -0.05), "ease": "lin"},
        {"t": 1.12, "pose": dive, "root": (-3.62, -0.04), "ease": "out"},
        {"t": 1.30, "pose": dict(dive, barF=2.5, barR=2.5), "root": (-3.60, -0.02), "ease": "io"},
        {"t": 1.42, "pose": dict(dive, barF=3.0, barR=3.0, t1=20.0), "root": (-3.60, -0.03), "ease": "io"},
        {"t": 1.55, "pose": {"t1": 10.0}, "root": (-3.60, 0.0), "ease": "io"},
    ], "hits": [{"id": "chongshuan", "t0": 0.65, "t1": 1.0, "dmg": 1, "heavy": True,
                 "box": {"kp": ["cs_a", "cs_b"], "grow": 0.0, "ground": True}}],
        "events": [(0.25, "shake"), (0.66, "splash@nose"), (0.82, "sweep@skid_f"), (0.95, "sweep@skid_b"), (1.12, "slam@nose")]}


def shuaisheng_clip():
    """甩绳磕扫（轻 · 亮金芒）：尾绳回卷（0.15）→ 绳结举着、亮金芒（0.45）→ 朝身后 / 身侧半弧抽扫（0.16）→ 软绳落水（0.40）。"""
    curl = {"barR": 2.5, "barF": 2.5, "t1": 110.0, "t2": 50.0, "t3": 40.0, "skB": -8.0}
    hold = {"barR": 4.0, "barF": 4.0, "t1": 128.0, "t2": 62.0, "t3": 55.0, "skB": -12.0}
    whip = {"barR": -3.0, "barF": -3.0, "t1": 18.0, "t2": -30.0, "t3": -24.0, "skB": 6.0}
    return {"len": 1.16, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.15, "pose": curl, "scale": {"t1": 1.15, "t2": 1.15}, "ease": "out"},
        {"t": 0.60, "pose": hold, "scale": {"t1": 1.2, "t2": 1.2}, "ease": "io"},
        {"t": 0.68, "pose": dict(whip, t1=70.0, t2=-10.0), "scale": {"t1": 1.5, "t2": 1.5}, "ease": "in"},
        {"t": 0.76, "pose": whip, "scale": {"t1": 1.5, "t2": 1.5}, "ease": "out"},
        {"t": 0.95, "pose": {"t1": 6.0, "t2": -8.0, "t3": -4.0}, "scale": {"t1": 1.25, "t2": 1.25}, "ease": "io"},
        {"t": 1.16, "pose": {}, "scale": {}, "ease": "io"},
    ], "hits": [{"id": "shuaisheng", "t0": 0.60, "t1": 0.76, "dmg": 1, "heavy": False, "glint": True,
                 "box": {"kp": ["sw_a", "sw_b"], "grow": 0.0}}],
        "events": [(0.15, "glint@glint_at"), (0.76, "splash@tail_tip")]}


def hit_clip():
    """受击震墨：一刀砍在闩上，整根一震、往后一挫。"""
    return {"len": 0.42, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.05, "pose": {"barF": -4.0, "barR": -4.0, "t1": 25.0, "skF": -10.0}, "root": (0.08, 0.04), "ease": "snap"},
        {"t": 0.18, "pose": {"barF": 1.5, "barR": 1.5, "t1": 10.0}, "root": (0.04, 0.0), "ease": "io"},
        {"t": 0.42, "pose": {}, "root": (0.0, 0.0), "ease": "io"},
    ]}


def death_clip():
    """化墨散入水洼：闩从中间软折下去，两头翘起又塌，沉进墨潭。"""
    a = {"barF": 12.0, "barR": -12.0, "skF": 20.0, "skB": -20.0, "t1": 30.0, "t2": 20.0}
    b = {"barF": -10.0, "barR": 10.0, "skF": 50.0, "skB": -50.0, "t1": -10.0, "t2": 10.0}
    return {"len": 1.3, "loop": False, "move": 0.0, "keys": [
        {"t": 0.0, "pose": {}},
        {"t": 0.20, "pose": a, "root": (0.0, 0.06), "ease": "out"},
        {"t": 0.70, "pose": b, "root": (0.0, -0.10), "ease": "in"},
        {"t": 1.3, "pose": dict(b, barF=-12.0, barR=12.0), "root": (0.0, -0.14), "ease": "io"},
    ], "events": [(0.0, "burst@mid"), (0.70, "splash@mid")]}


CLIPS = {"idle": idle_clip(True), "lurk": idle_clip(False), "wake": wake_clip(), "walk": walk_clip(), "tui": tui_clip(),
         "chongshuan": chongshuan_clip(), "shuaisheng": shuaisheng_clip(), "hit": hit_clip(), "death": death_clip()}
for c in CLIPS.values():
    c.setdefault("fps", FPS)


def springs_for(clip, allb):
    drips = [b for b in allb if b.startswith("drip")]
    out = [{"bones": drips, "hz": 1.8, "zeta": 0.3, "g": 0.7, "drag": 1.0}] if drips else []
    if clip not in ("shuaisheng",):
        out.append({"bones": ["t2", "t3"], "hz": 1.4, "zeta": 0.45, "g": 0.35, "drag": 0.9, "limit": 45.0})
    return out


SPEC = {"name": NAME, "height_m": HEIGHT,
        "hurt": {"body": {"kp": ["hurt_a", "hurt_b"], "grow": 0.0, "ground": True}},
        "kp_keep": ["core", "mid", "tail_tip", "glint_at", "nose", "fx_at", "skid_f", "skid_b"]}
VIEW = (-5.0, 2.6, -0.1, 1.7)


def main():
    args = sys.argv[1:]
    out = args[0]
    render_on, still, names = True, None, []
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
    rng = random.Random(20261218)
    sc = K.new_scene()
    M = build_mesh(rng)
    ob, arm, allb = K.build(M, BONES, NAME, stretch=STRETCH)
    for nm, r in (("ink", 0.6), ("ink_edge", 0.75)):
        ob.data.materials[K.Mesh.MATS.index(nm)].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = r
    # 核光只是一点很弱的光（V 6.6 上下）
    core = ob.data.materials[K.Mesh.MATS.index("core")].node_tree.nodes["Principled BSDF"]
    core.inputs["Emission Strength"].default_value = 0.45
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
