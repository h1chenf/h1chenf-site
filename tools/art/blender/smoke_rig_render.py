"""Blender 无界面冒烟测试：建低模 → 绑骨 → 做一段循环动画 → 渲染序列帧 → 导出 GLB。

只验证工具链能跑通，不是美术产出：几何体小人、中性灰材质，
分辨率 / 帧率 / 帧数全部由参数给定，不锁死 docs/08 第 8 节的任何 [待定] 参数。

用法（setup.sh 装好的 venv 里）：
    tools/art/.venv/bin/python tools/art/blender/smoke_rig_render.py --out /tmp/taper-smoke
    可选：--res 64 --frames 8 --samples 8
"""

import argparse
import math
import os
import sys

import bpy


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, help="输出目录")
    p.add_argument("--res", type=int, default=64, help="渲染边长（测试值，非定稿像素高度）")
    p.add_argument("--frames", type=int, default=8, help="循环动画帧数")
    p.add_argument("--samples", type=int, default=8, help="Cycles 采样数")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    return p.parse_args(argv)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def flat_material(name, rgb):
    """平涂材质：只有底色，粗糙度拉满，不加任何贴图。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
    return mat


def add_box(name, size, loc, mat):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    ob.data.materials.append(mat)
    return ob


def build_figure():
    mat = flat_material("smoke_grey", (0.18, 0.18, 0.18))
    parts = [
        add_box("torso", (0.36, 0.2, 0.5), (0, 0, 1.15), mat),
        add_box("head", (0.24, 0.22, 0.26), (0, 0, 1.58), mat),
        add_box("leg_L", (0.13, 0.14, 0.85), (0.1, 0, 0.45), mat),
        add_box("leg_R", (0.13, 0.14, 0.85), (-0.1, 0, 0.45), mat),
        add_box("arm_L", (0.1, 0.1, 0.6), (0.26, 0, 1.1), mat),
        add_box("arm_R", (0.1, 0.1, 0.6), (-0.26, 0, 1.1), mat),
    ]
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = "SmokeFigure"
    return body


def build_armature():
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    arm = bpy.context.active_object
    arm.name = "SmokeRig"
    eb = arm.data.edit_bones
    root = eb[0]
    root.name = "spine"
    root.head, root.tail = (0, 0, 0.9), (0, 0, 1.45)

    def bone(name, head, tail, parent):
        b = eb.new(name)
        b.head, b.tail = head, tail
        b.parent = parent
        return b

    bone("head", (0, 0, 1.45), (0, 0, 1.75), root)
    bone("leg.L", (0.1, 0, 0.88), (0.1, 0, 0.02), root)
    bone("leg.R", (-0.1, 0, 0.88), (-0.1, 0, 0.02), root)
    bone("arm.L", (0.26, 0, 1.4), (0.26, 0, 0.8), root)
    bone("arm.R", (-0.26, 0, 1.4), (-0.26, 0, 0.8), root)
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm


def skin(body, arm):
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")


def animate(arm, frames):
    scn = bpy.context.scene
    scn.frame_start, scn.frame_end = 1, frames
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    swing = {"leg.L": 1, "leg.R": -1, "arm.L": -1, "arm.R": 1}
    for f in range(1, frames + 1):
        t = (f - 1) / frames * 2 * math.pi
        for name, sign in swing.items():
            pb = arm.pose.bones[name]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (sign * 0.5 * math.sin(t), 0, 0)
            pb.keyframe_insert("rotation_euler", frame=f)
    bpy.ops.object.mode_set(mode="OBJECT")


def camera_and_light(res, samples):
    scn = bpy.context.scene
    bpy.ops.object.camera_add(location=(4, 0, 0.9), rotation=(math.pi / 2, 0, math.pi / 2))
    cam = bpy.context.active_object
    cam.data.type = "ORTHO"  # 横版侧视正交
    cam.data.ortho_scale = 2.0
    scn.camera = cam
    bpy.ops.object.light_add(type="SUN", location=(2, -2, 4))
    bpy.context.active_object.data.energy = 3.0

    scn.render.engine = "CYCLES"
    scn.cycles.device = "CPU"
    scn.cycles.samples = samples
    scn.render.resolution_x = scn.render.resolution_y = res
    scn.render.resolution_percentage = 100
    scn.render.film_transparent = True  # 透明底，方便 Godot / 手修
    scn.render.filter_size = 0.01  # 关掉像素滤波的软边，接近硬边像素
    scn.render.image_settings.file_format = "PNG"
    scn.render.image_settings.color_mode = "RGBA"


def main():
    args = parse_args()
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    reset_scene()
    body = build_figure()
    arm = build_armature()
    skin(body, arm)
    animate(arm, args.frames)
    camera_and_light(args.res, args.samples)

    scn = bpy.context.scene
    scn.render.filepath = os.path.join(out, "frames", "walk_")
    bpy.ops.render.render(animation=True)

    glb = os.path.join(out, "smoke_figure.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_animations=True,
                              export_anim_slide_to_zero=True)  # 第 1 帧对齐 t=0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "smoke_figure.blend"))

    faces = len(body.data.polygons)
    print(f"[smoke] blender {bpy.app.version_string} faces={faces} "
          f"frames={args.frames} res={args.res} -> {out}")


if __name__ == "__main__":
    main()
