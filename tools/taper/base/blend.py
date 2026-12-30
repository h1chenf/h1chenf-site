# -*- coding: utf-8 -*-
"""第一章底子：路、地形、地块、灯、1.75 米的人，加上跟游戏一模一样的镜头，存成 .blend 和 .glb。
python blend.py 真画面文件夹 出图文件夹 过程文件夹（要 bpy 5.3.1，先跑过 now.py、overview.py、overlay.py）
Blender 里 X = 图上的 x，Y = 往画面里头（图上的 -z），Z = 高。glb 是 y 朝上，跟游戏一样。"""
import sys, os, json, glob, math
import numpy as np, bpy
from mathutils import Matrix
from bpy_extras.object_utils import world_to_camera_view
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from plots import *
import plots as D

shots, out, tmp = map(os.path.abspath, sys.argv[1:4]); now = np.load(tmp + "/now.npz")
cams = {c["name"]: c for f in sorted(glob.glob(shots + "/cam_*.json")) for c in json.load(open(f))}; SHOTS["V1新"] = ("出城门洞_改成晴天以后", "整屏只有一个亮门洞，走不过去。")
g_ = D.SUN; far = g_["view"] / 2 / math.tan(math.radians(10)); cams["V1新"] = dict(cams["V1"], name="V1新", view=g_["view"], hero=[g_["stop"], 0, 0], cam=[g_["stop"] - .55, .2 * g_["view"] + far * math.sin(.055), far * math.cos(.055)], pts=[])
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.unit_settings.system = "METRIC"
B = lambda p: (p[0], -p[2], p[1])                              # 图上的点 → Blender 的点


def group(name, hide=False):
    c = bpy.data.collections.new(name); sc.collection.children.link(c)
    if hide: bpy.context.view_layer.layer_collection.children[name].exclude = True
    return c


def mat(name, rgb, glow=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, alpha); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = .9
    if glow: b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = glow
    return m


M = dict(road=mat("路", (.16, .165, .17)), land=mat("地形", (.09, .10, .105)), plot=mat("地块", (.34, .36, .38)), lock=mat("死的", (.62, .30, .20)), lamp=mat("灯", (1.0, .55, .18), 6), man=mat("人", (.012, .012, .014)), sun=mat("晴天", (1, 1, 1), 3), now=mat("现在的样子", (.22, .23, .25)))


def mesh(name, verts, faces, m, col, at=(0, 0, 0), **extra):
    """verts 是图上的坐标，at 是原点，也是图上的坐标。"""
    me = bpy.data.meshes.new(name); me.from_pydata([B((v[0] - at[0], v[1] - at[1], v[2] - at[2])) for v in verts], [], faces); me.materials.append(M[m]); me.update(); o = bpy.data.objects.new(name, me); o.location = B(at); col.objects.link(o)
    for k, v in extra.items(): o[k] = v
    return o


BOX = [(0, 1, 2, 3), (5, 4, 7, 6), (4, 0, 3, 7), (1, 5, 6, 2), (3, 2, 6, 7), (4, 5, 1, 0)]
def block(name, x0, x1, y0, y1, z0, z1, m, col, **extra):
    """方块，原点在底面正中。z0 是前沿，z1 是后沿。"""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return mesh(name, v, BOX, m, col, ((x0 + x1) / 2, y0, (z0 + z1) / 2), **extra)


def ribbon(name, line, zf, zb, thick, col):
    """一条路：顶面、前头的断面。"""
    v, f = [], []
    for x, y in line: v += [(x, y, zf), (x, y, zb), (x, y - thick, zf), (x, y - thick, zb)]
    for i in range(len(line) - 1): a, b = 4 * i, 4 * i + 4; f += [(a, b, b + 1, a + 1), (a + 2, b + 2, b, a), (b + 3, a + 3, a + 1, b + 1)]
    return mesh(name, v, f, "road", col)


g = group("路"); ribbon("路_低街", LOW, FRONT, BACK, 3.0, g); ribbon("路_上半村", UP, UPF, UPB, .4, g)
for n, zt in ((9, -20.6), (14, -21.4)):
    p = BY[n]; a, b, y0, y1 = p["x0"] + .26, p["x1"] - .26, p["y"], p["y"] + p["h"]; k = 34; v, f = [], []
    for i in range(k): z0, z1 = -4.6 + (zt + 4.6) * i / k, -4.6 + (zt + 4.6) * (i + 1) / k; t0, t1 = y0 + (y1 - y0) * i / k, y0 + (y1 - y0) * (i + 1) / k; q = len(v); v += [(a, t0, z0), (b, t0, z0), (b, t1, z0), (a, t1, z0), (b, t1, z1), (a, t1, z1)]; f += [(q, q + 1, q + 2, q + 3), (q + 3, q + 2, q + 4, q + 5)]
    mesh("%02d_%s" % (n, p["name"].replace("，", "_")), v, f, "road", g, ((a + b) / 2, y0, -4.6))
G = now["ground"]; xs, zs = np.arange(-60, 212, 1.0), np.arange(4, -61, -1.0); ix, iz = np.arange(0, 272, 2), np.arange(0, 65, 2); nx = len(ix)                 # 地形两米一格
G = G.copy(); k_ = (xs[None, :] < -38) & (zs[:, None] > -9); G[k_] = np.minimum(G[k_], -.1)                          # 门洞往左的地以后要重做，先压到路面底下，别挡着看
v = [(xs[i], G[j, i] - .06, zs[j]) for j in iz for i in ix]; f = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(len(iz) - 1) for i in range(nx - 1)]
mesh("地形_近处", v, f, "land", group("地形"))
g = group("地块")
for p in P:
    n = p["n"]
    if n in (1, 9, 14, 16, 18, 19, 20, 25, 26): continue
    ex = {"大小": "宽%.1f 深%.1f 高%.1f" % (p["x1"] - p["x0"], p["d"], p["h"]), "不能动": p["lock"], "能改": p["free"], "多半归": p["who"]}
    y0 = p["y"] - (.35 if n in (29,) else .5 if n == 30 else 0); y1 = p["y"] - .02 if n in (29, 30) else p["y"] + p["h"]
    block("%02d_%s" % (n, p["name"].replace("，", "_")), p["x0"], p["x1"], y0, y1, p["z"], p["z"] - p["d"], "plot", g, **ex)
    if n == 30: block("30_风雨廊桥_顶", p["x0"], p["x1"], p["y"] + 2.7, p["y"] + p["h"], p["z"], p["z"] - p["d"], "plot", g); [block("30_廊桥前柱_%02d" % i, x - .1, x + .1, p["y"], p["y"] + 2.7, -23.0, -23.2, "plot", g) for i, x in enumerate(np.arange(p["x0"], p["x1"] + .1, 2.75))]
info = lambda p: {"大小": "宽%.1f 深%.1f 高%.1f" % (p["x1"] - p["x0"], p["d"], p["h"]), "不能动": p["lock"], "能改": p["free"], "多半归": p["who"]}
p = BY[16]; block("16_寨门_门楼", p["x0"], p["x1"], p["y"] + 3.4, p["y"] + p["h"], p["z"], p["z"] - p["d"], "plot", g, **info(p)); block("16_寨门_后头那面墙", p["x0"], p["x1"], p["y"], p["y"] + 3.4, -2.6, -2.95, "plot", g)
p = BY[26]; a, b, y = p["x0"], p["x1"], p["y"]; mesh("26_残石古亭_檐和顶", [(a, y + 3.7, 1.5), (b, y + 3.7, 1.5), (171.2, y + 6.8, 1.5), (a, y + 3.7, -2.0), (b, y + 3.7, -2.0), (171.2, y + 6.8, -2.0)], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], "plot", g, (170.7, y, 0), **info(p)); [block("26_残石古亭_后柱%d" % i, x - .13, x + .13, y, y + 3.7, -9.0, -9.3, "plot", g) for i, x in enumerate((166.6, 170.3, 174.0))]
from mathutils.geometry import tessellate_polygon
def prism(name, rings, f0, f1, m, col, at=(0, 0, 0), **extra):
    """一片带洞的板：rings 是正面的轮廓（第一圈是外形，后头是洞），f0、f1 把 (横, 高) 变成前脸、后脸上的点。"""
    flat = [p for r in rings for p in r]; k = len(flat); tri = tessellate_polygon([[Vector((x, y, 0)) for x, y in r] for r in rings]); v = [f0(*p) for p in flat] + [f1(*p) for p in flat]; f = [tuple(t) for t in tri] + [tuple(i + k for i in t[::-1]) for t in tri]; q = 0
    for r in rings: n = len(r); f += [(q + i, q + (i + 1) % n, k + q + (i + 1) % n, k + q + i) for i in range(n)]; q += n
    o = mesh(name, v, f, m, col, at, **extra); import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o


from mathutils import Vector
s = D.SUN; zf, zb = D.CLIFFZ; on = lambda t: (lambda u, v: (lambda p: (p[0], v, p[1]))(D.gate(u, t))); w = D.arch()
prism("01_出城门洞_山", [D.CLIFF, D.HOLE], lambda x, y: (x, y, zf), lambda x, y: (x, y, zb), "plot", g, (-45.0, 0, zf), **info(BY[1]))
for i, ((z, pts), t) in enumerate(zip(D.BEHIND, (2.0, 3.0, 4.0))): prism("01_出城门洞_后头的山_%d" % (i + 1), [pts], lambda x, y: (x, y, z), lambda x, y: (x, y, z - t), "plot", g, (pts[1][0], 0, z))
prism("01_出城门洞_石墙和拱门", [[(s["wa"], 0)] + w + [(s["wb"], 0), (s["wb"], s["wall"]), (s["wa"], s["wall"])]], on(0), on(-s["thick"]), "plot", g, (s["ax"], 0, s["az"]))
mesh("18_老枯树_树干", [(94.6 + math.cos(a) * r, y, -4.4 + math.sin(a) * r) for y, r in ((2.0, .45), (7.6, .28)) for a in np.arange(6) * math.pi / 3], [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)], "plot", g, (94.6, 2.33, -4.4))
g = group("死的"); w = D.WINDOW; block("死_修锁铺的窗", w["x"] - w["half"], w["x"] + w["half"], w["y0"], w["y1"], w["z"] + .06, w["z"] - .06, "lock", g); w = D.SOLID; block("死_落壁影贴的墙", w["x0"], w["x1"], w["y0"], w["y1"], w["z"] + .04, w["z"] - .1, "lock", g)
l = D.light(); mesh("晴天_铺在路上的光", [(x, .015, z) for x, z in l], [(3, 2, 1, 0)], "sun", g); mesh("晴天_门里头", [on(-2.6)(-2.4, 0), on(-2.6)(2.4, 0), on(-2.6)(2.4, 4.0), on(-2.6)(-2.4, 4.0)], [(0, 1, 2, 3)], "sun", g)
g = group("灯")
for n, x, y, z in D.LAMPS:
    r = .16; v = [(x + r, y, z), (x - r, y, z), (x, y + r, z), (x, y - r, z), (x, y, z + r), (x, y, z - r)]; mesh("灯_" + n, v, [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)], "lamp", g, (x, y, z))
g = group("人"); body = [(-.13, .13, .0, .80), (-.20, .20, .80, 1.50), (-.11, .11, 1.50, 1.75)]; v, f = [], []
for a, b, y0, y1 in body: q = len(v); v += [(a, y0, .11), (b, y0, .11), (b, y1, .11), (a, y1, .11), (a, y0, -.11), (b, y0, -.11), (b, y1, -.11), (a, y1, -.11)]; f += [tuple(q + i for i in t) for t in BOX]
man = mesh("人_V4", v, f, "man", g); man.data.name = "人_1.75米"; man.location = B(cams["V4"]["hero"])
for n, c in cams.items():
    if c["room"] != "shop" and n != "V4": o = bpy.data.objects.new("人_" + n, man.data); o.location = B(c["hero"]); g.objects.link(o)
g = group("镜头"); worst = 0; shift = {}
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; order = [n for n in SHOTS if n in cams]
for i, n in enumerate(order):
    c = cams[n]; d = bpy.data.cameras.new("镜头_%s_%s" % (n, SHOTS[n][0].replace("，", "_"))); o = bpy.data.objects.new(d.name, d); g.objects.link(o); o.location = B(c["cam"]); o.rotation_euler = (math.pi / 2 + c["tilt"], 0, 0); wide = c["size"] * 16 / 9
    d.sensor_fit = "HORIZONTAL"; d.sensor_width = 36; d.lens = c["near"] * 36 / wide; d.shift_y = c["off"][1] / wide; d.clip_start, d.clip_end = (15.4 if c["room"] == "upper" else 1), 2000; d.display_size = 2; o["这一屏"] = SHOTS[n][1]
    if abs(d.shift_y) > 1e-6: shift[n] = d.shift_y
    im = bpy.data.images.load("%s/small/%s.jpg" % (tmp, n) if n != "V1新" else glob.glob(out + "/镜头/V1新_*_底图.jpg")[0]); im.pack(); d.show_background_images = True; b = d.background_images.new(); b.image = im; b.alpha = .55; b.display_depth = "BACK"
    k = sc.timeline_markers.new(n, frame=i + 1); k.camera = o
sc.frame_start, sc.frame_end = 1, len(order); sc.camera = bpy.data.objects["镜头_V4_修锁铺"]; bpy.context.view_layer.update()
for n in order:                                                # 核对：同一串点，游戏里落在哪、Blender 的镜头里落在哪
    c = cams[n]; o = next(o for o in g.objects if o.name.startswith("镜头_%s_" % n))
    for q in c["pts"]:
        r = world_to_camera_view(sc, o, Vector(B(q[:3]))); worst = max(worst, abs(r.x * 1920 - q[3]), abs((1 - r.y) * 1080 - q[4]))
print("Blender 的镜头跟游戏最多差 %.4f 像素" % worst, "要挪镜头的", shift)
tri = now["q"].reshape(-1, 3); g = group("现在的样子_只看别用", True); mesh("现在的样子", tri.tolist(), [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tri) // 3)], "now", g)
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=out + "/第一章_底子.blend", compress=True)
for n in shift: bpy.data.objects.remove(next(o for o in bpy.data.objects if o.name.startswith("镜头_%s_" % n)))              # glb 里存不了挪过的镜头
if "现在的样子_只看别用" in bpy.data.collections: bpy.data.collections.remove(bpy.data.collections["现在的样子_只看别用"])
bpy.ops.export_scene.gltf(filepath=out + "/第一章_底子.glb", export_format="GLB", export_cameras=True, export_yup=True, export_extras=True, export_apply=False)
print("面", sum(len(m.polygons) for m in bpy.data.meshes), "件", len(bpy.data.objects))
