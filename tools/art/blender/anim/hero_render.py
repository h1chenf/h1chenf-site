"""把主角摆成某个姿势后画成一张图（任意放大倍数），给关键姿势图、挑姿势用。

和 bake_hero.py 用的是同一套东西（planar_pose 摆姿势、softraster 光栅化、hero_palette 上色），
只是不压成 60px 像素，而是按给定的 像素/米 直接出图，看剪影和负空间用。

    from hero_render import HeroRenderer
    R = HeroRenderer()                      # 读 protagonist/v4/hero_rigged.blend
    rgba, ids = R.render(pose, ppm=120, size=(400, 340), origin=(150, 300))
"""
from __future__ import annotations

import json
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hero_palette as PAL                                          # noqa: E402
from planar_pose import PlanarPoser, RigSpec, add_cloth, full_pose  # noqa: E402
from softraster import downsample, rasterize                                    # noqa: E402

RIGHT, UP, TOWARD = (1, 0, 0), (0, 0, 1), (0, -1, 0)   # 镜头在角色右侧（-Y）看过去，角色朝画面右


class HeroRenderer:
    def __init__(self, rig_dir: str | None = None):
        rig_dir = os.path.abspath(rig_dir or os.path.join(HERE, "..", "protagonist", "v4"))
        bpy.ops.wm.open_mainfile(filepath=os.path.join(rig_dir, "hero_rigged.blend"))
        j = json.load(open(os.path.join(rig_dir, "hero_rig.json"), encoding="utf-8"))
        self.spec_j = j
        self.spec = RigSpec(armature=j["armature"], bones=j["bones"],
                            forward=tuple(j["forward"]), up=tuple(j["up"]))
        self.poser = PlanarPoser(self.spec)
        self.rig = bpy.data.objects[j["armature"]]
        self.objs = [bpy.data.objects[j["objects"]["body"]], bpy.data.objects[j["objects"]["sword"]]]
        self.mid = j["materials"]
        self.nid = max(self.mid.values())
        self.blade_len = j["sword"]["tip_m"]
        self.sword_bone = j["sword"]["bone"]
        lut = np.zeros((self.nid + 1, 3, 3))
        for name, i in self.mid.items():
            lut[i] = np.array(PAL.RAMPS[name])
        self.lut = lut

    # ---- 姿势 ----
    def prepare(self, poses: list[dict], ground: bool | list[bool] = True, loop: bool = False,
                plant: bool = False) -> list[dict]:
        """一串姿势（同一招的几拍）：补默认值、按腿算下摆（带慢半拍）、踩地、刀尖不入地。
        ground 可以是一个布尔，也可以每拍一个（空中那几拍给 False）。
        plant=True：两只脚都踩实（身高由支撑腿定，另一条腿整条转到落地），刀谱的姿势都用这个。
        姿势里可以写 support="f"（支撑腿换成远侧/左腿）、lift=True（另一只脚有意离地，不去按它）。"""
        frames = add_cloth([full_pose(p) for p in poses], loop)
        out = []
        for i, p in enumerate(frames):
            g = ground[i] if isinstance(ground, (list, tuple)) else ground
            if g:
                # stab（米）：这一拍刀尖要扎进地里这么深（下劈落地帧），其余时候刀尖不许入地
                p = self.poser.keep_blade_up(self.poser.planted(p, p.get("support", "n"), bool(p.get("lift")))
                                             if plant else self.poser.grounded(p),
                                             self.blade_len,
                                             margin=-p["stab"] if p.get("stab", 0.0) > 0 else 0.04)
            out.append(p)
        return out

    def _grab(self):
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        Vs, Ts, Ns, IDs, off = [], [], [], [], 0
        for ob in self.objs:
            e = ob.evaluated_get(dg)
            me = e.to_mesh()
            me.calc_loop_triangles()
            mw = np.array(e.matrix_world)
            V = np.array([v.co for v in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
            T = np.array([t.vertices[:] for t in me.loop_triangles])
            rot = np.linalg.inv(mw[:3, :3])
            if ob is self.objs[1]:
                fn = np.array([t.normal for t in me.loop_triangles]) @ rot
                N = np.repeat(fn[:, None, :], 3, axis=1)
            else:
                vn = np.array([v.normal for v in me.vertices]) @ rot
                N = vn[T]
            names = [m.name for m in me.materials]
            ids = np.array([self.mid[names[t.material_index]] for t in me.loop_triangles])
            Vs.append(V); Ts.append(T + off); Ns.append(N); IDs.append(ids)
            off += len(V)
            e.to_mesh_clear()
        return np.concatenate(Vs), np.concatenate(Ts), np.concatenate(Ns), np.concatenate(IDs)

    def render_pixel(self, pose: dict, size: tuple[int, int], origin: tuple[float, float], ss: int = 6):
        """按游戏里的真实大小（60px 高，约 34 像素/米）出一帧像素图，做法和 bake_hero.py 一样：
        超采样后每格投票，刀这种细东西放宽保留。返回 rgba uint8。"""
        self.poser.apply(pose)
        bpy.context.view_layer.update()
        V, T, N, ID = self._grab()
        w, h = size
        ids, nrm, dep = rasterize(V, T, ID, N, RIGHT, UP, TOWARD, self.spec_j["px_per_m"], w, h, origin, ss=ss)
        thin = (self.mid["blade"], self.mid["blade_edge"], self.mid["hilt"])
        ids, nrm, dep, _ = downsample(ids, nrm, dep, ss, self.nid, thin_ids=thin)
        sky = np.array(PAL.SKY_DIR, float)
        sky /= np.linalg.norm(sky)
        d = nrm @ sky
        band = np.where(d < PAL.BANDS[0], 0, np.where(d > PAL.BANDS[1], 2, 1))
        out = np.zeros(ids.shape + (4,), np.uint8)
        out[..., :3] = np.clip(self.lut[ids, band] * 255 + 0.5, 0, 255).astype(np.uint8)
        out[..., 3] = np.where(ids > 0, 255, 0)
        return out

    def render(self, pose: dict, ppm: float, size: tuple[int, int], origin: tuple[float, float]):
        """pose 要先过 prepare()。返回 (rgba uint8, ids int16, info)。
        origin = 脚底原点落在图里的像素 (x, y)。info 里有刀柄、刀尖、头顶在图里的位置。"""
        self.poser.apply(pose)
        bpy.context.view_layer.update()
        V, T, N, ID = self._grab()
        w, h = size
        ids, nrm, _ = rasterize(V, T, ID, N, RIGHT, UP, TOWARD, ppm, w, h, origin, ss=1)
        sky = np.array(PAL.SKY_DIR, float)
        sky /= np.linalg.norm(sky)
        d = nrm @ sky
        band = np.where(d < PAL.BANDS[0], 0, np.where(d > PAL.BANDS[1], 2, 1))
        rgb = self.lut[ids, band]
        out = np.zeros(ids.shape + (4,), np.uint8)
        out[..., :3] = np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8)
        out[..., 3] = np.where(ids > 0, 255, 0)
        pb = self.rig.pose.bones[self.sword_bone]
        mw = self.rig.matrix_world

        def px(v):
            v = np.array(mw @ v)
            return (origin[0] + float(v @ np.array(RIGHT)) * ppm, origin[1] - float(v @ np.array(UP)) * ppm)
        y_axis = (pb.matrix.to_3x3().col[1]).normalized()
        info = {"hilt": px(pb.head), "tip": px(pb.head + y_axis * self.blade_len)}
        return out, ids, info
