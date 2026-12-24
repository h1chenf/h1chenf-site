"""《烛城》路边的油灯：小石龛里一盏黄铜油灯。没点、点着各一张，转成像素拼成 game/art/lamp.png（左没点，右点着）。

  bash tools/art/setup.sh                                   # 装过就不用再跑
  tools/art/bin/blender-py tools/art/blender/lamp/lamp.py   # 出游戏用的图（几秒）
  ... lamp.py --look 目录                                    # 另出一张 10 倍大的近看图

构件、材质、灯光、分色全用开场那一套（../diaojiao 的 kit / scene / strips / strips_px），所以和崖边路是一种石头。
原点 = 龛脚正中、地面上；1 米 = 34 像素。图最下面 4 行在路面以下。火苗在哪，lamp.gd 的 FLAME 跟着改。
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "diaojiao"))
import kit  # noqa: E402
import scene as S  # noqa: E402
import strips  # noqa: E402
import strips_px as PX  # noqa: E402

GAME_ART = os.path.join(HERE, "..", "..", "..", "..", "game", "art")
W, H, UNDER = 64, 64, 4

OPEN_W, OPEN_Z0, OPEN_Z1 = 0.25, 0.37, 0.74      # 龛口：半宽、口底、起拱的高度
FRONT, BACK = -0.24, 0.26


def niche(B, rng):
    """龛：两层座、凿空的龛身、一块带脊的盖石。龛口是真的空的，灯光照得到里面的石壁。"""
    # 下层三块、上层两块，错缝，高低深浅都差一点；右下那块沉下去一角
    B.box("stone_dark", (0.92, 0.5, 0.14), (0.02, 0.09, 0.07), tint=1.6)       # 石缝后面垫一层，缝是暗的，不透底
    B.box("stone_dark", (0.76, 0.42, 0.17), (0.0, 0.07, 0.235), tint=1.8)
    for x, w, y, h, r, t in ((-0.33, 0.36, 0.0, 0.17, 0.02, 0.66), (0.04, 0.34, -0.02, 0.18, -0.01, 0.82), (0.37, 0.30, 0.03, 0.15, 0.05, 0.6)):
        B.box("stone", (w - 0.025, 0.72, h), (x, y, h / 2 - 0.02), rot=(0, r, 0), tint=t)
    for x, w, y, h, r, t in ((-0.2, 0.46, 0.03, 0.17, -0.012, 1.0), (0.23, 0.38, 0.01, 0.18, 0.02, 0.86)):
        B.box("stone", (w - 0.025, 0.56, h), (x, y, 0.15 + h / 2), rot=(0, r, 0), tint=t)
    # 龛身：外轮廓上窄下宽、边角不齐，中间掏一个券口
    n = 9
    inner, outer = [], []
    pts = [(-OPEN_W, OPEN_Z0)] + [(-OPEN_W * math.cos(math.pi * k / (n - 1)), OPEN_Z1 + OPEN_W * math.sin(math.pi * k / (n - 1))) for k in range(n)] + [(OPEN_W, OPEN_Z0)]
    top = 1.07
    for i, (x, z) in enumerate(pts):
        inner.append((x, z))
        t = i / (len(pts) - 1)
        if t < 0.3:
            ox, oz = -0.40 + 0.03 * t / 0.3, 0.3 + (top - 0.05 - 0.3) * t / 0.3
        elif t > 0.7:
            ox, oz = 0.37 + 0.03 * (t - 0.7) / 0.3, 0.3 + (top - 0.05 - 0.3) * (1 - t) / 0.3
        else:
            ox, oz = -0.37 + 0.74 * (t - 0.3) / 0.4, top
        outer.append((ox + kit.jit(rng, 0.012), oz + kit.jit(rng, 0.012)))
    m = len(pts)
    lip = 0.035
    V = [Vector((x, FRONT, z)) for x, z in outer]
    V += [Vector((x * (1 + lip / OPEN_W), FRONT, z + (lip if 0 < i < m - 1 else 0))) for i, (x, z) in enumerate(inner)]
    V += [Vector((x, FRONT + 0.05, z)) for x, z in inner]                 # 口沿往里斜一道，接住光
    V += [Vector((x * 0.94, BACK - 0.12, z)) for x, z in inner]
    V += [Vector((x, BACK, z)) for x, z in outer]
    F, T = [], []
    for i in range(m - 1):
        F.append((i, i + 1, m + i + 1, m + i)); T.append(1.05 + kit.jit(rng, 0.14))
        F.append((m + i, m + i + 1, 2 * m + i + 1, 2 * m + i)); T.append(1.45)
        F.append((2 * m + i, 2 * m + i + 1, 3 * m + i + 1, 3 * m + i)); T.append(0.8)
        F.append((i + 1, i, 4 * m + i, 4 * m + i + 1)); T.append(0.9 + kit.jit(rng, 0.15))
    F.append(tuple(3 * m + i for i in range(m))); T.append(0.62)           # 龛里的后壁
    F.append((2 * m, 3 * m, 4 * m - 1, 3 * m - 1)); T.append(1.1)          # 龛底，灯放在上面
    F.append((0, m, 2 * m - 1, m - 1)); T.append(0.95)
    B.poly("stone", V, F, T)
    # 龛口上沿一道刻出来的眉线，两边各一条浅柱
    for sx in (-1, 1):
        B.beam("stone", (sx * 0.335, FRONT - 0.012, 0.34), (sx * 0.325, FRONT - 0.012, 1.0), 0.055, 0.03, tint=1.28 if sx < 0 else 1.0)
    B.beam("stone", (-0.37, FRONT - 0.02, 1.02), (0.37, FRONT - 0.02, 1.025), 0.05, 0.045, tint=0.8)
    # 盖石：一块石头凿成瓦顶的样子。檐口两角翘，右边短一截（磕掉了）；坡面上一垄一垄，垄亮沟暗
    def eave(x):
        return 1.05 + 0.10 * (abs(x) / 0.56) ** 2.6
    xl, xr = -0.57, 0.50
    k = 13
    V, F, T = [], [], []
    for i in range(k + 1):
        x = xl + (xr - xl) * i / k
        z = eave(x) + kit.jit(rng, 0.006)
        V += [Vector((x, -0.42, z)), Vector((x, -0.43, z + 0.062)), Vector((x * 0.84, -0.03, 1.315)), Vector((x, 0.4, z + 0.05)), Vector((x, 0.4, z))]
    for i in range(k):
        a, b = i * 5, i * 5 + 5
        F.append((a, b, b + 1, a + 1)); T.append((0.72 if i % 2 else 1.08) + kit.jit(rng, 0.08))
        F.append((a + 1, b + 1, b + 2, a + 2)); T.append(0.62 + kit.jit(rng, 0.08))
        F.append((a + 2, b + 2, b + 3, a + 3)); T.append(0.8)
        F.append((a + 4, a, b, b + 4)); T.append(0.5)
    F += [(0, 1, 2, 3, 4), tuple(k * 5 + q for q in (4, 3, 2, 1, 0))]; T += [0.7, 0.55]
    B.poly("stone", V, F, T)
    for i in range(0, k, 2):                                               # 垄
        x = xl + (xr - xl) * (i + 0.5) / k
        B.cyl("stone", (x, -0.445, eave(x) + 0.05), (x * 0.84, -0.03, 1.325), 0.034, seg=7, tint=1.12 + kit.jit(rng, 0.2), r2=0.028)
    B.beam("stone", (-0.46, -0.02, 1.35), (0.40, -0.02, 1.335), 0.09, 0.075, tint=0.95)
    for sx, x in ((-1, -0.46), (1, 0.40)):                                 # 脊两头翘起来
        B.beam("stone", (x - sx * 0.05, -0.02, 1.35), (x + sx * 0.07, -0.02, 1.41), 0.07, 0.07, tint=1.1)
    B.blob("stone", (-0.03, -0.02, 1.43), 0.066, rng, squash=(1, 1, 1.2), tint=1.05, rough=0.08)
    # 送行的人留下的残烛：座上两三截，淌成一摊
    for x, y, z, h, r in ((0.30, -0.27, 0.32, 0.085, 0.030), (0.375, -0.24, 0.32, 0.045, 0.034), (-0.36, -0.33, 0.14, 0.06, 0.032)):
        B.blob("wax", (x, y, z), 0.062, rng, squash=(1.2, 0.8, 0.3), tint=0.34, rough=0.15)
        B.cyl("wax", (x, y, z), (x + 0.006, y, z + h), r * 1.15, seg=9, tint=0.42, r2=r * 0.85)
        B.beam("thread", (x + 0.006, y, z + h), (x + 0.012, y, z + h + 0.03), 0.012)
    kit.moss_clump(B, -0.15, -0.34, 0.135, rng, n=4, spread=0.1, size=0.045)
    kit.moss_clump(B, -0.3, -0.24, 1.21, rng, n=5, spread=0.1, size=0.05)
    kit.moss_clump(B, 0.44, -0.3, 0.03, rng, n=3, spread=0.08, size=0.05)


def lamp(B, z, lit):
    """黄铜油灯：盘底、细柄、灯盏，盏沿朝右伸一个嘴，灯芯搭在嘴上。"""
    x, y = -0.03, -0.12
    B.cyl("brass", (x, y, z), (x, y, z + 0.025), 0.125, seg=12, tint=1.3, r2=0.115)
    B.cyl("brass", (x, y, z + 0.025), (x, y, z + 0.06), 0.06, seg=10, tint=1.3, r2=0.028)
    B.cyl("brass", (x, y, z + 0.06), (x, y, z + 0.15), 0.03, seg=8, tint=1.9)
    B.cyl("brass", (x, y, z + 0.15), (x, y, z + 0.215), 0.045, seg=12, tint=1.5, r2=0.125)
    B.cyl("brass", (x, y, z + 0.215), (x, y, z + 0.235), 0.132, seg=12, tint=2.2)
    B.beam("brass", (x + 0.1, y, z + 0.215), (x + 0.19, y, z + 0.245), 0.05, 0.03, tint=1.3)
    B.beam("thread", (x + 0.12, y, z + 0.24), (x + 0.185, y, z + 0.275), 0.016)
    if lit:
        fx, fz = x + 0.17, z + 0.27
        B.cyl("lamp_fire", (fx, y, fz), (fx, y, fz + 0.05), 0.022, seg=8, r2=0.036)
        B.cyl("lamp_fire", (fx, y, fz + 0.05), (fx, y, fz + 0.17), 0.036, seg=8, r2=0.004)


def render(out, lit, k=1, samples=128):
    sc = S.reset()
    kit.MATS["lamp_fire"] = dict(base=(0, 0, 0), emit=(1.0, 0.66, 0.24), strength=1.25)
    mats = kit.make_materials()
    strips.MATS = mats
    rng = random.Random(24)
    B = kit.Builder("lamp")
    niche(B, rng)
    lamp(B, OPEN_Z0, lit)
    B.flush(mats)
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.225, 0.26, 0.335, 1)
    S.sun("wet", (math.radians(-78), 0, math.radians(-18)), 2.0, (0.80, 0.86, 1.0), angle=0.5)
    S.sun("rim", (math.radians(-60), 0, math.radians(200)), 1.7, (0.75, 0.8, 0.9), angle=0.2)
    if lit:
        S.point("flame", (0.06, -0.10, OPEN_Z0 + 0.42), 3.6, (1.0, 0.62, 0.28), 0.04)
        S.point("spill", (0.1, -0.5, OPEN_Z0 + 0.15), 2.2, (1.0, 0.60, 0.28), 0.12)
    sc.render.film_transparent = True
    # 相机同活动层（正交、同一个俯角），地面线落在图底往上 UNDER 行
    cam = strips.add_camera(sc, True, W, H, 0.0, 0)
    ob = sc.camera
    c = ob.matrix_basis.to_3x3()
    foot = Vector((0, 0, 0)) - ob.location
    v = foot.dot(c @ Vector((0, 1, 0))) * strips.PPM                       # 脚底现在比画面正中高几个像素
    cam.shift_y = (v + (H / 2 - UNDER)) / W
    S.setup_render(sc, out, W * k, H * k, samples)
    sc.cycles.filter_width = 0.01 if k == 1 else 1.0
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    tmp = os.environ.get("TMPDIR", "/tmp")
    if argv[:1] == ["--look"]:
        os.makedirs(argv[1], exist_ok=True)
        for lit in (0, 1):
            p = os.path.join(tmp, f"lamp_look_{lit}.exr")
            render(p, bool(lit), k=10, samples=48)
            rgb, a, _ = PX.load(p)
            rgb = PX.PZ.to_srgb(rgb / np.maximum(a[..., None], 1e-4))
            img = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)]) * 255
            Image.fromarray(img.astype(np.uint8), "RGBA").save(os.path.join(argv[1], ["没点", "点着"][lit] + ".png"))
        return
    sheet = Image.new("RGBA", (W * 2, H))
    for lit in (0, 1):
        p = os.path.join(tmp, f"lamp_{lit}.exr")
        render(p, bool(lit), samples=256)
        px = PX.near_layer(p, H - UNDER, mist=False, glow=1.2 if lit else 0.0)
        # 石棱上零星几点过曝的白压下来：全屏最亮只留给火（docs/08 §2.1）
        v = px[..., :3].max(-1).astype(np.float32) / 255
        warm = (px[..., 0].astype(np.int32) - px[..., 2] > 30) & bool(lit)      # 没点的灯，铜上也不许有亮点
        k = np.where((v > 0.52) & ~warm, 0.52 / np.maximum(v, 1e-3), 1.0)
        px[..., :3] = (px[..., :3] * k[..., None]).astype(np.uint8)
        sheet.paste(Image.fromarray(px, "RGBA"), (lit * W, 0))
    sheet.save(os.path.join(GAME_ART, "lamp.png"))
    print("[lamp]", sheet.size)


if __name__ == "__main__":
    main()
