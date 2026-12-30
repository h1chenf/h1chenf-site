"""《烛城》濡墨鹤 · 把 anim.py 出的逐帧图拼成胶片图：一排排帧（标第几帧、几秒，关键拍加深，出招判定的帧下面一道红）
+ 一张全部叠在一起的叠影（越早越淡，看得出走的是弧还是直线、哪里密（慢）哪里疏（快））。

用法：
  python3 anim_strip.py 帧目录/ 动作名 输出.png [--cols 12] [--title 标题] [--note 说明]
  python3 anim_strip.py 帧目录/ --sheet 输出.png --title 标题 [--note 说明] 动作名 动作名 ...   # 几段拼成一张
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
TEXT, NOTE, KEYC, HITC, EVC = (26, 28, 32), (66, 70, 78), (150, 60, 40), (196, 56, 44), (40, 90, 160)
PAPER = (232, 233, 235)
EVENTS = {"glint": "金芒", "stuck": "卡住", "pop": "拔出·墨蓬", "dip": "蘸水", "trail_on": "拖痕", "trail_off": "拖痕止",
          "flick": "甩水", "kick": "踢", "slide": "滑", "slide_off": "滑停", "burst": "墨点炸开", "drop": "滴墨", "strike": "扎下",
          "land": "落地", "kneel": "跪", "cut": "斩", "neck_down": "颈落"}


def font(px):
    return ImageFont.truetype(FONT, px)


def block(d, name, cols=None, title=None, note="", scale=1.0, max_w=3600):
    """一段动作 → 一张图（标题、帧格、叠影）。"""
    meta = json.load(open(os.path.join(d, name + ".json")))
    ppm = meta["px_per_m"]
    vx0, vx1, vz0, vz1 = meta["view"]
    fr = meta["frames"]
    # 公共取景：所有帧外框的并集，左右各留一点
    bx0 = max(min(f["bbox"][0] for f in fr) - 0.25, vx0)
    bx1 = min(max(f["bbox"][2] for f in fr) + 0.25, vx1)
    bz1 = min(max(f["bbox"][3] for f in fr) + 0.2, vz1)
    eave = any(f["bbox"][3] > meta["eave_z"] + 0.3 for f in fr)        # 上了檐的才画檐（地上的动作扬喙也可能够到檐口高）
    if eave:
        bz1 = vz1
    bz0 = -0.12
    X = lambda x: round((x - vx0) * ppm)          # noqa: E731
    Y = lambda z: round((vz1 - z) * ppm)          # noqa: E731
    box = (X(bx0), Y(bz1), X(bx1), Y(bz0))
    cw0, ch0 = box[2] - box[0], box[3] - box[1]
    gy0 = Y(0.0) - box[1]
    ey0 = Y(meta["eave_z"]) - box[1]

    def cell_bg(w, h, gy, ey):
        c = Image.new("RGBA", (w, h), BG + (255,))
        dr = ImageDraw.Draw(c)
        dr.rectangle([0, gy, w, h], fill=FLOOR + (255,))
        dr.line([(0, gy), (w, gy)], fill=GROUND + (255,), width=1)
        if eave:
            dr.rectangle([0, 0, w, ey], fill=EAVE + (255,))
        return c

    def crane(i):
        im = Image.open(os.path.join(d, "%s_%03d.png" % (name, i))).convert("RGBA").crop(box)
        arr = np.asarray(im).copy()
        arr[gy0 + 1:, :, 3] = 0                    # 地面以下不画（游戏里也一样：插进地里的喙尖就是“扎进去了”）
        if eave:
            arr[:ey0, :, :3] = GHOST                # 檐口以上：藏在檐影里（游戏里看不见），淡画出来给人看
        return arr

    cw, ch = round(cw0 * scale), round(ch0 * scale)
    gy, ey = round(gy0 * scale), round(ey0 * scale)
    LAB, GAP = 26, 6
    n = len(fr)
    if cols is None:
        cols = max(4, min(n, (max_w - GAP) // (cw + GAP)))
    rows = math.ceil(n / cols)
    head_h = 92
    over_w, over_h = cw0, ch0                      # 叠影按原大（比帧格大）
    grid_w = cols * (cw + GAP) + GAP
    W = grid_w + over_w + 40
    H = head_h + max(rows * (ch + LAB + GAP + 8), over_h + 40) + 16
    img = Image.new("RGB", (max(W, 900), H), PAPER)
    dr = ImageDraw.Draw(img)
    t_ = title or name
    extra = "  %d 帧 · %.2f 秒%s" % (n, (n if meta.get("loop") else n - 1) / meta["fps"], " · 循环" if meta.get("loop") else "")
    dr.text((10, 8), t_, font=font(34), fill=TEXT)
    dr.text((10 + dr.textlength(t_, font=font(34)) + 8, 20), extra, font=font(20), fill=NOTE)
    if note:
        dr.text((10, 52), note, font=font(20), fill=NOTE)
    hits = meta.get("hits", [])
    evs = {}
    for e in meta.get("events", []):
        evs.setdefault(e["frame"], []).append(EVENTS.get(e["name"], e["name"]))
    for k, f in enumerate(fr):
        r, c = divmod(k, cols)
        x = GAP + c * (cw + GAP)
        y = head_h + r * (ch + LAB + GAP + 8)
        cell = cell_bg(cw, ch, gy, ey)
        cr = Image.fromarray(crane(f["i"]))
        if scale != 1.0:
            cr = cr.resize((cw, ch), Image.LANCZOS)
        cell.alpha_composite(cr)
        img.paste(cell.convert("RGB"), (x, y + LAB))
        col = KEYC if f["key"] else NOTE
        dr.text((x + 2, y + 4), "%d %.2fs%s" % (f["i"], f["t"], (" ◆" + f.get("label", "")) if f["key"] else ""), font=font(16), fill=col)
        dr.rectangle([x - 1, y + LAB - 1, x + cw, y + LAB + ch], outline=KEYC if f["key"] else (160, 164, 170), width=2 if f["key"] else 1)
        if any(h["t0"] - 1e-6 <= f["t"] <= h["t1"] + 1e-6 for h in hits):
            dr.rectangle([x, y + LAB + ch + 2, x + cw - 1, y + LAB + ch + 6], fill=HITC)
        if f["i"] in evs:
            dr.text((x + 4, y + LAB + 4), "·".join(evs[f["i"]]), font=font(16), fill=EVC)
    # 叠影：越早越淡
    ox, oy = grid_w + 24, head_h + 28
    big = cell_bg(cw0, ch0, gy0, ey0)
    acc = np.zeros((ch0, cw0, 4), np.float32)
    for k, f in enumerate(fr):
        arr = crane(f["i"]).astype(np.float32)
        w = 0.18 + 0.82 * (k / max(1, n - 1)) ** 1.6
        a_ = arr[..., 3:4] / 255.0 * w
        acc[..., :3] = acc[..., :3] * (1 - a_) + arr[..., :3] * a_
        acc[..., 3:4] = acc[..., 3:4] * (1 - a_) + a_
    lay = np.zeros((ch0, cw0, 4), np.uint8)
    lay[..., :3] = np.clip(acc[..., :3] / np.maximum(acc[..., 3:4], 1e-4), 0, 255)
    lay[..., 3] = np.clip(acc[..., 3] * 255, 0, 255)
    big.alpha_composite(Image.fromarray(lay))
    bd = ImageDraw.Draw(big)
    # 髋和喙尖走的路：小点，一帧一个
    for key, colr in (("hips", (180, 70, 50, 255)), ("tip", (40, 90, 160, 255))):
        pts = [((f["keypoints"][key][0] - bx0) * ppm, (bz1 - f["keypoints"][key][1]) * ppm) for f in fr]
        for p, q in zip(pts, pts[1:]):
            bd.line([p, q], fill=colr[:3] + (110,), width=2)
        for k, p in enumerate(pts):
            r_ = 4 if fr[k]["key"] else 2.5
            bd.ellipse([p[0] - r_, p[1] - r_, p[0] + r_, p[1] + r_], fill=colr)
    img.paste(big.convert("RGB"), (ox, oy))
    dr.text((ox, oy - 26), "叠影：越早越淡　红点＝髋　蓝点＝喙尖　点密＝慢", font=font(16), fill=NOTE)
    return img


def legend():
    im = Image.new("RGB", (1500, 34), PAPER)
    dr = ImageDraw.Draw(im)
    x = 10
    dr.rectangle([x, 12, x + 30, 16], fill=HITC)
    x += 38
    s = "这几帧有伤害判定　"
    dr.text((x, 6), s, font=font(18), fill=NOTE)
    x += dr.textlength(s, font=font(18))
    dr.text((x, 6), "蓝字＝这一帧起的特效　", font=font(18), fill=EVC)
    x += dr.textlength("蓝字＝这一帧起的特效　", font=font(18))
    dr.text((x, 6), "◆＝关键拍　灰的部分＝藏在檐影里，游戏里看不见", font=font(18), fill=KEYC)
    return im


def sheet(d, names, out, title, note=""):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        from clips import INFO
    except Exception:
        INFO = {}
    blocks = [block(d, n, title=INFO.get(n, (n, ""))[0], note=INFO.get(n, ("", ""))[1], scale=0.75) for n in names]
    W = max(b.width for b in blocks)
    head = 110
    H = head + sum(b.height + 18 for b in blocks)
    img = Image.new("RGB", (W, H), PAPER)
    dr = ImageDraw.Draw(img)
    dr.text((12, 10), title, font=font(44), fill=TEXT)
    if note:
        dr.text((14, 62), note, font=font(22), fill=NOTE)
    img.paste(legend(), (W - 1510, 70))
    y = head
    for b in blocks:
        dr.line([(0, y - 9), (W, y - 9)], fill=(200, 202, 206), width=2)
        img.paste(b, (0, y))
        y += b.height + 18
    img.save(out)
    print(out, img.size)


def main():
    a = sys.argv[1:]
    if "--sheet" in a:
        d = a[0]
        out = a[a.index("--sheet") + 1]
        title = a[a.index("--title") + 1] if "--title" in a else ""
        note = a[a.index("--note") + 1] if "--note" in a else ""
        skip = {a.index(k) + o for k in ("--sheet", "--title", "--note") if k in a for o in (0, 1)}
        names = [x for i, x in enumerate(a[1:], 1) if i not in skip]
        sheet(d, names, out, title, note)
        return
    d, name, out = a[0], a[1], a[2]
    cols = int(a[a.index("--cols") + 1]) if "--cols" in a else None
    title = a[a.index("--title") + 1] if "--title" in a else name
    note = a[a.index("--note") + 1] if "--note" in a else ""
    im = block(d, name, cols, title, note)
    im.save(out)
    print(out, im.size)


if __name__ == "__main__":
    main()
