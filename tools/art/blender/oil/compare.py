"""油画样片：同镜头对照图 + 7.4 自检里能量化的几项。

  python compare.py 样片.png --b1 参考图B1.png --gpt GPT版_10_崖边路.png --out 目录 [--hero-feet 733,912]

出：
  对照_样片_参考图_GPT版.png   上：样片整屏 vs GPT 版整屏（同一镜头，GPT 版 640x360 放大 3 倍）
                               下：样片裁到参考图取景（游戏屏中间那块）vs 参考图 B1
  量数.json                     每张图：明度 V（L*/10）分档占比、饱和度中位、V>8.8 占比、两值休息区占比；样片另量主角与身后背景的明度差
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CONCEPT_FRAME_1080 = (477, 477, 1439, 954)   # 濡墨鹤场景 layout.json 的 concept_frame（640 屏）x3


def value_map(rgb):
    c = np.asarray(rgb, np.float32) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    lab_l = np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)
    return lab_l / 10.0


def sat_map(rgb):
    c = np.asarray(rgb, np.float32) / 255.0
    mx, mn = c.max(-1), c.min(-1)
    return np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)


def stats(im):
    v = value_map(im)
    s = sat_map(im)
    small = value_map(im.resize((im.width // 4, im.height // 4), Image.BOX))
    bands = np.histogram(small, bins=[0, 2, 4, 6, 8, 10.01])[0] / small.size
    # 两值：以整屏 V 中位为阈；16x16 块里 90% 以上同色算“休息区”
    th = float(np.median(v))
    b = v > th
    h, w = b.shape
    bh, bw = h // 16 * 16, w // 16 * 16
    blk = b[:bh, :bw].reshape(bh // 16, 16, bw // 16, 16).mean((1, 3))
    rest = float(((blk > 0.9) | (blk < 0.1)).mean())
    return {
        "V中位": round(float(np.median(v)), 2),
        "V_P5_P95": [round(float(np.percentile(v, 5)), 2), round(float(np.percentile(v, 95)), 2)],
        "缩1/4后明度分档占比(0-2,2-4,4-6,6-8,8-10)": [round(float(x), 3) for x in bands],
        "饱和度中位%": round(float(np.median(s)) * 100, 1),
        "饱和度>30%的占比": round(float((s > 0.30).mean()), 4),
        "V>8.8占比": round(float((v > 8.8).mean()), 5),
        "两值阈值V": round(th, 2),
        "两值休息区占比": round(rest, 3),
    }


def hero_contrast(im, feet):
    v = value_map(im)
    x, y = feet
    box = v[y - 190:y - 10, x - 70:x + 70]
    hero = box[box < 1.2]
    bg = box[box >= 1.2]
    return {"主角V中位": round(float(np.median(hero)), 2) if hero.size else None,
            "主角身后背景V中位": round(float(np.median(bg)), 2) if bg.size else None,
            "差": round(float(np.median(bg) - np.median(hero)), 2) if hero.size and bg.size else None}


def label(im, text, font):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 44), fill=(20, 20, 22))
    d.text((14, 8), text, fill=(235, 230, 215), font=font)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sample")
    ap.add_argument("--b1", required=True)
    ap.add_argument("--gpt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--hero-feet", default="733,912")
    ap.add_argument("--title", default="油画样片")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sample = Image.open(a.sample).convert("RGB")
    b1 = Image.open(a.b1).convert("RGB")
    gpt = Image.open(a.gpt).convert("RGB")
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 26)
    except OSError:
        font = ImageFont.load_default()

    gpt3 = gpt.resize((gpt.width * 3, gpt.height * 3), Image.NEAREST)
    crop = sample.crop(CONCEPT_FRAME_1080).resize((b1.width, round(b1.width * 477 / 962)), Image.LANCZOS)
    W = 1920
    top_h = 1080 // 2
    sheet = Image.new("RGB", (W, top_h + 44 + 768 // 2 + 44 + 8), (20, 20, 22))
    p1 = label(Image.new("RGB", (960, top_h + 44)), "", font)
    p1.paste(sample.resize((960, 540), Image.LANCZOS), (0, 44))
    label(p1, f"{a.title}（1920x1080 整屏，主角 180px）", font)
    p2 = Image.new("RGB", (960, top_h + 44))
    p2.paste(gpt3.resize((960, 540), Image.NEAREST), (0, 44))
    label(p2, "现行 GPT 版 崖边路（640x360 像素，同一镜头）", font)
    sheet.paste(p1, (0, 0))
    sheet.paste(p2, (960, 0))
    y = top_h + 44 + 8
    p3 = Image.new("RGB", (960, 384 + 44))
    p3.paste(crop.resize((960, 384), Image.LANCZOS), (0, 44))
    label(p3, "样片裁到参考图取景（游戏屏中间那块，放大）", font)
    p4 = Image.new("RGB", (960, 384 + 44))
    p4.paste(b1.resize((960, 480), Image.LANCZOS).crop((0, 48, 960, 432)), (0, 44))
    label(p4, "参考图 B1（海报镜头，主角占屏高 38%）", font)
    sheet.paste(p3, (0, y))
    sheet.paste(p4, (960, y))
    sheet.save(out / "对照_样片_参考图_GPT版.png")

    fx, fy = (int(t) for t in a.hero_feet.split(","))
    res = {"样片": stats(sample), "样片_主角对比": hero_contrast(sample, (fx, fy)),
           "样片裁参考图取景": stats(sample.crop(CONCEPT_FRAME_1080)),
           "参考图B1": stats(b1), "GPT版崖边路": stats(gpt)}
    (out / "量数.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
