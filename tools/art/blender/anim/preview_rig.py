"""绑骨检查图：静止站姿三面 + 骨架，材质分区，几个极限姿势。

    blender-py preview_rig.py [--rig 目录] 输出.png
"""
from __future__ import annotations

import json
import os
import sys

import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import moves_hero as MV                                              # noqa: E402
from planar_pose import PlanarPoser, RigSpec, add_cloth, full_pose   # noqa: E402
from softraster import rasterize                                     # noqa: E402

args = [a for a in sys.argv[1:] if a != "--"]
RIG = os.path.join(HERE, "..", "protagonist", "v4")
if "--rig" in args:
    RIG = args[args.index("--rig") + 1]
OUTP = args[-1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(RIG, "hero_rigged.blend"))
sj = json.load(open(os.path.join(RIG, "hero_rig.json"), encoding="utf-8"))
poser = PlanarPoser(RigSpec(armature=sj["armature"], bones=sj["bones"]))
rig = bpy.data.objects[sj["armature"]]
objs = [bpy.data.objects[sj["objects"]["body"]], bpy.data.objects[sj["objects"]["sword"]]]
MID = sj["materials"]
ZONE = {"hair": (58, 60, 72), "face": (214, 196, 170), "skin": (226, 172, 150), "vest": (70, 104, 190),
        "robe": (196, 198, 206), "belt": (214, 164, 60), "sleeve": (140, 192, 146), "guard": (232, 226, 120),
        "thread_arm": (222, 88, 88), "boot": (92, 72, 62), "blade": (140, 150, 170), "blade_edge": (236, 240, 246),
        "hilt": (180, 126, 62)}
ZH = {"hair": "头发", "face": "无面", "skin": "皮肤", "vest": "外褂", "robe": "内袍 / 下摆", "belt": "腰带",
      "sleeve": "袖", "guard": "左护臂", "thread_arm": "右小臂（引线）", "boot": "靴", "blade": "刀身",
      "blade_edge": "刃口", "hilt": "柄 / 环首"}
PAL = np.zeros((max(MID.values()) + 1, 3))
for n, i in MID.items():
    PAL[i] = ZONE[n]
VIEWS = {"side": ((1, 0, 0), (0, 0, 1), (0, -1, 0)), "front": ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
         "back": ((0, -1, 0), (0, 0, 1), (-1, 0, 0))}


def grab():
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    Vs, Ts, Ns, IDs, off = [], [], [], [], 0
    for ob in objs:
        e = ob.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        mw = np.array(e.matrix_world)
        V = np.array([v.co for v in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
        N = np.array([v.normal for v in me.vertices]) @ np.linalg.inv(mw[:3, :3])
        T = np.array([t.vertices[:] for t in me.loop_triangles])
        names = [m.name for m in me.materials]
        Vs.append(V); Ts.append(T + off); Ns.append(N)
        IDs.append(np.array([MID[names[t.material_index]] for t in me.loop_triangles]))
        off += len(V)
        e.to_mesh_clear()
    return np.concatenate(Vs), np.concatenate(Ts), np.concatenate(Ns), np.concatenate(IDs)


def render(view, S, w, h, ox, oy, bones=False, sword=True):
    r, u, t = VIEWS[view]
    V, T, N, ID = grab()
    if not sword:
        keep = ~np.isin(ID, [MID["blade"], MID["blade_edge"], MID["hilt"]])
        T, ID = T[keep], ID[keep]
    ids, nrm, dep = rasterize(V, T, ID, N, r, u, t, S, w, h, (ox, oy))
    L = np.clip(nrm @ np.array([0.35, 0.5, 0.78]), 0, 1) * 0.7 + 0.3
    img = (PAL[ids] * L[..., None]).astype(np.uint8)
    d = np.where(np.isfinite(dep), dep, -9)
    e = (np.abs(np.diff(d, axis=0, prepend=d[:1])) > 0.035) | (np.abs(np.diff(d, axis=1, prepend=d[:, :1])) > 0.035)
    img[e & (ids > 0)] = (24, 24, 28)
    img[ids == 0] = (104, 110, 120)
    img[oy:] = np.where((ids[oy:] == 0)[..., None], np.array([70, 74, 82], np.uint8), img[oy:])
    im = Image.fromarray(img)
    if bones:
        dr = ImageDraw.Draw(im)
        ra, ua = np.array(r, float), np.array(u, float)
        for pb in rig.pose.bones:
            if pb.name == "sword" and not sword:
                continue
            a = np.array(rig.matrix_world @ pb.head)
            b = np.array(rig.matrix_world @ pb.tail)
            pa = (ox + a @ ra * S, oy - a @ ua * S)
            pb2 = (ox + b @ ra * S, oy - b @ ua * S)
            c = (255, 214, 64) if pb.bone.use_deform else (120, 230, 255)
            if pb.name.startswith("skirt"):
                c = (255, 140, 200)
            dr.line([pa, pb2], fill=c, width=2)
            dr.ellipse([pa[0] - 3, pa[1] - 3, pa[0] + 3, pa[1] + 3], fill=(255, 255, 255), outline=(0, 0, 0))
    return im


def font(size):
    p = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


S = 300
tiles = []
for pb in rig.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()
for v in ("side", "front", "back"):
    tiles.append(render(v, S, 330, 620, 165 if v != "side" else 150, 580, bones=True, sword=False))
poses = [("run", 2, "跑·腾空"), ("attack1", 1, "一段·举刀"), ("attack3", 3, "三段·劈到底"), ("fall", 0, "下落"),
         ("parry", 2, "架刀"), ("window", 1, "蹲窗台")]
ptiles = []
for name, i, label in poses:
    a = MV.ANIMS[name]
    fr = add_cloth([full_pose(p) for p in a["frames"]()], a["loop"])
    p = poser.keep_blade_up(poser.grounded(fr[i]), sj["sword"]["tip_m"])
    if name == "window":
        p = dict(p); p["root"] = (0.0, p["root"][1])
    poser.apply(p)
    bpy.context.view_layer.update()
    ptiles.append((render("side", 150, 440, 460, 210, 420), label))
W = 40 + 3 * 340 + 3 * 450 + 20
H = 60 + 620 + 40 + 60
img = Image.new("RGB", (W, 60 + 620 + 30 + 2 * 0 + 330), (38, 41, 48))
d = ImageDraw.Draw(img)
d.text((20, 14), "主角绑骨检查 · 29 根骨头（黄 = 身体，粉 = 下摆布骨，青 = 根骨；刀另挂在右手）· 色块是材质分区，不是最终颜色",
       font=font(22), fill=(214, 216, 220))
x = 20
for t in tiles:
    img.paste(t, (x, 56))
    x += 340
px, py = x + 10, 56
for k, (t, label) in enumerate(ptiles):
    cx = px + (k % 3) * 450
    cy = py + (k // 3) * 480
    img.paste(t, (cx, cy))
    d.text((cx + 8, cy + 6), label, font=font(18), fill=(240, 240, 244))
# 图例
lx, ly = 20, 56 + 620 + 16
for n in MID:
    d.rectangle([lx, ly, lx + 18, ly + 18], fill=ZONE[n])
    d.text((lx + 24, ly - 2), ZH[n], font=font(17), fill=(200, 204, 212))
    lx += 44 + int(d.textlength(ZH[n], font=font(17)))
    if lx > 3 * 340 - 80:
        lx, ly = 20, ly + 28
img = img.crop((0, 0, img.size[0], max(ly + 40, 56 + 960 + 20)))
img.save(OUTP)
print("saved", OUTP, img.size)
