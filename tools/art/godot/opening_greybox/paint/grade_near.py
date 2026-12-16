"""《烛城》开场 · 近景层（寄居巷 / 坡地村落 / 崖边路）调色、重画地面、出湿地反光图。

  python grade_near.py <EXR 目录> <输出目录>

输入还是 blender/diaojiao/strips.py 渲染的分层 EXR（Combined + Depth）；建筑是 3D 的，这里不改造型，
只做“画面上的事”（对应 08 §1.1 古典绘画感、§2 明度层级）：

  1. 压暗、去饱和、统一到冷蓝紫的灰里；木头留一点暖褐，瓦留一点蓝紫，苔留一点绿（S ≤ 18%）。
     暖色只留给亮着的窗和灯，以及灯下很小一圈。
  2. 用深度图做体积：凹进去的地方（檐下、门洞、柱间）暗一级，凸出来的梁头柱头亮一级。
  3. 瓦面是湿的：屋脊下面一段映着天光，往下暗下去；檐口一条亮线。
  4. 后排按距离一层比一层淡，脚泡在雾里（不再露出台地的大方块）。
  5. 活动层的地面重画成湿青石板：按深度图还原每个像素在地上的位置来铺石板，所以透视是对的、
     路上的箱笼和柱脚原样留着。路面本身是暗的中灰，亮度主要来自倒影（Godot 里的 wet_ground.gdshader，
     用这里出的 *_wet.png）。路沿一条断续的湿亮线，挡墙往下压暗。
  6. 分色成有限的颜色（不抖动）。

用户 12-15 晚定：路面用中灰就行，不必是全画面最亮（太亮会和雾分不开），标准是黑色主角在哪儿都读得清。
"""
import json
import os
import sys

import numpy as np
import OpenEXR
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import px2d as P  # noqa: E402

PPM = 640 / 18.8
FEET = {"alley": 60 + 303, "road": 303, "village": 100 + 303}     # 主角脚底所在行
GROUND_SLOPE = -0.2793         # 水平地面在深度图里每往下一行近多少米（镜头俯 6°）
HERO_D = 59.45                 # 主角站的那条线的深度

FOG = (4.75, 219, 0.085)       # 近景用的雾色（比天边暗一点、蓝一点）
MIST = (5.15, 218, 0.075)      # 脚下的谷雾


def load(path):
    f = OpenEXR.File(path, separate_channels=True)
    ch = {}
    for p in f.parts:
        for k, v in p.channels.items():
            ch[k.split(".", 1)[1]] = np.asarray(v.pixels, dtype=np.float32)
    rgb = np.stack([ch["Combined.R"], ch["Combined.G"], ch["Combined.B"]], -1)
    a = ch["Combined.A"]
    alpha = a > 0.5
    rgb = np.where(alpha[..., None], rgb / np.maximum(a[..., None], 1e-4), 0)
    return rgb, alpha, np.where(alpha, ch["Depth.Z"], 1e4)


def to_srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(a, 1 / 2.4) - 0.055)


def rgb_to_hsv(img):
    mx, mn = img.max(-1), img.min(-1)
    d = mx - mn
    s = d / np.maximum(mx, 1e-5)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    h = np.zeros_like(mx)
    dd = np.maximum(d, 1e-6)
    h = np.where(mx == r, ((g - b) / dd) % 6, h)
    h = np.where(mx == g, (b - r) / dd + 2, h)
    h = np.where(mx == b, (r - g) / dd + 4, h)
    return h * 60.0, s, mx


def blur_masked(v, mask, sigma):
    m = mask.astype(np.float32)
    return ndi.gaussian_filter(v * m, sigma) / np.maximum(ndi.gaussian_filter(m, sigma), 1e-3)


def quantize(base, alpha, colors, keep=None):
    """分色（不抖动）。keep = 不参与分色的像素（灯、亮窗）。"""
    q = base.copy()
    sel = alpha & ~(keep if keep is not None else np.zeros_like(alpha))
    if sel.any():
        px = base[sel][None, :, :]
        q[sel] = np.asarray(Image.fromarray(px).quantize(colors=colors, method=Image.Quantize.MEDIANCUT,
                                                         dither=Image.Dither.NONE).convert("RGB"))[0]
    return q


# ------------------------------------------------------------------ 表面分类（只靠深度图）

def surfaces(D, alpha):
    """水平顶面 / 屋面 / 立面。水平面每往下一行近 0.279 米；屋面是斜的；立面几乎不变。"""
    dy = np.zeros_like(D)
    dy[1:-1] = (D[2:] - D[:-2]) / 2.0
    dx = np.zeros_like(D)
    dx[:, 1:-1] = (D[:, 2:] - D[:, :-2]) / 2.0
    ok = alpha & (np.abs(dx) < 0.25)
    top = ok & (np.abs(dy - GROUND_SLOPE) < 0.075) & (np.abs(dx) < 0.06)
    top = ndi.binary_closing(top, np.ones((3, 5)), iterations=1) & alpha
    top = ndi.binary_opening(top, np.ones((2, 3)))
    roof = ok & (dy < -0.012) & (dy > -0.16) & ~top
    roof = ndi.binary_opening(roof, np.ones((2, 2)))
    return top, roof


def run_down(mask):
    """每个像素往上数，连续在 mask 里的行数（从 1 起）。"""
    out = np.zeros(mask.shape, np.float32)
    acc = np.zeros(mask.shape[1], np.float32)
    for r in range(mask.shape[0]):
        acc = np.where(mask[r], acc + 1, 0)
        out[r] = acc
    return out


# ------------------------------------------------------------------ 地面：湿青石板

def paint_ground(D, top, alpha, seed, x_off=0.0):
    """按深度还原每个地面像素在地上的位置（横 = 列，纵深 = 深度），铺石板。
    返回 (明度, 色相, 饱和度, 反光强度, 石板编号噪声)。"""
    Hh, W = D.shape
    rng = np.random.default_rng(seed)
    xx = np.broadcast_to(np.arange(W, dtype=np.float32)[None, :], D.shape) + x_off
    course_d = 3.3                                   # 一排石板进深约 2 米（侧着看只有七八行高）
    ci = np.floor((D - 40.0) / course_d).astype(np.int32)
    # 每一排的竖缝错开：石板长 1.0–2.6 米
    slab = np.zeros(D.shape, np.int32)
    joint_v = np.zeros(D.shape, bool)
    for c in np.unique(ci[top]):
        r2 = np.random.default_rng(seed * 131 + int(c))
        edges = [-r2.uniform(0, 60)]
        while edges[-1] < W + x_off + 100:
            edges.append(edges[-1] + r2.uniform(34, 88))
        e = np.array(edges, np.float32)
        idx = np.searchsorted(e, xx[0]) + int(c) * 1000
        sel = ci == c
        slab = np.where(sel, idx[None, :], slab)
        jv = np.zeros(W, bool)
        jv[np.clip(np.round(e - x_off).astype(int), 0, W - 1)] = True
        joint_v |= sel & jv[None, :]
    joint_h = top & (ci != np.roll(ci, 1, axis=0)) & np.roll(top, 1, axis=0)
    # 每块石板自己的深浅（平涂），少数几块是磨亮的、少数几块是糙的干面
    r_slab = (np.sin(slab * 12.9898) * 43758.5453) % 1.0
    r_slab2 = (np.sin(slab * 78.233) * 12543.123) % 1.0
    depth_t = np.clip((61.7 - D) / 10.0, 0, 1.3)       # 0 = 贴着屋脚，1 = 路沿
    v = 3.35 - 0.55 * depth_t + (r_slab - 0.5) * 0.26
    refl = 0.50 + 0.20 * r_slab2
    rough = r_slab > 0.91                              # 糙面：亮一点、几乎不反光
    v = np.where(rough, v + 0.30, v)
    refl = np.where(rough, 0.16, refl)
    # 积水：世界空间里的扁圆团，镜子一样（更暗的底、更强的反光），远侧一线亮边
    wx, wy = xx / 30.0, (D - 40.0) * PPM / 30.0
    pn = ndi.map_coordinates(rng.random((64, 256)).astype(np.float32),
                             [np.clip(wy * 0.55, 0, 62), (wx * 0.24) % 254], order=3, mode="reflect")
    pn2 = ndi.map_coordinates(rng.random((64, 256)).astype(np.float32),
                              [np.clip(wy * 1.3, 0, 62), (wx * 0.6) % 254], order=3, mode="reflect")
    pud = (0.65 * pn + 0.35 * pn2) > 0.615
    pud &= top
    v = np.where(pud, v - 0.42, v)
    refl = np.where(pud, 0.86, refl)
    rim = pud & ~np.roll(pud, 1, axis=0)               # 水洼远侧的边
    v = np.where(rim, v + 0.75, v)
    # 石缝：暗一级；靠屋脚和路沿的缝里长苔
    v = np.where(joint_v | joint_h, v - 0.42, v)
    refl = np.where(joint_v | joint_h, refl * 0.35, refl)
    moss_n = ndi.map_coordinates(rng.random((64, 256)).astype(np.float32),
                                 [np.clip(wy * 1.1, 0, 62), (wx * 0.5) % 254], order=3, mode="reflect")
    moss = (joint_v | joint_h | np.roll(joint_h, 1, axis=0)) & (moss_n > 0.56) & ((depth_t < 0.22) | (depth_t > 0.8))
    hue = np.full(D.shape, 222.0, np.float32)
    sat = np.full(D.shape, 0.12, np.float32)
    hue = np.where(moss, 128.0, hue)
    sat = np.where(moss, 0.15, sat)
    v = np.where(moss, v - 0.1, v)
    refl = np.where(moss, 0.08, refl)
    return v, hue, sat, refl, r_slab


# ------------------------------------------------------------------ 一层的调色

def grade(name, src, sect, grp):
    lin, alpha, D = load(os.path.join(src, name + ".exr"))
    Hh, W = D.shape
    img = to_srgb(lin)
    hue, sat, val = rgb_to_hsv(img)
    yy = np.broadcast_to(np.arange(Hh, dtype=np.float32)[:, None], D.shape)
    feet = FEET[sect]
    lamp = alpha & (img[..., 0] > 0.74) & (img[..., 0] - img[..., 2] > 0.26)        # 亮着的窗 / 灯
    paper = alpha & (val > 0.62) & (sat < 0.12) & ~lamp                            # 没点的白纸灯笼、封条
    wood = (hue < 55) & (sat > 0.22) & ~lamp
    moss = (hue > 80) & (hue < 175) & (sat > 0.2) & (img[..., 1] > img[..., 0] * 1.06) & ~lamp
    wood = wood | ((hue >= 55) & (hue <= 80) & (sat > 0.2) & ~lamp)        # 被灯照黄的木头也算木头
    top, roof = (surfaces(D, alpha) if grp in ("front", "over", "back") else (np.zeros_like(alpha), np.zeros_like(alpha)))

    # ---- 1. 明度：整体压到 08 中景立面 2.5–4.8 的下半段；反差收一点
    v = val * 10.0
    v = (0.80 if grp == "front" else 0.74) * v + 0.15
    if grp == "front":
        # 2. 深度体积：比周围凹进去的暗，比周围凸出来的亮（只看 8px 范围，不吃大形）
        Dm = blur_masked(D, alpha, 5.0)
        cav = np.clip((Dm - D) * 0.55, -0.42, 0.26)
        cav = np.where(top, 0, cav)
        v = v * (1.0 + cav)
    # 3. 湿瓦：从每片屋面的上沿往下，头十几行映着天，往下暗下去
    # 屋面 = 斜面 + 瓦的颜色（偏蓝）。石堆、油布棚也是斜的，但不是瓦，不画瓦垄
    tileish = (hue > 195) & (hue < 265) & (sat > 0.16)
    roof = roof & ndi.binary_dilation(ndi.binary_opening(tileish & alpha, np.ones((3, 3))), np.ones((5, 5)))
    # 只补瓦面里的小洞；瓦面之间的木构（斗拱、梁头、翘角）不许被吞掉，它们是屋顶剪影里最要紧的骨头
    roof_f = ndi.binary_closing(roof, np.ones((5, 3)), iterations=1) & alpha & ~top & ~wood & tileish
    run = run_down(roof_f)
    sheen = np.exp(-np.maximum(run - 1, 0) / 9.0) * roof_f
    if roof_f.any():
        # 瓦面重画（中形，08 §3.1）：一垄一垄的小青瓦 —— 盖瓦的脊朝天亮一级、底瓦的沟暗一级，每四行一道瓦口；
        # 不满铺：只有一片一片的地方瓦垄清楚，其余收成平的（留出休息区）。渲染图里的大明暗和苔、缺瓦只留低频。
        run_up = run_down(roof_f[::-1])[::-1]
        col = np.broadcast_to(np.arange(W)[None, :], D.shape)
        stripe = col % 5
        tone = np.choose(stripe, [0.50, 0.05, -0.42, -0.42, 0.05]).astype(np.float32)
        tick = (((run.astype(np.int32) + (col // 5) * 2) % 4) == 0) & ((stripe == 0) | (stripe == 1) | (stripe == 4))
        cm = 0.22 + 0.78 * P.smooth((P.noise(Hh, W, 44, 17 + len(name), 3, stretch=2.4) - 0.40) / 0.22)
        if grp != "front":
            cm = cm * 0.55
        rel = blur_masked(v, roof_f, 2.5) - blur_masked(v, roof_f, 22.0)
        rv = 2.22 + 0.70 * sheen + np.clip(rel, -0.7, 0.5) * 0.75 + cm * tone * 0.85 - 0.28 * tick * cm
        # 檐口：最下面一行是一排瓦当滴水（亮点和暗沟相间），它上面一行压暗，把檐口线托出来
        rv = np.where(run_up <= 1, np.where((stripe == 2) | (stripe == 3), 1.7, 4.15), rv)
        rv = np.where(run_up == 2, rv - 0.45, rv)
        v = np.where(roof_f, rv, v)
    roof = roof_f
    # 颜色：冷灰里留各自一点倾向
    h2 = np.where(wood, 23.0, np.where(moss, 118.0, 226.0))
    # 苔是画面里除了灯以外唯一带点颜色的小东西（色板 moss_dark），面积很小，饱和度给到 0.28
    s2 = np.where(wood, np.clip(sat * 0.55, 0.14, 0.18), np.where(moss, 0.28, np.clip(sat * 0.7 + 0.05, 0.11, 0.15)))
    # 被灯照到的木头：Blender 里渲出来的暖光留着（亮、暖），这是画面里唯一成片的暖色（08 §2.2 第 1 类：火与灯）
    warm_lit = np.where(wood, P.smooth((val - 0.40) / 0.30) * P.smooth((sat - 0.30) / 0.25), 0.0)
    s2 = s2 + (np.clip(sat * 0.7, 0.18, 0.33) - s2) * warm_lit
    h2 = np.where(wood, 23.0 + 9.0 * warm_lit, h2)
    v = v + warm_lit * 0.9
    h2 = np.where(roof, 232.0, h2)
    s2 = np.where(roof, 0.155 - 0.04 * sheen, s2)
    refl = np.zeros(D.shape, np.float32)
    mirror = np.zeros(D.shape, np.float32)
    wall = np.zeros_like(alpha)
    if grp == "front":
        # ---- 5. 地面重画
        ground = top & (D < 67.5) & (D > 51.5)
        gv, gh, gs, gr, _ = paint_ground(D, ground, alpha, {"alley": 11, "village": 23, "road": 37}[sect])
        wood = wood & ~ground
        v = np.where(ground, gv, v)
        h2 = np.where(ground, gh, h2)
        s2 = np.where(ground, gs, s2)
        refl = np.where(ground, gr, 0.0)
        mirror = run_down(ground)                         # 离“屋脚 / 物件脚”那条线多少行
        # 路沿：地面最靠前那一两行是一条断续的湿亮线（08 §5.1 顶边高光线）；下面是挡墙，往下压暗
        below = np.roll(ground, -1, axis=0)
        lip = ground & ~below & (D < 52.6)
        lipn = (np.sin(np.arange(W) * 0.37) + np.sin(np.arange(W) * 0.113 + 1.7) + P.noise1(W, 23, 5, 3) * 1.6)[None, :]
        v = np.where(lip, np.where(lipn > -0.55, 5.7, 4.4), v)
        refl = np.where(lip, 0.0, refl)
        wall = alpha & (D < 52.3) & ~ground & (np.cumsum(lip, axis=0) > 0)
        depth_px = np.cumsum(wall, axis=0).astype(np.float32)
        wv = (v - 2.6) * 0.38 + 2.25 - 1.25 * P.smooth(depth_px / 56.0)
        wv = np.where(depth_px <= 1, 1.35, wv)             # 路沿下一线压暗，把亮线托出来
        v = np.where(wall, np.maximum(wv, 0.85), v)
        s2 = np.where(wall, 0.11, s2)
        h2 = np.where((wall & ~moss) | lip, 226.0, h2)
        s2 = np.where(lip, 0.08, s2)
        # 屋脚的接触阴影：地面最靠里那两行压暗（08 §4.2 墙根落地）
        v = np.where(ground & (mirror <= 2) & (D > 58.0), v - 0.55, v)
        # 活动区托底：主角身后、脚底往上 96px 这一带，立面往雾色靠一点、反差收一点（08 §2.3）
        behind = alpha & ~ground & ~wall & (D > HERO_D + 0.6)
        base_row = ndi.maximum_filter1d(np.where(ground & (D > 58.5), yy, 0).max(0), 9)   # 每列的屋脚行
        up = (base_row[None, :] - yy)
        lift = behind & (up >= -2) & (up < 104) & (base_row[None, :] > 0)
        w = np.where(lift, P.smooth(1.0 - up / 104.0) * 0.30, 0.0)
        vm = blur_masked(v, behind, 7.0)
        v = np.where(lift, v + (vm - v) * 0.45 * (w / 0.30), v)
        v = v + (MIST[0] - 0.9 - v) * w * (~lamp)
        s2 = s2 * (1 - 0.5 * w)

    # ---- 4. 距离雾（后排）和脚雾
    fog = np.zeros(D.shape, np.float32)
    if grp == "back":
        # 村子的后排离活动层只有几米，光靠距离雾分不开前后两排，所以起步的雾量给足：
        # 前排压暗、后排浅一档、天再浅一档（08 §2.1 的次序）
        fog = np.clip(FOG_BASE.get(sect, 0.24) + (D - 62.0) * 0.040, 0, 0.88)
        # 脚雾：每栋楼自己的下半截泡在雾里。用“这一列往下还有多少不透明的行”近似离地高度
        hgt = run_down(alpha[::-1])[::-1]
        ft = P.noise(Hh, W, 60, 7, 4, stretch=4.0)
        foot = P.smooth((yy - (feet - 60 + 40 * ft)) / 80.0)
        fog = np.clip(np.maximum(fog, foot * 0.75), 0, 0.92)
        # 后排的树：收成一整块剪影，不要一片一片的碎叶
        tree = moss & alpha
        tree_zone = np.zeros_like(alpha)
        if tree.any():
            v = np.where(tree, blur_masked(v, tree, 5.0) * 0.9 + v * 0.1, v)
            s2 = np.where(tree, 0.14, s2)
            # 树冠缝里露出来的树干、枝子跟树冠算一块：不然亮灰的树干会被下面“发白的石头”那条规则化成一个白洞
            tree_zone = ndi.binary_closing(tree, np.ones((21, 21))) & alpha & ~(wood | roof | lamp | paper)
            trunk = tree_zone & ~tree
            v = np.where(trunk, float(np.median(v[tree])) * 0.92, v)
            s2 = np.where(trunk, 0.12, s2)
        v = v * (1 - 0.22 * (1 - fog))                    # 后排自身的反差先收掉一些
        # 台地的石头方块不要（08 §3.1：大形先成立，一排灰方块不是大形）。两类：
        #   一直连到图最下面、或者特别大的冷灰立面 —— 整块化掉；
        #   每一列里最低的那根木头 / 那片瓦 / 那棵树再往下的东西 —— 十几行之内淡出。
        # 化掉的地方是透明的：后面真的远山和贴地的雾（level.gd 的 POCKET_MIST）会透出来，楼就像是从雾里长出来的。
        keepm = ndi.binary_dilation(wood | roof | moss | lamp | paper | tree_zone, np.ones((3, 3)), iterations=1) & alpha
        stone = ndi.binary_opening(alpha & ~keepm, np.ones((3, 3)))
        lab, nlab = ndi.label(stone)
        big = np.zeros_like(alpha)
        if nlab:
            touch = np.unique(lab[-12:][lab[-12:] > 0])
            large = np.nonzero(ndi.sum(stone, lab, np.arange(1, nlab + 1)) > 9000)[0] + 1
            big = np.isin(lab, np.union1d(touch, large))
        # 还有一种：又高又直的一条（台地的侧面），竖着连续 64 行以上都是冷灰立面的也化掉
        tall = run_down(stone)
        tall = np.maximum.accumulate(np.where(stone, tall, 0)[::-1], axis=0)[::-1] * stone
        col_run = np.zeros_like(tall)
        for c in range(0, W):
            seg = stone[:, c]
            if seg.any():
                l2, n2 = ndi.label(seg)
                ln = ndi.sum(seg, l2, np.arange(1, n2 + 1))
                col_run[:, c] = np.where(l2 > 0, ln[np.maximum(l2 - 1, 0)], 0)
        big = big | ndi.binary_opening(col_run >= 64, np.ones((1, 3)))
        # 以及所有发白的冷灰平面（台地的顶面、侧面）：后排里凡是亮的石头都不留
        big = big | ndi.binary_opening(alpha & ~keepm & (val > 0.27) & (sat < 0.2), np.ones((2, 2)))
        low_keep = np.where(keepm.any(0), Hh - 1 - np.argmax(keepm[::-1], axis=0), -1).astype(np.float32)
        low_keep = ndi.maximum_filter1d(low_keep, 7)
        below = yy - low_keep[None, :]
        dissolve = np.maximum(np.where(low_keep[None, :] < 0, 1.0, P.smooth((below - 2.0) / 16.0)), big * 1.0)
        dissolve = np.clip(ndi.gaussian_filter(dissolve, (1.2, 3.5)), 0, 1)
    elif grp == "front":
        fog = np.clip((D - 63.0) * 0.07, 0, 0.5) * ~lamp
    fv = FOG[0] + (MIST[0] - FOG[0]) * P.smooth((yy - (feet - 110)) / 110.0)

    alpha_f = alpha.astype(np.float32)
    if grp == "back":
        # 后排整层：越泡在雾里越透明（让真的远山和会飘的雾从后面透出来），按 8 级出台阶
        alpha_f = alpha_f * (1.0 - dissolve * 0.97)
        if sect == "road":
            # 崖边路：越往前走越空，寨门外第三栋以后的屋顶不要了，把河谷让出来
            xs = np.arange(W, dtype=np.float32)[None, :]
            alpha_f = alpha_f * (1.0 - P.smooth((xs - 330.0) / 120.0))
        alpha_f = np.round(alpha_f * 8) / 8
    out = P.hsv_field(np.clip(v, 0, 10), h2, s2)
    fogc = P.hsv_field(fv, FOG[1], FOG[2])
    out = out * (1 - fog[..., None]) + fogc * fog[..., None]      # 雾在 RGB 里混（按色相插值会从褐经过绿）
    # 灯和亮窗：保留暖色，明度落在 8.2–9.4（08 §2.2 第 1 类）。后排的灯被雾冲淡。
    # 灯色：琥珀（色板 shop_lamp_glow 0.98/0.74/0.38 一路），最亮的芯子才往白里走一点
    hot = np.clip((val - 0.985) / 0.015, 0, 1)[..., None] * 0.6
    lv = np.clip(0.82 + (val - 0.75) * 0.5, 0.80, 0.93)[..., None]
    lampcol = (np.array([1.0, 0.75, 0.40]) * (1 - hot) + np.array([1.0, 0.86, 0.58]) * hot) * lv
    k = (fog * 0.8)[..., None]
    out = np.where(lamp[..., None], lampcol * (1 - k) + fogc * k, out)
    # 白纸灯笼 / 封条：冷的浅灰，不许比灯亮
    pv = np.clip(v, 0, 6.2)
    out = np.where(paper[..., None] & ~lamp[..., None], P.hsv_field(pv + (fv - pv) * fog, 220, 0.05), out)

    # ---- 灯晕：亮着的灯窗周围一小圈暖光（两级台阶，随距离很快落到 S ≤ 18% 以内）
    if grp in ("front", "over", "back") and lamp.any():
        lit = (lamp & (fog < 0.6)).astype(np.float32)
        g = 1.1 * ndi.gaussian_filter(lit, 4.0) + 1.3 * ndi.gaussian_filter(lit, 13.0) + 1.2 * ndi.gaussian_filter(lit, 30.0)
        g = np.clip(g * 1.5, 0, 0.5) * alpha * ~lamp * (1 - fog)
        warm = np.array([1.0, 0.64, 0.32])
        out = out + g[..., None] * warm * (0.62 - out * 0.35)
    if name == "alley_fg":
        # 寄居巷前景里那根横在路中间的灯笼杆去掉（08 §2.1：前景压边绝不遮挡战斗路径），只留贴底的箱笼
        lab, nlab = ndi.label(alpha)
        for i, sl in enumerate(ndi.find_objects(lab)):
            if sl is not None and sl[0].stop - sl[0].start > 70:
                alpha_f = np.where(lab == i + 1, 0.0, alpha_f)
    if grp == "fg":
        # 前景压边：墨色剪影（08 §2.1：V 0.5–1.5，S ≤ 10%），只留一点点形体
        fv2 = np.clip(val * 10 * 0.30 + 0.45, 0.5, 1.5)
        out = P.hsv_field(fv2, 222, 0.09)

    base = (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)
    q = quantize(base, alpha, 72 if grp == "front" else 40, keep=lamp)
    rgba = np.dstack([q, (alpha_f * 255 + 0.5).astype(np.uint8)])
    wet = None
    if grp == "front":
        # 反光图：R = 反光强度，G = 离镜面线的行数（/128），B = 每块石板的随机数（给倒影横向错位用）
        _, _, _, _, rs = paint_ground(D, top & (D < 67.5) & (D > 51.5), alpha, {"alley": 11, "village": 23, "road": 37}[sect])
        wet = np.dstack([np.clip(refl, 0, 1), np.clip(mirror / 128.0, 0, 1), rs, (refl > 0.01).astype(np.float32)])
        wet = (wet * 255 + 0.5).astype(np.uint8)
    glow_png = None
    if grp == "front" and lamp.any():
        # 灯在雨雾里的那一圈晕（另出一层，Godot 里用相加混合叠在活动层上、主角后面）：
        # 两圈，抖动出 6 级台阶，不是糊的泛光；主角从灯前走过时正好被这圈光托出来。
        lit = lamp.astype(np.float32)
        gl = 0.75 * ndi.gaussian_filter(lit, 5.0) + 1.5 * ndi.gaussian_filter(lit, 13.0) + 1.6 * ndi.gaussian_filter(lit, 28.0)
        gl = np.clip(gl * 0.34, 0, 0.15)
        gl = np.where(lamp, 0.0, gl)
        gl = np.clip(P.band(gl, 1 / 24.0, 0.9), 0, 0.15)
        gcol = np.array([1.0, 0.62, 0.30], np.float32)[None, None, :] * gl[..., None]
        glow_png = (np.clip(np.dstack([gcol, (gl > 0).astype(np.float32)]), 0, 1) * 255 + 0.5).astype(np.uint8)
    drips = []
    if grp == "front":
        # 檐口滴水点：屋面的下沿、下面悬空的地方，每隔十来个像素取一个；落点 = 同一列里深度最接近的那行地面
        ground = top & (D < 67.5) & (D > 51.5)
        eave = roof & ~np.roll(roof, -1, axis=0)
        b4a, b4d = np.roll(alpha, -4, axis=0), np.roll(D, -4, axis=0)
        eave &= (~b4a) | (b4d > D + 0.3)
        eave &= (D < 62.6) & (D > 52.0)
        rng = np.random.default_rng(len(name) * 7 + 3)
        c = int(rng.integers(3, 12))
        while c < W - 2:
            rows = np.nonzero(eave[:, c])[0]
            grows = np.nonzero(ground[:, c])[0]
            last = -99
            for r in rows:
                if r - last < 12 or len(grows) == 0:
                    continue
                gr = grows[np.argmin(np.abs(D[grows, c] - min(D[r, c], 61.5)))]
                if gr - r > 24:
                    drips.append([int(c + OFFSET[sect][0]), int(r + 1 + OFFSET[sect][1]), int(gr + OFFSET[sect][1])])
                    last = r
            c += int(rng.integers(9, 19))
    return rgba, wet, drips, glow_png


# 每段长图左上角在世界里的位置（同 level.gd 的 LAYERS）
FOG_BASE = {"alley": 0.24, "village": 0.40, "road": 0.30}
OFFSET = {"alley": (0, 300 - 363), "village": (1112, 300 - 403), "road": (2366, 220 - 303)}


def main():
    src, dst = sys.argv[1], sys.argv[2]
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    os.makedirs(dst, exist_ok=True)
    all_drips = {}
    dj = os.path.join(dst, "drips_parts.json")
    if os.path.exists(dj):
        all_drips = json.load(open(dj))
    for f in sorted(os.listdir(src)):
        if not f.endswith(".exr") or f.startswith("far_"):
            continue
        name = f[:-4]
        if only and name not in only:
            continue
        sect, grp = name.split("_", 1)
        rgba, wet, drips, glow_png = grade(name, src, sect, grp)
        if glow_png is not None:
            Image.fromarray(glow_png, "RGBA").save(os.path.join(dst, name.replace("_front", "_glow") + ".png"))
        if drips:
            all_drips.setdefault(sect, drips)
        Image.fromarray(rgba, "RGBA").save(os.path.join(dst, name + ".png"))
        if wet is not None:
            Image.fromarray(wet, "RGBA").save(os.path.join(dst, name.replace("_front", "_wet") + ".png"))
        print(name, rgba.shape[1], "x", rgba.shape[0])
    json.dump(all_drips, open(dj, "w"))
    json.dump([d for k in sorted(all_drips) for d in all_drips[k]], open(os.path.join(dst, "drips.json"), "w"))
    print("drips", {k: len(v) for k, v in all_drips.items()})


if __name__ == "__main__":
    main()
