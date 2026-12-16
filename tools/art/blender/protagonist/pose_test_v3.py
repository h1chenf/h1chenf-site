"""hero_v3 骨架试动：摆一个迈步、一个举刀，侧面各渲一张，看长影下摆和手臂跟不跟得住。

  blender -b <输出目录>/hero_v3.blend --python pose_test_v3.py -- <输出目录>
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
rig = bpy.data.objects["hero_rig"]
sc = bpy.context.scene


def pose(rot):
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler((0, 0, 0))
    for name, (x, y, z) in rot.items():
        rig.pose.bones[name].rotation_euler = Euler((math.radians(x), math.radians(y), math.radians(z)))
    bpy.context.view_layer.update()


# 骨头沿 +Y（局部），侧视平面里前后摆是绕局部 X 轴
STRIDE = {"thigh_n": (38, 0, 0), "shin_n": (-30, 0, 0), "thigh_f": (-30, 0, 0), "shin_f": (-35, 0, 0),
          "uarm_f": (25, 0, 0), "uarm_n": (-15, 0, 0), "spine": (6, 0, 0)}
RAISE = {"uarm_n": (100, 0, 0), "farm_n": (40, 0, 0), "sword": (60, 0, 0), "thigh_n": (20, 0, 0), "shin_n": (-15, 0, 0),
         "thigh_f": (-15, 0, 0)}
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
nt = w.node_tree
bgn = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
if bgn is None:
    bgn = nt.nodes.new("ShaderNodeBackground")
    outn = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None) or nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bgn.outputs[0], outn.inputs[0])
bgn.inputs["Color"].default_value = (0.40, 0.42, 0.44, 1)
for nm, e, c, r in (("key", 2.2, (1, 1, 1), (50, 0, -40)), ("rim", 4.0, (0.82, 0.9, 1.0), (70, 0, 160))):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "SUN"))
    L.data.energy, L.data.color = e, c
    L.rotation_euler = [math.radians(v) for v in r]
    sc.collection.objects.link(L)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type = "ORTHO"
sc.collection.objects.link(cam)
sc.camera = cam
cam.location = Vector((0, -6.0, 0.95))
cam.rotation_euler = (math.radians(90), 0, 0)
cam.data.ortho_scale = 2.4
sc.render.resolution_x, sc.render.resolution_y = 900, 1000
sc.cycles.samples = 32
for name, p in (("stride", STRIDE), ("raise", RAISE)):
    pose(p)
    sc.render.filepath = os.path.join(OUT, "review_pose_%s.png" % name)
    bpy.ops.render.render(write_still=True)
print("[pose_test] done")
