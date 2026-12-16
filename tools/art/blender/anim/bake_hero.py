"""把主角的 3D 动作烘成 60px 像素精灵：颜色 + 法线 + 遮罩 + 帧表。

    blender-py bake_hero.py [--rig 目录] [--out 目录] [--only idle,run] [--ss 6]

输入：protagonist/v4/rig_hero.py 生成的 hero_rigged.blend + hero_rig.json
输出（默认写到 protagonist/v4/sprites/）：
    hero_color.png    颜色（每块材质三档色，色板在 hero_palette.py）
    hero_normal.png   法线（R=右 G=上 B=朝镜头，Godot 2D 法线贴图的约定；A=轮廓）
    hero_mask.png     遮罩：R = 右小臂引线（拉紧时闪亮用） G = 刀身 B = 刃口 A = 轮廓
    hero_sprites.json 每个动作的帧矩形、脚底原点、帧率、是否循环、打击帧等标记
    每个动作一行，帧从左到右。角色朝右；朝左时游戏里水平翻转（法线的 R 通道也要翻）。

像素化做法：先放大 ss 倍光栅化出"材质编号 + 法线"，再每 ss×ss 一格投票：
占格不到一半 = 透明，否则取占得最多的材质；刀这种细东西放宽到占两成就保留，免得断成虚线。
没有抗锯齿、没有半透明边（docs/08 §3.4：禁止模糊半透明渐变）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import bpy
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hero_palette as PAL                       # noqa: E402
import moves_hero as MV                          # noqa: E402
from planar_pose import PlanarPoser, RigSpec, add_cloth, full_pose   # noqa: E402
from softraster import downsample, rasterize     # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--rig", default=os.path.join(HERE, "..", "protagonist", "v4"))
ap.add_argument("--out", default=None)
ap.add_argument("--only", default="")
ap.add_argument("--ss", type=int, default=6)
ap.add_argument("--actions", action="store_true", help="同时把动作写成 Blender Action 并导出带动画的 glb")
args = ap.parse_args([a for a in sys.argv[1:] if a != "--"])
RIG = os.path.abspath(args.rig)
OUT = os.path.abspath(args.out or os.path.join(RIG, "sprites"))
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=os.path.join(RIG, "hero_rigged.blend"))
spec_j = json.load(open(os.path.join(RIG, "hero_rig.json"), encoding="utf-8"))
spec = RigSpec(armature=spec_j["armature"], bones=spec_j["bones"],
               forward=tuple(spec_j["forward"]), up=tuple(spec_j["up"]))
poser = PlanarPoser(spec)
rig = bpy.data.objects[spec_j["armature"]]
objs = [bpy.data.objects[spec_j["objects"]["body"]], bpy.data.objects[spec_j["objects"]["sword"]]]
MID = spec_j["materials"]
NID = max(MID.values())
PPM = spec_j["px_per_m"]
RIGHT, UP, TOWARD = (1, 0, 0), (0, 0, 1), (0, -1, 0)      # 镜头在角色右侧（-Y）看过去，角色朝画面右
BLADE_LEN = spec_j["sword"]["tip_m"]
THIN = (MID["blade"], MID["blade_edge"], MID["hilt"])


def grab():
    """当前姿势下所有网格的世界坐标三角面。"""
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    Vs, Ts, Ns, IDs, off = [], [], [], [], 0
    for ob in objs:
        e = ob.evaluated_get(dg)
        me = e.to_mesh()
        me.calc_loop_triangles()
        mw = np.array(e.matrix_world)
        V = np.array([v.co for v in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
        flat = ob is objs[1]                                   # 刀用面法线（硬边），身体用平滑法线
        T = np.array([t.vertices[:] for t in me.loop_triangles])
        rot = np.linalg.inv(mw[:3, :3])
        if flat:
            fn = np.array([t.normal for t in me.loop_triangles]) @ rot
            N = np.repeat(fn[:, None, :], 3, axis=1)
        else:
            vn = np.array([v.normal for v in me.vertices]) @ rot
            N = vn[T]
        names = [m.name for m in me.materials]
        ids = np.array([MID[names[t.material_index]] for t in me.loop_triangles])
        Vs.append(V); Ts.append(T + off); Ns.append(N); IDs.append(ids)
        off += len(V)
        e.to_mesh_clear()
    return np.concatenate(Vs), np.concatenate(Ts), np.concatenate(Ns), np.concatenate(IDs)


def clean(ids):
    """像素清理：去掉孤零零的单个像素（四邻全空），补上被四面包住的单像素洞。"""
    f = ids > 0
    p = np.pad(f, 1)
    n4 = p[:-2, 1:-1].astype(int) + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]
    n8 = n4 + p[:-2, :-2] + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:]
    out = ids.copy()
    out[f & (n8 == 0)] = 0
    return out


def shade(ids, nrm):
    """按天光给每个像素选三档色之一。"""
    sky = np.array(PAL.SKY_DIR, float)
    sky /= np.linalg.norm(sky)
    d = nrm @ sky
    band = np.where(d < PAL.BANDS[0], 0, np.where(d > PAL.BANDS[1], 2, 1))
    lut = np.zeros((NID + 1, 3, 3))
    for name, i in MID.items():
        lut[i] = np.array(PAL.RAMPS[name])
    rgb = lut[ids, band]
    out = np.zeros(ids.shape + (4,), np.uint8)
    out[..., :3] = np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = np.where(ids > 0, 255, 0)
    return out


def encode_normal(ids, nrm):
    out = np.zeros(ids.shape + (4,), np.uint8)
    out[..., :3] = np.clip((nrm * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
    out[ids == 0, :3] = (128, 128, 255)
    out[..., 3] = np.where(ids > 0, 255, 0)
    return out


def encode_mask(ids):
    out = np.zeros(ids.shape + (4,), np.uint8)
    out[..., 0] = np.where(ids == MID["thread_arm"], 255, 0)
    out[..., 1] = np.where(ids == MID["blade"], 255, 0)
    out[..., 2] = np.where(ids == MID["blade_edge"], 255, 0)
    out[..., 3] = np.where(ids > 0, 255, 0)
    return out


only = [s for s in args.only.split(",") if s]
names = [n for n in MV.ANIMS if not only or n in only]
rows = []
meta = {"px_per_m": PPM, "height_px": 60, "facing": "right",
        "normal_convention": "R=+X right, G=+Y up, B=+Z toward camera (flip R when sprite is flipped)",
        "mask_channels": {"R": "thread_arm", "G": "blade", "B": "blade_edge"},
        "fps": MV.FPS, "anims": {}}
y_cursor = 0
for name in names:
    a = MV.ANIMS[name]
    fw, fh, ox, oy = a["frame"]
    frames = [full_pose(p) for p in a["frames"]()]
    frames = add_cloth(frames, a["loop"])
    if a["ground"]:
        frames = [poser.keep_blade_up(poser.grounded(p), BLADE_LEN) for p in frames]
    strip_c, strip_n, strip_m = [], [], []
    for p in frames:
        poser.apply(p)
        bpy.context.view_layer.update()
        V, T, N, ID = grab()
        ids, nrm, dep = rasterize(V, T, ID, N, RIGHT, UP, TOWARD, PPM, fw, fh, (ox, oy), ss=args.ss)
        ids, nrm, dep, cov = downsample(ids, nrm, dep, args.ss, NID, thin_ids=THIN)
        ids = clean(ids)
        strip_c.append(shade(ids, nrm)); strip_n.append(encode_normal(ids, nrm)); strip_m.append(encode_mask(ids))
    rows.append((np.concatenate(strip_c, 1), np.concatenate(strip_n, 1), np.concatenate(strip_m, 1)))
    meta["anims"][name] = {
        "row_y": y_cursor, "frame_w": fw, "frame_h": fh, "origin": [ox, oy], "frames": len(frames),
        "loop": a["loop"], "fps": a.get("fps", MV.FPS), "events": a["events"],
    }
    if "end_offset_m" in a:
        ex, ez = a["end_offset_m"]
        meta["anims"][name]["end_offset_px"] = [round(ex * PPM), round(-ez * PPM)]
    y_cursor += fh
    print("baked", name, len(frames), "frames")

W = max(r[0].shape[1] for r in rows)
for k, fn in enumerate(("hero_color.png", "hero_normal.png", "hero_mask.png")):
    sheet = np.zeros((y_cursor, W, 4), np.uint8)
    if k == 1:
        sheet[..., :3] = (128, 128, 255)
    y = 0
    for r in rows:
        h, w = r[k].shape[:2]
        sheet[y:y + h, :w] = r[k]
        y += h
    if not only:
        Image.fromarray(sheet).save(os.path.join(OUT, fn))
    else:
        Image.fromarray(sheet).save(os.path.join(OUT, "part_" + fn))
meta["sheet_size"] = [W, y_cursor]
if not only:
    with open(os.path.join(OUT, "hero_sprites.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
else:
    with open(os.path.join(OUT, "part_hero_sprites.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)

if args.actions:
    for name in names:
        a = MV.ANIMS[name]
        frames = add_cloth([full_pose(p) for p in a["frames"]()], a["loop"])
        if a["ground"]:
            frames = [poser.keep_blade_up(poser.grounded(p), BLADE_LEN) for p in frames]
        poser.bake_action(name, frames)
    for pb in rig.pose.bones:
        pb.matrix_basis.identity()
    bpy.context.scene.render.fps = MV.FPS
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(RIG, "hero_anim.blend"))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(RIG, "hero_anim.glb"), export_format="GLB",
                              export_animations=True, export_animation_mode="ACTIONS",
                              export_force_sampling=True, export_yup=True)
print("done", OUT)
