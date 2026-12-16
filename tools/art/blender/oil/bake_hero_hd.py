"""《烛城》油画样片 · 主角动作按原生 1080p（180px 高）烘成剪影精灵（不缩像素、保留抗锯齿边）

    blender-py bake_hero_hd.py 输出目录/ [--only idle,walk] [--ss 3] [--scale 3]

和 anim/bake_hero.py 用同一套骨架、姿势表（moves_hero.py）和软光栅器，区别：
  - 尺寸 ×scale（默认 3：60px → 180px），帧格子、脚底原点同比例放大；
  - 边缘保留覆盖率当透明度（抗锯齿），不投票成硬边像素；
  - 不上色，只出给剪影 shader 用的数据：
      hero_hd_shape.png  RGB = 画面空间法线（R 右 G 上 B 朝镜头），A = 覆盖率
      hero_hd_mask.png   R = 右小臂引线  G = 刀身  B = 往里离轮廓的距离（0–edge_px → 0–255，干笔边用；edge_px = 4×scale）  A = 覆盖率
      hero_hd.json       帧表（和 hero_sprites.json 同结构）
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import bpy
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ANIM = os.path.join(HERE, "..", "anim")
sys.path.insert(0, ANIM)
import moves_hero as MV                          # noqa: E402
from planar_pose import PlanarPoser, RigSpec, add_cloth, full_pose   # noqa: E402
from softraster import rasterize                 # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--rig", default=os.path.join(HERE, "..", "protagonist", "v4"))
ap.add_argument("--only", default="idle,walk,run,attack1,attack2,attack3,dash,jump_up,jump_top,fall,land,parry,hurt")
ap.add_argument("--ss", type=int, default=3)
ap.add_argument("--scale", type=int, default=3)
args = ap.parse_args([a for a in sys.argv[1:] if a != "--"])
OUT = os.path.abspath(args.out)
os.makedirs(OUT, exist_ok=True)
RIG = os.path.abspath(args.rig)

bpy.ops.wm.open_mainfile(filepath=os.path.join(RIG, "hero_rigged.blend"))
spec_j = json.load(open(os.path.join(RIG, "hero_rig.json"), encoding="utf-8"))
spec = RigSpec(armature=spec_j["armature"], bones=spec_j["bones"],
               forward=tuple(spec_j["forward"]), up=tuple(spec_j["up"]))
poser = PlanarPoser(spec)
objs = [bpy.data.objects[spec_j["objects"]["body"]], bpy.data.objects[spec_j["objects"]["sword"]]]
MID = spec_j["materials"]
S = args.scale
PPM = spec_j["px_per_m"] * S
RIGHT, UP, TOWARD = (1, 0, 0), (0, 0, 1), (0, -1, 0)
BLADE_LEN = spec_j["sword"]["tip_m"]
EDGE_PX = 4.0 * S          # 距离通道的量程：180px 主角 12px，按比例放大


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
        T = np.array([t.vertices[:] for t in me.loop_triangles])
        rot = np.linalg.inv(mw[:3, :3])
        if ob is objs[1]:
            fn = np.array([t.normal for t in me.loop_triangles]) @ rot
            N = np.repeat(fn[:, None, :], 3, axis=1)
        else:
            N = (np.array([v.normal for v in me.vertices]) @ rot)[T]
        names = [m.name for m in me.materials]
        IDs.append(np.array([MID[names[t.material_index]] for t in me.loop_triangles]))
        Vs.append(V); Ts.append(T + off); Ns.append(N)
        off += len(V)
        e.to_mesh_clear()
    return np.concatenate(Vs), np.concatenate(Ts), np.concatenate(Ns), np.concatenate(IDs)


def inner_distance(alpha):
    """离轮廓往里多少像素（近似：反复腐蚀计数），封顶 EDGE_PX。"""
    m = Image.fromarray(((alpha > 0.5) * 255).astype(np.uint8))
    d = np.zeros(alpha.shape, np.float32)
    cur = m
    for i in range(int(EDGE_PX)):
        a = np.asarray(cur) > 127
        d += a
        if not a.any():
            break
        cur = cur.filter(ImageFilter.MinFilter(3))
    return d


def frame(fw, fh, origin):
    V, T, N, ID = grab()
    ss = args.ss
    ids, nrm, dep = rasterize(V, T, ID, N, RIGHT, UP, TOWARD, PPM, fw, fh, origin, ss=ss)
    H, W = fh, fw
    on = (ids > 0).astype(np.float32)
    cov = on.reshape(H, ss, W, ss).mean((1, 3))
    n = (nrm * on[..., None]).reshape(H, ss, W, ss, 3).sum((1, 3)) / np.maximum(on.reshape(H, ss, W, ss).sum((1, 3))[..., None], 1)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    def share(k):
        return (ids == k).astype(np.float32).reshape(H, ss, W, ss).mean((1, 3))
    thread = share(MID["thread_arm"])
    blade = share(MID["blade"]) + share(MID["blade_edge"]) + share(MID["hilt"])
    shape = np.zeros((H, W, 4), np.uint8)
    shape[..., :3] = np.clip((n * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
    shape[..., 3] = np.clip(cov * 255 + 0.5, 0, 255).astype(np.uint8)
    mask = np.zeros((H, W, 4), np.uint8)
    mask[..., 0] = np.clip(thread / np.maximum(cov, 1e-3) * 255, 0, 255).astype(np.uint8)
    mask[..., 1] = np.clip(blade / np.maximum(cov, 1e-3) * 255, 0, 255).astype(np.uint8)
    mask[..., 2] = np.clip(inner_distance(cov) / EDGE_PX * 255, 0, 255).astype(np.uint8)
    mask[..., 3] = shape[..., 3]
    return shape, mask


names = [s for s in args.only.split(",") if s]
rows, meta, y = [], {"px_per_m": PPM, "height_px": 60 * S, "edge_px": EDGE_PX, "facing": "right", "fps": MV.FPS, "anims": {}}, 0
for name in names:
    a = MV.ANIMS[name]
    fw, fh, ox, oy = (v * S for v in a["frame"])
    frames = add_cloth([full_pose(p) for p in a["frames"]()], a["loop"])
    if a["ground"]:
        frames = [poser.keep_blade_up(poser.grounded(p), BLADE_LEN) for p in frames]
    sh, mk = [], []
    for p in frames:
        poser.apply(p)
        bpy.context.view_layer.update()
        s, m = frame(fw, fh, (ox, oy))
        sh.append(s); mk.append(m)
    rows.append((np.concatenate(sh, 1), np.concatenate(mk, 1)))
    meta["anims"][name] = {"row_y": y, "frame_w": fw, "frame_h": fh, "origin": [ox, oy], "frames": len(frames),
                           "loop": a["loop"], "fps": a.get("fps", MV.FPS), "events": a["events"],
                           "root_px": [round(float(p["root"][0]) * PPM) for p in frames]}
    y += fh
    print("baked", name, len(frames), flush=True)

Wd = max(r[0].shape[1] for r in rows)
for k, fn in enumerate(("hero_hd_shape.png", "hero_hd_mask.png")):
    sheet = np.zeros((y, Wd, 4), np.uint8)
    yy = 0
    for r in rows:
        h, w = r[k].shape[:2]
        sheet[yy:yy + h, :w] = r[k]
        yy += h
    Image.fromarray(sheet).save(os.path.join(OUT, fn))
meta["sheet_size"] = [Wd, y]
json.dump(meta, open(os.path.join(OUT, "hero_hd.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("sheet", Wd, y)
