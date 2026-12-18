"""刀谱九招的逐帧对照图 + 逐帧硬约束检查（12-18 补过程图时用）。

    .venv/bin/python blender/anim/anim_sheet.py --out 目录 [--only duanshui,nilin]

每招一行，按 moves_blade_anim.ANIMS 的帧序：
  上半  约 1080p 绘画尺寸（主角约 180px 高），每格淡淡垫着上一帧的剪影，看动作往哪边走；
        最后一格是“刀走过的路”：从蓄势到过冲，每一帧的刀叠在一起（越晚越深），不靠刀光看刀是怎么过去的。
  下半  游戏里的真实像素大小（60px 高），放大 3 倍最近点，看小尺寸下读不读得出来。
每帧都过一遍 pose_rules.check（补的过程帧 kind = mid：只查手腕不过额、刀不竖、不怼脸、不穿腰这几条全局红线）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import moves_blade_anim as MBA                    # noqa: E402
from hero_render import HeroRenderer              # noqa: E402
from pose_rules import check                      # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--only", default="")
ap.add_argument("--ppm", type=float, default=180.0 / 1.75)
ap.add_argument("--pages", type=int, default=1)
args = ap.parse_args([a for a in sys.argv[1:] if a != "--"])
OUT = os.path.abspath(args.out)
os.makedirs(OUT, exist_ok=True)

R = HeroRenderer()
PPM = args.ppm
PIX_PPM = R.spec_j["px_per_m"]
FOG = np.array([150, 154, 160], np.uint8)
UNDER = np.array([112, 116, 122], np.uint8)
GROUND = np.array([70, 74, 80], np.uint8)
GHOST = np.array([128, 132, 139], np.uint8)
BLADE_IDS = (R.mid["blade"], R.mid["blade_edge"], R.mid["hilt"])


def font(size):
    for p in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def prepared(a):
    """和 bake_blade.prepare 一样：踩地的帧踩实，空中的帧最低的脚尖贴着原点；位移不画（每格原点对齐）。"""
    poses = R.prepare(a["frames"], ground=a["ground"], plant=True)
    out = []
    for p, g in zip(poses, a["ground"]):
        q = dict(p)
        q["root"] = (0.0, q["root"][1]) if g else (0.0, 0.0)
        if not g:
            q = R.poser.grounded(q)
        out.append((q, p))
    return out


only = [s for s in args.only.split(",") if s]
names = [n for n in MBA.ANIMS if not only or n in only]
CW, CH = int(3.4 * PPM), int(2.9 * PPM)
OX, OY = int(1.3 * PPM), int(2.6 * PPM)
PW, PH, POX, POY, PZ = 192, 128, 80, 118, 3
report, all_fails, strips = {}, [], []
f_big, f_small = font(17), font(15)
for name in names:
    a = MBA.ANIMS[name]
    pp = prepared(a)
    n = len(pp)
    rend = [R.render(q, PPM, (CW, CH), (OX, OY)) for q, _ in pp]
    pix = [R.render_pixel(q, (PW, PH), (POX, POY)) for q, _ in pp]
    back = any(bool(q.get("back")) for q, _ in pp)
    cells, rep = [], []
    for i, ((img, ids, info), (q, full)) in enumerate(zip(rend, pp)):
        cell = np.empty((CH, CW, 3), np.uint8)
        cell[:] = FOG
        cell[OY:] = UNDER
        cell[OY:OY + 2] = GROUND
        if i > 0:
            cell[rend[i - 1][1] > 0] = GHOST
        m_ = img[..., 3] > 0
        cell[m_] = img[..., :3][m_]
        if a["ground"][i]:
            cell[OY + 2:] = UNDER
            cell[OY:OY + 2] = GROUND
        cells.append(cell)
        kind = a["kinds"][i]
        meas, fails = check(R, full, kind if kind in ("pre", "hit", "over", "rest", "land", "fall") else "mid",
                            a["ground"][i], MBA.BEATS[name]["free"], shot=(ids, info, OY))
        rep.append({"label": a["labels"][i], "kind": kind, "ticks": a["ticks"][i],
                    "measure": {k: round(float(v), 3) for k, v in meas.items()}, "fails": fails})
        for f_ in fails:
            all_fails.append(f"{a['name']} {i}·{a['labels'][i]}：{f_}")
    # 刀走过的路：蓄势（第一个 pre）到第一个过冲，每帧的刀叠起来
    path = np.empty((CH, CW, 3), np.uint8)
    path[:] = FOG
    path[OY:] = UNDER
    path[OY:OY + 2] = GROUND
    k0 = next((i for i, k in enumerate(a["kinds"]) if k == "pre"), 0)
    k1 = next((i for i, k in enumerate(a["kinds"]) if k in ("over", "land")), n - 1)
    seq = list(range(k0, k1 + 1))
    hit_i = next((i for i in seq if a["kinds"][i] in ("hit", "land")), seq[-1])
    body = rend[hit_i][1] > 0
    path[body & ~np.isin(rend[hit_i][1], BLADE_IDS)] = GHOST
    for j, i in enumerate(seq):
        t = j / max(1, len(seq) - 1)
        col = np.array([200 - 170 * t, 196 - 166 * t, 186 - 150 * t], np.float32).astype(np.uint8)
        bl = np.isin(rend[i][1], BLADE_IDS)
        path[bl] = col
    strip = np.concatenate(cells + [path], 1)
    big = Image.fromarray(strip)
    d = ImageDraw.Draw(big)
    for i in range(n):
        lab = "%d·%s %df" % (i, a["labels"][i], a["ticks"][i])
        bad = rep[i]["fails"]
        new = a["labels"][i] in MBA.ADDED_12_18.get(name, [])
        if new:
            d.rectangle((i * CW + 1, 1, (i + 1) * CW - 2, CH - 2), outline=(196, 128, 40), width=3)
            lab += "  新补"
        d.text((i * CW + 6, 4), lab, fill=(150, 20, 20) if bad else ((150, 84, 10) if new else (20, 22, 26)), font=f_big)
        if bad:
            d.text((i * CW + 6, 26), "；".join(bad)[:40], fill=(150, 20, 20), font=f_small)
    d.text((n * CW + 6, 4), "刀走过的路（浅→深）", fill=(20, 22, 26), font=f_big)
    d.text((6, CH - 24), a["name"], fill=(20, 22, 26), font=f_big)
    # 下半：真实像素大小
    prow = np.empty((PH * PZ, CW * (n + 1), 3), np.uint8)
    prow[:] = 232
    for i in range(n):
        c = np.empty((PH, PW, 3), np.uint8)
        c[:] = FOG
        c[POY:] = UNDER
        al = pix[i][..., 3] > 0
        c[al] = pix[i][..., :3][al]
        z = np.asarray(Image.fromarray(c).resize((PW * PZ, PH * PZ), Image.NEAREST))
        s0 = max(0, POX * PZ - OX)                 # 和上半格子同一个原点
        w = min(PW * PZ - s0, CW)
        prow[:, i * CW:i * CW + w] = z[:, s0:s0 + w]
    strips.append(np.concatenate([np.asarray(big), prow], 0))
    Image.fromarray(strips[-1]).save(os.path.join(OUT, f"逐帧_{name}.png"))
    report[name] = rep
    print(name, n, "帧", "没过：" + "；".join(f for f in all_fails if f.startswith(a["name"])) if any(
        f.startswith(a["name"]) for f in all_fails) else "全过", flush=True)
W = max(s.shape[1] for s in strips)
sheet = np.full((sum(s.shape[0] for s in strips) + 8 * len(strips), W, 3), 232, np.uint8)
y = 0
for s in strips:
    sheet[y:y + s.shape[0], :s.shape[1]] = s
    y += s.shape[0] + 8
tag = "_".join(names) if only else "全部"
Image.fromarray(sheet).save(os.path.join(OUT, f"逐帧_{tag}.png"))
if args.pages > 1:                                 # 分几页存（一页几招），给人看的图别太长
    per = (len(strips) + args.pages - 1) // args.pages
    for k in range(args.pages):
        part = strips[k * per:(k + 1) * per]
        if not part:
            continue
        pw = max(s_.shape[1] for s_ in part)
        pg = np.full((sum(s_.shape[0] for s_ in part) + 8 * len(part), pw, 3), 232, np.uint8)
        y = 0
        for s_ in part:
            pg[y:y + s_.shape[0], :s_.shape[1]] = s_
            y += s_.shape[0] + 8
        Image.fromarray(pg).save(os.path.join(OUT, f"第{k + 1}页_{'、'.join(MBA.ANIMS[n]['name'].split()[-1] for n in names[k * per:(k + 1) * per])}.png"))
with open(os.path.join(OUT, f"逐帧_{tag}.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
print("硬约束没过的：" + ("无" if not all_fails else "\n  " + "\n  ".join(all_fails)))
