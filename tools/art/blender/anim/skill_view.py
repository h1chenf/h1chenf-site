"""摆 skills3.py、skills4.py 的动作时用的看图工具：灰模逐格图，外加自检和姿势数。只给做动作的人看，不是交付画面。

  python skill_view.py chansi out.png --r 20,44,1 --cols 13                 # 编排 tick 20–44，每 1 tick 一格
  python skill_view.py fanyao out.png --t 35,38,41 --ppm 170 --w 420 --h 560 # 只看这几格，放大
  python skill_view.py chuanzhen out.png --t 43 --view "0,0;90,0;0,60"       # 侧面、正面、俯看
  python skill_view.py chansi --check                                         # 不出图，打印自检和蓄势/砍中的姿势数

红框是砍中那一刻。格子左上角：编排 tick，# 后面是成片 tick（加了顿帧以后的）。
"""
from __future__ import annotations

import argparse
import json
import math

import numpy as np
from PIL import Image, ImageDraw

from body3 import Body, Rig3
from skills3 import MOVES as M3
from skills4 import MOVES as M4

MOVES = {**M3, **M4}

SS = 2
GREY = [120, 60, 170, 200, 90, 110, 150, 120, 150, 80, 70, 190, 235, 140]            # 各材质的灰度，只为分得清衣服、脸、刀
GROUND = 0.88                                                                          # 地面在格子里的高度


def camera(yaw, pitch):
    """yaw 0 = 游戏里的侧视，90 = 从正面看；pitch = 往下俯多少度。返回右、上、朝镜头三个方向。"""
    a, p = math.radians(yaw), math.radians(pitch)
    r = np.array([math.cos(a), math.sin(a), 0.0])
    t = np.array([math.sin(a), -math.cos(a), 0.0]) * math.cos(p) + np.array([0, 0, 1.0]) * math.sin(p)
    return r, np.cross(t, r), t


def cell(rig, st, view, a, tris, mats, text, hit, rope=None):
    r, u, t = camera(*view)
    im = Image.new("RGB", (a.w * SS, a.h * SS), (150, 154, 160) if a.ink else (60, 62, 70))
    d = ImageDraw.Draw(im)
    gy, k = GROUND * a.h * SS, a.ppm * SS
    hip = st["head"][rig.i["hips"]] * np.array([1.0, 1.0, 0.0])
    d.line([(0, gy), (a.w * SS, gy)], fill=(110, 112, 120), width=2)
    for m in np.arange(-6, 12, 0.5):                                                   # 半米一格的刻度，看得出人走了多远
        x = (np.array([m, 0, 0]) - hip) @ r * k + a.w * SS / 2
        d.line([(x, gy), (x, gy + 12)], fill=(200, 160, 90) if m == int(m) else (110, 112, 120), width=2)
    V = np.concatenate(rig.skin(st, st["c"]["fist"])) - hip
    P = np.stack([V @ r * k + a.w * SS / 2, gy - V @ u * k], axis=1)[tris]
    n = np.cross(V[tris[:, 1]] - V[tris[:, 0]], V[tris[:, 2]] - V[tris[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    n *= np.where(n @ t < 0, -1.0, 1.0)[:, None]
    sky = r * 0.30 + u * 0.78 + t * 0.55
    lit = np.array(GREY)[mats] * (0.45 + 0.95 * np.clip(n @ (sky / np.linalg.norm(sky)) * 0.5 + 0.5, 0, 1))
    for q in np.argsort((V @ t)[tris].mean(1)):
        g = 24 if a.ink else int(min(255, lit[q]))
        d.polygon([tuple(v) for v in P[q]], fill=(g, g, g + 4), outline=(g, g, g + 4))
    if rope is not None:
        q = rope - hip
        d.line([(x, y) for x, y in zip(q @ r * k + a.w * SS / 2, gy - q @ u * k)], fill=(230, 120, 60), width=3)
    im = im.resize((a.w, a.h), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.text((5, 3), text, fill=(240, 200, 90))
    if hit:
        d.rectangle([0, 0, a.w - 1, a.h - 1], outline=(230, 60, 50), width=2)
    return im


def posture(rig, m, t):
    """侧面看前倾多少、肩线对正前方拧了多少、骨盆比站着低多少、刀和地面的夹角。"""
    i, st = rig.i, m.frames[m.real(t)]
    H = st["head"]
    spine, sh = H[i["neck"]] - H[i["hips"]], H[i["uarm_L"]] - H[i["uarm_R"]]
    low = m.frames[0]["head"][i["hips"]][2] - H[i["hips"]][2]
    return (f"编排 {t:>5} 成片 {m.real(t):>3}：侧面前倾 {math.degrees(math.atan2(spine[0], spine[2])):4.0f}°，"
            f"肩线朝向 {math.degrees(math.atan2(-sh[0], sh[1])):4.0f}°，骨盆低 {low:5.2f} 米，刀 {math.degrees(math.asin(np.clip(st['d'][2], -1, 1))):4.0f}°"
            + ("  ← 砍中" if t in m.hits else ""))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("move", choices=list(MOVES))
    ap.add_argument("out", nargs="?")
    ap.add_argument("--r", default="0,999,4", help="起,止,步长（编排 tick）")
    ap.add_argument("--t", help="只看这几个编排 tick，逗号隔开")
    ap.add_argument("--view", default="0,0", help="镜头 yaw,pitch，分号隔开可以几个一起看")
    ap.add_argument("--ppm", type=float, default=80, help="1 米多少像素")
    ap.add_argument("--w", type=int, default=200)
    ap.add_argument("--h", type=int, default=240)
    ap.add_argument("--cols", type=int, default=10)
    ap.add_argument("--ink", action="store_true", help="纯剪影")
    ap.add_argument("--check", action="store_true", help="打印自检和姿势数")
    a = ap.parse_args()
    rig = Rig3()
    m = MOVES[a.move](Body(rig))
    m.build()
    if a.check:
        print(json.dumps(m.check(), ensure_ascii=False, indent=1))
        for h in m.hits:
            for t in (h - 5, h, h + 8):
                print(posture(rig, m, t))
    if a.out:
        x0, x1, dx = (float(v) for v in a.r.split(","))
        ts = [float(v) for v in a.t.split(",")] if a.t else list(np.arange(x0, min(x1, m.n - 1) + 1e-6, dx))
        views = [tuple(float(q) for q in v.split(",")) for v in a.view.split(";")]
        tris, mats = np.concatenate([rig.T, rig.ST + len(rig.V)]), np.concatenate([rig.I, rig.SI])
        cells = []
        for t in ts:
            k = min(m.real(t), len(m.frames) - 1)
            cells += [cell(rig, m.frames[k], v, a, tris, mats, f"{t:g}  #{k}", any(abs(t - h) < 0.01 for h in m.hits), m.rope[k]) for v in views]
        sheet = Image.new("RGB", (a.cols * a.w, math.ceil(len(cells) / a.cols) * a.h), (30, 30, 34))
        for j, c in enumerate(cells):
            sheet.paste(c, (j % a.cols * a.w, j // a.cols * a.h))
        sheet.save(a.out)
