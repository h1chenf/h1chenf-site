"""strips.py 渲染出的分层 EXR → 透明底像素 PNG（雾、分色），给 Godot 当视差层。

  python strips_px.py <EXR 目录> <输出目录>

远景层（far_*.exr）直接用 pixelize.atmosphere：和开局雨巷那张图同一套天、距离雾、谷雾、塔腰云。
活动层 / 后排（alley_* / road_*）只做距离雾和崖下的脚雾，不动近处的颜色。
雨不烘进图里（游戏里另下）。每层单独分色，暖光和塔顶火不参与分色。
"""
import os
import sys

import numpy as np
import OpenEXR
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixelize as PZ  # noqa: E402

FOG = np.array([0.510, 0.535, 0.596])
PPM = 640 / 18.8                   # 约 34 px/m
SECT_X0 = {"village": -2.0}        # 长图左边在场景里的 X（米），同 strips.SECTIONS
# 村子三级街面（同 village.py 的 Z_A/Z_B/Z_C 和两段石阶）
VILLAGE_TIERS = ((-2.0, 1.65, 0.0, 0.0), (1.65, 4.0, 0.0, 1.35), (4.0, 28.15, 1.35, 1.35), (28.15, 29.6, 1.35, 2.35), (29.6, 40.0, 2.35, 2.35))


def load(path):
    f = OpenEXR.File(path, separate_channels=True)
    ch = {}
    for p in f.parts:
        for k, v in p.channels.items():
            ch[k.split(".", 1)[1]] = np.asarray(v.pixels, dtype=np.float32)
    rgb = np.stack([ch["Combined.R"], ch["Combined.G"], ch["Combined.B"]], -1)
    return rgb, ch["Combined.A"], ch["Depth.Z"]


def quantize(base, alpha, colors):
    """分色（不抖动）；高饱和暖色和极亮像素保留原色。
    色板只从“不透明、且不保留原色”的像素里取：不然灯光多的图层里，色板全被暖色占了，
    浅灰的石面会被就近并到土黄上去。"""
    b = base.astype(np.float32) / 255
    mx, mn = b.max(-1), b.min(-1)
    keep = ((mx - mn) / np.maximum(mx, 1e-3) > 0.3) & (mx > 0.45) | (mx > 0.93)
    q = base.copy()
    sel = (alpha > 0) & ~keep
    if sel.any():
        px = base[sel][None, :, :]
        q[sel] = np.asarray(Image.fromarray(px).quantize(colors=colors, method=Image.Quantize.MEDIANCUT,
                                                         dither=Image.Dither.NONE).convert("RGB"))[0]
    return np.dstack([q, (alpha * 255).astype(np.uint8)])


def far_layer(path):
    rgb, a, depth = load(path)
    alpha = a > 0.5
    rgb = np.where(alpha[..., None], rgb / np.maximum(a[..., None], 1e-4), 0)
    depth = np.where(alpha, depth, 1e10)
    out, tower, _ = PZ.atmosphere(rgb, depth)
    base = (np.clip(out, 0, 1) * 255).astype(np.uint8)
    base[~alpha] = (133, 140, 149)
    return quantize(base, alpha, 12 if tower.any() else 24)


def near_layer(path, ground_row, mist=True, haze=None, glow=0.0, calm=None, pocket=None):
    rgb, a, depth = load(path)
    alpha = a > 0.5
    rgb = np.where(alpha[..., None], rgb / np.maximum(a[..., None], 1e-4), 0)
    H, W = depth.shape
    D = np.where(alpha, depth, PZ.CAM_DIST)
    fog = np.clip(0.11 * np.log(np.maximum(D, PZ.CAM_DIST) / PZ.CAM_DIST) + 0.02, 0, 0.8)
    fog[D < 64] = 0
    if haze:        # 雨雾：坡上一排比一排灰（haze = 起始距离, 过渡米数, 最浓）
        fog = np.maximum(fog, np.where(alpha, np.clip((D - haze[0]) / haze[1], 0, 1) * haze[2], 0))
    lin = rgb * (1 - fog[..., None]) + PZ.to_lin(FOG) * fog[..., None]
    out = PZ.to_srgb(lin)
    if mist:
        # 崖下那几栋的脚泡在雾里：从地面线往下 38 行渐浓（只管 75 米以外的）
        rr = np.broadcast_to(np.arange(H, dtype=np.float32)[:, None], (H, W))
        t = np.clip((rr - (ground_row - 38)) / 38, 0, 1)
        t = t * t * (3 - 2 * t)
        vn = 0.75 + 0.5 * PZ.vnoise(H, W, 60, 11)
        m = np.where(D > 72, np.clip(t * 0.55 * vn, 0, 0.8), 0)[..., None]
        out = out * (1 - m) + (FOG + 0.03) * m
    if calm:
        # 干净活动区（08 §2.3）：比铺面门口更靠里的东西（铺子里的货架、后墙、院坝里的杂物）往里越远越“糊成大块”：
        # 向自己的局部平均靠拢，保留冷暖和大明暗，去掉碎纹；分色以后是平涂的色块，不是虚焦
        pm = (np.clip(np.dstack([out * alpha[..., None], alpha.astype(np.float32)]), 0, 1) * 255).astype(np.uint8)
        bl = np.asarray(Image.fromarray(pm, "RGBA").filter(ImageFilter.GaussianBlur(calm[2])), np.float32) / 255
        mean = bl[..., :3] / np.maximum(bl[..., 3:4], 1e-3)
        k = (np.clip((D - calm[0]) / calm[1], 0, 1) * calm[3])[..., None]
        out = out * (1 - k) + mean * k
    if pocket:
        # 干净活动区（08 §2.3）：脚底线往上 96px、主角身后的那一带，明度向局部平均收拢（只压明度反差，冷暖和饱和度不动），
        # 柱子、货架、铺面的明暗不再把这一带切碎；灯和亮窗不动。pocket = (台地分段 [(x0, x1, z0, z1) 米], 保留的反差比例)
        segs, keepc = pocket
        gx = np.arange(W, dtype=np.float32) / PPM + SECT_X0["village"]
        gz = np.zeros(W, np.float32)
        for (xa, xb, za, zb) in segs:
            t = np.clip((gx - xa) / max(xb - xa, 1e-3), 0, 1)
            gz = np.where((gx >= xa) & (gx <= xb), za + (zb - za) * t, gz)
        feet = ground_row - gz * PPM * 0.9945
        rr = np.arange(H, dtype=np.float32)[:, None]
        wgt = np.clip((rr - (feet[None, :] - 110)) / 14, 0, 1) * (rr <= feet[None, :] + 2)
        V = out.max(-1)
        lampish = (out[..., 0] > 0.8) & (out[..., 0] - out[..., 2] > 0.3)
        m8 = (np.clip(np.dstack([V * alpha, alpha.astype(np.float32)]), 0, 1) * 255).astype(np.uint8)
        blv = np.asarray(Image.fromarray(m8, "LA").filter(ImageFilter.GaussianBlur(9)), np.float32) / 255
        Vm = blv[..., 0] / np.maximum(blv[..., 1], 1e-3)
        k = wgt * (D > 61.15) * alpha * ~lampish * (1 - keepc)
        Vn = V + (Vm - V) * k
        out = out * (Vn / np.maximum(V, 1e-3))[..., None]
    if glow:
        # 灯晕：亮着的灯和窗周围一圈暖光，照在后面的木头和墙上（分色以后是两三级台阶，不是糊的泛光）
        lit = (alpha & (out[..., 0] > 0.8) & (out[..., 0] - out[..., 2] > 0.3)).astype(np.uint8) * 255
        q = Image.fromarray(lit).resize((W // 4, H // 4), Image.BILINEAR)
        g = np.zeros((H, W), np.float32)
        for rad, k in ((2.0, 0.55), (5.0, 0.45)):
            g += k * np.asarray(q.filter(ImageFilter.GaussianBlur(rad)).resize((W, H), Image.BILINEAR), np.float32) / 255
        g = np.clip(g * glow, 0, 0.22)[..., None]
        out = out + g * np.array([1.0, 0.58, 0.22]) * (1 - out)
    base = (np.clip(out, 0, 1) * 255).astype(np.uint8)
    base[~alpha] = (60, 62, 66)
    return quantize(base, alpha, 64)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    # 天：一张不动的底图（atmosphere 对“全是天”的画面的输出）
    sky, _, _ = PZ.atmosphere(np.zeros((360, 640, 3), np.float32), np.full((360, 640), 1e10, np.float32))
    Image.fromarray((np.clip(sky, 0, 1) * 255).astype(np.uint8)).quantize(colors=10, dither=Image.Dither.NONE).convert("RGB").save(
        os.path.join(dst, "sky.png"))
    # 主角脚底所在行（含上方多渲染的行）；hill 是空寨坡后排，按崖脚（低 110px）算
    ground = {"alley": 60 + 303, "road": 303, "village": 100 + 303, "descent": 303, "hill": 60 + 303 + 110}
    for f in sorted(os.listdir(src)):
        if not f.endswith(".exr"):
            continue
        name = f[:-4]
        sect, grp = name.split("_", 1)
        if sect == "far":
            img = far_layer(os.path.join(src, f))
        else:
            img = near_layer(os.path.join(src, f), ground[sect], mist=(grp == "back" and sect != "village"),
                             haze=(62.5, 9.0, 0.86) if name == "village_back" else ((66.0, 16.0, 0.7) if name == "hill_back" else None),
                             glow=2.2 if grp in ("front", "over") else 0.0,
                             pocket=(VILLAGE_TIERS, 0.42) if name == "village_front" else None)
            if name == "village_fg":      # 前景压边：整体压暗（08 §2.1 前景 0.5–1.5 附近）
                img[..., :3] = (img[..., :3].astype(np.float32) * 0.42).astype(np.uint8)
        Image.fromarray(img, "RGBA").save(os.path.join(dst, name + ".png"))
        print(name, img.shape[1], "x", img.shape[0], int((img[..., 3] > 0).sum()), "px")


if __name__ == "__main__":
    main()
