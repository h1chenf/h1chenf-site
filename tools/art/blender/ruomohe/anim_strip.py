"""《烛城》濡墨鹤 · 把 anim.py 出的逐帧图拼成一张胶片图：一排排帧（标第几帧、几秒，关键拍加深）+ 一张全部叠在一起的叠影

用法：python3 anim_strip.py 帧目录/ 动作名 输出.png [--cols 12] [--title 标题] [--note 说明]
叠影里越早的帧越淡，看得出走的是弧还是直线、哪里密（慢）哪里疏（快）。
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/opentype/unifont/unifont.otf"
BG, FLOOR, GROUND = (196, 200, 204), (176, 180, 185), (126, 131, 138)
EAVE, GHOST, BEAM = (60, 64, 74), (112, 119, 134), (84, 88, 99)
TEXT, NOTE, KEYC = (26, 28, 32), (66, 70, 78), (150, 60, 40)
INK = (24, 26, 30)


def font(px):
    return ImageFont.truetype(FONT, px)


def main():
    a = sys.argv[1:]
    d, name, out = a[0], a[1], a[2]
    cols = int(a[a.index("--cols") + 1]) if "--cols" in a else 12
    title = a[a.index("--title") + 1] if "--title" in a else name
    note = a[a.index("--note") + 1] if "--note" in a else ""
    meta = json.load(open(os.path.join(d, name + ".json")))
    ppm = meta["px_per_m"]
    vx0, vx1, vz0, vz1 = meta["view"]
    fr = meta["frames"]
    # 公共取景：所有帧外框的并集，左右各留一点
    bx0 = min(f["bbox"][0] for f in fr) - 0.25
    bx1 = max(f["bbox"][2] for f in fr) + 0.25
    bz1 = min(max(f["bbox"][3] for f in fr) + 0.2, vz1)
    eave = any(f["bbox"][3] > meta["eave_z"] - 0.3 for f in fr)
    if eave:
        bz1 = vz1
    bz0 = -0.12
    X = lambda x: round((x - vx0) * ppm)          # noqa: E731
    Y = lambda z: round((vz1 - z) * ppm)          # noqa: E731
    box = (X(bx0), Y(bz1), X(bx1), Y(bz0))
    cw, ch = box[2] - box[0], box[3] - box[1]
    gy = Y(0.0) - box[1]
    ey = Y(meta["eave_z"]) - box[1]

    def cell_bg():
        c = Image.new("RGBA", (cw, ch), BG + (255,))
        dr = ImageDraw.Draw(c)
        dr.rectangle([0, gy, cw, ch], fill=FLOOR + (255,))
        dr.line([(0, gy), (cw, gy)], fill=GROUND + (255,), width=1)
        if eave:
            dr.rectangle([0, 0, cw, ey], fill=EAVE + (255,))
        return c

    def crane(i):
        im = Image.open(os.path.join(d, "%s_%03d.png" % (name, i))).convert("RGBA").crop(box)
        arr = np.asarray(im).copy()
        arr[gy + 1:, :, 3] = 0
        if eave:
            arr[:ey, :, :3] = GHOST
        return arr

    LAB = 34
    n = len(fr)
    rows = math.ceil(n / cols)
    GAP = 6
    head_h = 96
    over_w = cw * 2 + 40
    W = max(cols * (cw + GAP) + GAP, 900)
    H = head_h + rows * (ch + LAB + GAP) + 20
    sheet = Image.new("RGB", (W + over_w + 30, max(H, head_h + ch * 2 + 80)), (232, 233, 235))
    dr = ImageDraw.Draw(sheet)
    dr.text((10, 10), title, font=font(40), fill=TEXT)
    if note:
        dr.text((10, 58), note, font=font(22), fill=NOTE)
    for k, f in enumerate(fr):
        r, c = divmod(k, cols)
        x = GAP + c * (cw + GAP)
        y = head_h + r * (ch + LAB + GAP)
        cell = cell_bg()
        cell.alpha_composite(Image.fromarray(crane(f["i"])))
        sheet.paste(cell.convert("RGB"), (x, y + LAB))
        col = KEYC if f["key"] else NOTE
        dr.text((x + 2, y + 6), "%d  %.2fs%s" % (f["i"], f["t"], ("  ◆ " + f.get("label", "")) if f["key"] else ""), font=font(20), fill=col)
        dr.rectangle([x - 1, y + LAB - 1, x + cw, y + LAB + ch], outline=KEYC if f["key"] else (160, 164, 170), width=2 if f["key"] else 1)
    # 叠影：放大两倍，越早越淡
    ox, oy = W + 20, head_h
    big = cell_bg().resize((cw * 2, ch * 2), Image.NEAREST)
    acc = np.zeros((ch, cw, 4), np.float32)
    for k, f in enumerate(fr):
        arr = crane(f["i"]).astype(np.float32)
        w = 0.18 + 0.82 * (k / max(1, n - 1)) ** 1.6
        a_ = arr[..., 3:4] / 255.0 * w
        acc[..., :3] = acc[..., :3] * (1 - a_) + arr[..., :3] * a_
        acc[..., 3:4] = acc[..., 3:4] * (1 - a_) + a_
    lay = np.zeros((ch, cw, 4), np.uint8)
    lay[..., :3] = np.clip(acc[..., :3] / np.maximum(acc[..., 3:4], 1e-4), 0, 255)
    lay[..., 3] = np.clip(acc[..., 3] * 255, 0, 255)
    big.alpha_composite(Image.fromarray(lay).resize((cw * 2, ch * 2), Image.LANCZOS))
    bd = ImageDraw.Draw(big)
    # 髋和喙尖走的路：小点，一帧一个
    for key, colr in (("hips", (180, 70, 50, 255)), ("tip", (40, 90, 160, 255))):
        pts = [((f["keypoints"][key][0] - bx0) * ppm * 2, (bz1 - f["keypoints"][key][1]) * ppm * 2) for f in fr]
        for p, q in zip(pts, pts[1:]):
            bd.line([p, q], fill=colr[:3] + (110,), width=2)
        for k, p in enumerate(pts):
            r_ = 5 if fr[k]["key"] else 3
            bd.ellipse([p[0] - r_, p[1] - r_, p[0] + r_, p[1] + r_], fill=colr)
    sheet.paste(big.convert("RGB"), (ox, oy))
    dr.text((ox, oy - 30), "叠影（越早越淡）  红点＝髋  蓝点＝喙尖  一帧一个点：点密＝慢，点疏＝快", font=font(20), fill=NOTE)
    sheet.save(out)
    print(out, sheet.size, "cell", (cw, ch), "frames", n)


if __name__ == "__main__":
    main()
