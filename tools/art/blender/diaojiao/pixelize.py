"""3D 渲染 → 640×360 像素画面（雾、天、云、雨、分色）

  python pixelize.py alley.exr out_dir/

输入是 scene.py 出的多层 EXR（Combined / Depth / Position，像素原生 640×360、无抗锯齿）。
做的事都在“镜头空间”里，对应 Godot 里视差层 + 屏幕后处理能做到的：
  1. 天空：冷灰渐变 + 大块低频云（docs/08：远景托底 V 3.5–6.0）
  2. 距离雾：按深度分层，远山一层比一层淡（Bierstadt 式空气透视）
  3. 谷雾：远村台地之间横向雾带
  4. 烛塔：雾里留住白（V 7–8.2），云横穿塔腰；塔顶火保持全图最亮
  5. 雨：远近两层 1px 雨丝 + 路面溅点（避开主角周围的干净活动区）
  6. 分色：中位切分到有限色数，不抖动（抖动只该出现在雾和光边）
"""
import os
import sys

import numpy as np
import OpenEXR
from PIL import Image

CAM_DIST = 60.0


def load(path):
    f = OpenEXR.File(path, separate_channels=True)
    out = {}
    for p in f.parts:
        for k, v in p.channels.items():
            out[k.split(".", 1)[1]] = np.asarray(v.pixels, dtype=np.float32)
    rgb = np.stack([out["Combined.R"], out["Combined.G"], out["Combined.B"]], -1)
    pos = np.stack([out["Position.X"], out["Position.Y"], out["Position.Z"]], -1)
    return rgb, out["Depth.Z"], pos


def to_srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(a, 1 / 2.4) - 0.055)


def to_lin(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def vnoise(h, w, scale, seed, octaves=3):
    """简单值噪声（低频云、雾带用）。"""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gh, gw = max(2, int(h / scale) + 2), max(2, int(w / scale) + 2)
        g = rng.random((gh, gw)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w + int(scale), h + int(scale)), Image.BICUBIC)
        out += amp * np.asarray(im, np.float32)[:h, :w] / 255
        tot += amp
        amp *= 0.5
        scale /= 2
    return out / tot


def atmosphere(rgb, depth):
    """天、距离雾、谷雾、云、烛塔提亮。任意分辨率（行号按 360 行设计，自动缩放）。
    返回 (sRGB 浮点图, 塔遮罩)。"""
    H, W = depth.shape
    k = H / 360.0
    rows = np.arange(H, dtype=np.float32)[:, None] / H
    sky = depth > 1e6

    # ---- 1. 天空（sRGB 里设计，再转线性合成）
    top = np.array([0.355, 0.375, 0.428])
    hor = np.array([0.553, 0.575, 0.632])
    grad = top + (hor - top) * np.clip(rows / 0.7, 0, 1)[..., None]
    clouds = vnoise(H, W, 90 * k, 3)
    streak = vnoise(H, W // 4, 30 * k, 5)            # 横向拉长的云
    streak = np.asarray(Image.fromarray((streak * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    cl = np.clip((clouds * 0.6 + streak * 0.4 - 0.45) * 2.2, 0, 1)
    sky_srgb = grad * (1 - 0.10 * cl[..., None]) + 0.05 * (1 - cl[..., None]) * (rows < 0.5)[..., None]
    fog_srgb = np.array([0.505, 0.532, 0.600])
    fog_lin = to_lin(fog_srgb)

    # ---- 2. 距离雾（对数分层）
    D = np.where(sky, 1e9, depth)
    fog = np.clip(0.11 * np.log(np.maximum(D, CAM_DIST) / CAM_DIST) + 0.02, 0, 0.8)
    fog[D < 64] = 0                                       # 活动层与前景不加雾
    tower = (D > 6500) & ~sky
    fog[tower] = 0.34
    lin = rgb * (1 - fog[..., None]) + fog_lin * fog[..., None]
    out = to_srgb(lin)
    out[sky] = sky_srgb[sky]
    # 烛塔：唯一允许突破远景上限的大体量地标（V 7.0–8.2）
    thread = tower & (rgb.max(-1) < 0.03)                 # 断线保持黑（只被雾冲淡一点）
    out[tower] = np.clip(out[tower] * 1.5 + 0.06, 0, 0.88)
    out[thread] = to_srgb(fog_lin * 0.28)
    # 塔顶静火：全图最亮的一点，不受雾影响（peak_flame，V≈9.8）
    flame = tower & (rgb.max(-1) > 1.5)
    out[flame] = (1.0, 0.96, 0.86)

    # ---- 3. 谷雾：远村台地之间的横向雾带（只盖在活动层后面）
    band_noise = vnoise(H, W, 60 * k, 11)
    mist = np.zeros((H, W), np.float32)
    for r0, wdt, a in ((216, 5, 0.4), (202, 5, 0.35), (190, 5, 0.3)):
        mist += a * np.exp(-((np.arange(H)[:, None] / k - r0) / wdt) ** 2)
    mist = np.clip(mist * (0.55 + 0.6 * band_noise), 0, 0.9)
    behind = (D > 950) & ~tower
    m = np.where(behind, mist, 0)
    # V 形河谷：每一面坡越往谷底雾越厚，坡顶从雾里露出来（按坡所在的距离段分别算）
    rr = np.broadcast_to(np.arange(H, dtype=np.float32)[:, None] / k, (H, W))
    def ramp(a, b):
        t = np.clip((rr - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)
    vn = 0.75 + 0.5 * band_noise
    for d0, d1, a, b, amt in ((300, 500, 246, 296, 0.85), (500, 760, 240, 284, 0.85), (760, 950, 224, 244, 0.7)):
        m = np.where((D > d0) & (D <= d1), np.clip(ramp(a, b) * amt * vn, 0, 0.92), m)
    m = np.where((D > 75) & (D <= 300), np.clip(ramp(262, 300) * 0.55 * vn, 0, 0.8), m)   # 崖下那几栋的脚也泡在雾里
    m = m[..., None]
    out = out * (1 - m) + (fog_srgb + 0.03) * m

    # ---- 4. 云横穿塔腰（只盖远景：塔和远山）
    waist = np.exp(-((np.arange(H)[:, None] / k - 138) / 8) ** 2) * (0.5 + 0.7 * vnoise(H, W, 40 * k, 21))
    waist2 = np.exp(-((np.arange(H)[:, None] / k - 178) / 6) ** 2) * (0.4 + 0.6 * vnoise(H, W, 30 * k, 22))
    cw = np.clip(waist * 0.8 + waist2 * 0.6, 0, 0.85)
    cw = np.where(D > 3000, cw, 0)[..., None]
    out = out * (1 - cw) + (fog_srgb + 0.04) * cw

    return np.clip(out, 0, 1), tower, D


def main():
    exr, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    rgb, depth, pos = load(exr)
    H, W = depth.shape
    out, tower, D = atmosphere(rgb, depth)
    out = np.clip(out, 0, 1)
    base = (out * 255).astype(np.uint8)

    # ---- 6. 分色（先分色再下雨：雨是独立的一层 VFX）
    q = Image.fromarray(base).quantize(colors=56, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    px = np.asarray(q.convert("RGB")).copy()
    # 火与灯（高饱和暖色、塔顶火）不参与分色，保住极亮配额里的颜色
    b = base.astype(np.float32) / 255
    mx, mn = b.max(-1), b.min(-1)
    keep = ((mx - mn) / np.maximum(mx, 1e-3) > 0.3) & (mx > 0.45) | (mx > 0.93)
    px[keep] = base[keep]
    # 烛塔单独分色（它只占很少像素，和全图一起分会被并成一个平色，丢掉影痕和受光面）
    tb = base.copy()
    tb[~tower] = (128, 128, 128)
    tq = np.asarray(Image.fromarray(tb).quantize(colors=10, method=Image.Quantize.MEDIANCUT,
                                                 dither=Image.Dither.NONE).convert("RGB"))
    px[tower & ~keep] = tq[tower & ~keep]

    # ---- 5. 雨：两层 1px 雨丝（略斜），活动带里稀一些
    rng = np.random.default_rng(42)
    rain = px.astype(np.float32)
    for n, (lo, hi), alpha, col in ((520, (4, 8), 0.11, 0.80), (110, (10, 16), 0.18, 0.86)):
        for _ in range(n):
            x0, y0 = rng.integers(0, W), rng.integers(-20, H)
            L = rng.integers(lo, hi)
            if 200 < y0 < 300 and rng.random() < 0.6:     # 活动带留干净
                continue
            for t in range(L):
                y, x = y0 + t, x0 - t // 6
                if 0 <= y < H and 0 <= x < W:
                    rain[y, x] = rain[y, x] * (1 - alpha) + 255 * col * alpha
    # 路面溅点：活动层顶边
    for _ in range(70):
        x = rng.integers(0, W)
        col_d = depth[:, x]
        ys = np.where((col_d < 64) & (pos[:, x, 2] > -0.05) & (pos[:, x, 2] < 0.05))[0]
        if len(ys):
            y = ys.min()
            rain[y, x] = rain[y, x] * 0.5 + 255 * 0.85 * 0.5
            if x + 1 < W and rng.random() < 0.5:
                rain[y - 1, x + 1] = rain[y - 1, x + 1] * 0.6 + 255 * 0.8 * 0.4
    final = np.clip(rain, 0, 255).astype(np.uint8)

    Image.fromarray(final).save(os.path.join(out_dir, "native_640x360.png"))
    Image.fromarray(final).resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(out_dir, "x3.png"))
    Image.fromarray(base).resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(out_dir, "x3_no_rain.png"))
    # 去灯检查 / 眯眼测试用的小图
    Image.fromarray(final).resize((160, 90), Image.BOX).resize((640, 360), Image.NEAREST).save(
        os.path.join(out_dir, "squint_160x90.png"))
    v = np.asarray(Image.fromarray(final).convert("L"), np.float32) / 25.5
    print("明度 V(0-10): 中位 %.1f  P5 %.1f  P95 %.1f  >8.8 占比 %.2f%%" % (
        np.median(v), np.percentile(v, 5), np.percentile(v, 95), 100 * (v > 8.8).mean()))


if __name__ == "__main__":
    main()
