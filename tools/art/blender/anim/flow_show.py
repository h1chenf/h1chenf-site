"""单独一招的短片（flow_moves.py 的输出目录 → mp4 + 逐格静图）。和 flow_clip.py 同一种画法：雾灰底、墨色剪影、
地上每 0.25 米一道刻度、脚踩住时脚尖下面一道色杠（右脚橙、左脚蓝）。正常速度放三遍，再 1/4 慢放一遍。

    blender-py flow_show.py --flow 目录 --out 目录 --name 回风 --title "回风" --sub "一行说明" [--x0 -1.45 --ppm 205 --step 3]
"""
from __future__ import annotations

import argparse
import os
import pickle
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from hero_render import HeroRenderer                # noqa: E402
from mathutils import Vector                        # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--flow", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--name", required=True)
ap.add_argument("--title", default="")
ap.add_argument("--sub", default="")
ap.add_argument("--x0", type=float, default=-1.45)
ap.add_argument("--ppm", type=float, default=360.0 / 1.75)
ap.add_argument("--step", type=int, default=3, help="静图每几个 tick 一格")
ap.add_argument("--cols", type=int, default=6)
ap.add_argument("--marks", default="", help="静图上额外的标注：tick:字,tick:字")
args = ap.parse_args([a for a in sys.argv[1:] if a != "--"])
os.makedirs(args.out, exist_ok=True)

PPM, X0 = args.ppm, args.x0
W, ROW = 1280, 440
OX, OY = int(round(-X0 * PPM)), ROW - 50
FOG, GROUND, INK = (150, 154, 160), (118, 121, 128), (28, 30, 34)
COL = {"n": (196, 96, 44), "f": (44, 104, 190)}


def font(sz):
    for p in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


F_BIG, F_SM = font(22), font(15)
R = HeroRenderer()
D = pickle.load(open(os.path.join(args.flow, "frames.pkl"), "rb"))
frames, probe, hits = D["frames"], D["probe"], list(D["hits"])
for p in frames:
    for k in list(p):
        if k.startswith("_dir_"):
            p[k] = Vector(p[k])
N = len(frames)

bg = Image.new("RGB", (W, ROW), FOG)
d = ImageDraw.Draw(bg)
d.rectangle([0, OY, W, ROW], fill=GROUND)
x = int(np.ceil(X0 / 0.25)) * 0.25
while OX + x * PPM < W:
    px = OX + x * PPM
    big = abs(x - round(x)) < 1e-6
    d.line([(px, OY + 1), (px, OY + (16 if big else 7))], fill=(84, 87, 94), width=2 if big else 1)
    x += 0.25
d.text((16, 12), args.title, font=F_BIG, fill=INK)
d.text((16, 42), args.sub, font=F_SM, fill=(60, 62, 68))

imgs = []
for i, p in enumerate(frames):
    rgba = R.render(p, PPM * 2, (W * 2, ROW * 2), (OX * 2, OY * 2))[0]
    a = Image.fromarray(rgba[..., 3]).resize((W, ROW), Image.LANCZOS)
    im = Image.new("RGBA", (W, ROW), INK + (0,))
    im.putalpha(a)
    imgs.append(im)
    if i % 20 == 0:
        print(args.name, i, "/", N, flush=True)


def compose(t, slow):
    im = bg.copy()
    im.paste(imgs[t], (0, 0), imgs[t])
    dr = ImageDraw.Draw(im)
    for s in "nf":
        xx, zz = probe[t]["toe_" + s]
        if zz < 0.012:
            dr.line([(OX + xx * PPM, OY + 20), (OX + xx * PPM, OY + 38)], fill=COL[s], width=3)
    near = [h for h in hits if 0 <= t - h < (3 if slow else 6)]
    if near:
        lab = f"第 {hits.index(near[0]) + 1} 刀砍中" if len(hits) > 1 else "砍中"
        dr.text((W - 150, 12), lab, font=F_BIG, fill=INK)
    if slow:
        dr.text((W - 150, 44), f"慢放 1/4   tick {t}", font=F_SM, fill=(60, 62, 68))
    return im


order = []
for _ in range(3):
    order += [(t, False) for t in range(N)] + [(N - 1, False)] * 24
order += [(t, True) for t in range(N) for _ in range(4)] + [(N - 1, True)] * 30
mp4 = os.path.join(args.out, args.name + ".mp4")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{ROW}",
                       "-r", "60", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium",
                       "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
cache = {}
for t, slow in order:
    if (t, slow) not in cache:
        cache[(t, slow)] = compose(t, slow).tobytes()
    ff.stdin.write(cache[(t, slow)])
ff.stdin.close()
ff.wait()
print("写了", mp4, len(order), "帧")

pick = sorted(set(list(range(0, N, args.step)) + [h for h in hits]))
cols = args.cols
cw, ch = W // 2, ROW // 2
sheet = Image.new("RGB", (cw * cols, ch * ((len(pick) + cols - 1) // cols)), FOG)
for k, t in enumerate(pick):
    c = compose(t, True).resize((cw, ch), Image.LANCZOS)
    sheet.paste(c, ((k % cols) * cw, (k // cols) * ch))
sheet.save(os.path.join(args.out, args.name + "_逐格.png"))
