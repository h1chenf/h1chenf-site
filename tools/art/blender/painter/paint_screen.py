"""把 render_screen.py 出的分层 EXR 逐笔重画成油画层，再拼成一屏游戏画面的样张。

  python paint_screen.py <EXR 目录> keep|stage <输出目录> [--assets 目录] [--no-paint]

keep  保守版：打光、构图、灯一盏不动，只把“压像素 + 分色”换成逐笔重画，到处一样细（D 处处相同）。
stage 突破版：同一个画家，但按三条规则来——
        光是画笔：只有灯照到的地方、朝天反光的湿面、层的外轮廓准用细笔，其余大笔带过（D 跟着光走）；
        明暗两头：镜头这边的框压到近黑、雾提亮、中间的立面只留一档暗灰，颜色只留在灯下；
        灯是活的：天光、逆光、灯光各自成层（Combined_sky / _rim / _warm），这里分开调，游戏里可以单独明灭。
每层输出一张带透明的 PNG（能直接当视差层用），外加拼好的一屏。
"""
import json
import math
import os
import sys
import time

import numpy as np
import OpenEXR
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brush  # noqa: E402

LAYERS = ("back", "front", "over", "fg")
PITCH = math.radians(6)

CLASS_OF = dict(
    wood=1, wood_old=1, plank=1, bamboo=1, deck=7, leather=1,
    tile=2,
    stone=3, stone_dark=3, plaster=3, mountain=3, wax=3,
    moss=4, leaf=4, bamboo_g=4, straw=4, corn=4, chili=4, terrace=4,
    paper=5, oilcloth=5, indigo=5, hemp=5, npc_dark=5, brass=5, steel=5, thread=5, thread_taut=5, paper_lit=5, ink=5, dark_in=5,
    glow=6, glow_dim=6, flame=6,
    path=7, path_v=7, puddle=7, water=7,
)
#            笔长/半径 明度抖 冷暖抖 飞白  边软  收细
CLS_TAB = np.array([
    [3.0, 0.050, 0.015, 0.35, 0.45, 0.35],    # 0 其他
    [7.0, 0.060, 0.022, 0.55, 0.35, 0.25],    # 1 木：长笔顺着木头走，飞白多
    [3.6, 0.070, 0.016, 0.45, 0.40, 0.30],    # 2 瓦：顺坡
    [2.0, 0.070, 0.022, 0.25, 0.30, 0.15],    # 3 石、土墙：短而方的块面
    [1.3, 0.100, 0.045, 0.30, 0.50, 0.40],    # 4 苔、叶、草：碎点
    [3.0, 0.040, 0.012, 0.30, 0.50, 0.35],    # 5 布、纸、人
    [1.5, 0.020, 0.000, 0.10, 0.60, 0.30],    # 6 灯和亮窗
    [5.5, 0.050, 0.016, 0.45, 0.45, 0.30],    # 7 路面、水：横着拉
], dtype=np.float32)


def log(msg):
    print(msg, flush=True)


def to_srgb(x):
    x = np.clip(x, 0, None)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - 0.055)


def to_lin(x):
    x = np.asarray(x, np.float32)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def luma(x):
    return x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722


def value10(img):
    """显示空间颜色 → docs/08 的 0–10 明度（L*/10）。"""
    y = luma(to_lin(np.clip(img, 0, 1)))
    return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y) / 10


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def vnoise(H, W, cell, seed):
    rng = np.random.default_rng(seed)
    gh, gw = int(H / cell) + 3, int(W / cell) + 3
    g = rng.random((gh, gw)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((int(gw * cell), int(gh * cell)), Image.BICUBIC)
    return np.asarray(im, np.float32)[:H, :W] / 255


def load_exr(path):
    f = OpenEXR.File(path, separate_channels=True)
    ch = {}
    for p in f.parts:
        for k, v in p.channels.items():
            ch[k.split(".", 1)[1]] = np.asarray(v.pixels, dtype=np.float32)
    return ch


def rgb_of(ch, name, sub="RGB"):
    return np.stack([ch[f"{name}.{c}"] for c in sub], -1)


# ---------------------------------------------------------------- 一层的各种“图”

class Layer:
    pass


def read_layer(path, meta):
    ch = load_exr(path)
    L = Layer()
    A = ch["Combined.A"]
    L.A = A
    inv = 1.0 / np.maximum(A, 1e-4)[..., None]
    solid = A > 0.02
    L.rgb = np.where(solid[..., None], rgb_of(ch, "Combined") * inv, 0)
    # 灯光分组没过降噪：用它们各自模糊后的比例去分已经降噪的总图
    grp = {}
    for g in ("sky", "rim", "warm"):
        if f"Combined_{g}.R" in ch:
            grp[g] = ndi.gaussian_filter(np.maximum(rgb_of(ch, f"Combined_{g}"), 0), (1.6, 1.6, 0))
        else:
            grp[g] = np.zeros_like(L.rgb)
    tot = np.maximum(grp["sky"] + grp["rim"] + grp["warm"], 1e-5)
    L.sky, L.rim, L.warm = (L.rgb * grp[g] / tot for g in ("sky", "rim", "warm"))
    L.pos = np.where(solid[..., None], rgb_of(ch, "Position", "XYZ") * inv, 0)
    n = rgb_of(ch, "Normal", "XYZ")
    L.nrm = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-4)
    L.pid = np.where(solid[..., None], rgb_of(ch, "prim") * inv, 0).astype(np.float32)
    L.axis = np.where(solid[..., None], rgb_of(ch, "axis") * inv, 0)
    L.depth = np.where(solid, ch["Depth.Z"], 1e4)
    mid = np.rint(ch["matid.X"] * inv[..., 0]).astype(np.int32)
    names = {v: k for k, v in meta["mat_ids"].items()}
    lut = np.zeros(max(names) + 2, np.int32)
    for i, nm in names.items():
        lut[i] = CLASS_OF.get(nm, 0)
    L.cls = lut[np.clip(mid, 0, len(lut) - 1)].astype(np.int32)
    L.mat = mid
    L.emit = (L.cls == 6) & solid                                 # 灯笼、亮窗本身
    L.names = names
    return L


def stroke_field(L, seed):
    """笔向（图像坐标，y 朝下）。墙和瓦顺着雨水往下流的方向，地面横着，梁柱顺着自己的长轴，苔叶乱点。"""
    n = L.nrm
    fx, fy, fz = n[..., 2] * n[..., 0], n[..., 2] * n[..., 1], n[..., 2] ** 2 - 1.0      # 重力投到面上
    sx = fx
    su = fz * math.cos(PITCH) + fy * math.sin(PITCH)
    th = np.arctan2(-su, sx)
    wf = smooth(0.15, 0.40, np.hypot(sx, su))
    vx = wf * np.cos(2 * th) + (1 - wf) * 1.0
    vy = wf * np.sin(2 * th)
    w0 = np.maximum(L.axis[..., 2], 1e-4)
    w = np.clip(w0 * 1.6, 0, 1) * (L.axis[..., 2] > 0.02)
    w = np.where((L.cls == 1) | (L.cls == 5), w, w * 0.5)             # 梁、柱、板、杆：听构件长轴的；别的只听一半
    vx = vx * (1 - w) + (L.axis[..., 0] / w0) * w
    vy = vy * (1 - w) - (L.axis[..., 1] / w0) * w                      # 画面 y 朝下，角度反号
    H, W = L.A.shape
    rnd = vnoise(H, W, 9, seed) * math.tau
    fol = L.cls == 4
    vx = np.where(fol, np.cos(rnd), vx)
    vy = np.where(fol, np.sin(rnd), vy)
    a = (L.A > 0.5).astype(np.float32)
    wsum = np.maximum(ndi.gaussian_filter(a, 1.4), 1e-4)
    vx = ndi.gaussian_filter(vx * a, 1.4) / wsum
    vy = ndi.gaussian_filter(vy * a, 1.4) / wsum
    wob = (vnoise(H, W, 70, seed + 1) - 0.5) * 0.36 + (vnoise(H, W, 17, seed + 2) - 0.5) * 0.16      # 手抖：±十来度
    return (0.5 * np.arctan2(vy, vx) + wob).astype(np.float32)


# ---------------------------------------------------------------- 两个版本各自怎么“定明暗”

def fog_color(far_img):
    h = far_img.shape[0]
    return np.median(far_img[int(h * 0.30):int(h * 0.45)].reshape(-1, 3), axis=0)


def target_keep(L, name, fogc, meta):
    """保守版：照原来像素管线的做法（后排雨雾、前景压暗），只是不压像素不分色；饱和度往残亭收一点。"""
    lin = L.rgb.copy()
    out = to_srgb(lin)
    if name == "back":
        haze = np.clip((L.depth - 62.5) / 9.0, 0, 1) * 0.86
        out = out * (1 - haze[..., None]) + fogc * haze[..., None]
    if name == "fg":
        out = out * 0.42
    y = luma(out)[..., None]
    warmish = smooth(0.05, 0.3, luma(to_srgb(L.warm)))[..., None]
    out = y + (out - y) * (0.72 + 0.28 * warmish)
    D = np.full(L.A.shape, 0.74, np.float32)
    return np.clip(out, 0, 1).astype(np.float32), D


def shoulder(x, knee=0.40, top=0.76):
    """亮部收肩：天光打出来的湿光不许冲到纯白，纯白只留给灯。"""
    return np.where(x <= knee, x, knee + (top - knee) * (1 - np.exp(-(x - knee) / (top - knee))))


# 突破版的“调色盘”：每层的天光、逆光各给多少，层和镜头之间隔着多少雨雾
STAGE = dict(
    #        天光  逆光  底雾   说明
    back=(1.6, 1.0, 0.00),      # 后排：雾另算（按远近）
    front=(1.6, 1.0, 0.07),     # 街面这一排：隔着六十米雨，暗部被雨雾托起来一点，不会和主角糊成一块黑
    over=(1.0, 0.8, 0.00),      # 主角身前的矮墙、屋脊：压黑，当框的下沿
    fg=(1.0, 0.35, 0.00),       # 镜头这边的檐廊：近黑，椽头只留一点点光
)
K_WARM = 1.7


def target_stage(L, name, fogc, meta):
    zc = meta["z_street"]
    ks, kr, f0 = STAGE[name]
    base = L.sky * ks + L.rim * kr
    y = luma(base)[..., None]
    base = y + (base - y) * 0.38                                 # 天光下的东西几乎没有颜色
    yd = to_srgb(y)
    t = smooth(0.10, 0.34, yd)
    tint = np.array([1.09, 1.0, 0.88]) * (1 - t) + np.array([0.985, 1.0, 1.025]) * t      # 暗处偏暖褐、亮处偏冷
    s_d = shoulder(to_srgb(base * tint))
    if name == "back":                                           # 雾里的东西不许比雾还亮（除了那扇窗）
        lim = float(luma(fogc)) * 0.93
        s_d = s_d * np.minimum(1.0, lim / np.maximum(luma(s_d), 1e-4))[..., None]
    w_d = to_srgb(L.warm * np.where(L.emit, 1.0, K_WARM)[..., None])       # 灯本身不再加亮：要的是琥珀色，不是发白的柠檬黄
    w_d = np.where(L.emit[..., None], w_d, shoulder(w_d, 0.55, 0.84))             # 地上的灯影、被照亮的墙不许冲过 V8.8，极亮只留给灯本身
    wl = luma(w_d)
    # 灯光和天光在显示空间里“叠亮”，不是简单相加（亮处不会糊成一片白）
    out = 1 - (1 - s_d) * (1 - np.clip(w_d, 0, 0.985))
    py, pz, px = L.pos[..., 1], L.pos[..., 2], L.pos[..., 0]
    F = np.full(L.A.shape, f0, np.float32)
    if name == "back":
        F = np.clip(0.64 + 0.035 * (py - 6.0), 0.64, 0.94)
        F = np.maximum(F, 0.60 + 0.36 * smooth(zc - 0.2, zc - 5.0, pz))          # 崖下：越往下越化在谷雾里
        F = np.maximum(F, 0.66 * smooth(zc + 2.6, zc + 0.6, pz) * (py > 5.0))    # 后排的屋脚泡在贴地的雨雾里，和街面分开
        F = F * (1 - 0.45 * smooth(0.25, 0.7, wl))                               # 雾里那扇亮窗：淡，但别灭
    elif name == "front":
        ground = (L.cls == 7) & (L.nrm[..., 2] > 0.7)
        F = F + np.clip(0.030 * (py - 0.5), 0.0, 0.22)                           # 越往里雨越厚
        mist = 0.27 * np.exp(-(np.maximum(pz - zc, 0) / 2.3) ** 2)               # 贴地一层溅起来的水汽：屋脚泡在里面，主角走到哪儿身后都比他亮两档
        F = F + np.where(ground, 0.05 * smooth(-1.5, 2.0, py), mist * smooth(-1.2, 0.8, py))
        F = np.maximum(F, 0.16 * smooth(39.5, 43.0, px))                         # 出了寨门，路面和矮墙开始进雾
        F = F * (1 - 0.65 * smooth(0.18, 0.6, wl))                               # 灯下不起雾，颜色才留得住
    out = out * (1 - F[..., None]) + fogc * F[..., None]
    if name == "back":
        yo = luma(out)[..., None]
        out = yo + (out - yo) * (0.55 + 0.45 * smooth(0.2, 0.6, wl))[..., None]   # 雾里的东西只剩明暗，除了那扇窗
    if name in ("over", "fg"):
        out = out * np.array([1.0, 0.965, 0.92])
    # D：值不值得细画。灯照到的、接到逆光的一线、映着天的湿面；雾里的东西一律粗
    dw = smooth(0.035, 0.26, wl)
    ds = np.maximum(smooth(0.05, 0.30, to_srgb(luma(L.rim * kr))), smooth(0.30, 0.52, luma(s_d)) * 0.6)
    D = 0.10 + 0.9 * np.maximum(dw, ds * 0.8)
    if name == "back":
        D = 0.12 + 0.5 * np.maximum(dw, ds * 0.5) * (1 - F)
    if name in ("over", "fg"):
        D = 0.14 + 0.5 * np.maximum(dw, ds * 0.7)
    return np.clip(out, 0, 1).astype(np.float32), np.clip(D, 0, 1).astype(np.float32)


# ---------------------------------------------------------------- 画一层

def paint(L, T, D, name, variant, scale, seed):
    A = np.ascontiguousarray(L.A, np.float32)
    inside = A > 0.5
    DO = ndi.distance_transform_edt(~inside).astype(np.float32)
    DI = ndi.distance_transform_edt(inside).astype(np.float32)
    D = np.maximum(D, 0.86 * (DI < 7 * scale)).astype(np.float32)       # 层的外轮廓永远用细笔收
    D = np.where(L.emit, 1.0, D).astype(np.float32)
    TH = stroke_field(L, seed)
    radii = [r * scale for r in (34, 17, 9, 5, 2.6)]
    prm = np.array([0.035, 0.12, 0.035, 0.11, 2.4 * scale, 26 * scale, 0.18, 0.30], np.float32)
    if variant == "keep":
        prm[1], prm[3] = 0.06, 0.05
    col, CA, SID = brush.paint_layer(T, A, DO, np.ascontiguousarray(L.pid), TH, D, np.ascontiguousarray(L.cls), CLS_TAB, radii, prm,
                                     seed=seed, log=log)
    # 笔痕：相邻两笔的交界处压一点明暗，像颜料有厚度；再加一点顺笔向的细颗粒
    e = np.roll(SID, (1, 1), (0, 1)) - np.roll(SID, (-1, -1), (0, 1))
    e = ndi.gaussian_filter(np.clip(e, -0.5, 0.5), 0.6)
    col = col * (1 + 0.075 * e[..., None])
    alpha = np.clip(CA, 0, 1)
    return np.clip(col, 0, 1), alpha, D, TH


# ---------------------------------------------------------------- 拼成一屏

def over(dst, col, a):
    return dst * (1 - a[..., None]) + col * a[..., None]


def load_backdrop(assets, W, H, shift):
    far = np.asarray(Image.open(os.path.join(assets, "far_clean.png")).convert("RGB").resize((1920, 1080), Image.LANCZOS), np.float32) / 255
    ext = np.concatenate([far[:, ::-1], far], axis=1)            # 左边接一张镜像，够这一屏取景
    x0 = 1920 - shift
    crop = ext[:, x0:x0 + 1920]
    if (W, H) != (1920, 1080):
        crop = np.asarray(Image.fromarray((crop * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS), np.float32) / 255
    return crop


def paste_rgba(dst, im, x, y, k=1.0):
    """把 PIL RGBA 图贴到 dst（float H,W,3）上，左上角 (x, y)。"""
    H, W = dst.shape[:2]
    a = np.asarray(im, np.float32) / 255
    h, w = a.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = a[y0 - y:y1 - y, x0 - x:x1 - x]
    al = s[..., 3:4] * k
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - al) + s[..., :3] * al


def compose(painted, layers, variant, meta, assets, scale, fogc, hero=True, rain=True, behind_only=False):
    H, W = painted["front"][0].shape[:2]
    sh = 580
    canvas = load_backdrop(assets, W, H, sh).copy()
    if variant == "stage":
        canvas = canvas + (fogc - canvas) * 0.16                 # 远山再退一步，雾更亮一点
        # 亮雾：寨门外、往塔去的那一片是全画最亮的地方（纯白仍只留给灯），眼睛顺着它出寨门
        gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
        glow = np.exp(-(((gx / W - 0.66) / 0.42) ** 2 + ((gy / H - 0.40) / 0.50) ** 2))
        canvas = canvas * (1 + 0.20 * glow[..., None])
    # 针塔：出了寨门才整个露出来。塔脚化在雾里
    tw = Image.open(os.path.join(assets, "tower.png")).convert("RGBA")
    tw = tw.resize((int(tw.width * scale), int(tw.height * scale)), Image.LANCZOS)
    ta = np.asarray(tw, np.float32) / 255
    fade = smooth(1.0, 0.62, np.linspace(0, 1, ta.shape[0]))[:, None]
    ta[..., 3] *= fade * (0.92 if variant == "stage" else 0.8)
    tw = Image.fromarray((ta * 255).astype(np.uint8), "RGBA")
    paste_rgba(canvas, tw, int(1548 * scale), int(356 * scale))
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    # 后排
    col, a = painted["back"][:2]
    canvas = over(canvas, col, a)
    if variant == "stage":
        # 后排和街面之间一条贴地的雨雾，右边崖下是整片谷雾
        feet = meta["feet_row"] * scale / H
        band = np.exp(-((yy - (feet - 0.075)) / 0.07) ** 2) * (0.30 + 0.20 * vnoise(H, W, 180 * scale, 5))
        valley = smooth(0.60, 0.74, xx) * smooth(feet - 0.30, feet - 0.02, yy) * 0.55
        m = np.clip(band + valley, 0, 0.8)[..., None]
        canvas = canvas * (1 - m) + fogc * m
    col, a = painted["front"][:2]
    canvas = over(canvas, col, a)
    # 灯晕：只在灯和亮窗周围，两圈，很克制（08 §7.3：不许泛光糊掉剪影）
    em = (layers["front"].emit & (layers["front"].A > 0.5)).astype(np.float32)
    if variant == "stage":
        em = em + (layers["back"].emit & (layers["back"].A > 0.5)) * 0.35
    g = ndi.gaussian_filter(em, 14 * scale) * 0.9 + ndi.gaussian_filter(em, 48 * scale) * 1.6
    g = np.clip(g, 0, 0.30 if variant == "stage" else 0.22)[..., None]
    canvas = canvas + g * np.array([1.0, 0.60, 0.26]) * (1 - canvas)
    if behind_only:
        return np.clip(canvas, 0, 1)
    if hero:
        hx, hy = hero_pos(meta, scale)
        hi = hero_sprite(assets, scale)
        if hi is not None:
            im, (ox, oy) = hi
            # 湿地上的倒影：压扁、往下淡出
            rf = im.transpose(Image.FLIP_TOP_BOTTOM).resize((im.width, int(im.height * 0.42)), Image.BILINEAR)
            ra = np.asarray(rf, np.float32) / 255
            ra[..., 3] *= np.linspace(0.34, 0.0, ra.shape[0])[:, None]
            paste_rgba(canvas, Image.fromarray((ra * 255).astype(np.uint8), "RGBA"), hx - ox, hy + int(2 * scale))
            paste_rgba(canvas, im, hx - ox, hy - oy)
    for name in ("over", "fg"):
        col, a = painted[name][:2]
        canvas = over(canvas, col, a)
    if rain:
        for fn, k, off in (("rain_far.png", 0.55, 0), ("rain_near.png", 0.5, 311)):
            p = os.path.join(assets, fn)
            if not os.path.exists(p):
                continue
            r = Image.open(p).convert("RGBA")
            r = r.resize((int(r.width * scale), int(r.height * scale)), Image.BILINEAR)
            ra = np.asarray(r, np.float32) / 255
            tiles = int(math.ceil(W / ra.shape[1])) + 1
            ra = np.roll(np.tile(ra, (1, tiles, 1)), off, axis=1)[:H, :W]
            al = ra[..., 3:4] * k
            canvas = canvas * (1 - al) + ra[..., :3] * al
    # 画布颗粒
    gr = (np.random.default_rng(3).random((H, W)).astype(np.float32) - 0.5)
    gr = ndi.gaussian_filter(gr, 0.7) * 0.035
    canvas = canvas * (1 + gr[..., None])
    return np.clip(canvas, 0, 1)


HERO_X = 32.55          # 样张里主角站的位置（村子坐标，米）
HERO_V = 0.40           # 主角剪影的明度


def path_contrast(behind, meta, scale):
    """08 §7.4：主角一路走过去，身后的画面比他亮几档。每隔 10 厘米取一个“主角大小”的框，看框里明度的中位数。"""
    V = value10(behind)
    feet = int(meta["feet_row"] * scale)
    top = feet - int(178 * scale)
    hw = int(26 * scale)
    out = []
    x = meta["x0"] + 0.6
    while x < meta["x0"] + meta["W"] / meta["ppm"] - 0.6:
        cx = int((x - meta["x0"]) * meta["ppm"] * scale)
        box = V[top:feet - int(6 * scale), max(0, cx - hw):cx + hw]
        out.append((round(x, 2), float(np.median(box)), float(np.percentile(box, 20))))
        x += 0.1
    arr = np.array(out)
    i = int(np.argmin(arr[:, 1]))
    return dict(主角明度=HERO_V, 身后中位明度_最暗处=round(float(arr[i, 1]), 2), 最暗处_米=float(arr[i, 0]),
                身后比主角亮不到两档的路段占比=round(float((arr[:, 1] - HERO_V < 2.0).mean() * 100), 1),
                身后中位明度_全程中位=round(float(np.median(arr[:, 1])), 2),
                逐米=[[float(a), round(float(b), 2)] for a, b, _ in out[::10]])


def hero_pos(meta, scale):
    return int((HERO_X - meta["x0"]) * meta["ppm"] * scale), int(meta["feet_row"] * scale)


def hero_sprite(assets, scale):
    p = os.path.join(assets, "hero", "walk.png")
    j = os.path.join(assets, "hero", "hero.json")
    if not (os.path.exists(p) and os.path.exists(j)):
        return None
    info = json.load(open(j, encoding="utf-8"))
    an = info["anims"]["walk"]
    fw, fh = an["frame_w"], an["frame_h"]
    sheet = Image.open(p).convert("RGBA")
    k = 3
    fr = sheet.crop(((k % an["cols"]) * fw, (k // an["cols"]) * fh, (k % an["cols"] + 1) * fw, (k // an["cols"] + 1) * fh))
    s = 180.0 / info["height_px"] * scale
    fr = fr.resize((max(1, int(round(fw * s))), max(1, int(round(fh * s)))), Image.LANCZOS)
    a = np.asarray(fr, np.float32) / 255
    a[..., :3] = np.array([0.050, 0.050, 0.058])          # 纯墨黑剪影（V≈0.4），不描边、不加光晕
    return Image.fromarray((a * 255).astype(np.uint8), "RGBA"), (int(round(an["origin"][0] * s)), int(round(an["origin"][1] * s)))


def measure(img):
    small = np.asarray(Image.fromarray((img * 255).astype(np.uint8)).resize((img.shape[1] // 4, img.shape[0] // 4), Image.BOX), np.float32) / 255
    V = value10(small)
    bands = [float(((V >= lo) & (V < hi)).mean() * 100) for lo, hi in ((0, 2), (2, 4), (4, 6), (6, 11))]
    mx, mn = small.max(-1), small.min(-1)
    S = (mx - mn) / np.maximum(mx, 1e-3)
    return dict(bands_0_2_4_6=[round(b, 1) for b in bands], sat_median_pct=round(float(np.median(S) * 100), 1),
                v_median=round(float(np.median(V)), 2), v_gt_8p8_pct=round(float((V > 8.8).mean() * 100), 2))


def main():
    src, variant, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    assets = sys.argv[sys.argv.index("--assets") + 1] if "--assets" in sys.argv else os.path.join(src, "..", "assets")
    os.makedirs(dst, exist_ok=True)
    meta = json.load(open(os.path.join(src, f"{variant}_meta.json"), encoding="utf-8"))
    t0 = time.time()
    layers = {n: read_layer(os.path.join(src, f"{variant}_{n}.exr"), meta) for n in LAYERS}
    H, W = layers["front"].A.shape
    scale = H / 1080.0
    far = load_backdrop(assets, W, H, 580)
    fogc = fog_color(far).astype(np.float32)
    log(f"读入 {W}x{H}，雾色 {np.round(fogc, 3)}，V={value10(fogc[None, None])[0, 0]:.2f}（{time.time() - t0:.1f}s）")
    painted, raw = {}, {}
    for i, n in enumerate(LAYERS):
        L = layers[n]
        if variant == "keep":
            T, D = target_keep(L, n, fogc, meta)
        else:
            T, D = target_stage(L, n, fogc, meta)
        raw[n] = (T, np.clip(L.A, 0, 1))
        if "--no-paint" in sys.argv:
            painted[n] = raw[n]
            continue
        log(f"画 {n} …")
        t1 = time.time()
        col, a, D2, TH = paint(L, T, D, n, variant, scale, seed=7 + i)
        painted[n] = (col, a)
        log(f"  {n} 画完 {time.time() - t1:.1f}s")
        rgba = (np.dstack([col, a]) * 255).astype(np.uint8)
        Image.fromarray(rgba, "RGBA").save(os.path.join(dst, f"{variant}_层_{n}.png"))
    final = compose(painted, layers, variant, meta, assets, scale, fogc)
    Image.fromarray((final * 255).astype(np.uint8)).save(os.path.join(dst, f"{variant}_一屏.png"))
    unp = compose(raw, layers, variant, meta, assets, scale, fogc)
    Image.fromarray((unp * 255).astype(np.uint8)).save(os.path.join(dst, f"{variant}_一屏_没上笔触的底.png"))
    nohero = compose(painted, layers, variant, meta, assets, scale, fogc, hero=False, rain=False)
    behind = compose(painted, layers, variant, meta, assets, scale, fogc, hero=False, rain=False, behind_only=True)
    m = dict(variant=variant, 全屏=measure(final), 不含主角和雨=measure(nohero), 主角可读=path_contrast(behind, meta, scale))
    Image.fromarray((nohero * 255).astype(np.uint8)).save(os.path.join(dst, f"{variant}_一屏_不含主角和雨.png"))
    json.dump(m, open(os.path.join(dst, f"{variant}_量数.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(json.dumps(m, ensure_ascii=False))
    log(f"总共 {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
