"""从戏台的 .blend 出几何通道：朝向、远近、料子编号、哪一件。只读原文件。
用法：blender-py passes.py 戏台.blend 输出目录 镜头x[,镜头x…]
每个镜头位置一份 geo_<x>.npz（1920×1080，一格从 4 个采样里挑占得最多的那个面，边才利）。"""
import json, os, sys, time
import bpy
import numpy as np

SRC, OUT, XS = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=SRC, load_ui=False, use_scripts=False)
s, vl = bpy.context.scene, bpy.context.scene.view_layers[0]
s.render.use_compositing = False
for o in bpy.data.objects:
    if o.type == "LIGHT" or any(m.material and m.material.name in ("雾片", "玻璃") for m in o.material_slots):
        o.hide_render = True
mats = sorted(m.name for m in bpy.data.materials)
for i, n in enumerate(mats, 1):
    bpy.data.materials[n].pass_index = i
obs = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE")]
for i, o in enumerate(obs, 1):
    o.pass_index = i
json.dump({"mats": mats, "objs": [o.name for o in obs]}, open(f"{OUT}/names.json", "w"), ensure_ascii=False)
for k in ("normal", "z", "material_index", "object_index"):
    setattr(vl, "use_pass_" + k, True)
W, H, HZ = 3840, 2160, (569 - 6) / 756.0
c = bpy.data.objects["镜头_正"]
c.data.sensor_width, c.data.lens, c.data.shift_x, c.data.shift_y = 36, 36 * 16 / 18.67, 0, (HZ - 0.5) * H / W
s.camera = c
r, y = s.render, s.cycles
r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent, r.use_persistent_data = "CYCLES", W, H, 100, True, True
y.samples, y.use_denoising, y.use_adaptive_sampling, y.max_bounces, y.pixel_filter_type, y.filter_width = 1, False, False, 0, "BOX", 0.01
im = r.image_settings
im.media_type, im.file_format, im.color_depth = "MULTI_LAYER_IMAGE", "OPEN_EXR_MULTILAYER", "32"
import OpenEXR

# 细东西加权，不然一缩就断
THIN = {"线": 3.5, "窗棂": 1.6, "拉绳": 2.5, "黑索": 3.0, "花边": 1.4, "旧银": 1.25, "厅线脚": 1.25, "芯": 2.0}
wt = np.ones(256, np.float32)
for n, v in THIN.items():
    wt[mats.index(n) + 1] = v
for x in XS:
    t = time.time()
    c.location.x = x
    r.filepath = f"{OUT}/geo.exr"
    bpy.ops.render.render(write_still=True)
    with OpenEXR.File(f"{OUT}/geo.exr", separate_channels=True) as f:
        P = {k.split(".", 1)[-1]: v.pixels for q in f.parts for k, v in q.channels.items()}      # 5.x 一路一份
    g = lambda a: next(P[k] for k in P if k.startswith(a))
    mat, obj = g("Material Index").round().astype(np.int32), g("Object Index").round().astype(np.int32)
    z = np.where(mat > 0, g("Depth"), 1e4).astype(np.float32)
    N = np.stack([P["Normal." + a] for a in "XYZ"], -1).astype(np.float32)
    q = lambda a: np.stack([a[j::2, i::2] for j in (0, 1) for i in (0, 1)])      # [4, 1080, 1920, …]
    key, zz, NN = q(obj * 256 + mat), q(z), q(N)
    w = wt[key % 256]
    score = np.stack([((key == key[a]) * w).sum(0) for a in range(4)])
    best = np.take_along_axis(key, score.argmax(0)[None], 0)
    m = (key == best).astype(np.float32)
    n = (NN * m[..., None]).sum(0)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    np.savez(f"{OUT}/geo_{x:g}.npz", key=best[0].astype(np.int32), z=((zz * m).sum(0) / m.sum(0)).astype(np.float32), N=n.astype(np.float16))
    print("镜头", x, round(time.time() - t, 1), "秒", flush=True)
os.remove(f"{OUT}/geo.exr")
