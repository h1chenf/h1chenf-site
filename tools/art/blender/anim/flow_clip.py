"""新旧并排短片：上面一排是现在游戏里的三连（逐帧图 + 位移表，照 player.gd 的放法），下面一排是连续运动层做的。

    blender-py flow_clip.py --flow <flow_jjj.py 的输出目录> --old <游戏工程 oil/art/hero 目录> --out 输出目录

两排同一个时间轴（同一 tick 按下、三刀在同样的 tick 砍中）、同一个比例（主角 360px 高）、同一把地面刻度尺
（每 25 厘米一小格、每米一大格），脚下的小竖线标的是“这只脚现在踩在哪”：踩住不动的脚，竖线就该不动。
先按原速放三遍，再放一遍四分之一速。
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from hero_render import HeroRenderer            # noqa: E402
from mathutils import Vector                    # noqa: E402  （bpy 之后才能 import）

ap = argparse.ArgumentParser()
ap.add_argument("--flow", required=True)
ap.add_argument("--old", required=True)
ap.add_argument("--old-table", default=os.path.join(HERE, "flow_old_jjj.json"))
ap.add_argument("--out", required=True)
ap.add_argument("--aa", type=int, default=2)
args = ap.parse_args([a for a in sys.argv[1:] if a != "--"])
os.makedirs(args.out, exist_ok=True)

PPM = 360.0 / 1.75
W, ROW = 1280, 440
X0 = -1.45
OX, OY = int(round(-X0 * PPM)), ROW - 50
FOG = (150, 154, 160)
GROUND = (118, 121, 128)
INK = (28, 30, 34)
COL_N, COL_F = (196, 96, 44), (44, 104, 190)       # 右脚（近侧）橙、左脚（远侧）蓝


def font(sz):
    for p in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "C:/Windows/Fonts/msyh.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


F_BIG, F_SM = font(22), font(15)

def flat(im):
    """两排都画成同一种墨色剪影（游戏里的图集存的是法线，不是颜色；主角本来也是黑剪影），只比动作。"""
    out = Image.new("RGBA", im.size, INK + (0,))
    out.putalpha(im.getchannel("A"))
    return out


# ---------------------------------------------------------------- 新的
D = pickle.load(open(os.path.join(args.flow, "frames.pkl"), "rb"))
frames, probe, hits = D["frames"], D["probe"], D["hits"]
for p in frames:
    for k in list(p):
        if k.startswith("_dir_"):
            p[k] = Vector(p[k])
N = len(frames)
R = HeroRenderer()
new_img, new_feet = [], []
for i, p in enumerate(frames):
    a = args.aa
    rgba, ids, info = R.render(p, PPM * a, (W * a, ROW * a), (OX * a, OY * a))
    im = Image.fromarray(rgba)
    if a > 1:
        im = im.resize((W, ROW), Image.LANCZOS)
    new_img.append(flat(im))
    marks = []
    for s, col in (("n", COL_N), ("f", COL_F)):
        x, z = probe[i]["toe_" + s]
        if z < 0.012:
            marks.append((OX + x * PPM, col))
    new_feet.append(marks)
    if i % 10 == 0:
        print("新", i, "/", N, flush=True)

# ---------------------------------------------------------------- 旧的（照 player.gd：每帧停 ticks 个 tick，位移按 1-(1-k/n)² 摊）
T = json.load(open(args.old_table, encoding="utf-8"))
meta = json.load(open(os.path.join(args.old, "hero.json"), encoding="utf-8"))["anims"]
atlas = {k: Image.open(os.path.join(args.old, k + ".png")).convert("RGBA") for k in T["moves"]}
OLD_K = PPM / T["px_per_m"]


def old_local(move, lt):
    ticks, adv = T["moves"][move]["ticks"], T["moves"][move]["adv_px"]
    s = 0
    for f, n in enumerate(ticks):
        if lt < s + n or f == len(ticks) - 1:
            k = max(1, min(n, lt - s + 1))
            prev = adv[f - 1] if f > 0 else 0.0
            u = 1.0 - k / n
            return f, prev + (adv[f] - prev) * (1.0 - u * u)
        s += n


def old_state(tick):
    base = 0.0
    seq = T["chain"]                        # [[招, 从第几个 tick 开始], ...]
    for j, (move, start) in enumerate(seq):
        nxt = seq[j + 1][1] if j + 1 < len(seq) else 10 ** 9
        if tick < nxt:
            f, a = old_local(move, tick - start)
            return move, f, base + a
        base += old_local(move, nxt - start - 1)[1]


def old_frame(tick):
    move, f, adv = old_state(tick)
    m = meta[move]
    fw, fh, cols = m["frame_w"], m["frame_h"], m["cols"]
    ox, oy = m["origin"]
    cell = atlas[move].crop(((f % cols) * fw, (f // cols) * fh, (f % cols + 1) * fw, (f // cols + 1) * fh))
    x = int(round(OX + adv * OLD_K - ox))
    y = OY - oy
    im = Image.new("RGBA", (W, ROW), (0, 0, 0, 0))
    im.paste(flat(cell), (x, y), cell)
    # 脚踩在哪：贴地那一条里成片的像素（刀尖那种细的不算）
    al = np.array(cell)[..., 3] > 128
    band = al[oy - 9:oy + 3].any(axis=0)
    thick = al[oy - 30:oy + 3].sum(axis=0)
    xs = np.where(band)[0]
    runs = []
    if len(xs):
        s = p = xs[0]
        for v in xs[1:]:
            if v - p > 6:
                runs.append((s, p))
                s = v
            p = v
        runs.append((s, p))
    marks = [(x + e, (70, 70, 74)) for s, e in runs if e - s >= 12 and thick[s:e + 1].max() >= 14]
    return im, marks, (move, f)


OLD_END = T["end"]
old = [old_frame(min(t, OLD_END - 1)) for t in range(N)]
OLD_HITS = T["hits"]


# ---------------------------------------------------------------- 拼
def backdrop(label, sub):
    im = Image.new("RGB", (W, ROW), FOG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, OY, W, ROW], fill=GROUND)
    x = int(np.ceil(X0 / 0.25)) * 0.25
    while OX + x * PPM < W:
        px = OX + x * PPM
        big = abs(x - round(x)) < 1e-6
        d.line([(px, OY + 1), (px, OY + (16 if big else 7))], fill=(84, 87, 94), width=2 if big else 1)
        x += 0.25
    d.text((16, 12), label, font=F_BIG, fill=INK)
    d.text((16, 42), sub, font=F_SM, fill=(60, 62, 68))
    return im


BG_OLD = backdrop("现在游戏里的三连", "逐张图 + 停顿；人往前走靠位移表推")
BG_NEW = backdrop("新做法（同样的关键姿势、同样的节奏）", "每个 tick 都在动；脚踩住就不动，要挪就迈步；胯先动、刀最后到")


def compose(tick, slow):
    out = Image.new("RGB", (W, ROW * 2), FOG)
    for row, (bg, img, marks, hs) in enumerate((
            (BG_OLD, old[tick][0], old[tick][1], OLD_HITS), (BG_NEW, new_img[tick], new_feet[tick], hits))):
        im = bg.copy()
        im.paste(img, (0, 0), img)
        d = ImageDraw.Draw(im)
        for x, col in marks:
            d.line([(x, OY + 20), (x, OY + 38)], fill=col, width=3)
        near = [h for h in hs if 0 <= tick - h < (3 if slow else 6)]
        if near:
            d.text((W - 150, 12), f"第 {hs.index(near[0]) + 1} 刀砍中", font=F_BIG, fill=INK)
        if slow:
            d.text((W - 150, 44), f"慢放 1/4   tick {tick}", font=F_SM, fill=(60, 62, 68))
        out.paste(im, (0, row * ROW))
    ImageDraw.Draw(out).line([(0, ROW), (W, ROW)], fill=(84, 87, 94), width=2)
    return out


order = []
for _ in range(3):
    order += [(t, False) for t in range(N)] + [(N - 1, False)] * 24
order += [(t, True) for t in range(N) for _ in range(4)] + [(N - 1, True)] * 30
mp4 = os.path.join(args.out, "三连_新旧并排.mp4")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{ROW * 2}",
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

# 同一时刻的静图对照（每 3 个 tick 一格），不方便看视频时用
pick = list(range(0, min(N, 81), 3))
cols = 4
cw, ch = W // 2, ROW
sheet = Image.new("RGB", (cw * cols, ch * ((len(pick) + cols - 1) // cols)), FOG)
for k, t in enumerate(pick):
    c = compose(t, True).resize((cw, ch), Image.LANCZOS)
    sheet.paste(c, ((k % cols) * cw, (k // cols) * ch))
sheet.save(os.path.join(args.out, "三连_新旧同刻对照.png"))
for t in [int(v) for v in os.environ.get("FLOW_DUMP", "").split(",") if v]:
    compose(t, True).save(os.path.join(args.out, f"tick_{t:02d}.png"))
