"""主角刀谱的关键姿势图：每招一条，几拍极致姿势并排，带上一拍的淡影和真实前移距离。

    blender-py pose_sheet_hero.py [--out 目录] [--only duanshui,nilin] [--ppm 120] [--pages 3]

输出：
    <目录>/单招/<招>.png          每招一条（自己挑姿势时看这个）
    <目录>/关键姿势_第N页.png      每页 --pages 招，给人看
    <目录>/poses.json             每拍刀柄、刀尖的位置和“刀露出来多少”

图怎么读：深色人形 = 这一拍；浅灰影子 = 上一拍（看得出这一拍甩了多远）；
金色短杠标的是判定爆发那一拍，这一拍要过“刀、手臂、躯干分得开”的红线。
人往右的位移是真的（按 root 的米数画），所以弓步、滑刺冲出去多远一眼能看到。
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
from hero_render import HeroRenderer      # noqa: E402
import moves_blade as MB                  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=os.path.join(HERE, "..", "protagonist", "v4", "pose_sheet"))
ap.add_argument("--only", default="")
ap.add_argument("--ppm", type=float, default=120.0)
ap.add_argument("--pages", type=int, default=3)
args = ap.parse_args([a for a in sys.argv[1:] if a != "--"])
OUT = os.path.abspath(args.out)
os.makedirs(os.path.join(OUT, "单招"), exist_ok=True)
PPM = args.ppm

FOG = np.array([150, 154, 160], np.uint8)          # 雨雾底，V≈5.9
GHOST = np.array([126, 130, 137], np.uint8)        # 上一拍的淡影
GROUND = np.array([70, 74, 80], np.uint8)
UNDER = np.array([112, 116, 122], np.uint8)
INK = (28, 30, 34)
GOLD = (255, 219, 112)                             # 08 色板 vfx_parry_gold
PAPER = (232, 233, 235)


def font(size):
    for p in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "C:/Windows/Fonts/msyh.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


R = HeroRenderer()
BLADE_IDS = (R.mid["blade"], R.mid["blade_edge"])
ARM_IDS = (R.mid["sleeve"], R.mid["guard"], R.mid["thread_arm"], R.mid["skin"])

only = [s for s in args.only.split(",") if s]
moves = [m for m in MB.MOVES if not only or m["key"] in only]
report = {}
strips = []
pixel_cells = []          # 判定爆发帧按游戏里真实大小（60px 高）的样子
WALL = np.array([72, 78, 86], np.uint8)            # 中景墙 V≈3.1（08 §2.1：2.5–4.8）
FLOOR = np.array([30, 33, 38], np.uint8)
PX_W, PX_H, PX_OX, PX_OY, PX_UP = 160, 176, 56, 160, 3
for m in moves:
    poses = R.prepare([b[1] for b in m["beats"]], ground=m["ground"])
    # 先在一张足够大的画布上画，再按这一招所有拍的并集裁边（保留真实位移）
    cw, ch = int(7.0 * PPM), int(4.6 * PPM)
    ox, oy = int(2.2 * PPM), int(4.2 * PPM)
    rend = [R.render(p, PPM, (cw, ch), (ox, oy)) for p in poses]
    union = np.zeros((ch, cw), bool)
    for img, ids, _ in rend:
        union |= ids > 0
    xs = np.where(union.any(0))[0]
    ys = np.where(union.any(1))[0]
    pad = int(0.22 * PPM)
    x0, x1 = max(0, xs[0] - pad), min(cw, xs[-1] + pad)
    min_w = int(2.5 * PPM)                         # 太窄的格子底下的字会挤到一起
    if x1 - x0 < min_w:
        grow = (min_w - (x1 - x0)) // 2
        x0, x1 = max(0, x0 - grow), min(cw, x1 + grow)
    y0 = max(0, ys[0] - pad)
    y1 = min(ch, oy + int(0.16 * PPM))
    w, h = x1 - x0, y1 - y0
    gy = oy - y0
    cells = []
    rep = []
    for i, (img, ids, info) in enumerate(rend):
        cell = np.empty((h, w, 3), np.uint8)
        cell[:] = FOG
        cell[gy:] = UNDER
        cell[gy:gy + 2] = GROUND
        if i > 0:
            g = rend[i - 1][1][y0:y1, x0:x1] > 0
            cell[g] = GHOST
        a = img[y0:y1, x0:x1, 3] > 0
        cell[a] = img[y0:y1, x0:x1, :3][a]
        cells.append(cell)
        blade_px = int(np.isin(ids, BLADE_IDS).sum())
        rep.append({"beat": m["beats"][i][0], "hilt": [round(v - o, 1) for v, o in zip(info["hilt"], (x0, y0))],
                    "tip": [round(v - o, 1) for v, o in zip(info["tip"], (x0, y0))],
                    "blade_px": blade_px, "root_m": [round(float(v), 3) for v in poses[i]["root"]]})
    report[m["key"]] = rep
    for i in m["hit"]:
        q = dict(poses[i])
        q["root"] = (0.0, q["root"][1])            # 小图里不画前移，免得冲出格子
        px = R.render_pixel(q, (PX_W, PX_H), (PX_OX, PX_OY))
        cell = np.empty((PX_H, PX_W, 3), np.uint8)
        cell[:] = WALL
        cell[PX_OY:] = FLOOR
        a = px[..., 3] > 0
        cell[a] = px[..., :3][a]
        name = m["name"] + ("" if len(m["hit"]) == 1 else " · " + m["beats"][i][0].replace("爆发", "").strip("·"))
        pixel_cells.append((name, cell))
    head_h, foot_h, gap = 58, 34, 10
    W = w * len(cells) + gap * (len(cells) - 1) + 24
    strip = Image.new("RGB", (W, head_h + h + foot_h + 14), PAPER)
    d = ImageDraw.Draw(strip)
    d.text((12, 6), m["name"], font=font(26), fill=INK)
    tw = d.textlength(m["name"], font=font(26))
    d.text((12 + tw + 16, 14), f"{m['how']}　·　{m['old']}", font=font(16), fill=(70, 74, 82))
    d.text((12, 36), m["timing"], font=font(14), fill=(96, 100, 108))
    for i, cell in enumerate(cells):
        x = 12 + i * (w + gap)
        strip.paste(Image.fromarray(cell), (x, head_h))
        label = m["beats"][i][0]
        hit = i in m["hit"]
        if hit:
            d.rectangle([x, head_h + h + 4, x + w - 1, head_h + h + 9], fill=GOLD)
        dx = poses[i]["root"][0] - poses[0]["root"][0]
        extra = f"　前移 {dx:.2f} 米" if abs(dx) > 0.04 else ""
        d.text((x + 2, head_h + h + 12), label + ("（判定）" if hit else "") + extra, font=font(16),
               fill=INK if hit else (80, 84, 92))
    strip.save(os.path.join(OUT, "单招", m["key"] + ".png"))
    strips.append(strip)
    print("sheet", m["key"], strip.size)

if not only:
    n = args.pages
    for pi in range(0, len(strips), n):
        part = strips[pi:pi + n]
        W = max(s.width for s in part)
        H = sum(s.height for s in part) + 12 * (len(part) - 1) + 62
        page = Image.new("RGB", (W, H), PAPER)
        d = ImageDraw.Draw(page)
        d.text((12, 8), f"主角刀谱 · 关键姿势（第 {pi // n + 1} 页）", font=font(22), fill=INK)
        d.text((12, 36), "深色 = 这一拍　浅影 = 上一拍　金杠 = 判定爆发帧（要过“刀、手臂、躯干分得开”）　位移按真实距离画",
               font=font(14), fill=(96, 100, 108))
        y = 62
        for s in part:
            page.paste(s, (0, y))
            y += s.height + 12
        page.save(os.path.join(OUT, f"关键姿势_第{pi // n + 1}页.png"))
if not only and pixel_cells:
    cols = 4
    rows_n = (len(pixel_cells) + cols - 1) // cols
    cw_, ch_ = PX_W * PX_UP, PX_H * PX_UP
    page = Image.new("RGB", (cols * (cw_ + 10) + 14, 62 + rows_n * (ch_ + 40)), PAPER)
    d = ImageDraw.Draw(page)
    d.text((12, 8), "判定爆发帧 · 游戏里的真实大小（主角 60 像素高，这里放大 3 倍）", font=font(22), fill=INK)
    d.text((12, 36), "背景是像素房间中景墙的明度。看的是：缩到这么小以后，刀、手臂、躯干还分不分得开。",
           font=font(14), fill=(96, 100, 108))
    for k, (name, cell) in enumerate(pixel_cells):
        x = 12 + (k % cols) * (cw_ + 10)
        y = 62 + (k // cols) * (ch_ + 40)
        big = Image.fromarray(cell).resize((cw_, ch_), Image.NEAREST)
        page.paste(big, (x, y))
        d.text((x + 2, y + ch_ + 6), name, font=font(18), fill=INK)
    page.save(os.path.join(OUT, "判定帧_游戏实际大小.png"))
with open(os.path.join(OUT, "poses.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
print("done", OUT)
