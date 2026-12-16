"""主角精灵的静态预览图（不依赖 Blender，只读 bake_hero.py 的输出）。

    python preview_hero.py 精灵目录 输出目录 [游戏截图.png 脚底y 抹掉旧主角的x0,x1,y0,y1]

出三类图：
    动作总览_1_移动.png / 动作总览_2_战斗.png   每个动作一行（太长自动折行），3 倍放大，离灯远的样子
    近灯远灯对照.png      几个关键帧 × [离灯远 / 灯在前 / 灯在后 / 法线]，6 倍放大
    实机镜头试放.png      （给了游戏截图才出）按 1:1 像素放进 640×360 镜头里，再整体放大 3 倍
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from hero_lighting import lit   # noqa: E402

SP, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
col = np.array(Image.open(os.path.join(SP, "hero_color.png")))
nor = np.array(Image.open(os.path.join(SP, "hero_normal.png")))
meta = json.load(open(os.path.join(SP, "hero_sprites.json"), encoding="utf-8"))
WALL = np.array([72, 78, 86], np.uint8)        # 中景墙 V≈3.1（08 §2.1：2.5–4.8）
GROUND = np.array([30, 33, 38], np.uint8)      # 地面本体 V≈1.3
PAPER = (38, 41, 48)
INK = (214, 216, 220)
NAMES = {
    "idle": "待机（16 帧，这里隔帧显示）", "run": "跑（8 帧循环）", "jump_up": "起跳", "jump_top": "跳到顶",
    "fall": "下落（循环）", "land": "落地", "attack1": "一段·劈（第 3 格打击）", "attack2": "二段·撩（第 3 格打击）",
    "attack3": "三段·力劈（第 4 格打击）", "parry": "架刀（0 死很弱）", "parry_break": "架崩",
    "hurt": "受击", "window": "翻窗（开场）",
}


def font(size):
    for p in ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "C:/Windows/Fonts/msyh.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def frame(a, i, mode="far"):
    fw, fh = a["frame_w"], a["frame_h"]
    y0 = a["row_y"]
    c = col[y0:y0 + fh, i * fw:(i + 1) * fw]
    n = nor[y0:y0 + fh, i * fw:(i + 1) * fw]
    if mode == "raw":
        return c
    if mode == "normal":
        return n
    if mode == "far":
        return lit(c, n, None, 0.0, far=1.0)
    if mode == "front":
        return lit(c, n, (0.85, 0.45), 0.9, far=0.0)
    if mode == "back":
        return lit(c, n, (-0.85, 0.45), 0.9, far=0.0)
    if mode == "top":
        return lit(c, n, (0.35, 0.9), 0.75, far=0.15)
    raise ValueError(mode)


def on_wall(a, sprite, box, dark=False):
    """把一帧画到"中景墙 + 地面"的底上，按 box=(l,t,r,b) 裁。"""
    fw, fh = a["frame_w"], a["frame_h"]
    oy = a["origin"][1]
    cv = np.zeros((fh, fw, 3), np.uint8)
    cv[:] = (40, 40, 44) if dark else WALL
    if not dark and "end_offset_px" in a:
        # 翻窗：原点是窗台。窗台以下是屋墙，真正的地面在落点那一行
        ex, ey = a["end_offset_px"]
        cv[oy:, :a["origin"][0] + 10] = (54, 58, 65)
        cv[oy + ey:] = GROUND
    elif not dark:
        cv[oy:] = GROUND
    m = sprite[..., 3] > 0
    cv[m] = sprite[..., :3][m]
    l, t, r, b = box
    return cv[t:b, l:r]


def extents(a, frames):
    fw, fh = a["frame_w"], a["frame_h"]
    y0 = a["row_y"]
    m = np.zeros((fh, fw), bool)
    for i in frames:
        m |= col[y0:y0 + fh, i * fw:(i + 1) * fw, 3] > 0
    ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
    floor = a["origin"][1] + a.get("end_offset_px", [0, 0])[1]
    return max(xs.min() - 3, 0), max(ys.min() - 3, 0), min(xs.max() + 4, fw), min(max(ys.max() + 4, floor + 4), fh)


# ---------------------------------------------------------------- 动作总览（分两张：移动 / 战斗）
S = 3
MAXW = 1860
GROUPS = [
    ("动作总览_1_移动.png", "移动类", ["idle", "run", "jump_up", "jump_top", "fall", "land", "window"]),
    ("动作总览_2_战斗.png", "战斗类", ["attack1", "attack2", "attack3", "parry", "parry_break", "hurt"]),
]
for fn, gtitle, members in GROUPS:
    blocks = []
    for name in members:
        if name not in meta["anims"]:
            continue
        a = meta["anims"][name]
        idx = list(range(a["frames"]))
        if name == "idle":
            idx = idx[::2]
        box = extents(a, idx)
        tiles = [on_wall(a, frame(a, i, "far"), box) for i in idx]
        tw = tiles[0].shape[1] + 1
        per = max(1, MAXW // (tw * S))
        if len(tiles) > per:                       # 折行时每行放得一样多
            n_rows = -(-len(tiles) // per)
            per = -(-len(tiles) // n_rows)
        rows = []
        for k in range(0, len(tiles), per):
            parts = []
            for t in tiles[k:k + per]:
                parts += [t, np.full((t.shape[0], 1, 3), 104, np.uint8)]
            rows.append(np.concatenate(parts[:-1], 1))
        blocks.append((name, rows))
    H = sum(26 + sum(r.shape[0] * S + 4 for r in rows) + 10 for _, rows in blocks) + 70
    sheet = Image.new("RGB", (MAXW + 40, H), PAPER)
    d = ImageDraw.Draw(sheet)
    d.text((20, 14), f"主角动作总览 · {gtitle} · 60px 高 · 12 帧/秒 · 离灯远时的样子（放大 3 倍）", font=font(22), fill=INK)
    y = 56
    for name, rows in blocks:
        d.text((20, y), f"{NAMES.get(name, name)}", font=font(17), fill=(170, 176, 186))
        y += 26
        for r in rows:
            sheet.paste(Image.fromarray(r).resize((r.shape[1] * S, r.shape[0] * S), Image.NEAREST), (20, y))
            y += r.shape[0] * S + 4
        y += 10
    sheet.crop((0, 0, MAXW + 40, y + 10)).save(os.path.join(OUT, fn))

# ---------------------------------------------------------------- 近灯 / 远灯
S = 6
picks = [("idle", 0), ("run", 2), ("attack1", 2)]
modes = [("far", "离灯远：冷的深墨色"), ("front", "灯在身前：暖光 + 1px 暖轮廓"), ("back", "灯在身后"), ("normal", "法线贴图")]
tiles_rows = []
for name, i in picks:
    a = meta["anims"][name]
    box = extents(a, [i])
    tiles_rows.append([on_wall(a, frame(a, i, m), box, dark=(m == "normal")) for m, _ in modes])
colw = [max(tr[k].shape[1] for tr in tiles_rows) * S + 12 for k in range(len(modes))]
W = sum(colw) + 40
H = sum(tr[0].shape[0] * S + 12 for tr in tiles_rows) + 100
img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img)
d.text((20, 12), "同一张贴图，游戏里靠灯光变脸（放大 6 倍）", font=font(24), fill=INK)
x = 20
for k, (_, label) in enumerate(modes):
    d.text((x, 50), label, font=font(18), fill=(170, 176, 186))
    x += colw[k]
y = 84
for tr in tiles_rows:
    x = 20
    for k, t in enumerate(tr):
        img.paste(Image.fromarray(t).resize((t.shape[1] * S, t.shape[0] * S), Image.NEAREST), (x, y))
        x += colw[k]
    y += tr[0].shape[0] * S + 12
img.save(os.path.join(OUT, "近灯远灯对照.png"))

# ---------------------------------------------------------------- 实机镜头试放
if len(sys.argv) > 3:
    shot = np.array(Image.open(sys.argv[3]).convert("RGB"))
    foot_y = int(sys.argv[4])
    x0, x1, y0, y1 = [int(v) for v in sys.argv[5].split(",")]
    clean = shot.copy()
    w = x1 - x0
    clean[y0:y1, x0:x1] = shot[y0:y1, x0 - w - 4:x0 - 4]            # 用左边同样的墙根盖掉旧的占位主角

    def put(base, name, i, mode, x, flip=False):
        a = meta["anims"][name]
        s = frame(a, i, mode)
        ox, oy = a["origin"]
        if flip:
            s = s[:, ::-1]
            ox = a["frame_w"] - 1 - ox
        H_, W_ = s.shape[:2]
        for yy in range(H_):
            for xx in np.nonzero(s[yy, :, 3])[0]:
                Y, X = foot_y - oy + yy, x - ox + xx
                if 0 <= Y < base.shape[0] and 0 <= X < base.shape[1]:
                    base[Y, X] = s[yy, xx, :3]

    shots = []
    for title, items in (
        ("离灯远（巷子中段）：待机", [("idle", 0, "far", 262, False)]),
        ("离灯远：跑 / 一段劈", [("run", 2, "far", 150, False), ("attack1", 2, "far", 330, False)]),
        ("亮窗底下：暖光从上方来", [("idle", 0, "top", 560, False), ("attack3", 3, "top", 470, False)]),
    ):
        b = clean.copy()
        for it in items:
            put(b, *it)
        shots.append((title, b))
    S = 3
    W = 640 * S + 40
    img = Image.new("RGB", (W, (360 * S + 44) * len(shots) + 20), PAPER)
    d = ImageDraw.Draw(img)
    y = 12
    for title, b in shots:
        d.text((20, y), title + "（640×360 原生镜头，放大 3 倍；背景是 GPT 版开场截图）", font=font(18), fill=INK)
        y += 28
        img.paste(Image.fromarray(b).resize((640 * S, 360 * S), Image.NEAREST), (20, y))
        y += 360 * S + 16
    img.save(os.path.join(OUT, "实机镜头试放.png"))
    Image.fromarray(shots[0][1]).save(os.path.join(OUT, "_shot_native.png"))
print("previews ->", OUT)
