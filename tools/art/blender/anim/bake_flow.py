"""把连续运动层（flow.py + flow_jjj.py）做的断水、逆鳞、折竹烘成游戏用的图，换掉现有图集里这三招（12-21 第二版落地）。

    blender-py bake_flow.py --base-pixel <宽格子的 hero/ 目录> --base-hd <宽格子的 oil/art/hero/ 目录> --out <输出目录>

和 bake_blade.py 一样输出宽格子的整套文件，放进 game/ 之前再过一遍 pack_hero.py（宽格子的底图怎么取也写在那里）：
  <out>/hero/       hero_color / hero_normal / hero_mask / hero_fx.png + hero_sprites.json（别的动作原样照抄）
  <out>/oil_hero/   duanshui / nilin / zhezhu 各一张 .png（法线）+ _mask.png，hero.json（别的动作原样照抄）
  <out>/预览_*.png   逐帧图，自己检查用；<out>/烘焙记录.json  每招多少帧、多少 tick、判定框参考

三招怎么切（tick = 1/60 秒，都是连续运动层里的同一条时间线）：
  断水  第 0–16 个 tick 取三连（jjj），17 以后取“只按一下”（d：过冲、收刀、左脚跟上、站回待战）；
  逆鳞  三连的 17–34，35 以后取“按两下”（n：过冲、收刀、右脚上步、站回待战）；
  折竹  “按三下”（z）的 35 到最后（收刀以后左脚跟上、站回待战）。
游戏里连按时，砍完那一 tick 马上接下一招（player.gd 里 chain = 0），接上去的正好是三连里的下一个 tick，所以连按
放出来的就是短片里那一段；没再按就放这一招自己的收招，最后一帧是待战站姿（= idle 第一帧），接 idle 不跳。

每个 tick 一张图（60 张 / 秒）。只有动得很慢的地方（收招最后站起来那几下：刀尖、手、脚、胯每 tick 都走不到
1.2 厘米）两个 tick 合成一张，省图集。判定、过冲那几帧不合并。

位移：图里身子不带位移，烘在格子原点；帧表 adv_px = 这一帧胯相对这一招第一帧往前多少像素，游戏推节点。
每帧 1–2 个 tick，节点跟着胯一个 tick 一个 tick 走，所以踩住的脚在地上不动（被敌人挡住、推不过去时除外）。

像素图集里这三招一招占好几行（16 列一行），帧表里多写一项 cols；hero_actor.gd 要认 cols（见 hero_blade_game/flow/）。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bake_blade as BB                          # noqa: E402  （import 时只借出图函数，不跑它的主流程）
import flow_jjj as J                             # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--base-pixel", required=True)
ap.add_argument("--base-hd", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--merge-cm", type=float, default=1.2, help="慢到每 tick 走不到这么多厘米的两个 tick 合成一张")
ap.add_argument("--no-hd", action="store_true")
args = ap.parse_args([a for a in sys.argv[1:] if a != "--"])
OUT = os.path.abspath(args.out)
os.makedirs(os.path.join(OUT, "hero"), exist_ok=True)

R = BB.R
PPM = BB.PPM
FW, FH, OX, OY, S = BB.FW, BB.FH, BB.OX, BB.OY, BB.S
COLS = 16                                        # 像素图集一行放几帧（3072 / 192）
BOIL_EVERY = 12                                  # 油画笔触“沸腾”几帧换一次（原来的招 3 帧一换，帧是 12 fps；这里 60 张 / 秒）


# ---------------------------------------------------------------- 时间线
def run(variant):
    F = J.build(R, variant)
    return F, F.build(F.n_ticks)


FJ, JJJ = run("jjj")
FD, DD = run("d")
FN, NN = run("n")
FZ, ZZ = run("z")
H1, H2, H3 = J.HITS

# 每招：[(这一 tick 的姿势, 从哪条时间线来, 第几个 tick)]，判定开始在第几个 tick，判定 / 过冲几个 tick，帧名
MOVES = {
    "duanshui": dict(seq=[(JJJ, FJ, t) for t in range(0, 17)] + [(DD, FD, t) for t in range(17, FD.n_ticks)],
                     hit=H1, hit_n=5, over_n=5, labels={0: "起手", 5: "蓄势", H1: "爆发", 17: "过冲", 28: "收刀"}),
    "nilin": dict(seq=[(JJJ, FJ, t) for t in range(17, 35)] + [(NN, FN, t) for t in range(35, FN.n_ticks)],
                  hit=H2 - 17, hit_n=5, over_n=6, labels={0: "接", 6: "蓄势", H2 - 17: "爆发", 18: "过冲", 30: "收刀"}),
    "zhezhu": dict(seq=[(ZZ, FZ, t) for t in range(35, FZ.n_ticks)],
                   hit=H3 - 35, hit_n=5, over_n=6, labels={0: "接", 7: "蓄势", H3 - 35: "爆发", 23: "过冲", 39: "收刀"}),
}


def kinds_of(m, n):
    k = ["mid"] * n
    for i in range(m["hit"] - 3, m["hit"]):
        k[i] = "mid"
    for lab_t, lab in m["labels"].items():
        if lab == "蓄势":
            k[lab_t] = "pre"
    for i in range(m["hit"], m["hit"] + m["hit_n"]):
        k[i] = "hit"
    for i in range(m["hit"] + m["hit_n"], m["hit"] + m["hit_n"] + m["over_n"]):
        k[i] = "over"
    k[-1] = "rest"
    return k


def probe_pts(F, p):
    q = F.probe(p)
    return [q["tip"], q["hilt"], q["toe_n"], q["toe_f"], q["hips"], (p["root"][0], 0.0)]


report = {}
moves = {}
for name, m in MOVES.items():
    seq = m["seq"]
    n = len(seq)
    poses = [frames[t] for frames, F, t in seq]
    x0 = poses[0]["root"][0]
    kinds = kinds_of(m, n)
    labels = {t: lab for t, lab in m["labels"].items()}
    labels[n - 1] = "待战"
    pts = [probe_pts(F, frames[t]) for frames, F, t in seq]
    # 合并：慢到看不出来的两个 tick 合成一张（判定、过冲、有帧名的 tick 不合并，一张最多停 2 个 tick）
    frames_out = []                       # [(第一个 tick, 几个 tick)]
    for i in range(n):
        slow = i > 0 and max(math.dist(a, b) for a, b in zip(pts[i], pts[i - 1])) < args.merge_cm / 100.0
        if (frames_out and slow and frames_out[-1][1] < 2 and kinds[i] == "mid" and kinds[frames_out[-1][0]] == "mid"
                and i not in labels and i != n - 1):
            frames_out[-1] = (frames_out[-1][0], frames_out[-1][1] + 1)
        else:
            frames_out.append((i, 1))
    sel = [i for i, _ in frames_out]
    ticks = [c for _, c in frames_out]
    # 位移：这一帧最后一个 tick 时胯在哪（游戏在这一帧的几个 tick 里把节点推过去）
    adv = [round((poses[i + c - 1]["root"][0] - x0) * PPM, 2) for i, c in frames_out]
    bake = []
    for i in sel:
        q = dict(poses[i])
        q["root"] = (0.0, poses[i]["root"][1])
        bake.append(q)
    moves[name] = dict(poses=bake, ticks=ticks, adv=adv, kinds=[kinds[i] for i in sel],
                       labels=[labels.get(i, "") for i in sel], hit=sel.index(m["hit"]))
    assert sum(ticks) == n and sum(ticks[:moves[name]["hit"]]) == m["hit"]
    report[name] = dict(ticks_total=n, frames=len(sel), hit_tick=m["hit"], adv_end_px=adv[-1],
                        held_2=sum(1 for c in ticks if c == 2))
    print(name, "tick", n, "帧", len(sel), "判定第", m["hit"], "个 tick  总位移 %.1f px" % adv[-1], flush=True)


# ---------------------------------------------------------------- 像素
pix = {}
for name, mv in moves.items():
    cols, nms, mks = [], [], []
    for p in mv["poses"]:
        c, nm, mk = BB.pixel_frame(p, True)
        cols.append(c); nms.append(nm); mks.append(mk)
    pix[name] = (cols, nms, mks)
    h = mv["hit"]
    m = (mks[h][..., 1] > 0) | (mks[h][..., 2] > 0)
    ys, xs = np.nonzero(m)
    box = [int(xs.min() - OX), int(ys.min() - OY), int(xs.max() + 1 - OX), int(ys.max() + 1 - OY)]
    mv["blade_box"] = {str(h): box}
    report[name]["blade_box_px"] = box
    print("像素", name, len(cols), "帧  判定那一帧刀身", box, flush=True)

base = os.path.abspath(args.base_pixel)
meta = json.load(open(os.path.join(base, "hero_sprites.json"), encoding="utf-8"))
blade_names = [k for k in meta["anims"] if "ticks" in meta["anims"][k]]          # 刀谱九招（帧表里有 ticks 的）
y_old = min(meta["anims"][k]["row_y"] for k in blade_names)
rows_of = {k: (math.ceil(len(moves[k]["poses"]) / COLS) if k in moves else 1) for k in blade_names}
H_new = y_old + FH * sum(rows_of.values())
W_new = meta["sheet_size"][0]
anims = {k: v for k, v in meta["anims"].items() if k not in blade_names}
for k_img, fn in enumerate(("hero_color.png", "hero_normal.png", "hero_mask.png", "hero_fx.png")):
    src = np.asarray(Image.open(os.path.join(base, fn)).convert("RGBA"))
    sheet = np.zeros((H_new, W_new, 4), np.uint8)
    if k_img == 1:
        sheet[..., :3] = (128, 128, 255)
    sheet[:y_old, :src.shape[1]] = src[:y_old]
    y = y_old
    for name in blade_names:
        if name in moves:
            if k_img < 3:
                for i, cell in enumerate(pix[name][k_img]):
                    r, q = divmod(i, COLS)
                    sheet[y + r * FH:y + (r + 1) * FH, q * FW:(q + 1) * FW] = cell
        else:
            y0 = meta["anims"][name]["row_y"]
            sheet[y:y + FH, :src.shape[1]] = src[y0:y0 + FH]
        if k_img == 0:
            if name in moves:
                mv = moves[name]
                n = len(mv["poses"])
                anims[name] = {"frames": n, "loop": False, "fps": 12,
                               "events": {"hit": [mv["hit"]], "flash": [mv["hit"]], "slash": []},
                               "root_px": [0] * n, "ticks": mv["ticks"], "adv_px": mv["adv"], "kinds": mv["kinds"],
                               "labels": mv["labels"], "blade_box": mv["blade_box"],
                               "row_y": y, "frame_w": FW, "frame_h": FH, "origin": [OX, OY], "cols": COLS,
                               "flow": "12-21 连续运动层（bake_flow.py）：每帧 1–2 个 tick"}
            else:
                e = dict(meta["anims"][name])
                e["row_y"] = y
                anims[name] = e
        y += FH * rows_of[name]
    Image.fromarray(sheet).save(os.path.join(OUT, "hero", fn))
meta["anims"] = anims
meta["sheet_size"] = [W_new, H_new]
meta["blade"] = meta.get("blade", "") + ("；12-21 起断水 / 逆鳞 / 折竹换成连续运动层（bake_flow.py）：每个 tick 一张图，"
                                         "一招占好几行，cols = 一行几帧（第 i 帧在第 i // cols 行、第 i % cols 列）")
with open(os.path.join(OUT, "hero", "hero_sprites.json"), "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=1)
print("像素图集", meta["sheet_size"], flush=True)

# 像素预览：每招一张，2 倍放大，帧下面写 tick
for name, (cols, _, _) in pix.items():
    mv = moves[name]
    z = 2
    n = len(cols)
    rows = math.ceil(n / COLS)
    im = Image.new("RGB", (COLS * FW * z, rows * (FH + 14) * z), (150, 154, 160))
    d = ImageDraw.Draw(im)
    t = 0
    for i, c in enumerate(cols):
        r, q = divmod(i, COLS)
        cell = Image.fromarray(c).resize((FW * z, FH * z), Image.NEAREST)
        im.paste(cell, (q * FW * z, r * (FH + 14) * z), cell)
        d.text((q * FW * z + 4, r * (FH + 14) * z + FH * z + 2), "%d t%d %s %s" % (i, t, mv["kinds"][i], mv["labels"][i]),
               fill=(20, 20, 20))
        t += mv["ticks"][i]
    im.save(os.path.join(OUT, f"预览_像素_{name}.png"))

# ---------------------------------------------------------------- 油画
if not args.no_hd:
    hd_out = os.path.join(OUT, "oil_hero")
    os.makedirs(hd_out, exist_ok=True)
    res = json.load(open(os.path.join(os.path.abspath(args.base_hd), "hero.json"), encoding="utf-8"))
    for name, mv in moves.items():
        shapes, masks = [], []
        for p in mv["poses"]:
            s_, m_, _ = BB.hd_frame(p, True)
            shapes.append(s_); masks.append(m_)
        n = len(shapes)
        used = np.zeros(shapes[0].shape[:2], bool)
        for c in shapes:
            used |= c[..., 3] > 0
        ys, xs = np.nonzero(used)
        x0, y0 = int(max(0, xs.min() - BB.PAD)), int(max(0, ys.min() - BB.PAD))
        x1, y1 = int(min(FW * S, xs.max() + 1 + BB.PAD)), int(min(FH * S, ys.max() + 1 + BB.PAD))
        cw, ch = x1 - x0, y1 - y0
        cols_n = max(1, min(n, BB.MAX_W // cw))
        rows_n = (n + cols_n - 1) // cols_n
        for cells, suffix in ((shapes, ""), (masks, "_mask")):
            sheet = np.zeros((rows_n * ch, cols_n * cw, 4), np.uint8)
            for i, c in enumerate(cells):
                r, q = divmod(i, cols_n)
                sheet[r * ch:(r + 1) * ch, q * cw:(q + 1) * cw] = c[y0:y1, x0:x1]
            Image.fromarray(sheet).save(os.path.join(hd_out, f"{name}{suffix}.png"))
        res["anims"][name] = {"frame_w": cw, "frame_h": ch, "cols": cols_n, "frames": n,
                              "origin": [OX * S - x0, OY * S - y0], "fps": 12, "loop": False,
                              "events": {"hit": [mv["hit"]], "flash": [mv["hit"]], "slash": []}, "fx": False,
                              "ticks": mv["ticks"], "boil_every": BOIL_EVERY}
        report[name]["oil_sheet"] = [cols_n * cw, rows_n * ch]
        print("油画 %-9s %d 帧  格子 %dx%d  %d 列 %d 行" % (name, n, cw, ch, cols_n, rows_n), flush=True)
    with open(os.path.join(hd_out, "hero.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)

json.dump(report, open(os.path.join(OUT, "烘焙记录.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("done", OUT)
