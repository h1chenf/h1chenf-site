"""镜头、快看渲染。镜头是照用户那张 1344×768 的图反推的。"""
import bpy, math, numpy as np, time
import kit as k
F, D, HC, HY = 1152.0, 16.0, 1.055, 569.0      # 焦距(像素)、镜头离人走的那条线多远、镜头高、地平线在图上第几行
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.use_denoising = True; s.view_settings.view_transform = 'Standard'; s.world = bpy.data.worlds.new('天'); return s
def main_cam(name='主镜头'):
    c = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.sensor_width = 36; c.lens = F / 1344 * 36; c.shift_y = (HY - 384) / 1344; c.clip_end = 200; o.location = (0, -D, HC); o.rotation_euler = (math.pi / 2, 0, 0); return o
def cam(loc, at, lens=50, name='看'):
    from mathutils import Vector
    c = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.lens = lens; c.clip_end = 200; o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def px(p):
    p = np.asarray(p, float); d = p[..., 1] + D; return np.stack([672 + p[..., 0] / d * F, HY - (p[..., 2] - HC) / d * F], -1)
def mat(name, col, rough=.7, metal=0, tone=True, emit=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF'] if 'Principled BSDF' in nt.nodes else [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; c = (*col, 1)
    if tone:
        a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'tone'; x = nt.nodes.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; x.inputs[0].default_value = col; nt.links.new(a.outputs['Fac'], x.inputs['Scale']); nt.links.new(x.outputs[0], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = c
    if emit: b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = c; return m
def obj(name, m, ma, smooth=35, coll=None):
    me = m if isinstance(m, bpy.types.Mesh) else k.to_mesh(name, m, smooth); me.materials.append(ma) if ma else None; o = bpy.data.objects.new(name, me); (coll or bpy.context.scene.collection).objects.link(o); return o
def area(loc, at, size, power, col=(1, 1, 1), name='灯'):
    from mathutils import Vector
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = power; l.color = col; o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def sky(v, col=(1, 1, 1)):
    w = bpy.context.scene.world; w.use_nodes = True; b = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    if not b.outputs[0].links: o = [n for n in w.node_tree.nodes if n.type == 'OUTPUT_WORLD']; o = o[0] if o else w.node_tree.nodes.new('ShaderNodeOutputWorld'); w.node_tree.links.new(b.outputs[0], o.inputs[0])
    b.inputs[0].default_value = (*col, 1); b.inputs[1].default_value = v
def shot(path, c, w=672, h=384, spp=24, exposure=0):
    s = bpy.context.scene; s.camera = c; s.render.resolution_x = w; s.render.resolution_y = h; s.cycles.samples = spp; s.render.filepath = path; s.view_settings.exposure = exposure; s.render.image_settings.file_format = 'PNG'; t = time.time(); bpy.ops.render.render(write_still=True); print(path, round(time.time() - t, 1), 's', flush=True)
