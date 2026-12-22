"""残亭往右接两屏要用的画层（生产线验证 1 画好的五屏半里取右边两屏）。

  python3 side_to_game.py 画层目录(五屏半解压) game

写进 game/oil/art/painted/：
  far_clean.png       去过亭子残影的远景板（镜头往右卷时淡入；残亭原来的取景里不出现）
  near_R1.png / near_R2.png   右边两屏的近层（原样）
  ground_strip_R.png  贯穿各屏的挡墙条，只取残亭 6.4 米往右那段（往左那段和残亭原画逐像素一样到 2741 列，切口在 2600 列、60 列渐隐，残亭推近取景里看不到）
  near.png            只换最右 151 列（8.48–9.4 米，接缝渐变带）为验证版；其余逐像素不动
  layers.json         加 far_clean / far_pad / x_range / near_cards，原有键不动
"""
import json
import os
import sys

import numpy as np
from PIL import Image

SRC, GAME = sys.argv[1], sys.argv[2]
DST = os.path.join(GAME, "oil", "art", "painted")
SW = 1920.0

L = json.load(open(os.path.join(SRC, "layers.json")))
ks = float(L["canvas"][0]) / SW                     # 画层画布 px / 屏幕 px（3094/1920）

for f in ["far_clean.png", "near_R1.png", "near_R2.png"]:
    Image.open(os.path.join(SRC, f)).save(os.path.join(DST, f))

# 挡墙条：屏幕框 [-1934.18, 906, 3854.18, 1080]，画布 9328 宽
gs = next(c for c in L["near_cards"] if c.get("kind") == "ground")
bx = gs["box"]
g = np.asarray(Image.open(os.path.join(SRC, gs["file"])).convert("RGBA")).copy()
spx = g.shape[1] / (bx[2] - bx[0])                  # 条图 px / 屏幕 px
CUT = 2600.0 / ks                                    # 屏幕 x（残亭画布第 2600 列）
RAMP = 60.0 / ks
c0 = int(round((CUT - bx[0]) * spx))
ramp = int(round(RAMP * spx))
g = g[:, c0:]
w = np.clip(np.arange(g.shape[1]) / max(ramp, 1), 0, 1)
g[..., 3] = (g[..., 3].astype(np.float32) * w[None, :]).round().astype(np.uint8)
Image.fromarray(g).save(os.path.join(DST, "ground_strip_R.png"))
x_cut = bx[0] + c0 / spx

# near.png 右边接缝带
GN = os.path.join(DST, "near.png")
n = np.asarray(Image.open(GN).convert("RGBA")).copy()
nl = np.asarray(Image.open(os.path.join(SRC, "near.png")).convert("RGBA"))
n[:, 2943:] = nl[:, 2943:]
Image.fromarray(n).save(GN)

G = json.load(open(os.path.join(DST, "layers.json")))
G["far_clean"] = "far_clean"
G["far_pad"] = 0.01
G["x_range"] = [-9.4, float(L["x_range"][1])]
cards = []
for c in L["near_cards"]:
    if c.get("kind") == "ground":
        cards.append({"file": "ground_strip_R.png", "cam_x": 0.0, "box": [round(x_cut, 2), bx[1], bx[2], bx[3]], "kind": "ground"})
    elif c.get("side", 0) > 0:
        cards.append(c)
G["near_cards"] = cards
json.dump(G, open(os.path.join(DST, "layers.json"), "w"), ensure_ascii=False, indent=1)
print("挡墙条从屏幕 x=%.1f（%.2f 米）起，%d×%d" % (x_cut, x_cut / SW * 18.8 - 9.4, g.shape[1], g.shape[0]))
