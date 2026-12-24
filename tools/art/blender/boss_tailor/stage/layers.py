"""把“裁缝的戏台.blend”拆成游戏用的一层层图，再把十四件裙子减到游戏跑得动。

用法：layers.py 戏台.blend 去处 [层名 …]        不写层名就全出；四核上一层 1 到 3 分钟，全部约二十分钟
  去处/<层>.png    直通透明的 sRGB，裁掉空边；去处/stage.json 记着每张在整幅（1512×864）里的位置
  去处/g_<字母>.npz  减过面的裙子，交给 pack_gowns.py 打包

层名：
  back set whiteL whiteR box near lip table     场灯全开时的样子，从远到近：后厅、黑幕和台口、两幅白幕、八音盒、侧门、台沿、裁衣台
  k_floor k_near k_lip k_table                  场灯灭了、白幕合上、只剩裁衣台上那盏油灯时，另外加上去的那点光
  wheel                                         八音盒转轮的十格（一格 4.5 度，转十格正好接回去）
  gowns                                         裙子

每一层只是镜头看不见别的东西，灯、影子、反光都照整座戏台算，所以叠回去和原来那张一样。
雾按离镜头多远混在画里；晕光不带（叠起来会重）。白幕那两层把挡在它前头的黑幕扣掉了，要画在 set 上面。
"""

import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

WIDE = 1512  # 整幅多宽（镜头_正 是 1344 宽，左右各多 84、上头多 72，镜头横着挪的时候才有东西露出来）
TALL = 864
W = 3024
SAMPLES = 10
GROUPS = {
    "back": ("后厅", "尽头", "大窗", "灯骨蜡", "开间蜡", "雾", "落光", "地砖", "地面"),
    "set": ("黑幕", "楣幕", "台口柱", "后幕", "幕_", "地上的蜡堆", "拖地的线", "滑轮"),
    "whiteL": ("白幕_左",),
    "whiteR": ("白幕_右",),
    "box": ("八音盒", "弦轮", "音筒"),
    "near": ("侧墙", "侧门"),
    "lip": ("台沿", "台口_", "乐池"),
    "table": ("裁衣台", "油灯", "剪子"),
}
IN_FRONT = {"whiteL": ("set",), "whiteR": ("set",)}  # 谁挡在它前头，要从它身上扣掉
LAMP = (-6.28, -4.06, 0.30)
WHEEL_AT = (752, 60, 872, 236)
WHEEL_N = 10
FACES = {**dict.fromkeys("ABCDE", 10500), **dict.fromkeys("FGHIJKLMN", 3600)}  # 吊在台上的五件看得近，后厅的远


def group_of(name, groups):
    return next((g for g, p in groups.items() if name.startswith(p)), None)


def encode(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 1e-9, None) ** (1 / 2.4) - 0.055)


class Stage:
    def __init__(self, blend, out):
        bpy.ops.wm.open_mainfile(filepath=blend)
        self.out = out
        self.scene = bpy.context.scene
        self.objects = bpy.data.objects
        self.energy = {o.name: o.data.energy for o in self.objects if o.type == "LIGHT"}
        self.meta_path = os.path.join(out, "stage.json")
        self.meta = json.load(open(self.meta_path)) if os.path.exists(self.meta_path) else {}
        self._camera()
        self._fog_only()

    def _camera(self):
        src = self.objects["镜头_正"]
        cam = bpy.data.cameras.new("镜头_宽")
        cam.sensor_width = 36
        cam.clip_end = 200
        cam.lens = 1152 / WIDE * 36
        cam.shift_y = (569 - 360) / WIDE
        o = bpy.data.objects.new("镜头_宽", cam)
        o.location = src.location.copy()
        o.rotation_euler = src.rotation_euler.copy()
        self.scene.collection.objects.link(o)
        self.scene.camera = o

    def _fog_only(self):
        """合成里只留按距离的雾，去掉晕光，透明度原样留着。"""
        t = self.scene.compositing_node_group
        end = next(n for n in t.nodes if n.type == "GROUP_OUTPUT")
        view = next(n for n in t.nodes if n.type == "R_LAYERS")
        keep = t.nodes.new("CompositorNodeSetAlpha")
        for s in keep.inputs:
            if s.name == "Type":
                s.default_value = "Replace Alpha"
        mixed = next(o for o in t.nodes["Mix.001"].outputs if o.name == "Result" and o.enabled)
        t.links.new(mixed, keep.inputs["Image"])
        t.links.new(view.outputs["Alpha"], keep.inputs["Alpha"])
        t.links.new(keep.outputs[0], end.inputs[0])

    def _show_only(self, name, groups):
        for o in self.objects:
            if o.type not in ("MESH", "CURVE"):
                continue
            g = group_of(o.name, groups)
            if o.name.startswith(("裙子", "吊线")):
                o.hide_render = True
            elif g is None and not o.name.startswith("临_"):
                o.hide_render = True
            o.visible_camera = g == name or g in IN_FRONT.get(name, ())
            o.is_holdout = g in IN_FRONT.get(name, ())

    def _render(self, border=None):
        r = self.scene.render
        r.resolution_x = W
        r.resolution_y = round(W * TALL / WIDE)
        r.use_border = r.use_crop_to_border = border is not None
        if border:
            x0, y0, x1, y1 = border
            r.border_min_x, r.border_max_x = x0 / WIDE, x1 / WIDE
            r.border_min_y, r.border_max_y = 1 - y1 / TALL, 1 - y0 / TALL
        self.scene.cycles.samples = SAMPLES
        r.filepath = os.path.join(self.out, "_layer.exr")
        s = r.image_settings
        s.file_format, s.color_mode, s.color_depth = "OPEN_EXR", "RGBA", "16"
        t = time.time()
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(r.filepath)
        w, h = im.size
        a = np.empty(w * h * 4, "f4")
        im.pixels.foreach_get(a)
        bpy.data.images.remove(im)
        os.remove(r.filepath)
        a = a.reshape(h, w, 4)[::-1]
        alpha = np.clip(a[..., 3:], 0, 1)
        c = np.clip(a[..., :3] / np.maximum(alpha, 1e-4), 0, 1)
        png = (np.concatenate([encode(c), alpha], 2) * 255 + 0.5).astype("u1")
        png[alpha[..., 0] <= 0] = 0
        print(f"渲完 {w}×{h} {time.time() - t:.0f} 秒", flush=True)
        return Image.fromarray(png, "RGBA")

    def _save(self, name, im, box=None, **more):
        """裁掉空边存下来，记住它在整幅里的位置。"""
        k = WIDE / W
        if box is None:
            ys, xs = np.nonzero(np.asarray(im)[..., 3] > 1)
            x0, x1 = max(xs.min() - 2, 0), min(xs.max() + 3, im.width)
            y0, y1 = max(ys.min() - 2, 0), min(ys.max() + 3, im.height)
            im = im.crop((x0, y0, x1, y1))
            box = [round(float(v) * k, 3) for v in (x0, y0, x1, y1)]
        im.save(os.path.join(self.out, name + ".png"), compress_level=6)
        self.meta[name] = dict(box=list(box), alpha=True, size=more.pop("size", list(im.size)), **more)
        json.dump(self.meta, open(self.meta_path, "w"), ensure_ascii=False, indent=0)

    def layer(self, name):
        self._show_only(name, GROUPS)
        self._save(name, self._render())

    def lamp_layer(self, name):
        """场灯压到几乎没有，白幕合上，点上油灯；出来的图在游戏里当“油灯那一份光”加上去。"""
        groups = {g: p[:-2] if g == "back" else p for g, p in GROUPS.items()} | {"floor": ("地砖", "地面")}
        for n, e in self.energy.items():
            self.objects[n].data.energy = e * (0.4 if n.startswith("台沿补光") else 0.07)
        self._show_only(name[2:], groups)
        made = [self._closed_curtain(), self._point(66, (1, 0.62, 0.3))]
        self._save(name, self._render())
        for o in made:
            self.objects.remove(o)
        for n, e in self.energy.items():
            self.objects[n].data.energy = e

    def _point(self, energy, color):
        q = bpy.data.lights.new("临_灯", "POINT")
        q.energy, q.color, q.shadow_soft_size = energy, color, 0.045
        o = bpy.data.objects.new("临_灯", q)
        o.location = LAMP
        self.scene.collection.objects.link(o)
        return o

    def _closed_curtain(self, x0=-9.3, x1=9.3, top=11.8, y=1.5, depth=0.075, nx=1400, nz=60):
        """合上的白幕只用来挡光、反光，镜头看不见它；游戏里那幅是 curtain.gdshader 现画的。"""
        rng = np.random.default_rng(3)
        n = int((x1 - x0) / 0.62)
        c = np.r_[0, np.cumsum(rng.uniform(0.45, 1.6, n))]
        u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nz))
        ph = np.interp(u, c / c[-1], np.arange(len(c))) * math.tau
        k = depth * np.interp(u, c / c[-1], rng.uniform(0.6, 1.15, len(c))) * (0.55 + 0.45 * (1 - v))
        P = np.stack([x0 + u * (x1 - x0) + 0.25 * k * np.sin(2 * ph), y + k * (np.sin(ph) + 0.25 * np.sin(2 * ph + v * 2.2)), 0.02 + v * top], -1)
        i = np.arange(nx * nz).reshape(nz, nx)
        F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        me = bpy.data.meshes.new("临_幕")
        me.from_pydata(P.reshape(-1, 3).tolist(), [], F.tolist())
        me.materials.append(bpy.data.materials["白幕"])
        me.shade_smooth()
        o = bpy.data.objects.new("临_幕", me)
        o.visible_camera = False
        self.scene.collection.objects.link(o)
        return o

    def wheel(self):
        """弦轮一圈八十格，十格正好转过一根轮辐，接得回去；音筒转得慢一半。"""
        a, b = self.objects["弦轮"], self.objects["音筒"]
        a0, b0 = a.matrix_world.copy(), b.matrix_world.copy()
        self._show_only("box", GROUPS)
        frames = []
        for i in range(WHEEL_N):
            a.matrix_world = a0 @ Matrix.Rotation(math.radians(4.5 * i), 4, "Z")
            b.matrix_world = b0 @ Matrix.Rotation(math.radians(2.25 * i), 4, "Z")
            frames.append(self._render(WHEEL_AT))
        a.matrix_world, b.matrix_world = a0, b0
        w, h = frames[0].size
        sheet = Image.new("RGBA", (w * WHEEL_N, h))
        for i, f in enumerate(frames):
            sheet.paste(f, (i * w, 0))
        self._save("wheel", sheet, WHEEL_AT, size=[w, h], frames=WHEEL_N)

    def gown(self, letter, faces, rays=40, far=0.9):
        """减面，再量每个点正反两面各被挡住多少（游戏里没有环境遮挡，褶子靠它）。"""
        src = self.objects["裙子_" + letter]
        src.data.calc_loop_triangles()
        o = src.copy()
        self.scene.collection.objects.link(o)
        o.modifiers.new("减", "DECIMATE").ratio = min(1, faces / len(src.data.loop_triangles))
        graph = bpy.context.evaluated_depsgraph_get()
        graph.update()
        e = o.evaluated_get(graph)
        me = e.to_mesh()
        me.calc_loop_triangles()

        def read(items, key, width, kind):
            a = np.empty(len(items) * width, kind)
            items.foreach_get(key, a)
            return a.reshape(-1, width) if width > 1 else a

        V = read(me.vertices, "co", 3, "f4")
        N = read(me.vertices, "normal", 3, "f4")
        F = read(me.loop_triangles, "vertices", 3, "i4")
        mi = read(me.loop_triangles, "material_index", 1, "i4")
        mats = [m.name if m else "" for m in me.materials]
        e.to_mesh_clear()
        self.objects.remove(o)
        tree = BVHTree.FromPolygons([tuple(v) for v in V.tolist()], [tuple(f) for f in F.tolist()])
        D = np.random.default_rng(1).normal(size=(rays, 3))
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        ao = np.zeros((len(V), 2), "f4")
        for i, (v, n) in enumerate(zip(V, N)):
            dn = D @ n
            for s, sign in ((0, 1), (1, -1)):
                seen = all_ = 0.0
                for k in range(rays):
                    x = dn[k] * sign
                    if x <= 0.05:
                        continue
                    all_ += x
                    hit = tree.ray_cast(Vector(v + n * sign * 0.012), Vector(D[k]), far)
                    seen += x if hit[0] is None else x * min(1, hit[3] / far) ** 1.5
                ao[i, s] = seen / max(all_, 1e-6)
        np.savez(os.path.join(self.out, f"g_{letter}.npz"), V=V, F=F, N=N, mi=mi, mats=np.array(mats), ao=ao)
        print(f"裙子 {letter}：{len(F)} 面", flush=True)


def main():
    blend, out, *want = sys.argv[1:]
    os.makedirs(out, exist_ok=True)
    st = Stage(blend, out)
    for name in want or [*GROUPS, "k_floor", "k_near", "k_lip", "k_table", "wheel", "gowns"]:
        if name == "gowns":
            for letter, faces in FACES.items():
                st.gown(letter, faces)
        elif name == "wheel":
            st.wheel()
        elif name.startswith("k_"):
            st.lamp_layer(name)
        else:
            st.layer(name)


if __name__ == "__main__":
    main()
