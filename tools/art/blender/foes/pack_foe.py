"""洇影通用：把 foekit.bake 烘的帧压成游戏（油画房间）用的图集和判定表（濡墨鹤 pack_game.py 的通用版）。

  python3 pack_foe.py 帧目录 输出目录 名字        → 输出目录/<动作>.png + <名字>_anim.json
  python3 pack_foe.py --sheet 帧目录 拼图.png [动作 ...]   逐帧胶片（自查用）

帧目录里要有 spec.json（怪的脚本写）：
  {"name": 名字, "hurt": {块名: {"kp": [关键点...], "grow": 米, "ground": 是否一直到地}},
   "kp_keep": [游戏里要用的关键点]}
每段动作的 hits: [{"id", "t0", "t1", "dmg", "heavy", "box": {"kp": [...], "grow": 米, "ground": bool, "pad": [左, 下, 右, 上]}}]

图集格式同濡墨鹤（游戏里 crane_figure.gdshader 直接用）：LA 两个通道
  L = 渲染明度 × LUMA_K；A ≤ 100：边上像素覆盖率；A > 100：实心，离轮廓 1–24 像素。
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

EDGE = 24
LUMA_K = 0.82
TINT = (0.931, 0.986, 1.083)
PAD = 2
MAX_W = 4096


def inner_distance(mask):
    cur = Image.fromarray(np.where(mask, 255, 0).astype(np.uint8))
    dist = np.zeros(mask.shape, np.float32)
    for _ in range(EDGE):
        a = np.asarray(cur) > 0
        if not a.any():
            break
        dist += a
        cur = cur.filter(ImageFilter.MinFilter(3))
    return dist


def encode(rgba, ground_row):
    h, w = rgba.shape[:2]
    a = rgba[..., 3].copy()
    rows = np.arange(h, dtype=np.float32)[:, None]
    a *= np.clip(ground_row - rows, 0.0, 1.0)
    a[a < 0.004] = 0.0
    rgb = rgba[..., :3]
    lum = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]) * LUMA_K
    solid = a >= 0.5
    lum = np.where(a > 0.0, lum, 0.0)
    filled = lum.copy()
    have = a > 0.0
    for _ in range(3):
        img = Image.fromarray((filled * 255).astype(np.uint8))
        grown = np.asarray(img.filter(ImageFilter.MaxFilter(3))).astype(np.float32) / 255.0
        filled = np.where(have, filled, grown)
        have = have | (grown > 0)
    dist = inner_distance(solid)
    code = np.where(a < 0.98, np.round(a * 100.0),
                    100.0 + np.round((np.clip(dist, 1.0, EDGE) - 1.0) / (EDGE - 1.0) * 155.0))
    code[a <= 0.0] = 0.0
    la = np.stack([np.clip(np.round(filled * 255.0), 0, 255), np.clip(code, 0, 255)], axis=-1).astype(np.uint8)
    ys, xs = np.nonzero(a > 0.0)
    if len(xs) == 0:
        return la, None
    return la, (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def box_of(spec, kp):
    pts = [kp[k] for k in spec["kp"] if k in kp]
    g = spec.get("grow", 0.1)
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    b = [min(xs) - g, max(0.0, min(zs) - g), max(xs) + g, max(zs) + g]
    if spec.get("ground"):
        b[1] = 0.0
    pad = spec.get("pad")
    if pad:
        b = [b[0] - pad[0], max(0.0, b[1] - pad[1]), b[2] + pad[2], b[3] + pad[3]]
    return [round(v, 3) for v in b]


def pack(rects):
    order = sorted(rects, key=lambda r: (-r[2], -r[1]))
    pos = {}
    x = y = row_h = 0
    width = 0
    for i, w, h in order:
        if x + w > MAX_W:
            y += row_h
            x = row_h = 0
        pos[i] = (x, y)
        x += w
        row_h = max(row_h, h)
        width = max(width, x)
    return pos, width, y + row_h


def atk_of(hits, kp, t0, fps):
    atk = []
    for h in hits:
        if t0 + 1.0 / fps > h["t0"] and t0 < h["t1"] + 1e-6:
            atk.append({"id": h["id"], "r": box_of(h["box"], kp)})
    return atk


def hits_out(hits):
    return [{k: h[k] for k in ("id", "t0", "t1", "dmg", "heavy") if k in h} | {"glint": h.get("glint", not h.get("heavy", False))} for h in hits]


def main_pack(src, out, foe):
    os.makedirs(out, exist_ok=True)
    spec = json.load(open(os.path.join(src, "spec.json")))
    names = sorted(f[:-5] for f in os.listdir(src) if f.endswith(".json") and f != "spec.json")
    allmeta = {"name": foe, "px_per_m": None, "edge_px": EDGE, "luma_k": LUMA_K, "tint": TINT,
               "height_m": spec.get("height_m"), "clips": {}}
    total = 0
    for name in names:
        d = json.load(open(os.path.join(src, name + ".json")))
        ppm = float(d["px_per_m"])
        vx0, vx1, vz0, vz1 = d["view"]
        allmeta["px_per_m"] = ppm
        ox, oy = (0.0 - vx0) * ppm, (vz1 - 0.0) * ppm
        fps = d["fps"]
        crops, rects = [], []
        for fr in d["frames"]:
            im = np.asarray(Image.open(os.path.join(src, "%s_%03d.png" % (name, fr["i"])))).astype(np.float32)
            im /= 65535.0 if im.max() > 255.0 else 255.0
            la, bb = encode(im, oy)
            if bb is None:
                bb = (int(ox), int(oy) - 1, int(ox) + 1, int(oy))
            x0, y0 = max(bb[0] - PAD, 0), max(bb[1] - PAD, 0)
            x1, y1 = min(bb[2] + PAD, la.shape[1]), min(bb[3] + PAD, la.shape[0])
            crops.append((la[y0:y1, x0:x1], (x0, y0)))
            rects.append((fr["i"], x1 - x0, y1 - y0))
        pos, aw, ah = pack(rects)
        atlas = np.zeros((ah, aw, 2), np.uint8)
        frames = []
        hits = d.get("hits", [])
        for fr, (crop, (x0, y0)) in zip(d["frames"], crops):
            px, py = pos[fr["i"]]
            h, w = crop.shape[:2]
            atlas[py:py + h, px:px + w] = crop
            kp = fr["keypoints"]
            frames.append({"r": [px, py, w, h], "o": [round(ox - x0, 2), round(oy - y0, 2)],
                           "hurt": {k: box_of(v, kp) for k, v in spec["hurt"].items()},
                           "atk": atk_of(hits, kp, fr["i"] / fps, fps),
                           "kp": {k: kp[k] for k in spec.get("kp_keep", kp.keys()) if k in kp}})
        Image.fromarray(atlas, "LA").save(os.path.join(out, name + ".png"))
        total += aw * ah
        allmeta["clips"][name] = {
            "fps": fps, "loop": d["loop"], "move": d["move"], "len": d["len"], "n": len(frames),
            "events": [{"frame": e["frame"], "t": e["t"], "name": e["name"]} for e in d["events"]],
            "hits": hits_out(hits), "frames": frames}
        print("%-14s %3d 帧  图集 %4d×%-5d %5.2f MP" % (name, len(frames), aw, ah, aw * ah / 1e6), flush=True)
    json.dump(allmeta, open(os.path.join(out, foe + "_anim.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("合计 %.1f MP（显存约 %.0f MB）" % (total / 1e6, total * 2 / 1e6))


def main_sheet(src, path, names, scale=0.5, cols=8):
    """逐帧胶片：每段一行（太长换行），灰底、地面线、出手框（红）挨打框（绿）。"""
    spec = json.load(open(os.path.join(src, "spec.json")))
    if not names:
        names = sorted(f[:-5] for f in os.listdir(src) if f.endswith(".json") and f != "spec.json")
    rows = []
    try:
        font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 22)
    except Exception:
        font = ImageFont.load_default()
    for name in names:
        d = json.load(open(os.path.join(src, name + ".json")))
        ppm = float(d["px_per_m"]) * scale
        vx0, vx1, vz0, vz1 = d["view"]
        W, H = int((vx1 - vx0) * ppm), int((vz1 - vz0) * ppm)
        fr_imgs = []
        for fr in d["frames"]:
            p = os.path.join(src, "%s_%03d.png" % (name, fr["i"]))
            bg = Image.new("RGB", (W, H), (150, 152, 155))
            if os.path.exists(p):
                im = Image.open(p).convert("RGBA").resize((W, H), Image.LANCZOS)
                bg.paste(im, (0, 0), im)
            dr = ImageDraw.Draw(bg)
            gy = int((vz1 - 0) * ppm)
            dr.line([(0, gy), (W, gy)], fill=(90, 90, 90), width=1)

            def R(b, col):
                dr.rectangle([(b[0] - vx0) * ppm, (vz1 - b[3]) * ppm, (b[2] - vx0) * ppm, (vz1 - b[1]) * ppm], outline=col, width=2)
            for k, v in spec["hurt"].items():
                R(box_of(v, fr["keypoints"]), (60, 170, 80))
            for a in atk_of(d.get("hits", []), fr["keypoints"], fr["i"] / d["fps"], d["fps"]):
                R(a["r"], (220, 50, 40))
            ev = [e["name"] for e in d.get("events", []) if e["frame"] == fr["i"]]
            dr.text((4, 2), "%s %d %s" % (name, fr["i"], " ".join(ev)), fill=(20, 20, 20), font=font)
            fr_imgs.append(bg)
        for k in range(0, len(fr_imgs), cols):
            chunk = fr_imgs[k:k + cols]
            row = Image.new("RGB", (W * cols, H), (235, 235, 235))
            for j, im in enumerate(chunk):
                row.paste(im, (j * W, 0))
            rows.append(row)
    Wt = max(r.width for r in rows)
    out = Image.new("RGB", (Wt, sum(r.height for r in rows)), (235, 235, 235))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    out.save(path, quality=88)
    print(path, out.size)


if __name__ == "__main__":
    if sys.argv[1] == "--sheet":
        main_sheet(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        main_pack(sys.argv[1], sys.argv[2], sys.argv[3])
