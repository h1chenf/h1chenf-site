"""把据点「坡地村落 Fable 版」(hub_b_fable.py) 拆成横向卷轴用的视差层。

  python3 hub_layers.py  <hub_b_fable.py 所在目录>  <输出目录>

原脚本是从后往前画到同一张图上的，这里不改它的画法：
  main  后排叠屋、老树、地面、铺子、道具、NPC（把脚本跑两遍，每遍在画完天和山以后把画面
        刷成不同的纯色；两遍结果相同的像素就是“真画上去的”，其余是透出来的天，设为透明）
  fg    前景压边（画前景前后两张快照的差）
原图自带的天、群山、对岸远寨、旧版烛塔不要（游戏里换成 3D 场景渲染的远景和针塔）；
左端那间敞开铺面的修锁铺不要（定案是门板上闩的吊脚楼、走窗，游戏里用 3D 雨巷那栋）；
画里的主角不要（游戏里是能动的那个）；雨不要（游戏里另下）。
画布加宽到 1380，把原来被右边裁掉的出村寨门补全。
"""
import os
import sys

import numpy as np
from PIL import Image

src_dir, out_dir = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.makedirs(out_dir, exist_ok=True)
code = open(os.path.join(src_dir, "hub_b_fable.py"), encoding="utf-8").read()

W2 = 1380
MARK = "# ================================================================== "


def before(marker, insert):
    global code
    i = code.index(MARK + marker)
    code = code[:i] + insert + "\n" + code[i:]


code = code.replace("lib.W = 1280", f"lib.W = {W2}").replace("W, H = 1280, 360", f"W, H = {W2}, 360")
code = code.replace("SRC = os.path.dirname(os.path.abspath(__file__))", f"SRC = {src_dir!r}")
# 去掉画里的主角
i, j = code.index("# ---- 主角"), code.index(MARK + "前景框景")
code = code[:i] + code[j:]
before("后排", "put(np.zeros((H, W, 3)) + np.array(FILL))")
# 寨门补上右边那根柱，屋顶收完整
code = code.replace("roof(GX - 30, W + 40, C2 - 108, C2 - 94, lift_l=7, lift_r=0, inset=12)", "roof(GX - 30, 1362, C2 - 108, C2 - 94, lift_l=7, lift_r=7, inset=12)")
code = code.replace("d.rectangle((GX - 22, C2 - 84, W, C2 - 81), fill=P['wood']); d.rectangle((GX - 16, C2 - 76, W, C2 - 74), fill=P['wood'])", "d.rectangle((GX - 22, C2 - 84, 1354, C2 - 81), fill=P['wood']); d.rectangle((GX - 16, C2 - 76, 1348, C2 - 74), fill=P['wood'])")
before("灯光落地", "d.rectangle((1330, C2 - 96, 1333, C2), fill=P['wood']); d.rectangle((1327, C2 - 5, 1336, C2), fill=P['stone'])")
before("前景框景", "SNAP('front')")
before("雨（檐下", "SNAP('fg')\nraise SystemExit")

base = code
runs = []
for fill in ((255, 0, 255), (0, 255, 0)):
    snaps = {}
    env = {"__name__": "hub", "FILL": fill}

    def SNAP(name, env=env, snaps=snaps):
        snaps[name] = np.array(env["im"].convert("RGB")).astype(np.int16)

    env["SNAP"] = SNAP
    sys.argv = ["hub_b_fable.py", os.path.join(out_dir, "_unused.png")]
    try:
        exec(compile(base, "hub_b_fable_patched.py", "exec"), env)
    except SystemExit:
        pass
    runs.append(snaps)

a, b = runs
solid = (a["front"] == b["front"]).all(-1)
yy, xx = np.mgrid[0:360, 0:W2]
solid &= ~((xx < 280) & (yy < env["A"]))          # 去掉左端的修锁铺和它身后那栋
main = np.dstack([a["front"].astype(np.uint8), (solid * 255).astype(np.uint8)])
Image.fromarray(main, "RGBA").save(os.path.join(out_dir, "hub_main.png"))
fg = np.abs(a["fg"] - a["front"]).sum(-1) > 0
Image.fromarray(np.dstack([a["fg"].astype(np.uint8), (fg * 255).astype(np.uint8)]), "RGBA").save(os.path.join(out_dir, "hub_fg.png"))
print("main", int(solid.sum()), "px; fg", int(fg.sum()), "px")
