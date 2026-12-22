"""把主角大图集（待机、受击、架刀、翻窗、九招）收拾成游戏里用的样子（12-22）。

    python pack_hero.py --pixel <宽格子的 hero 目录> --oil <宽格子的 oil_hero 目录> --game <游戏工程，默认仓库里的 game/>

bake_hero.py、bake_blade.py、bake_flow.py 出的是“宽格子”：每帧一样大（192×128），空的地方很多，油画那套还是八字节一像素，
整套进显存要一个多 GB。游戏里不用那种，烘完都要过一遍这里：
  像素房间  每个动作按自己所有帧的外框裁格子 → hero/hero_color、hero_normal、hero_mask.png + hero_sprites.json
            （帧表的写法没变：row_y、cols、frame_w、frame_h、origin）
  油画房间  每帧按人自己的大小裁，存法见 oil_pages.py → oil/art/hero/<动作>_N.png、_N_n.png + hero.json
只留 LIVE 里的动作：走、跑、跳、影穿、旧三连、突刺、坠刺早就换成别的做法（loco/、九招），不再进游戏。

要重烘九招里的某一招：bake_blade.py / bake_flow.py 的 --base-pixel、--base-hd 要宽格子的底，用最后一版宽格子：
    git archive 86f9da8 game/hero game/oil/art/hero | tar x -C <临时目录>
烘出来的整套再过这里装进游戏。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import oil_pages as OP                                          # noqa: E402

LIVE = ("idle", "parry", "parry_break", "hurt", "window",
        "duanshui", "nilin", "zhezhu", "jinghong", "chuanlin", "lueying", "huima", "tayun", "duanyue")
SHEET_W = 1024
EDGE = 2                                                        # 像素格子四边留几像素空的：着色器描暖边要看隔壁那格

load = lambda *p: np.asarray(Image.open(os.path.join(*p)).convert("RGBA"))


def box_of(on, edge):
    ys, xs = np.nonzero(on)
    h, w = on.shape
    return max(int(xs.min()) - edge, 0), max(int(ys.min()) - edge, 0), min(int(xs.max()) + 1 + edge, w), min(int(ys.max()) + 1 + edge, h)


def frames(sheet, a):
    """一个动作的每一帧（宽格子）。"""
    w, h, n = int(a["frame_w"]), int(a["frame_h"]), int(a["frames"])
    c = int(a.get("cols", n))
    y0 = int(a.get("row_y", 0))
    return [sheet[y0 + i // c * h:y0 + (i // c + 1) * h, i % c * w:(i % c + 1) * w] for i in range(n)]


def pixel(src, out):
    meta = json.load(open(os.path.join(src, "hero_sprites.json"), encoding="utf-8"))
    names = ("hero_color", "hero_normal", "hero_mask")
    sheets = [load(src, n + ".png") for n in names]
    rows, y = [], 0
    anims = {}
    for nm in LIVE:
        a = dict(meta["anims"][nm])
        cells = [frames(s, a) for s in sheets]
        x0, y0, x1, y1 = box_of(np.any([c[..., 3] > 0 for c in cells[0] + cells[2]], axis=0), EDGE)
        w, h, n = x1 - x0, y1 - y0, int(a["frames"])
        cols = min(n, SHEET_W // w)
        a.update(row_y=y, frame_w=w, frame_h=h, cols=cols, origin=[a["origin"][0] - x0, a["origin"][1] - y0])
        anims[nm] = a
        rows.append((y, w, h, cols, [[c[y0:y1, x0:x1] for c in cs] for cs in cells]))
        y += (n + cols - 1) // cols * h
    size = (max(w * c for _, w, _, c, _ in rows), y)
    for k, nm in enumerate(names):
        sh = np.zeros((size[1], size[0], 4), np.uint8)
        if k == 1:
            sh[..., :3] = (128, 128, 255)
        for y, w, h, cols, cells in rows:
            for i, c in enumerate(cells[k]):
                sh[y + i // cols * h:y + (i // cols + 1) * h, i % cols * w:(i % cols + 1) * w] = c
        Image.fromarray(sh).save(os.path.join(out, nm + ".png"), compress_level=6)
    meta["anims"], meta["sheet_size"] = anims, list(size)
    meta.pop("fx", None)
    with open(os.path.join(out, "hero_sprites.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("像素  %d 个动作，图集 %d×%d，显存 %.0f MB" % (len(anims), *size, size[0] * size[1] * 12 / 1e6))


def oil(src, out):
    meta = json.load(open(os.path.join(src, "hero.json"), encoding="utf-8"))
    assert int(meta["edge_px"]) == OP.FAR
    anims, total = {}, 0
    for nm in LIVE:
        if nm not in meta["anims"]:                             # 翻窗只在像素房间里放
            continue
        a = meta["anims"][nm]
        cells, orgs = [], []
        for t, m in zip(frames(load(src, nm + ".png"), a), frames(load(src, nm + "_mask.png"), a)):
            x0, y0, x1, y1 = box_of(t[..., 3] > 0, 1)
            t, m = t[y0:y1, x0:x1], m[y0:y1, x0:x1]
            keep = np.where(m[..., 1] > 0, m[..., 1], m[..., 0].astype(int) * 128 // 255).astype(np.uint8)
            cells.append(OP.squeeze(np.dstack([t[..., 0], t[..., 1], m[..., 2], t[..., 3]]), keep))
            orgs.append((a["origin"][0] - x0, a["origin"][1] - y0))
        table, sheets = OP.pages(cells, orgs, meta["px_per_m"])
        OP.save(sheets, os.path.join(out, nm))
        anims[nm] = dict(pages=table["pages"], rects=table["rects"], boil_every=int(a.get("boil_every", 3)))
        total += sum(w * h * 2 for w, h in table["pages"])
    with open(os.path.join(out, "hero.json"), "w", encoding="utf-8") as f:
        f.write('{"px_per_m": %r, "edge_px": %d, "anims": {\n' % (meta["px_per_m"], OP.DEEP)
                + ",\n".join(' "%s": %s' % (k, json.dumps(v, separators=(", ", ": "))) for k, v in anims.items()) + "\n}}\n")
    print("油画  %d 个动作，显存 %.0f MB" % (len(anims), total / 1e6))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pixel", help="宽格子的 hero 目录")
    ap.add_argument("--oil", help="宽格子的 oil_hero 目录（或老游戏工程的 oil/art/hero）")
    ap.add_argument("--game", default=os.path.join(HERE, *[".."] * 4, "game"))
    a = ap.parse_args()
    if a.pixel:
        pixel(a.pixel, os.path.join(a.game, "hero"))
    if a.oil:
        oil(a.oil, os.path.join(a.game, "oil", "art", "hero"))
