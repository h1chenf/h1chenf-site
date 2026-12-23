"""看招谱（skills5.py）的灰模逐格图，外加自检。只给做动作的人看。

  python score_view.py cuzhu hero out.png --r 0,60,2 --cols 10          # 主角打，编排 tick 0–60，每 2 tick 一格
  python score_view.py cuzhu tailor out.png --t 10,23,38,48 --ppm 90     # 裁缝打同一招
  python score_view.py cuzhu hero out.png --t 23 --view "0,0;90,0;0,70"  # 侧面、正面、俯看
  python score_view.py cuzhu hero --check                                # 只打印自检

灰影子是站着不动的对手（1.75 米），站在招谱写的位置上；红框是出伤害的那一格。
"""
from __future__ import annotations

import argparse
import importlib
import json
import math

import numba as nb
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 14)


@nb.njit(cache=True)
def raster(P, D, col, W, H, img, zb):
    for f in range(P.shape[0]):
        x0, y0, x1, y1, x2, y2 = P[f, 0, 0], P[f, 0, 1], P[f, 1, 0], P[f, 1, 1], P[f, 2, 0], P[f, 2, 1]
        a = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(a) < 1e-9:
            continue
        for j in range(max(0, int(min(y0, y1, y2))), min(H - 1, int(max(y0, y1, y2)) + 1) + 1):
            for i in range(max(0, int(min(x0, x1, x2))), min(W - 1, int(max(x0, x1, x2)) + 1) + 1):
                px, py = i + 0.5, j + 0.5
                w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) / a
                w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) / a
                w2 = 1 - w0 - w1
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6:
                    continue
                d = w0 * D[f, 0] + w1 * D[f, 1] + w2 * D[f, 2]
                if d > zb[j, i]:
                    zb[j, i] = d
                    img[j, i] = col[f]


def camera(yaw, pitch):
    a, p = math.radians(yaw), math.radians(pitch)
    r = np.array([math.cos(a), math.sin(a), 0.0])
    t = np.array([math.sin(a), -math.cos(a), 0.0]) * math.cos(p) + np.array([0, 0, 1.0]) * math.sin(p)
    return r, np.cross(t, r), t


def cell(parts, view, center, ppm, w, h, text="", hit=False, ground=0.88, ss=2):
    """parts = [(V, F, 每面的灰度或颜色)]；center = 画面中间对着世界里哪个 x、y。"""
    r, u, t = camera(*view)
    W, H = w * ss, h * ss
    img = np.full((H, W, 3), 74, np.uint8)
    zb = np.full((H, W), -1e9)
    gy, k = ground * H, ppm * ss
    img[int(gy):] = 60
    sky = r * 0.30 + u * 0.78 + t * 0.55
    sky /= np.linalg.norm(sky)
    c = np.array([center[0], center[1], 0.0])
    for V, F, col in parts:
        Q = V - c
        P = np.stack([Q @ r * k + W / 2, gy - Q @ u * k], 1)[F]
        T = V[F]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        n *= np.where(n @ t < 0, -1.0, 1.0)[:, None]
        q = 0.45 + 0.95 * np.clip(n @ sky * 0.5 + 0.5, 0, 1)
        cc = np.asarray(col, float)
        cc = np.repeat(cc[:, None], 3, 1) if cc.ndim == 1 else cc
        raster(P, (Q @ t)[F], np.clip(cc * q[:, None], 0, 255).astype(np.uint8), W, H, img, zb)
    im = Image.fromarray(img).resize((w, h), Image.BOX)
    d = ImageDraw.Draw(im)
    if abs(view[1]) < 1:
        for m in np.arange(-6, 14, 0.5):
            x = (np.array([m, 0, 0]) - c) @ r * ppm + w / 2
            d.line([(x, ground * h), (x, ground * h + (9 if m == int(m) else 4))], fill=(230, 180, 90))
    d.text((5, 3), text, font=FONT, fill=(245, 205, 95))
    if hit:
        d.rectangle([0, 0, w - 1, h - 1], outline=(235, 70, 50), width=2)
    return im


HERO_GREY = np.array([120, 60, 170, 200, 90, 110, 150, 120, 150, 80, 70, 190, 235, 140], float)


def dummy(scale=1.0):
    """站着的对手：主角的身子转过来，浅灰。"""
    from skills5 import stage
    s = stage("hero", "站", 4)
    s.ready(0)
    s.ready(3)
    s.foot("R").plant(4)
    s.foot("L").plant(4)
    s.build()
    V = s.verts(0) * scale
    F, _ = s.mesh()
    n = len(s.r.T)
    return V * np.array([-1.0, -1.0, 1.0]), F[:n]


def book(move):
    """这一招写在哪个招谱里。"""
    for m in ("skills5", "skills_solo", "skills_shadow"):
        q = importlib.import_module(m)
        if move in q.MOVES:
            return q
    raise SystemExit(f"没有这一招：{move}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("move")
    ap.add_argument("who", nargs="?", default="hero")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--r", default="0,999,4")
    ap.add_argument("--t")
    ap.add_argument("--view", default="0,0")
    ap.add_argument("--ppm", type=float, default=80)
    ap.add_argument("--w", type=int, default=230)
    ap.add_argument("--h", type=int, default=230)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--fix", action="store_true", help="镜头不跟人，对着原点")
    ap.add_argument("--nofoe", action="store_true")
    ap.add_argument("--pair", action="store_true", help="对手会挨打（reacts.py），不是站着的影子")
    ap.add_argument("--player", action="store_true", help="BOSS 也按主角的快慢打（看动作用）")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    s = book(a.move).perform(a.move, a.who, player=a.player)
    if a.check or not a.out:
        print(json.dumps(s.m.check(), ensure_ascii=False))
        for q in s.report():
            print(q)
    if a.out:
        x0, x1, dx = (float(v) for v in a.r.split(","))
        ts = [float(v) for v in a.t.split(",")] if a.t else list(np.arange(x0, min(x1, s.n0 - 1) + 1e-6, dx))
        F, col = s.mesh()
        col = HERO_GREY[col] if a.who == "hero" else col
        if a.pair:
            from reacts import react
            v_ = react(a.move, s)
            DF = v_.mesh()[0][:len(v_.r.T)]
        else:
            DV, DF = dummy(s.foe_h / 1.75)
        cells = []
        for t in ts:
            k = min(s.m.real(t), len(s.m.frames) - 1)
            V = s.verts(k)
            fx = s.foe_at(t)
            parts = [(V, F, col)]
            if not a.nofoe and s.foes:
                parts.append((v_.verts(k) if a.pair else DV + np.array([fx[0], fx[1], 0]), DF, np.full(len(DF), 205.0)))
            hip = s.bones(s.m.frames[k])[s.r.i["hips"]]
            c = (0.0 if a.fix else (hip[0] + fx[0]) / 2 if s.foes and not a.nofoe else hip[0], hip[1] if not a.fix else 0.0)
            for v in a.view.split(";"):
                vw = tuple(float(q) for q in v.split(","))
                cells.append(cell(parts, vw, c, a.ppm, a.w, a.h, f"{t:g}  #{k}", any(abs(t - q["t"]) < 0.01 for q in s.hits)))
        n = math.ceil(len(cells) / a.cols)
        sh = Image.new("RGB", (a.cols * a.w, n * a.h), (26, 26, 30))
        for j, c in enumerate(cells):
            sh.paste(c, (j % a.cols * a.w, j // a.cols * a.h))
        sh.save(a.out)
        print(a.out, sh.size)
