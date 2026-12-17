"""油画生产线 · 验收：把 Godot 里的截图和参考图 B1 并排，再量数。

  python compare_painted.py --cap 截图目录 --b1 参考图B1.png --b1-clean 去掉人物的B1.png --out 目录

--cap 是 Godot `-- --capture 目录` 在画层模式下出的那一组（L1 游戏镜头、L3 推近、L5 / L6 推近平移、L7 只有画层）。

出：
  对照_参考图_游戏内.png   上：参考图 B1 | 游戏内推近机位（裁成参考图的 2:1 画幅）
                          下：游戏镜头 | 推近后镜头右移 0.6 米（看视差）
  眯眼与两值_画层.png     参考图、推近机位、游戏镜头各一行：缩到 1/4 | 压成黑白两值
  量数_画层.json          画层和参考图的逐像素差、明度分档、饱和度、主角和背景的明度差
"""
import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFont

_spec = importlib.util.spec_from_file_location("oil_compare", Path(__file__).with_name("compare.py"))
cmp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cmp)

B1_ROWS = (60, 1020)          # 参考图是 2:1，推近机位 16:9，上下各多 60 行
# 参考图里几处定点（1536x768 上的 x0, y0, x1, y1），两边量同一块
SPOTS = {
    "檐底": (300, 8, 1300, 40), "左柱": (118, 200, 152, 560), "右柱": (1425, 200, 1458, 500),
    "右石堆正面": (1300, 610, 1500, 680), "石台地面": (500, 688, 1100, 702), "雾（画面中间）": (500, 200, 760, 330),
    "左边的尖峰": (240, 380, 300, 520), "右边的崖": (1290, 300, 1380, 520),
}


def absdiff(a, b):
    d = np.abs(np.asarray(a).astype(np.int16) - np.asarray(b).astype(np.int16))
    return {"平均": round(float(d.mean()), 2), "95%的像素不超过": float(np.percentile(d, 95)), "99%的像素不超过": float(np.percentile(d, 99))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", required=True)
    ap.add_argument("--b1", required=True)
    ap.add_argument("--b1-clean", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--hero-feet-duel", default="504,926")
    ap.add_argument("--layers", help="可选：layers.json。给了就另报一个“不算针塔那一块”的差（去掉人物的参考图上没有塔）")
    a = ap.parse_args()
    cap, out = Path(a.cap), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    load = lambda pat: Image.open(next(cap.glob(pat))).convert("RGB")
    game, duel, pan, only = load("L1_*.png"), load("L3_*.png"), load("L6_*.png"), load("L7_*.png")
    crop = lambda im: im.crop((0, B1_ROWS[0], 1920, B1_ROWS[1]))
    b1 = Image.open(a.b1).convert("RGB")
    b1c = Image.open(a.b1_clean).convert("RGB")
    big = lambda im: im.resize((1920, 960), Image.BILINEAR)

    font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 26)
    cw, gap = 1280, 12
    bh = cw * 9 // 16
    cells = [(cmp.label(b1.resize((cw, cw // 2), Image.LANCZOS), "参考图 B1（Qwen 文生图，一张静态图）", font), (0, 0)),
             (cmp.label(crop(duel).resize((cw, cw // 2), Image.LANCZOS), "游戏内 · 推近机位（Godot 截图：近景、远景、针塔三层画 + 实时的主角、鹤、黑雨线、雨、雾）", font), (cw + gap, 0)),
             (cmp.label(game.resize((cw, bh), Image.LANCZOS), "游戏内 · 游戏镜头（四周是 Qwen 照 3D 结构补画的）", font), (0, cw // 2 + gap)),
             (cmp.label(pan.resize((cw, bh), Image.LANCZOS), "游戏内 · 推近后镜头右移 0.6 米（近处和远山错开，是真视差）", font), (cw + gap, cw // 2 + gap))]
    sheet = Image.new("RGB", (cw * 2 + gap, cw // 2 + bh + gap), (20, 20, 22))
    for im, pos in cells:
        sheet.paste(im, pos)
    sheet.save(out / "对照_参考图_游戏内.png")

    vb, vg = cmp.value_map(big(b1c)), cmp.value_map(crop(only))
    spots = {}
    for k, (x0, y0, x1, y1) in SPOTS.items():
        s = tuple(int(round(t * 1.25)) for t in (x0, y0, x1, y1))
        spots[k] = {"参考图": round(float(np.median(vb[s[1]:s[3], s[0]:s[2]])), 2), "游戏内": round(float(np.median(vg[s[1]:s[3], s[0]:s[2]])), 2)}
    # 眯眼（缩到 1/4）和两值（按明度中位切黑白）
    def squint(im):
        w, h = im.size
        return im.resize((w // 4, h // 4), Image.LANCZOS).resize((w // 2, h // 2), Image.NEAREST)

    def notan(im):
        w, h = im.size
        v = cmp.value_map(im.resize((w // 2, h // 2), Image.LANCZOS))
        return Image.fromarray(((v > np.median(v)) * 255).astype(np.uint8)).convert("RGB")

    rows = [("参考图 B1", b1.resize((1920, 960), Image.LANCZOS)), ("游戏内 · 推近机位", crop(duel)), ("游戏内 · 游戏镜头", game)]
    sq = Image.new("RGB", (960 * 2 + gap, sum(im.size[1] // 2 + gap for _, im in rows)), (20, 20, 22))
    y = 0
    for name, im in rows:
        sq.paste(cmp.label(squint(im), name + " · 缩到 1/4", font), (0, y))
        sq.paste(cmp.label(notan(im), name + " · 压成黑白两值", font), (960 + gap, y))
        y += im.size[1] // 2 + gap
    sq.save(out / "眯眼与两值_画层.png")

    no_tower = tower_v = None
    if a.layers:
        L = json.load(open(a.layers, encoding="utf-8"))
        if L.get("tower"):
            bx, tb = L["b1_box"], L["tower"]["box"]
            x0, y0, x1, y1 = [int(round((v - bx[i % 2]) * 1.25)) for i, v in enumerate(tb)]
            card = Image.open(Path(a.layers).with_name(L["tower"]["file"])).resize((x1 - x0, y1 - y0), Image.LANCZOS)
            solid = np.asarray(card)[..., 3] > 230                   # 只量塔身不透明的地方
            hh = y1 - y0
            solid[:int(hh * 0.2)] = False                            # 最上面一截是针眼（里面是暗的洞和火），不算塔身
            tv = cmp.value_map(crop(duel))[y0:y1, x0:x1]
            tower_v = {"塔身V中位": round(float(np.median(tv[solid])), 2), "针眼里的火最亮V": round(float(tv[:int(hh * 0.2)].max()), 2)}
            d = np.abs(np.asarray(crop(only)).astype(np.int16) - np.asarray(big(b1c)).astype(np.int16)).astype(np.float32)
            keep = np.ones(d.shape[:2], bool)
            keep[max(y0, 0):y1, max(x0, 0):x1] = False
            dd = d[keep]
            no_tower = {"平均": round(float(dd.mean()), 2), "95%的像素不超过": float(np.percentile(dd, 95)), "99%的像素不超过": float(np.percentile(dd, 99))}
    num = {
        "只有画层 对 去掉人物的参考图（0–255，逐像素差）": absdiff(crop(only), big(b1c)),
        "同上，不算针塔那一块": no_tower,
        "推近机位整屏 对 参考图原图（含主角、鹤、塔的差别）": absdiff(crop(duel), big(b1)),
        "参考图B1": cmp.stats(b1),
        "游戏内_推近机位(裁成参考图画幅)": cmp.stats(crop(duel)),
        "游戏内_游戏镜头": cmp.stats(game),
        "游戏内_推近机位_主角对比": cmp.hero_contrast(duel, tuple(int(x) for x in a.hero_feet_duel.split(","))),
        "定点明度V(中位)": spots,
        "针塔（推近机位）": tower_v,
    }
    json.dump(num, open(out / "量数_画层.json", "w"), ensure_ascii=False, indent=1)
    for k, d in num.items():
        print(k, json.dumps(d, ensure_ascii=False))


if __name__ == "__main__":
    main()
