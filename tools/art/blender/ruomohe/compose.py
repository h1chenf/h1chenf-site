"""《烛城》濡墨鹤场景 · 2D 合成：远景（喀斯特峰林 + 雾 + 针塔）、近景渲染层、角色精灵、雨

用法：python3 compose.py 渲染目录/ 输出目录/ [主角精灵目录]
渲染目录里要有 scene.py 出的 mid.png / fg.png / tower.png / crane4x.png / layout.json。
远景按开场（GPT 版）的做法用 2D 画；近景是 Blender 渲染图，只做缓的调色，不分色、不抖动。
"""
import json
import os
import sys

import numpy as np
from PIL import Image

W, H = 640, 360
FOG = np.array([0.545, 0.590, 0.645])


def vnoise(h, w, scale, seed, octaves=3):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(2, int(scale / (2 ** o)))
        g = rng.random((h // s + 3, w // s + 3)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize(((w // s + 3) * s, (h // s + 3) * s), Image.BICUBIC)
        out += amp * np.asarray(im, np.float32)[:h, :w] / 255
        tot += amp
        amp *= 0.5
    return out / tot


def n1(x, seed, scale):
    """一维噪声（给山脊线用）。"""
    rng = np.random.default_rng(seed)
    g = rng.random(int(W / scale) + 4)
    u = x / scale
    i = np.floor(u).astype(int)
    f = u - i
    f = f * f * (3 - 2 * f)
    return g[i] * (1 - f) + g[i + 1] * f


def karst(img, peaks, base_row, color, seed, trees=0.0, mist=0.55, base_h=5, mist_row=None):
    """一层喀斯特山影。peaks: [(中心x, 半宽, 高px, 形状指数, 偏斜)]；塔形（p≈3，壁陡顶圆）或笋形（p≈1.4）。
    脊线上长着树（trees = 树尖的锯齿高度 px）；山脚化进雾里。"""
    xs = np.arange(W, dtype=np.float32)
    h = base_h * (0.5 + n1(xs, seed, 60.0))
    prng = np.random.default_rng(seed)
    allp = []
    for (pc, pw, ph, p, skew) in peaks:
        allp.append((pc, pw, ph, p, skew))
        if ph > 50:                                            # 大峰旁边带一两座矮肩峰（峰丛不是一根根孤零零的柱子）
            for sgn in prng.permutation([-1, 1])[: prng.integers(1, 3)]:
                allp.append((pc + sgn * pw * prng.uniform(0.9, 1.3), pw * prng.uniform(0.5, 0.75), ph * prng.uniform(0.45, 0.72),
                             prng.uniform(1.6, 3.0), prng.uniform(-0.3, 0.3)))
    for (pc, pw, ph, p, skew) in allp:
        wr = pw * np.where(xs > pc, 1 + skew, 1 - skew)
        u = np.abs(xs - pc) / wr
        wob = 1 + 0.16 * (n1(xs, seed + int(pc), 9.0) - 0.5) + 0.10 * (n1(xs, seed + int(pc) + 1, 3.0) - 0.5)
        v = ph * (1 - np.minimum(u, 1) ** p) * wob
        sh = (u > 0.5) & (u < 0.66) & (p > 2)                 # 肩台
        v = np.where(sh, np.maximum(v * 0.0 + ph * (1 - 0.5 ** p) * 0.96 - (u - 0.5) * ph * 0.3, 0), v)
        h = np.maximum(h, np.where(u < 1, v + base_h * 0.4, 0))
    if trees:
        t = (n1(xs, seed + 50, 1.6) - 0.35) * trees * 2
        spike = np.where(n1(xs, seed + 51, 1.1) > 0.72, trees * 0.9, 0)
        h = h + np.maximum(t, 0) + spike
    top = base_row - h
    rows = np.arange(H, dtype=np.float32)[:, None]
    inside = rows >= top[None, :]
    # 山体里的明暗：崖壁的竖向条痕（很淡）+ 顶上略亮；越往山脚越化进雾
    streak = vnoise(H, W // 3, 10, seed + 7, 2)
    streak = np.asarray(Image.fromarray((streak * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    depth_in = np.clip((rows - top[None, :]) / np.maximum(h[None, :], 1), 0, 1)
    col = np.array(color)[None, None, :] * (0.94 + 0.12 * streak[..., None]) * (1.04 - 0.06 * np.clip((rows - top[None, :]) / 6, 0, 1)[..., None])
    mr = base_row if mist_row is None else mist_row
    m = np.clip(mist * (depth_in ** 2.4) * 1.2 + np.clip((rows - (mr - 16)) / 16, 0, 1) * 0.5, 0, 0.96)
    m = m * (0.8 + 0.4 * vnoise(H, W, 50, seed + 9))
    m = np.clip(m, 0, 0.97)[..., None]
    col = col * (1 - m) + FOG * m
    img[inside] = col[inside]
    return top


def crane_sprite(path4x):
    """2560×1440 的抗锯齿渲染 → 640×360 硬边像素：覆盖率过阈值的像素才算，细腿细喙保持 1px 连续；
    明度收成四档墨色（暗 / 灰 / 亮面 + 湿光），不要渐变。"""
    im = np.asarray(Image.open(path4x).convert("RGBA"), np.float32) / 255
    a = im[..., 3].reshape(H, 4, W, 4).mean((1, 3))
    rgb = (im[..., :3] * im[..., 3:]).reshape(H, 4, W, 4, 3).mean((1, 3)) / np.maximum(a[..., None], 1e-4)
    on = a > 0.20
    lum = rgb.mean(-1)
    levels = np.array([[0.040, 0.044, 0.055], [0.066, 0.072, 0.088], [0.105, 0.113, 0.135], [0.27, 0.29, 0.33]])
    idx = np.digitize(lum, [0.10, 0.15, 0.26])
    out = np.zeros((H, W, 4), np.float32)
    out[..., :3] = levels[idx]
    out[..., 3] = on
    return out


def over(dst, src):
    a = src[..., 3:4]
    dst[...] = dst * (1 - a) + src[..., :3] * a


def load(path):
    return np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255


def main():
    src, out = sys.argv[1], sys.argv[2]
    hero_dir = sys.argv[3] if len(sys.argv) > 3 else None
    os.makedirs(out, exist_ok=True)
    L = json.load(open(os.path.join(src, "layout.json")))
    rows = np.arange(H, dtype=np.float32)[:, None]

    # ---- 1. 天和雨雾（核心托底层，V 4.2 → 6.0，冷灰）
    top, hor = np.array([0.27, 0.305, 0.36]), FOG + 0.01
    t = np.clip(rows / 250, 0, 1) ** 0.85
    img = (top + (hor - top) * t[..., None]) * np.ones((H, W, 1), np.float32)
    cl = vnoise(H, W // 4, 26, 5)
    cl = np.asarray(Image.fromarray((cl * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    cl2 = vnoise(H, W, 70, 6)
    img *= (0.86 + 0.20 * cl[..., None] + 0.10 * cl2[..., None]) * (1 - 0.0 * t[..., None])

    # ---- 2. 远山：峰林（远、疏、孤峰）→ 峰丛（近、连座）。概念图洞口里那几座的位置照搬，洞口外面往两边接着长
    karst(img, [(60, 22, 128, 3.2, 0.1), (150, 13, 96, 3.4, -0.2), (252, 9, 64, 3.0, 0.2), (305, 8, 74, 1.5, 0.0),
                (398, 10, 58, 3.2, -0.1), (520, 17, 118, 3.4, 0.2), (604, 19, 92, 3.0, -0.2)], 266, (0.43, 0.475, 0.535), 11, trees=0.9, mist=0.7)
    karst(img, [(217, 13, 58, 3.0, 0.15), (243, 8, 38, 1.5, 0.0), (289, 17, 48, 3.2, -0.15), (401, 9, 35, 3.0, 0.1),
                (100, 22, 158, 3.4, 0.2), (28, 24, 112, 3.0, -0.1), (566, 22, 146, 3.2, -0.2)], 274, (0.345, 0.39, 0.45), 23, trees=1.4, mist=0.6)
    # 针塔：在第二层山后（塔根沉在雾和峰林后面），唯一允许突破远景明度上限的地标
    tw = load(os.path.join(src, "tower.png"))
    ta = tw[..., 3] > 0.5
    flame = ta & (tw[..., :3].min(-1) > 0.90)
    trgb = np.clip(tw[..., :3] * 1.6 + 0.42, 0, 0.86)
    dark = ta & (tw[..., :3].max(-1) < 0.2)                    # 风廊小洞、影痕重的地方
    trgb[dark] = tw[..., :3][dark] * 1.2 + 0.40
    fogt = np.clip((rows - 232) / 40, 0, 1) ** 1.5 * 0.85        # 越往塔根越化进雾
    trgb = trgb * (1 - fogt[..., None]) + FOG * fogt[..., None]
    trgb[flame] = (1.0, 0.96, 0.86)
    tx, tb, tt = L["tower"]
    Ht = tb - tt
    def tp(tn):                                                 # 塔中心线（和 needle_tower 的 lean 一致）
        return tx + (0.085 * tn + 0.035 * tn * tn) * Ht, tb - tn * Ht
    # 线：把塔和山缝在一起。绷紧的线是一根极细的亮线（淡）
    def line(p, q, col, alpha):
        n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1]))) + 1
        for i in range(n + 1):
            x = int(round(p[0] + (q[0] - p[0]) * i / n)); y = int(round(p[1] + (q[1] - p[1]) * i / n))
            if 0 <= x < W and 0 <= y < H:
                img[y, x] = img[y, x] * (1 - alpha) + np.array(col) * alpha
    for tn, peak in ((0.80, (289, 228)), (0.80, (435, 196)), (0.62, (217, 219))):
        line(tp(tn), peak, (0.80, 0.82, 0.84), 0.16)
    # 塔身周围一圈很淡的亮（雨雾里白石反的天光），让它从雾里站出来
    halo = np.asarray(Image.fromarray((ta * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR).resize((W, H), Image.BICUBIC), np.float32) / 255
    halo = np.clip(halo * 2.2, 0, 1)[..., None] * 0.22 * (1 - fogt[..., None])
    img = img * (1 - halo) + np.array([0.80, 0.83, 0.86]) * halo
    img[ta] = trgb[ta]
    # 云横穿塔腰
    waist = np.exp(-((rows - (tb - 0.42 * Ht)) / 4.5) ** 2) * (0.35 + 0.8 * vnoise(H, W, 36, 31))
    waist = np.clip(waist * 0.6, 0, 0.6)[..., None]
    img = img * (1 - waist) + (FOG + 0.03) * waist
    karst(img, [(435, 22, 90, 3.3, 0.1), (472, 17, 66, 3.0, 0.25), (160, 26, 176, 3.4, -0.15), (333, 10, 17, 2.4, 0.0),
                (602, 30, 196, 3.2, 0.1), (372, 7, 12, 2.0, 0.0), (10, 30, 150, 3.0, 0.2)], 282, (0.255, 0.295, 0.35), 37, trees=2.0, mist=0.5)
    karst(img, [(40, 34, 40, 2.2, 0.2), (618, 30, 52, 2.4, -0.2), (505, 16, 22, 2.0, 0.0), (250, 30, 9, 2.0, 0.0), (350, 40, 8, 2.0, 0.1)],
          292, (0.19, 0.235, 0.265), 41, trees=2.8, mist=0.3, base_h=4)
    # 谷雾：贴着石台后沿的一带亮雾（概念图里地平线那一条最亮）
    vm = np.clip(np.exp(-((rows - 287) / 6.0) ** 2) * (0.45 + 0.5 * vnoise(H, W, 44, 61)), 0, 0.8)[..., None]
    img = img * (1 - vm) + (FOG + 0.04) * vm
    far = img.copy()

    # ---- 3. 近景渲染层（只做缓的调色：整体往蓝灰收一点、暗部抬一点，不动渲染出来的明暗层次）
    def grade(layer, gain=1.0, lift=0.0):
        rgb = layer[..., :3]
        rgb = np.clip(rgb * gain + lift, 0, 1)
        g = rgb.mean(-1, keepdims=True)
        rgb = g + (rgb - g) * 0.85
        rgb = rgb * np.array([0.93, 1.0, 1.09])
        return np.concatenate([np.clip(rgb, 0, 1), layer[..., 3:]], -1)

    mid = grade(load(os.path.join(src, "mid.png")), 0.74, 0.012)
    fg = grade(load(os.path.join(src, "fg.png")), 0.62, 0.022)
    mid[..., 3] = (mid[..., 3] > 0.5)
    fg[..., 3] = (fg[..., 3] > 0.5)
    fb, ff = L["floor_back"][1], L["floor_front"][1]
    # 后排的墙和柱子带一点空气（离得越靠后的越淡）：只在地面以上、按高度加一层很薄的雾
    haze = np.clip((fb - rows) / 200, 0, 1) * 0.08 + 0.03
    haze = np.where(rows < fb - 2, haze, 0)[..., None]
    mid_rgb = mid[..., :3] * (1 - haze) + FOG * haze
    img = img * (1 - mid[..., 3:]) + mid_rgb * mid[..., 3:]
    # 湿石台：把远景的亮雾再映一点在水面上（渲染里已经有天光反射，这里补远山和塔的倒影，竖向拉长、很淡）
    floor = (rows >= fb + 1) & (rows <= ff) & (mid[..., 3] > 0.5)
    refl = far[::-1][H - int(2 * fb) - 1:][:H] if False else None
    mirror = np.zeros_like(far)
    for r in range(int(fb) + 1, int(ff) + 1):
        srcr = int(fb - (r - fb) * 4.0)
        if 0 <= srcr < H:
            mirror[r] = far[srcr]
    wet = vnoise(H * 4, W, 28, 71, 2)[::4][:H]                  # 横向拉长的水面
    k = (np.clip((wet - 0.40) * 3.5, 0, 1) * 0.50)[..., None] * floor[..., None]
    img = img * (1 - k) + mirror * k

    # 石台前沿以下（挡土墙）压暗，不抢戏；前沿长一排草（前景，硬边）
    below = np.clip((rows - (ff + 2)) / 10, 0, 1)[..., None] * (mid[..., 3:] > 0.5)
    img = img * (1 - 0.5 * below)
    grng = np.random.default_rng(9)
    for x in range(0, W):
        if grng.random() < 0.22:
            gh = int(grng.integers(2, 7) * (1.6 if grng.random() < 0.15 else 1.0))
            y0 = int(ff) + int(grng.integers(6, 30))
            lean = grng.integers(-1, 2)
            for i in range(gh):
                xx, yy2 = x + (lean * i) // 3, y0 - i
                if 0 <= xx < W and yy2 < H:
                    img[yy2, xx] = np.array([0.060, 0.090, 0.066]) * (1.0 + 0.5 * i / gh)

    # ---- 4. 角色：主角精灵（现成的 60px 待机帧）、濡墨鹤（从 4 倍渲染缩成硬边像素）
    cs = crane_sprite(os.path.join(src, "crane4x.png"))
    Image.fromarray((np.clip(cs, 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(out, "crane_layer.png"))
    over(img, cs)
    hx, hy = L["hero_feet"]
    if hero_dir:
        meta = json.load(open(os.path.join(hero_dir, "hero_sprites.json")))["anims"]["idle"]
        sheet = Image.open(os.path.join(hero_dir, "hero_color.png")).convert("RGBA")
        fr = sheet.crop((0, meta["row_y"], meta["frame_w"], meta["row_y"] + meta["frame_h"]))
        hl = np.zeros((H, W, 4), np.float32)
        ox, oy = int(round(hx)) - meta["origin"][0], int(round(hy)) - meta["origin"][1]
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        tmp.paste(fr, (ox, oy))
        hl = np.asarray(tmp, np.float32) / 255
        # 倒影：脚下翻转、压暗、很淡
        rf = np.zeros_like(hl)
        fy = int(round(hy))
        for r in range(fy, min(fy + 14, H)):
            s = fy - (r - fy) * 3 - 1
            if s >= 0:
                rf[r] = hl[s]
        rf[..., 3] *= 0.35 * floor
        rf[..., :3] *= 0.5
        over(img, rf)
        over(img, hl)
    # 残檐下垂着的那根纯黑雨线（濡墨鹤就是从它拔出来的）：1px，中间坠一滴
    rx = int(round(L["rain_line_top"][0]))
    for r in range(int(L["eave_row"]) - 6, int(L["rain_line_end"][1]) + 1):
        img[r, rx] = (0.05, 0.054, 0.066)
    by = int(L["rain_line_bead"][1])
    img[by:by + 3, rx - 1:rx + 1] = (0.05, 0.054, 0.066)
    img[by + 3, rx] = (0.05, 0.054, 0.066)

    # ---- 5. 前景：挑檐木架（在角色上方 / 前面）
    img = img * (1 - fg[..., 3:]) + fg[..., :3] * fg[..., 3:]

    # ---- 6. 雨、水花、贴地雾、暗角
    rng = np.random.default_rng(5)
    rain = np.zeros((H, W), np.float32)
    for _ in range(230):
        x, y, ln = rng.integers(0, W), rng.integers(-20, H), rng.integers(6, 15)
        a = rng.uniform(0.05, 0.14)
        for i in range(ln):
            yy, xx = y + i, x - i // 7
            if 0 <= yy < H and 0 <= xx < W:
                rain[yy, xx] = max(rain[yy, xx], a)
    covered = (fg[..., 3] > 0.5)
    under = np.zeros((H, W), bool)                              # 檐下少雨（只有破洞漏下来的）
    er = int(L["eave_row"])
    under[er:int(fb), int(L["col_l"][0]) + 6:int(L["col_r"][0]) - 6] = True
    rain = np.where(under, rain * 0.45, rain)
    rain = np.where(covered, rain * 0.3, rain)
    img = img + rain[..., None] * (0.85 - img)
    for _ in range(46):                                         # 水花：石台上的小亮点
        x, y = rng.integers(0, W), rng.integers(int(fb) + 2, int(ff))
        if floor[y, x]:
            img[y, x] = img[y, x] * 0.5 + 0.5 * np.array([0.66, 0.69, 0.72])
            if rng.random() < 0.5 and x + 1 < W:
                img[y, x + 1] = img[y, x + 1] * 0.7 + 0.3 * np.array([0.66, 0.69, 0.72])
    gm = np.clip(np.exp(-((rows - (fb + 1)) / 3.5) ** 2) * (0.25 + 0.5 * vnoise(H, W, 30, 81)), 0, 0.5)[..., None]
    img = img * (1 - gm * 0.5) + FOG * gm * 0.5
    yy, xx = np.mgrid[0:H, 0:W]
    vg = np.clip(((xx - W / 2) / (W / 2)) ** 2 * 0.55 + ((yy - H * 0.52) / (H / 2)) ** 2 * 0.5, 0, 1.2)
    img = img * (1 - 0.34 * np.clip(vg - 0.35, 0, 1))[..., None]

    # 整屏饱和度收到开场（GPT 版）那一档（中位约 13%）；苔的绿少收一点
    g = img.mean(-1, keepdims=True)
    green = ((img[..., 1] > img[..., 0] * 1.08) & (img[..., 1] > img[..., 2] * 1.04))[..., None]
    img = g + (img - g) * np.where(green, 1.0, 0.62)
    res = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    res.save(os.path.join(out, "scene_640x360.png"))
    res.resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(out, "scene_x3.png"))
    Image.fromarray((np.clip(far, 0, 1) * 255).astype(np.uint8)).save(os.path.join(out, "far.png"))
    (x0, y0), (x1, y1) = L["concept_frame"]
    res.crop((int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1)))).save(os.path.join(out, "scene_concept_frame.png"))


if __name__ == "__main__":
    main()
