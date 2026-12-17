"""生产线验证 · 自动筛废图（不是验收，过关靠人眼）：新接的屏和残亭那屏比明度分档、饱和度；每张近层卡片的轮廓对 3D 遮罩。

  python check_side.py --ref 画层_x+0.0.png --shots 画层_x+9.4.png,画层_x+18.8.png \
      --layers art/painted/layers.json --masks 遮罩目录 --out 量数_接屏.json

--shots 是 Godot `-- --at 目录 x,...` 在画层模式下出的“只有画层”截图；--masks 是纯 shader 版 `--at` 出的 遮罩_x±N.png。
判废的线（任一条不过就标“要人看”）：
  明度分档（缩 1/4 后 0-2/2-4/4-6/6-8/8-10 五档占比）每档和参考屏差 ≤ 5 个百分点；饱和度中位差 ≤ 5 个百分点；
  卡片轮廓：卡片不透明处（α>0.5）和 3D 遮罩近处的交并比 ≥ 0.85，卡片落在遮罩远处（天、远山）的面积 ≤ 2%。
"""
import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image

_spec = importlib.util.spec_from_file_location("oil_compare", Path(__file__).with_name("compare.py"))
cmp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cmp)

SW, SH = 1920, 1080


def grow(m, r):
    """方形膨胀（r<0 腐蚀），用积分图，不依赖 scipy"""
    if r == 0:
        return m.copy()
    neg = r < 0
    src = ~m if neg else m
    r = abs(r)
    k = 2 * r + 1
    p = np.pad(src.astype(np.int32), r)
    c = p.cumsum(0).cumsum(1)
    c = np.pad(c, ((1, 0), (1, 0)))
    s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    out = s > 0
    return ~out if neg else out


def card_check(card_path, meta, mask_path):
    """卡片按它自己的镜头位置（cam_x）和遮罩对：只量卡片框里、交叠渐变带以外的部分"""
    card = np.asarray(Image.open(card_path).convert("RGBA"))
    c0, r0, c1, r1 = [int(round(v)) for v in meta["box"]]
    m = np.asarray(Image.open(mask_path).convert("RGB")).astype(np.float32) / 255.0
    if meta.get("kind") == "pile":
        near = (m[..., 0] > 0.5) & (m[..., 1] > 0.5) & (m[..., 2] < 0.5)       # 石堆是黄的
    else:
        near = (m[..., 0] > 0.5) & (m[..., 2] < 0.5)                            # 红（黄也算近处）
    near = near[r0:r1, c0:c1]
    a = card[..., 3].astype(np.float32) / 255.0
    if a.shape != near.shape:
        a = np.asarray(Image.fromarray(card[..., 3]).resize(near.shape[::-1], Image.BILINEAR)).astype(np.float32) / 255.0
    # 交叠带（α 从 0 渐到 1 的那几列）不算：按每列 α 最大值找出“整列都还在渐变”的列
    colmax = a.max(0)
    use = np.broadcast_to(colmax > 0.97, a.shape)
    solid = (a > 0.5) & use
    nr = near & use
    inter = (solid & nr).sum()
    union = (solid | nr).sum()
    far_zone = use & ~grow(near, 16)
    return {
        "轮廓交并比": round(float(inter / max(union, 1)), 3),
        "落在天和远山上的面积占比": round(float((solid & far_zone).sum() / max(use.sum(), 1)), 4),
        "遮罩近处卡片没盖住的占比": round(float((nr & (a < 0.5)).sum() / max(nr.sum(), 1)), 4),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--shots", required=True)
    ap.add_argument("--layers")
    ap.add_argument("--masks")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ref = Image.open(a.ref).convert("RGB")
    rs = cmp.stats(ref)
    res = {"参考屏": {"文件": Path(a.ref).name, **rs}, "屏": [], "卡片": []}
    flags = []
    for p in a.shots.split(","):
        s = cmp.stats(Image.open(p).convert("RGB"))
        db = [round((x - y) * 100, 1) for x, y in zip(s["缩1/4后明度分档占比(0-2,2-4,4-6,6-8,8-10)"], rs["缩1/4后明度分档占比(0-2,2-4,4-6,6-8,8-10)"])]
        ds = round(s["饱和度中位%"] - rs["饱和度中位%"], 1)
        ok = all(abs(x) <= 5 for x in db) and abs(ds) <= 5
        res["屏"].append({"文件": Path(p).name, **s, "分档差(百分点)": db, "饱和度中位差": ds, "过筛": ok})
        if not ok:
            flags.append(Path(p).name)
    if a.layers and a.masks:
        L = json.load(open(a.layers, encoding="utf-8"))
        for nc in L.get("near_cards", []):
            if nc.get("kind") == "ground":
                continue
            mp = Path(a.masks) / ("遮罩_x%+.1f.png" % float(nc["cam_x"]))
            if not mp.exists():
                res["卡片"].append({"文件": nc["file"], "说明": f"没有 {mp.name}"})
                continue
            c = card_check(Path(a.layers).with_name(nc["file"]), nc, mp)
            ok = c["轮廓交并比"] >= 0.85 and c["落在天和远山上的面积占比"] <= 0.02
            res["卡片"].append({"文件": nc["file"], **c, "过筛": ok})
            if not ok:
                flags.append(nc["file"])
    res["要人看"] = flags
    json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in res["屏"]:
        print(r["文件"], "分档差", r["分档差(百分点)"], "饱和度差", r["饱和度中位差"], "过筛" if r["过筛"] else "要人看")
    for r in res["卡片"]:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
