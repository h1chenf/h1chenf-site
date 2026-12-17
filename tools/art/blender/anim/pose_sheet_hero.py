"""主角刀谱的关键姿势图：每招一条，几拍极致姿势并排，带上一拍的淡影和真实前移距离。

    blender-py pose_sheet_hero.py [--out 目录] [--only duanshui,nilin] [--ppm 120] [--pages 3]

输出：
    <目录>/单招/<招>.png          每招一条（自己挑姿势时看这个）
    <目录>/关键姿势_第N页.png      每页 --pages 招，给人看
    <目录>/关键姿势_第4页_实际大小180px.png   判定帧按 1080p 绘画管线的真实大小（主角约 180px 高）
    <目录>/poses.json             每拍量出来的数和硬约束检查结果（pose_rules.py）
每格底下第二行是量出来的数：倾 = 脊柱前倾，拧 = 水平拧转（+ 是握刀肩在前），沉 = 骨盆比站直低多少，
腕 = 手腕在额头下方多少。没过硬约束的会用红字写出来，脚本最后也会列一遍。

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
from pose_rules import check, clones      # noqa: E402
from blade_fx import trail_layers, over as fx_over   # noqa: E402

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
hits = []                 # 判定爆发帧的剪影，两两比撞不撞脸
real_cells = []           # 判定爆发帧按 1080p 绘画管线的真实大小（主角约 180px 高，1:1）
REAL_PPM = 180.0 / 1.75
RW, RH, ROX, ROY, RSS = 470, 330, 165, 292, 3
all_fails = []
for m in moves:
    poses = R.prepare([b[1] for b in m["beats"]], ground=m["ground"], plant=True)
    # 先在一张足够大的画布上画，再按这一招所有拍的并集裁边（保留真实位移）
    cw, ch = int(7.0 * PPM), int(4.6 * PPM)
    ox, oy = int(2.2 * PPM), int(4.2 * PPM)
    rend = [R.render(p, PPM, (cw, ch), (ox, oy)) for p in poses]
    fxs = []
    for i, p in enumerate(poses):
        spec = m["fx"].get(m["beats"][i][0])
        fxs.append(trail_layers(R, p, spec, PPM, (cw, ch), (ox, oy), ss=2) if spec else None)
    union = np.zeros((ch, cw), bool)
    for (img, ids, _), fl in zip(rend, fxs):
        union |= ids > 0
        if fl:
            union |= (fl[0][..., 3] > 40) | (fl[1][..., 3] > 40)      # 刀光也算进裁边范围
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
    x0 = max(x0, x1 - int(4.6 * PPM))                # 回马那一圈刀光很宽，别把格子撑得太大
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
        fxl = fxs[i]
        if fxl:
            cell = fx_over(cell.astype(np.float32), fxl[0][y0:y1, x0:x1])
        a = img[y0:y1, x0:x1, 3] > 0
        cell[a] = img[y0:y1, x0:x1, :3][a]
        if fxl:
            cell = np.clip(fx_over(cell.astype(np.float32), fxl[1][y0:y1, x0:x1]) + 0.5, 0, 255).astype(np.uint8)
        cell[gy + 2:] = UNDER                      # 地面盖在最上面：扎进地里的刀尖看不见
        cell[gy:gy + 2] = GROUND
        cells.append(cell)
        blade_px = int(np.isin(ids, BLADE_IDS).sum())
        rep.append({"beat": m["beats"][i][0], "hilt": [round(v - o, 1) for v, o in zip(info["hilt"], (x0, y0))],
                    "tip": [round(v - o, 1) for v, o in zip(info["tip"], (x0, y0))],
                    "blade_px": blade_px, "root_m": [round(float(v), 3) for v in poses[i]["root"]]})
        g = m["ground"][i] if isinstance(m["ground"], (list, tuple)) else m["ground"]
        meas, fails = check(R, poses[i], m["beats"][i][2], g, m["free"], shot=(ids, info, oy))
        rep[-1]["measure"] = {k: round(float(v), 3) for k, v in meas.items()}
        rep[-1]["fails"] = fails
        for f_ in fails:
            all_fails.append(f"{m['name']} · {m['beats'][i][0]}：{f_}")
    report[m["key"]] = rep
    for i in m["hit"]:
        q = dict(poses[i])
        q["root"] = (0.0, q["root"][1])            # 这张图里不画前移，免得冲出格子
        rox = RW - ROX - 70 if q.get("back") else ROX   # 往身后出刀的招，人往右挪，刀才不出格
        big, bids, _ = R.render(q, REAL_PPM * RSS, (RW * RSS, RH * RSS), (rox * RSS, ROY * RSS))
        prem = big.astype(np.float32)
        prem[..., :3] *= prem[..., 3:4] / 255.0
        sm = prem.reshape(RH, RSS, RW, RSS, 4).mean(axis=(1, 3))          # 3×3 平均 = 抗锯齿
        yy = np.linspace(0.0, 1.0, RH)[:, None, None]
        cell = (np.array([172, 176, 180.0]) * (1 - yy) + np.array([138, 143, 149.0]) * yy) * np.ones((RH, RW, 1))
        spec = m["fx"].get(m["beats"][i][0])
        fxl = trail_layers(R, q, spec, REAL_PPM, (RW, RH), (rox, ROY), ss=4) if spec else None
        if fxl:
            cell = fx_over(cell, fxl[0])
        a = sm[..., 3:4] / 255.0
        cell = cell * (1 - a) + sm[..., :3]
        if fxl:
            cell = fx_over(cell, fxl[1])
        cell[ROY:] = np.array([58, 62, 68.0])
        cell[ROY:ROY + 2] = np.array([40, 43, 48.0])
        name = m["name"] + ("" if len(m["hit"]) == 1 else " · " + m["beats"][i][0].replace("爆发", "").strip("·"))
        real_cells.append((name, np.clip(cell + 0.5, 0, 255).astype(np.uint8)))
        small = bids[RSS // 2::RSS, RSS // 2::RSS]
        g = m["ground"][i] if isinstance(m["ground"], (list, tuple)) else m["ground"]
        legs = (small > 0) & ~np.isin(small, BLADE_IDS)
        legs[:max(0, int(ROY - rep[i]["measure"]["pelvis_h"] * REAL_PPM))] = False
        mask = small > 0
        if rox != ROX:                              # 比撞脸时原点要对齐：把挪过的格子挪回去
            mask, legs = (np.roll(v, ROX - rox, axis=1) for v in (mask, legs))
            mask[:, ROX - rox:] = False
            legs[:, ROX - rox:] = False
        hits.append({"name": name, "move": m["key"], "mask": mask, "legs": legs, "ground": bool(g),
                     "stride": rep[i]["measure"]["stride"], "lead": rep[i]["measure"]["lead"]})
    head_h, foot_h, gap = 58, 58, 10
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
        ms, fl = rep[i]["measure"], rep[i]["fails"]
        line = f"倾 {ms['lean']:.0f}°　拧 {ms['twist']:+.0f}°"
        if "pelvis_drop" in ms:
            line += f"　沉 {ms['pelvis_drop'] * 100:.0f}cm"
        line += f"　腕在额下 {ms['wrist_below_forehead'] * 100:.0f}cm"
        d.text((x + 2, head_h + h + 34), line, font=font(13), fill=(110, 114, 122))
        if fl:
            d.text((x + 2, head_h + h + 52), "没过：" + "；".join(fl), font=font(13), fill=(190, 60, 50))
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
        d.text((12, 36), "深色 = 这一拍　浅影 = 上一拍　金杠 = 判定爆发帧，带刀光（素白）　位移按真实距离画",
               font=font(14), fill=(96, 100, 108))
        y = 62
        for s in part:
            page.paste(s, (0, y))
            y += s.height + 12
        page.save(os.path.join(OUT, f"关键姿势_第{pi // n + 1}页.png"))
if not only and real_cells:
    cols = 4
    rows_n = (len(real_cells) + cols - 1) // cols
    page = Image.new("RGB", (cols * (RW + 10) + 14, 66 + rows_n * (RH + 54)), PAPER)
    best, bad = clones(hits)
    all_fails.extend(bad)
    d = ImageDraw.Draw(page)
    d.text((12, 8), "主角刀谱 · 关键姿势（第 4 页）判定爆发帧 · 1080p 绘画管线的实际大小（主角约 180 像素高，1:1 不放大）",
           font=font(22), fill=INK)
    d.text((12, 38), "看的是：按游戏里真实大小摆在雨雾底上，刀、手臂、躯干分不分得开，招和招之间撞不撞脸。请按 100% 看这张图。",
           font=font(14), fill=(96, 100, 108))
    for k, (name, cell) in enumerate(real_cells):
        x = 12 + (k % cols) * (RW + 10)
        y = 66 + (k // cols) * (RH + 54)
        page.paste(Image.fromarray(cell), (x, y))
        d.text((x + 2, y + RH + 6), name, font=font(17), fill=INK)
        h_ = hits[k]
        who, w_, _ = best[name]
        note = (f"{'右' if h_['lead'] > 0 else '左'}脚在前 · 步幅 {h_['stride'] * 100:.0f}cm　" if h_["ground"] else "空中　")
        note += f"最像「{who}」，剪影重合 {w_ * 100:.0f}%"
        d.text((x + 2, y + RH + 30), note, font=font(13), fill=(110, 114, 122))
    page.save(os.path.join(OUT, "关键姿势_第4页_实际大小180px.png"))
with open(os.path.join(OUT, "poses.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
print("done", OUT)
print("硬约束没过的：" + ("无" if not all_fails else ""))
for f_ in all_fails:
    print("  没过：", f_)
