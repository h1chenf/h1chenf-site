"""油画房间里主角的图怎么存（12-22）：走跑影穿、技能动作包、待机受击和九招都是这一种，每像素两字节。

一格 = 一帧，按人自己的大小裁；一排一排放进“页”，一页最大 PAGE × PAGE。每页两张图：
  <名>_<第几页>.png     灰度：0–64 = 边上那一像素盖住了多少，64–255 = 往里离轮廓多远（量程 DEEP 像素）
  <名>_<第几页>_n.png   一半大小：R G = 法线 x y，B = 0 普通 / 128 引线 / 255 刀（刀和引线不吃干笔边）
表：{pages: [[宽, 高], ...], rects: [[第几页, x, y, w, h, 脚底 x, 脚底 y], ...], edge_px: DEEP, px_per_m}
谁来画：game/oil/oil_room.gd 的 show_cell()，着色器 game/oil/shaders/hero_figure.gdshader、hero_reflect.gdshader。

烘图脚本（bake3.py、bake_loco.py、pack_hero.py）都调这里：
  squeeze(图, 刀和引线)   一格五字节一像素的原图压成两张
  pages(格子, 脚底)       排页，返回 (表, [(后缀, 图), ...])；刀飞在外面的帧，刀和身子排在同一页
  save(图, 前缀)          存 PNG，返回写了哪些文件

    python oil_pages.py <acts/某招 目录> ...     把 12-22 以前烘的动作包（oil.png + oil_keep.png）就地换成这种
"""
from __future__ import annotations

import glob
import json
import multiprocessing as mp
import os
import sys

import numpy as np
from PIL import Image

PAGE = 4096                                                     # 一页最大多宽多高：再大，显存小的显卡吃不下，上显存那一下也久
DEEP = 12                                                       # 离轮廓多远记到几像素（干笔边和边光只用得到 6）
FAR = 24                                                        # 原图里那一路的量程
GAP = 2                                                         # 格子之间空几个像素（线性取样）


def squeeze(A, keep):
    """A：R G = 法线 x y，B = 往里离轮廓多远（量程 FAR），A = 覆盖率；keep：0 普通 / 128 引线 / 255 刀。
    轮廓合成一路；法线和 keep 只留一半大小（往外多铺一圈，边上取样不会掉）。"""
    h, w = A.shape[:2]
    h2, w2 = (h + 1) // 2, (w + 1) // 2
    pad = lambda a: np.pad(a, [(0, h2 * 2 - h), (0, w2 * 2 - w)] + [(0, 0)] * (a.ndim - 2))
    cov, d = A[..., 3].astype(np.float32) / 255, A[..., 2].astype(np.float32) / 255 * FAR
    s = np.maximum(np.round(d) - 1, 0) + cov
    v = np.where(s <= 1, s * 0.25, 0.25 + 0.75 * np.minimum((s - 1) / (DEEP - 1), 1))
    blk = lambda a: pad(a).reshape((h2, 2, w2, 2) + a.shape[2:])
    c4 = blk(cov)
    n = (blk((A[..., :2].astype(np.float32) - 127.5) * cov[..., None])).sum((1, 3)) / np.maximum(c4.sum((1, 3)), 1e-3)[..., None]
    k = blk(keep).max((1, 3))
    on = c4.sum((1, 3)) > 0
    for _ in range(2):
        q = np.pad(on, 1)
        cnt, sn, sk = np.zeros((h2, w2), np.float32), np.zeros((h2, w2, 2), np.float32), np.zeros((h2, w2), np.uint8)
        pn, pk = np.pad(n, ((1, 1), (1, 1), (0, 0))), np.pad(k, 1)
        for a in (0, 1, 2):
            for b in (0, 1, 2):
                m = q[a:a + h2, b:b + w2]
                cnt += m
                sn += pn[a:a + h2, b:b + w2] * m[..., None]
                sk = np.maximum(sk, pk[a:a + h2, b:b + w2] * m)
        new = ~on & (cnt > 0)
        n[new], k[new] = sn[new] / cnt[new][:, None], sk[new]
        on = on | new
    H = np.full((h2, w2, 4), 255, np.uint8)
    H[..., :2] = np.clip(n + 128, 0, 255)
    H[..., 2] = k
    return [np.clip(v * 255 + 0.5, 0, 255).astype(np.uint8), H]


def _place(hw, groups):
    """hw[i] = 第 i 格的高和宽。一组一组排（同一组挨着放、一定在同一页），高的先放，一页放不下就开下一页。
    返回 ({格: (第几页, x, y)}, [每页多大, ...])。"""
    even = lambda v: (v + 1) // 2 * 2                           # 格子对齐到偶数：一半大小的那张才不会串格
    at, size = {}, []
    p, x, y, row, mx = 0, GAP, GAP, 0, 0
    for g in sorted(groups, key=lambda g: (-max(hw[i][0] for i in g), -sum(hw[i][1] for i in g), g)):
        h, w = max(even(hw[i][0]) for i in g), sum(even(hw[i][1]) + GAP for i in g)
        assert w + GAP <= PAGE and h + GAP * 2 <= PAGE, "第 %s 格 %d×%d，一页放不下" % (g, w, h)
        if x + w > PAGE:
            x, y, row = GAP, y + row + GAP, 0
        if y + h + GAP > PAGE:
            size.append((mx, y + row + GAP))
            p, x, y, row, mx = p + 1, GAP, GAP, 0, 0
        for i in g:
            at[i] = (p, x, y)
            x += even(hw[i][1]) + GAP
        row, mx = max(row, h), max(mx, x)
    size.append((mx, y + row + GAP))
    return at, [(min((w + 3) // 4 * 4, PAGE), min((h + 3) // 4 * 4, PAGE)) for w, h in size]


def pages(cells, orgs, px_per_m, mate=None):
    """cells[i] = squeeze() 出来的一对，orgs[i] = 脚底在这一格里的位置。
    mate = {飞在外面的刀那一格: 同一帧身子那一格}：游戏里刀和身子共用一张图，两格一定排在同一页。"""
    mate = mate or {}
    hw = [c[0].shape[:2] for c in cells]
    at, size = _place(hw, [[i] for i in range(len(cells))])
    if any(at[i][0] != at[j][0] for i, j in mate.items()):      # 分开排更省地方；分到两页去了才绑在一起排
        at, size = _place(hw, [[j] + [i for i in mate if mate[i] == j] for j in range(len(cells)) if j not in mate])
    out = []
    for q, (W, H) in enumerate(size):
        for j, nm in enumerate(("%d" % q, "%d_n" % q)):
            f = 2 if j else 1
            sh = np.zeros((H // f, W // f) + cells[0][j].shape[2:], np.uint8)
            if j:
                sh[..., :2] = 128
                sh[..., 3] = 255
            for i, (p, x, y) in at.items():
                if p == q:
                    a = cells[i][j]
                    sh[y // f:y // f + a.shape[0], x // f:x // f + a.shape[1]] = a
            out.append((nm, sh))
    rects = [[*at[i], c[0].shape[1], c[0].shape[0], int(o[0]), int(o[1])] for i, (c, o) in enumerate(zip(cells, orgs))]
    return dict(pages=[list(s) for s in size], rects=rects, px_per_m=px_per_m, edge_px=DEEP), out


_TODO = []


def _write(j):
    path, a = _TODO[j]
    Image.fromarray(a).save(path, compress_level=6)


def save(sheets, prefix, procs=1):
    """存成 <prefix>_<后缀>.png；上一次烘的页数多，多出来的旧页删掉。"""
    global _TODO
    _TODO = [("%s_%s.png" % (prefix, nm), a) for nm, a in sheets]
    if procs > 1:
        with mp.get_context("fork").Pool(procs) as pool:
            pool.map(_write, range(len(_TODO)), chunksize=1)
    else:
        for j in range(len(_TODO)):
            _write(j)
    done = [f for f, _ in _TODO]
    _TODO = []
    for f in glob.glob(glob.escape(prefix) + "_*.png"):
        if f not in done and f[len(prefix) + 1:-4].replace("_n", "").isdigit():
            os.remove(f)
    return done


def convert_act(d):
    path = os.path.join(d, "act.json")
    act = json.load(open(path, encoding="utf-8"))
    o = act.get("oil")
    if o is None or "pages" in o:
        print(d, "不用换")
        return
    T, K = (np.asarray(Image.open(os.path.join(d, f))) for f in ("oil.png", "oil_keep.png"))
    fly = [(i, f) for i, f in enumerate(o.get("fly", [])) if f]
    R = o["rects"] + [f for _, f in fly]
    cut = lambda a, r: a[r[1]:r[1] + r[3], r[0]:r[0] + r[2]]
    act["oil"], sheets = pages([squeeze(cut(T, r), cut(K, r)) for r in R], [r[4:6] for r in R], o["px_per_m"],
                               {len(o["rects"]) + a: i for a, (i, _) in enumerate(fly)})
    if "fly" in o:
        new = act["oil"]["rects"]
        act["oil"]["fly"] = [None] * len(o["rects"])
        for (i, f), r in zip(fly, new[len(o["rects"]):]):
            act["oil"]["fly"][i] = r + [f[6]]
        act["oil"]["rects"] = new[:len(o["rects"])]
    act["格式"] = 2
    save(sheets, os.path.join(d, "oil"))
    import bake3
    with open(path, "w", encoding="utf-8") as f:
        f.write(bake3.dumps(act))
    for f in ("oil.png", "oil_keep.png"):
        os.remove(os.path.join(d, f))
    print("%-24s %.0f MB → %.0f MB（显存）" % (d, T.shape[0] * T.shape[1] * 5 / 1e6, sum(w * h for w, h in act["oil"]["pages"]) * 2 / 1e6))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for d in sys.argv[1:]:
        convert_act(d.rstrip("/"))
